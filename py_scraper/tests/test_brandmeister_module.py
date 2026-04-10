"""BrandMeister 模块测试。"""

import asyncio
import json
import unittest
from datetime import datetime
from types import SimpleNamespace

from src.link_scraper.modules.brandmeister.models.domain import BrandMeisterClusterSnapshot
from src.link_scraper.modules.brandmeister.models.domain import BrandMeisterDeviceSnapshot
from src.link_scraper.modules.brandmeister.repositories.brandmeister_graph_repository import (
    BrandMeisterGraphRepository,
)
from src.link_scraper.modules.brandmeister.repositories.brandmeister_mysql_repository import (
    BrandMeisterMySQLRepository,
)
from src.link_scraper.modules.brandmeister.repositories.brandmeister_redis_repository import (
    BrandMeisterRedisRepository,
)
from src.link_scraper.modules.brandmeister.services.cluster_service import BrandMeisterClusterService
from src.link_scraper.modules.brandmeister.services.device_master_service import (
    BrandMeisterDeviceMasterService,
)
from src.link_scraper.modules.brandmeister.services.talkgroup_service import BrandMeisterTalkgroupService
from src.link_scraper.modules.brandmeister.utils.country_resolver import (
    resolve_cluster_country,
    resolve_talkgroup_country,
)
from src.link_scraper.modules.brandmeister.utils.status_mapper import standardize_status


class FakeRedisClient:
    def __init__(self) -> None:
        self.values = {}
        self.lists = {}
        self.sets = {}
        self.expirations = {}

    async def set(self, key, value, **kwargs):
        if kwargs.get("nx") and key in self.values:
            return False
        self.values[key] = value
        return True

    async def get(self, key):
        return self.values.get(key)

    async def delete(self, key):
        self.values.pop(key, None)
        self.lists.pop(key, None)
        self.sets.pop(key, None)
        return 1

    async def rpush(self, key, *values):
        self.lists.setdefault(key, [])
        self.lists[key].extend(values)
        return len(self.lists[key])

    async def lpop(self, key):
        items = self.lists.get(key, [])
        if not items:
            return None
        return items.pop(0)

    async def llen(self, key):
        return len(self.lists.get(key, []))

    async def sadd(self, key, *values):
        self.sets.setdefault(key, set()).update(values)
        return len(self.sets[key])

    async def smembers(self, key):
        return self.sets.get(key, set())

    async def srem(self, key, value):
        self.sets.setdefault(key, set()).discard(value)
        return 1

    async def expire(self, key, seconds):
        self.expirations[key] = seconds
        return 1


class FakeRateLimiter:
    async def can_make_request(self):
        return True

    def get_remaining_time(self):
        return 0.0


class FakeMySQLManager:
    def __init__(self) -> None:
        self.transactions = []

    async def execute_transaction(self, statements):
        self.transactions.append(statements)


class FakeNeo4jManager:
    def __init__(self) -> None:
        self.calls = []

    async def execute_write(self, query, **kwargs):
        self.calls.append((query, kwargs))


class FakeClusterRestClient:
    def __init__(self, payload) -> None:
        self.payload = payload

    async def fetch_clusters(self):
        return list(self.payload)

    async def close(self):
        return None


class FakeTalkgroupRestClient:
    def __init__(self, talkgroups, devices_by_tg) -> None:
        self.talkgroups = talkgroups
        self.devices_by_tg = devices_by_tg

    async def fetch_talkgroups(self):
        return dict(self.talkgroups)

    async def fetch_talkgroup_devices(self, tg_id):
        return list(self.devices_by_tg.get(int(tg_id), []))

    async def close(self):
        return None


class FailingTalkgroupRestClient(FakeTalkgroupRestClient):
    def __init__(self, talkgroups, failed_tg_id) -> None:
        super().__init__(talkgroups, {})
        self.failed_tg_id = failed_tg_id

    async def fetch_talkgroup_devices(self, tg_id):
        if int(tg_id) == self.failed_tg_id:
            raise RuntimeError(f"查询 TG {tg_id} 设备失败")
        return []


