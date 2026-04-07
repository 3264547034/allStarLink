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

    async def test_task_status_is_stored_as_json(self) -> None:
        client = FakeRedisClient()
        repository = BrandMeisterRedisRepository(client)

        await repository.set_task_status("cluster", "2026040310", "RUNNING", expected_count=10)

        stored = json.loads(client.values["bm:task:status:cluster:2026040310"])
        self.assertEqual(stored["task_name"], "cluster")
        self.assertEqual(stored["batch_no"], "2026040310")
        self.assertEqual(stored["status"], "RUNNING")
        self.assertEqual(stored["expected_count"], 10)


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
    async def test_cluster_service_processes_pending_batch_before_current_batch(self) -> None:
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

        self.assertEqual(service.mysql_repository.persisted_batches, [[232010], [310123]])
        self.assertEqual(service.graph_repository.cluster_batches, [[232010], [310123]])
        self.assertEqual(await service.redis_repository.list_pending_batches("cluster"), [])

        previous_meta = json.loads(context.redis_client.values["bm:batch:meta:2026040309"])
        current_meta = json.loads(context.redis_client.values["bm:batch:meta:2026040310"])
        self.assertEqual(previous_meta["status"], "SUCCESS")
        self.assertEqual(current_meta["status"], "SUCCESS")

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