class SlowTalkgroupRestClient(FakeTalkgroupRestClient):
    def __init__(self, talkgroups, devices_by_tg, slow_tg_ids) -> None:
        super().__init__(talkgroups, devices_by_tg)
        self.slow_tg_ids = {int(tg_id) for tg_id in slow_tg_ids}
        self.calls = {}

    async def fetch_talkgroup_devices(self, tg_id):
        tg_id = int(tg_id)
        self.calls[tg_id] = self.calls.get(tg_id, 0) + 1
        if tg_id in self.slow_tg_ids:
            await asyncio.sleep(0.05)
        return list(self.devices_by_tg.get(tg_id, []))


class FakeDeviceMasterRealtimeClient:
    async def fetch_repeater_hotspot_payload(self):
        return []

    async def fetch_terminal_payload(self):
        return []

    async def close(self):
        return None


class FailingDeviceMasterRestClient:
    async def fetch_masters(self):
        return [{"id": 4601}]

    async def fetch_devices_by_master(self, master_id):
        raise RuntimeError(f"主站 {master_id} 设备明细接口失败")

    async def close(self):
        return None


class FakeClusterMySQLRepository:
    def __init__(self) -> None:
        self.persisted_batches = []

    async def persist_cluster_snapshot(self, clusters):
        self.persisted_batches.append([cluster.cluster_id for cluster in clusters])


class FakeTalkgroupMySQLRepository:
    def __init__(self) -> None:
        self.batch_sizes = []

    async def upsert_talkgroup_snapshots(self, talkgroups):
        self.batch_sizes.append(len(talkgroups))


class SlowTalkgroupMySQLRepository(FakeTalkgroupMySQLRepository):
    def __init__(self) -> None:
        super().__init__()
        self.started = asyncio.Event()
        self.allow_finish = asyncio.Event()

    async def upsert_talkgroup_snapshots(self, talkgroups):
        self.batch_sizes.append(len(talkgroups))
        self.started.set()
        await self.allow_finish.wait()


class FailingClusterMySQLRepository(FakeClusterMySQLRepository):
    async def persist_cluster_snapshot(self, clusters):
        raise RuntimeError("集群落库失败")


class FakeGraphRepository:
    def __init__(self) -> None:
        self.cluster_batches = []
        self.cluster_relation_batches = []
        self.talkgroup_batches = []
        self.talkgroup_edge_calls = []

    async def upsert_clusters(self, clusters):
        self.cluster_batches.append([cluster.cluster_id for cluster in clusters])

    async def sync_cluster_master_edges(self, relations):
        self.cluster_relation_batches.append(len(relations))

    async def upsert_talkgroups(self, talkgroups):
        self.talkgroup_batches.append([talkgroup.tg_id for talkgroup in talkgroups])

    async def sync_talkgroup_edges(self, talkgroup, relations):
        self.talkgroup_edge_calls.append((talkgroup.tg_id, len(relations)))


def build_brandmeister_context(*, talkgroup_batch_size: int = 2):
    return SimpleNamespace(
        settings=SimpleNamespace(
            brandmeister=SimpleNamespace(
                max_parallel_jobs=3,
                source=SimpleNamespace(
                    realtime_url="https://example.invalid/infoService/",
                    api_base_url="https://example.invalid/v2/",
                    request_timeout_seconds=30.0,
                    talkgroup_batch_size=talkgroup_batch_size,
                )
            ),
            network=SimpleNamespace(
                max_retries=1,
                retry_backoff=1,
                cooldown_429=1,
            ),
        ),
        bm_device_master_rate_limiter=FakeRateLimiter(),
        bm_cluster_rate_limiter=FakeRateLimiter(),
        bm_talkgroup_rate_limiter=FakeRateLimiter(),
        redis_client=FakeRedisClient(),
        relational_storage_manager=None,
        graph_storage_manager=None,
    )


class TestBrandMeisterUtils(unittest.TestCase):
    def test_talkgroup_country_rule_matches_frontend_special_cases(self) -> None:
        self.assertEqual(resolve_talkgroup_country("91"), "GLOBAL")
        self.assertEqual(resolve_talkgroup_country("4000"), "")
        self.assertEqual(resolve_talkgroup_country("24401"), "AX")
        self.assertEqual(resolve_talkgroup_country("3100"), "US")

    def test_cluster_country_rule_matches_frontend_prefix_map(self) -> None:
        self.assertEqual(resolve_cluster_country("232010"), "AT")
        self.assertEqual(resolve_cluster_country("310123"), "US")

    def test_status_text_is_standardized(self) -> None:
        self.assertEqual(standardize_status(3, None), (3, "Both slots linked"))
        self.assertEqual(standardize_status(None, "Both Slots Linked"), (3, "Both slots linked"))
        self.assertEqual(standardize_status(None, "Linked in DMO mode"), (4, "DMO"))


class TestBrandMeisterRedisRepository(unittest.IsolatedAsyncioTestCase):
    async def test_pending_batches_are_isolated_by_batch_no(self) -> None:
        repository = BrandMeisterRedisRepository(FakeRedisClient())

        await repository.enqueue_items("talkgroup", "2026040310", [91, 93])
        await repository.enqueue_retry_item("talkgroup", "2026040309", 4000)

        self.assertEqual(await repository.list_pending_batches("talkgroup"), ["2026040309", "2026040310"])
        self.assertEqual(await repository.dequeue_retry_item("talkgroup", "2026040309"), 4000)
        self.assertEqual(await repository.dequeue_queue_item("talkgroup", "2026040310"), 91)
        self.assertEqual(await repository.get_queue_size("talkgroup", "2026040310"), 1)

        await repository.clear_batch("talkgroup", "2026040309")

        self.assertEqual(await repository.list_pending_batches("talkgroup"), ["2026040310"])

    async def test_clear_stale_batches_keeps_only_current_batch(self) -> None:
        repository = BrandMeisterRedisRepository(FakeRedisClient())

        await repository.enqueue_items("talkgroup", "2026040309", [91])
        await repository.enqueue_retry_item("talkgroup", "2026040310", 92)
        await repository.enqueue_items("talkgroup", "2026040311", [93])

        cleared = await repository.clear_stale_batches("talkgroup", "2026040310")

        self.assertEqual(cleared, ["2026040309", "2026040311"])
        self.assertEqual(await repository.list_pending_batches("talkgroup"), ["2026040310"])
        self.assertEqual(await repository.get_queue_size("talkgroup", "2026040309"), 0)
        self.assertEqual(await repository.get_queue_size("talkgroup", "2026040311"), 0)
        self.assertEqual(await repository.get_retry_size("talkgroup", "2026040310"), 1)

    async def test_task_status_is_stored_as_json(self) -> None:
        client = FakeRedisClient()
        repository = BrandMeisterRedisRepository(client)

        await repository.set_task_status("cluster", "2026040310", "RUNNING", expected_count=10)

        stored = json.loads(client.values["bm:task:status:cluster:2026040310"])
        self.assertEqual(stored["task_name"], "cluster")
        self.assertEqual(stored["batch_no"], "2026040310")
        self.assertEqual(stored["status"], "RUNNING")
        self.assertEqual(stored["expected_count"], 10)
        self.assertEqual(
            client.expirations["bm:task:status:cluster:2026040310"],
            BrandMeisterRedisRepository.EXPIRE_TTL_SECONDS,
        )

    async def test_queue_related_keys_are_refreshed_with_three_hour_ttl(self) -> None:
        client = FakeRedisClient()
        repository = BrandMeisterRedisRepository(client)

        await repository.enqueue_items("talkgroup", "2026040310", [91, 93])
        await repository.enqueue_retry_item("talkgroup", "2026040310", 4000)
        await repository.update_batch_meta("2026040310", status="RUNNING")

        self.assertEqual(
            client.expirations["bm:queue:talkgroup:2026040310"],
            BrandMeisterRedisRepository.EXPIRE_TTL_SECONDS,
        )
        self.assertEqual(
            client.expirations["bm:retry:talkgroup:2026040310"],
            BrandMeisterRedisRepository.EXPIRE_TTL_SECONDS,
        )
        self.assertEqual(
            client.expirations["bm:pending_batches:talkgroup"],
            BrandMeisterRedisRepository.EXPIRE_TTL_SECONDS,
        )
        self.assertEqual(
            client.expirations["bm:batch:meta:2026040310"],
            BrandMeisterRedisRepository.EXPIRE_TTL_SECONDS,
        )


class TestBrandMeisterMySQLRepository(unittest.IsolatedAsyncioTestCase):
    async def test_talkgroup_upsert_uses_transactional_batches(self) -> None:
        manager = FakeMySQLManager()
        repository = BrandMeisterMySQLRepository(manager)
        original_batch_size = BrandMeisterMySQLRepository.BATCH_SIZE
        BrandMeisterMySQLRepository.BATCH_SIZE = 2
        try:
            talkgroups = [
                SimpleNamespace(
                    batch_no="2026040310",
                    snapshot_time=datetime(2026, 4, 3, 10, 0, 0),
                    tg_id=tg_id,
                    name=f"TG {tg_id}",
                    connections=1,
                    country="US",
                )
                for tg_id in (91, 92, 93)
            ]

            await repository.upsert_talkgroup_snapshots(talkgroups)
        finally:
            BrandMeisterMySQLRepository.BATCH_SIZE = original_batch_size

        self.assertEqual(len(manager.transactions), 1)
        statements = manager.transactions[0]
        self.assertEqual(len(statements), 4)
        self.assertEqual([len(params) for _query, params in statements], [2, 1, 2, 1])


class TestBrandMeisterGraphRepository(unittest.IsolatedAsyncioTestCase):
    async def test_upsert_devices_does_not_write_extra_map_to_neo4j(self) -> None:
        manager = FakeNeo4jManager()
        repository = BrandMeisterGraphRepository(manager)

        devices = [
            BrandMeisterDeviceSnapshot(
                batch_no="2026040610",
                snapshot_time=datetime(2026, 4, 6, 10, 0, 0),
                node_id=2082,
                callsign="TEST2082",
                device_type=2,
                hardware="Hytera",
                firmware="1.0",
                priority_description="normal",
                description="demo",
                extra={
                    "banner": "b6587840-7f28-4a62-81b5-46d1f0b9bdac",
                    "instance": "2082",
                    "type": "Hytera Multi-Site Connect",
                    "raw_extra": "",
                },
            )
        ]

        await repository.upsert_devices(devices)

        self.assertEqual(len(manager.calls), 1)
        query, kwargs = manager.calls[0]
        self.assertNotIn("d.extra = node.extra", query)
        self.assertNotIn("extra", kwargs["nodes"][0])


class TestBrandMeisterServices(unittest.IsolatedAsyncioTestCase):
    async def test_device_master_service_logs_failed_master_id_in_chinese(self) -> None:
        context = build_brandmeister_context()
        service = BrandMeisterDeviceMasterService(context)
        service.realtime_client = FakeDeviceMasterRealtimeClient()
        service.rest_client = FailingDeviceMasterRestClient()

        with self.assertLogs(
            "src.link_scraper.modules.brandmeister.services.device_master_service",
            level="ERROR",
        ) as captured:
            with self.assertRaisesRegex(RuntimeError, "4601"):
                await service.capture_and_sync("2026040310")

        joined = "\n".join(captured.output)
        self.assertIn("设备主站任务执行失败", joined)
        self.assertIn("涉及主站=4601", joined)
        self.assertIn("错误原因=主站 4601 设备明细接口失败", joined)

    async def test_cluster_service_clears_stale_batches_before_current_batch(self) -> None:
        context = build_brandmeister_context()
        service = BrandMeisterClusterService(context)
        service.rest_client = FakeClusterRestClient(
            [
                {
                    "id": 310123,
                    "clusterName": "Current",
                    "masterId": 3101,
                    "talkgroup": 3100,
                    "repeatersOnly": False,
                    "connections": 5,
                }
            ]
        )
        service.mysql_repository = FakeClusterMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        previous_cluster = BrandMeisterClusterSnapshot(
            batch_no="2026040309",
            snapshot_time=datetime(2026, 4, 3, 9, 0, 0),
            cluster_id=232010,
            name="Previous",
            master_id=2322,
            country="AT",
            talkgroup=232,
            repeaters_only=0,
            connections=3,
        )
        await service.redis_repository.enqueue_json_items(
            "cluster",
            "2026040309",
            [service._serialize_cluster(previous_cluster)],
        )

        await service.capture_and_sync("2026040310")

        self.assertEqual(service.mysql_repository.persisted_batches, [[310123]])
        self.assertEqual(service.graph_repository.cluster_batches, [[310123]])
        self.assertEqual(await service.redis_repository.list_pending_batches("cluster"), [])
        current_meta = json.loads(context.redis_client.values["bm:batch:meta:2026040310"])
        self.assertEqual(current_meta["status"], "SUCCESS")

    async def test_cluster_service_clears_stale_batches_before_seeding_current_batch(self) -> None:
        context = build_brandmeister_context()
        service = BrandMeisterClusterService(context)
        order = []

        async def fake_clear_stale_batches(task_name, keep_batch_no):
            order.append(("clear", task_name, keep_batch_no))
            return ["2026040309"]

        async def fake_seed(batch_no, clusters):
            order.append(("seed", batch_no, len(clusters)))

        async def fake_process_batch(batch_no, update_status):
            order.append(("process", batch_no, update_status))

        service.rest_client = FakeClusterRestClient([])
        service._process_batch = fake_process_batch
        service._ensure_current_batch_seeded = fake_seed
        service.redis_repository.clear_stale_batches = fake_clear_stale_batches

        await service.capture_and_sync("2026040310")
        self.assertEqual(
            order,
            [
                ("clear", "cluster", "2026040310"),
                ("seed", "2026040310", 0),
                ("process", "2026040310", False),
            ],
        )

    async def test_cluster_service_logs_failed_cluster_id_in_chinese(self) -> None:
        context = build_brandmeister_context()
        service = BrandMeisterClusterService(context)
        service.rest_client = FakeClusterRestClient(
            [
                {
                    "id": 310123,
                    "clusterName": "Current",
                    "masterId": 3101,
                    "talkgroup": 3100,
                    "repeatersOnly": False,
                    "connections": 5,
                }
            ]
        )
        service.mysql_repository = FailingClusterMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        with self.assertLogs(
            "src.link_scraper.modules.brandmeister.services.cluster_service",
            level="ERROR",
        ) as captured:
            with self.assertRaisesRegex(RuntimeError, "集群落库失败"):
                await service.capture_and_sync("2026040310")

        joined = "\n".join(captured.output)
        self.assertIn("BrandMeister", joined)
        self.assertIn("310123", joined)
        self.assertIn("集群落库失败", joined)

    async def test_talkgroup_service_flushes_mysql_in_configured_batches(self) -> None:
        context = build_brandmeister_context(talkgroup_batch_size=2)
        service = BrandMeisterTalkgroupService(context)
        service.rest_client = FakeTalkgroupRestClient(
            {"91": "World Wide", "92": "Regional", "93": "Local"},
            {
                91: [{"id": 1001, "slot": 1}],
                92: [{"id": 1002, "slot": 2}],
                93: [{"id": 1003, "slot": 1}],
            },
        )
        service.mysql_repository = FakeTalkgroupMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        await service.capture_and_sync("2026040310")

        self.assertEqual(service.mysql_repository.batch_sizes, [2, 1])
        self.assertEqual(service.graph_repository.talkgroup_batches, [[91, 92], [93]])
        self.assertEqual(
            service.graph_repository.talkgroup_edge_calls,
            [(91, 1), (92, 1), (93, 1)],
        )

    async def test_talkgroup_service_logs_failed_tg_id_in_chinese(self) -> None:
        context = build_brandmeister_context(talkgroup_batch_size=2)
        service = BrandMeisterTalkgroupService(context)
        service.rest_client = FailingTalkgroupRestClient(
            {"91": "World Wide", "92": "Regional"},
            failed_tg_id=92,
        )
        service.mysql_repository = FakeTalkgroupMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        with self.assertLogs(
            "src.link_scraper.modules.brandmeister.services.talkgroup_service",
            level="ERROR",
        ) as captured:
            await service.capture_and_sync("2026040310")

        joined = "\n".join(captured.output)
        self.assertIn("BrandMeister TalkGroup", joined)
        self.assertIn("92", joined)
        self.assertIn("查询 TG 92 设备失败", joined)
        self.assertEqual(service.graph_repository.talkgroup_batches, [[91]])

    async def test_talkgroup_service_requeues_timeout_without_blocking_current_round(self) -> None:
        context = build_brandmeister_context(talkgroup_batch_size=2)
        service = BrandMeisterTalkgroupService(context)
        service.TALKGROUP_FETCH_TIMEOUT_SECONDS = 0.01
        service.rest_client = SlowTalkgroupRestClient(
            {"91": "World Wide", "92": "Regional", "93": "Local"},
            {
                91: [{"id": 1001, "slot": 1}],
                92: [{"id": 1002, "slot": 2}],
                93: [{"id": 1003, "slot": 1}],
            },
            slow_tg_ids={92},
        )
        service.mysql_repository = FakeTalkgroupMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        await service.capture_and_sync("2026040310")

        self.assertEqual(service.rest_client.calls[92], service.RETRY_MAX_ATTEMPTS)
        self.assertEqual(service.graph_repository.talkgroup_batches, [[91, 93]])
        self.assertEqual(
            await service.redis_repository.get_retry_size(service.TASK_NAME, "2026040310"),
            0,
        )

    async def test_talkgroup_service_enqueues_next_flush_while_previous_flush_running(self) -> None:
        context = build_brandmeister_context(talkgroup_batch_size=1)
        service = BrandMeisterTalkgroupService(context)
        service.rest_client = FakeTalkgroupRestClient(
            {"91": "World Wide", "92": "Regional"},
            {
                91: [{"id": 1001, "slot": 1}],
                92: [{"id": 1002, "slot": 2}],
            },
        )
        service.mysql_repository = SlowTalkgroupMySQLRepository()
        service.graph_repository = FakeGraphRepository()

        task = asyncio.create_task(service.capture_and_sync("2026040310"))
        await asyncio.wait_for(service.mysql_repository.started.wait(), timeout=1.0)
        self.assertEqual(
            await service.redis_repository.get_queue_size(service.TASK_NAME, "2026040310"),
            0,
        )

        service.mysql_repository.allow_finish.set()
        await task

        self.assertEqual(service.mysql_repository.batch_sizes, [1, 1])
        self.assertEqual(service.graph_repository.talkgroup_batches, [[91], [92]])

    async def test_talkgroup_service_clears_stale_batches_before_current_batch(self) -> None:
        context = build_brandmeister_context(talkgroup_batch_size=2)
        service = BrandMeisterTalkgroupService(context)
        order = []

        async def fake_clear_stale_batches(task_name, keep_batch_no):
            order.append(("clear", task_name, keep_batch_no))
            return ["2026040309"]

        async def fake_seed(batch_no, talkgroup_ids):
            order.append(("seed", batch_no, tuple(talkgroup_ids)))

        async def fake_process_batch(batch_no, talkgroups, update_status):
            order.append(("process", batch_no, tuple(sorted(talkgroups.keys())), update_status))

        service.rest_client = FakeTalkgroupRestClient({"91": "World Wide"}, {})
        service._process_batch = fake_process_batch
        service._ensure_current_batch_seeded = fake_seed
        service.redis_repository.clear_stale_batches = fake_clear_stale_batches

        await service.capture_and_sync("2026040310")
        self.assertEqual(
            order,
            [
                ("clear", "talkgroup", "2026040310"),
                ("seed", "2026040310", (91,)),
                ("process", "2026040310", ("91",), False),
            ],
        )
