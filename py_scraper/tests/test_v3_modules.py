"""V3 module registration tests."""

import asyncio
import unittest
from datetime import datetime
from unittest.mock import patch

from src.link_scraper.app.bootstrap import load_modules
from src.link_scraper.app.context import AppContext
from src.link_scraper.app.contracts import ScheduleSpec
from src.link_scraper.app.scheduler import AppScheduler
from src.link_scraper.app.task_registry import TaskRegistry
from src.link_scraper.config.settings import Settings
from src.link_scraper.modules.allstarlink.jobs.node_list_snapshot_job import NodeListSnapshotJob
from src.link_scraper.modules.allstarlink.services.node_list_snapshot_service import NodeListSnapshotService
from src.link_scraper.modules.allstarlink.module import AllStarLinkModule
from src.link_scraper.modules.allstarlink.jobs.node_online_count_job import NodeOnlineCountJob
from src.link_scraper.modules.allstarlink.jobs.node_topology_job import NodeTopologyJob
from src.link_scraper.modules.aredn.mappers import ArednRecordMapper
from src.link_scraper.modules.aredn.models.domain import ArednNodeSnapshot
from src.link_scraper.modules.aredn.models.payload import ArednWorldMapPayload
from src.link_scraper.modules.aredn.module import ArednModule
from src.link_scraper.modules.aredn.jobs.online_snapshot_job import ArednOnlineSnapshotJob
from src.link_scraper.modules.aredn.services.online_snapshot_service import (
    ArednOnlineSnapshotService,
)
from src.link_scraper.modules.brandmeister.jobs.device_master_job import BrandMeisterDeviceMasterJob
from src.link_scraper.modules.brandmeister.module import BrandMeisterModule
from src.link_scraper.utils.geo_enricher import GeoEnricher


class FakePriorityQueue:
    def __init__(self) -> None:
        self.size = 0
        self.tasks = []
        self.locked = False
        self.cleared = 0

    async def get_size(self):
        return self.size if self.size else len(self.tasks)

    async def clear(self):
        self.tasks = []
        self.size = 0
        self.cleared += 1
        return None

    async def acquire_batch_lock(self):
        if self.locked:
            return False
        self.locked = True
        return True

    async def release_batch_lock(self):
        self.locked = False
        return None

    async def batch_enqueue(self, batch_data):
        self.tasks.extend(batch_data)
        self.size = len(self.tasks)
        return len(batch_data)

    async def dequeue(self):
        if self.locked or not self.tasks:
            return None
        node_id, _priority = self.tasks.pop(0)
        self.size = len(self.tasks)
        return node_id

    async def is_batch_locked(self):
        return self.locked


class FakeBatchManager:
    async def initialize_batch_no(self, mysql_manager):
        return "2026031410"

    async def create_next_batch_no(self):
        return "2026032010"

    async def get_or_create_current_hour_batch_no(self):
        return "2026032010"


class FakeClosable:
    async def close(self):
        return None


class FakeRedisPipeline:
    def __init__(self, client) -> None:
        self.client = client
        self.commands = []

    def set(self, key, value, ex=None):
        self.commands.append((key, value))
        return self

    async def execute(self):
        for key, value in self.commands:
            self.client.values[key] = value
        return True


class FakeRedisClient(FakeClosable):
    def __init__(self) -> None:
        self.values = {}

    async def set(self, key, value, **kwargs):
        if kwargs.get("nx") and key in self.values:
            return False
        self.values[key] = value
        return True

    async def get(self, key):
        return self.values.get(key)

    async def mget(self, keys):
        return [self.values.get(key) for key in keys]

    async def delete(self, key):
        self.values.pop(key, None)
        return 1

    def pipeline(self):
        return FakeRedisPipeline(self)


class FakeMySQLManager(FakeClosable):
    def __init__(self) -> None:
        self.transactions = []
        self.queries = []

    async def execute_statement(self, query, params=None):
        self.transactions.append([(query, params)])

    async def execute_transaction(self, statements):
        self.transactions.append(statements)

    async def execute_many(self, query, params_list):
        self.transactions.append([(query, params) for params in params_list])

    async def execute_query(self, query):
        self.queries.append(query)
        return []


class FakeCounter:
    nodes_created = 0
    relationships_created = 0
    properties_set = 0
    nodes_deleted = 0
    relationships_deleted = 0


class FakeSummary:
    def __init__(self, **kwargs) -> None:
        self.counters = FakeCounter()
        for key, value in kwargs.items():
            setattr(self.counters, key, value)


class FakeGraphManager(FakeClosable):
    def __init__(self) -> None:
        self.write_calls = []
        self.read_calls = []

    async def execute_write(self, query, **params):
        self.write_calls.append((query, params))
        if "MERGE (n:Node" in query:
            return FakeSummary(nodes_created=len(params.get("nodes", [])), properties_set=len(params.get("nodes", [])))
        if "MERGE (src)-[r:CONNECTED_TO]->(dst)" in query:
            return FakeSummary(
                relationships_created=len(params.get("links", [])),
                properties_set=len(params.get("links", [])),
            )
        return FakeSummary()

    async def execute_read(self, query, **params):
        self.read_calls.append((query, params))
        if "RETURN unique_id" in query:
            return [{"unique_id": unique_id} for unique_id in params.get("unique_ids", [])]
        return []


class FakeRateLimiter:
    async def can_make_request(self):
        return True


class FakeIntervalJob:
    def __init__(self) -> None:
        self.name = "fake.interval"
        self.schedule_spec = ScheduleSpec(
            mode="interval",
            interval_seconds=0.01,
            cooldown_seconds=0.01,
            max_consecutive_failures=3,
        )
        self.run_count = 0
        self.shutdown_called = False

    async def start(self) -> None:
        await self.run_once()

    async def run_once(self) -> None:
        self.run_count += 1
        if self.run_count == 1:
            raise RuntimeError("boom")

    async def shutdown(self) -> None:
        self.shutdown_called = True


class FakeContinuousJob:
    def __init__(self) -> None:
        self.name = "fake.continuous"
        self.schedule_spec = ScheduleSpec(mode="continuous")
        self.started = 0
        self.shutdown_called = False

    async def start(self) -> None:
        self.started += 1
        await asyncio.sleep(0.05)

    async def run_once(self) -> None:
        self.started += 1

    async def shutdown(self) -> None:
        self.shutdown_called = True


class FakeTimeoutJob:
    def __init__(self) -> None:
        self.name = "fake.timeout"
        self.schedule_spec = ScheduleSpec(
            mode="interval",
            interval_seconds=0.01,
            timeout_seconds=0.01,
            cooldown_seconds=0.01,
            max_consecutive_failures=1,
        )
        self.shutdown_called = False

    async def start(self) -> None:
        await self.run_once()

    async def run_once(self) -> None:
        await asyncio.sleep(0.05)

    async def shutdown(self) -> None:
        self.shutdown_called = True


class FakeArednClient:
    async def fetch_node_list(self):
        return ArednWorldMapPayload.from_dict(
            {
                "version": "1",
                "date": 1773825010390,
                "nodeInfo": [
                    {
                        "data": {
                            "node": "AA2CP-Brooklyn-NY-TUN",
                            "node_details": {"hardware": "Rocket M2"},
                            "tunnels": {"active_tunnel_count": 3},
                            "lat": 40.0,
                            "lon": -73.0,
                            "mlat": 40.1,
                            "mlon": -73.1,
                            "gridsquare": "FN30",
                            "meshrf": {"status": "on"},
                            "sysinfo": {"uptime": "1 day"},
                            "interfaces": [{"name": "wlan0"}],
                            "link_info": {
                                "10.1.1.2": {
                                    "hostname": "W2ABC-NODE-1",
                                    "linkType": "RF",
                                }
                            },
                            "lastseen": 1773824402,
                            "firstseen": 1773824402,
                        }
                    },
                    {
                        "data": {
                            "node": "W2ABC-NODE-1",
                            "node_details": {"hardware": "NanoStation"},
                            "tunnels": {"active_tunnel_count": 1},
                            "lat": 41.0,
                            "lon": -74.0,
                            "mlat": 41.1,
                            "mlon": -74.1,
                            "gridsquare": "FN20",
                            "meshrf": {"status": "on"},
                            "sysinfo": {"uptime": "2 day"},
                            "interfaces": [{"name": "eth0"}],
                            "link_info": {},
                            "lastseen": 1773824402,
                            "firstseen": 1773824402,
                        }
                    },
                ],
            }
        )

    async def close(self):
        return None


class FakeAllStarLinkClient:
    async def fetch_node_list(self):
        return {"rows": []}

    async def fetch_node_online_map(self):
        return {"features": []}

    async def close(self):
        return None


class FakeAllStarLinkMapper:
    def map_node_list(self, payload):
        return [
            {
                "node_id": 2105,
                "callsign": "KJ7OMO",
                "frequency": "443.000",
                "tone": "100.0",
                "location": "WA",
                "country": "US",
                "site_name": "Hub",
                "affiliation": "Club",
                "connections": 3,
                "link_count": 3,
                "latitude": 47.0,
                "longitude": -122.0,
            },
            {
                "node_id": 1001,
                "callsign": "N0NODE",
                "frequency": "146.520",
                "tone": "",
                "location": "OR",
                "country": "US",
                "site_name": "Simplex",
                "affiliation": "",
                "connections": 1,
                "link_count": 1,
                "latitude": 45.0,
                "longitude": -123.0,
            },
        ]

    def map_node_online_map(self, payload):
        return {}

    def attach_online_map(self, nodes, node_map):
        return nodes


class TestV3Modules(unittest.TestCase):
    def build_context(self) -> AppContext:
        settings = Settings.load()
        return AppContext(
            settings=settings,
            redis_client=FakeRedisClient(),
            relational_storage_manager=FakeMySQLManager(),
            graph_storage_manager=FakeGraphManager(),
            priority_queue=FakePriorityQueue(),
            allstarlink_rate_limiter=FakeRateLimiter(),
            bm_device_master_rate_limiter=FakeRateLimiter(),
            bm_cluster_rate_limiter=FakeRateLimiter(),
            bm_talkgroup_rate_limiter=FakeRateLimiter(),
            batch_manager=FakeBatchManager(),
        )

    def test_allstarlink_module_builds_jobs(self) -> None:
        module = AllStarLinkModule()

        jobs = module.build_jobs(self.build_context())

        self.assertEqual(len(jobs), 3)
        self.assertEqual(jobs[0].name, "allstarlink.node_topology")

    def test_aredn_module_builds_online_snapshot_job(self) -> None:
        module = ArednModule()
        jobs = module.build_jobs(self.build_context())

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].name, "aredn.online_snapshot")
        self.assertEqual(jobs[0].schedule_spec.mode, "continuous")

    def test_task_registry_collects_jobs_from_module(self) -> None:
        registry = TaskRegistry()
        registry.register_module(ArednModule(), self.build_context())

        self.assertEqual(len(registry.modules), 1)
        self.assertEqual(len(registry.jobs), 1)

    def test_bootstrap_loads_aredn_module(self) -> None:
        settings = Settings.load()
        settings.source_name = "aredn"
        settings.enabled_modules = ("aredn",)

        modules = load_modules(settings)

        self.assertEqual(len(modules), 1)
        self.assertEqual(modules[0].name, "aredn")

    def test_bootstrap_loads_multiple_modules(self) -> None:
        settings = Settings.load()
        settings.enabled_modules = ("allstarlink", "aredn", "brandmeister")

        modules = load_modules(settings)

        self.assertEqual([module.name for module in modules], ["allstarlink", "aredn", "brandmeister"])

    def test_bootstrap_skips_disabled_known_module(self) -> None:
        settings = Settings.load()
        settings.enabled_modules = ("allstarlink", "aredn", "brandmeister")
        settings.brandmeister.enabled = False

        modules = load_modules(settings)

        self.assertEqual([module.name for module in modules], ["allstarlink", "aredn"])

    def test_brandmeister_module_builds_jobs(self) -> None:
        module = BrandMeisterModule()

        jobs = module.build_jobs(self.build_context())

        self.assertEqual(len(jobs), 3)
        self.assertEqual([job.name for job in jobs], [
            "brandmeister.device_master",
            "brandmeister.cluster",
            "brandmeister.talkgroup",
        ])


class TestArednOnlineSnapshotService(unittest.IsolatedAsyncioTestCase):
    async def test_capture_and_sync_writes_mysql_and_neo4j(self) -> None:
        context = TestV3Modules().build_context()
        service = ArednOnlineSnapshotService(context)
        service.source_components.client = FakeArednClient()
        service.geo_enricher = GeoEnricher(
            redis_client=None,
            resolver=lambda coords: [
                {"cc": "US", "name": "New York"},
                {"cc": "US", "name": "Albany"},
            ],
        )

        await service.capture_and_sync("2026032010")

        self.assertEqual(len(context.relational_storage_manager.transactions), 2)
        statements = context.relational_storage_manager.transactions[0]
        self.assertEqual(len(statements), 7)
        self.assertEqual(statements[0][1]["count"], 2)
        self.assertIn("DELETE FROM ods_aredn_node_online_details", statements[1][0])
        self.assertIn("UPDATE dim_aredn_nodes_detail", statements[2][0])
        self.assertNotEqual(
            statements[0][1]["timestamp"],
            datetime.fromtimestamp(1773825010390 / 1000),
        )
        self.assertEqual(statements[3][1]["name"], "AA2CP-Brooklyn-NY-TUN")
        self.assertIn('"link_type": "RF"', statements[3][1]["connection_info"])
        self.assertEqual(statements[4][1]["name"], "W2ABC-NODE-1")
        self.assertEqual(statements[5][1]["name"], "AA2CP-Brooklyn-NY-TUN")
        self.assertEqual(statements[6][1]["name"], "W2ABC-NODE-1")
        self.assertEqual(len(context.graph_storage_manager.write_calls), 2)
        self.assertEqual(len(context.graph_storage_manager.read_calls), 1)
        topology_task_statement = context.relational_storage_manager.transactions[1][0]
        self.assertIn("neo4j_topology_task", topology_task_statement[0])
        self.assertEqual(topology_task_statement[1]["status"], "SUCCESS")
        await service.close()


class TestAllStarLinkNodeTopologyJob(unittest.IsolatedAsyncioTestCase):
    def test_runtime_builds_three_workers_with_shared_rate_limiter(self) -> None:
        context = TestV3Modules().build_context()
        job = NodeTopologyJob(context)

        self.assertEqual(len(job.runtime.workers), 3)
        self.assertTrue(
            all(worker.rate_limiter is context.allstarlink_rate_limiter for worker in job.runtime.workers)
        )

    def test_calculate_seconds_to_next_hour_rounds_up_at_hour_boundary(self) -> None:
        expected_now = datetime(2026, 3, 27, 22, 59, 58, 398000)

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return expected_now

        with patch(
            "src.link_scraper.modules.allstarlink.jobs.node_topology_job.datetime",
            FrozenDateTime,
        ):
            self.assertEqual(NodeTopologyJob(TestV3Modules().build_context())._calculate_seconds_to_next_hour(), 3602)

    async def test_job_skips_rerun_when_current_batch_already_success(self) -> None:
        context = TestV3Modules().build_context()
        context.priority_queue.size = 0
        context.redis_client.values["allstarlink:node_list_snapshot:last_summary"] = (
            '{"source_name":"allstarlink","batch_no":"2026032010","status":"success","captured_at":"2026-03-20T10:00:00","node_count":1,"connected_node_count":1}'
        )
        job = NodeTopologyJob(context)
        job._calculate_seconds_to_next_hour = lambda: 0

        await job.run_once()

        self.assertEqual(len(context.relational_storage_manager.transactions), 0)


class TestAllStarLinkNodeListSnapshotJob(unittest.IsolatedAsyncioTestCase):
    def test_calculate_seconds_to_next_hour_rounds_up_at_hour_boundary(self) -> None:
        expected_now = datetime(2026, 3, 27, 22, 59, 58, 398000)

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return expected_now

        with patch(
            "src.link_scraper.modules.allstarlink.jobs.node_list_snapshot_job.datetime",
            FrozenDateTime,
        ):
            self.assertEqual(NodeListSnapshotJob(TestV3Modules().build_context())._calculate_seconds_to_next_hour(), 2)

    async def test_start_waits_until_next_hour_before_first_snapshot(self) -> None:
        job = NodeListSnapshotJob(TestV3Modules().build_context())
        calls = []

        async def fake_sleep(seconds):
            calls.append(seconds)
            job._running = False

        async def fake_run_once():
            calls.append("run_once")

        job._calculate_seconds_to_next_hour = lambda: 123
        job.run_once = fake_run_once

        with patch("src.link_scraper.modules.allstarlink.jobs.node_list_snapshot_job.asyncio.sleep", fake_sleep):
            await job.start()

        self.assertEqual(calls, [123])


class TestAllStarLinkNodeListSnapshotService(unittest.IsolatedAsyncioTestCase):
    async def test_capture_snapshot_refreshes_topology_queue_from_same_node_list(self) -> None:
        context = TestV3Modules().build_context()
        service = NodeListSnapshotService(context)
        service.source_components.client = FakeAllStarLinkClient()
        service.source_components.mapper = FakeAllStarLinkMapper()
        service.geo_enricher = GeoEnricher(redis_client=None, resolver=lambda coords: [])

        snapshot = await service.capture_snapshot()

        self.assertIsNotNone(snapshot)
        self.assertEqual(snapshot.batch_no, "2026032010")
        self.assertEqual(context.priority_queue.tasks, [(2105, 3)])
        self.assertEqual(context.priority_queue.cleared, 1)
        self.assertEqual(len(context.relational_storage_manager.queries), 2)
        await service.close()


class TestAllStarLinkNodeOnlineCountJob(unittest.TestCase):
    def test_calculate_seconds_to_next_hour_rounds_up_to_avoid_early_start(self) -> None:
        expected_now = datetime(2026, 3, 27, 22, 59, 58, 398000)

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return expected_now

        with patch(
            "src.link_scraper.modules.allstarlink.jobs.node_online_count_job.datetime",
            FrozenDateTime,
        ):
            self.assertEqual(NodeOnlineCountJob(TestV3Modules().build_context())._calculate_seconds_to_next_hour(), 2)


class TestArednOnlineSnapshotJob(unittest.IsolatedAsyncioTestCase):
    def test_seconds_to_next_hour_rounds_up_to_avoid_early_start(self) -> None:
        expected_now = datetime(2026, 3, 27, 22, 59, 58, 398000)

        class FrozenDateTime(datetime):
            @classmethod
            def now(cls, tz=None):
                return expected_now

        with patch(
            "src.link_scraper.modules.aredn.jobs.online_snapshot_job.datetime",
            FrozenDateTime,
        ):
            self.assertEqual(ArednOnlineSnapshotJob._seconds_to_next_hour(), 2)

    async def test_startup_recovery_clears_stale_lock(self) -> None:
        context = TestV3Modules().build_context()
        context.redis_client.values["aredn:online_snapshot:state"] = (
            '{"status": "running", "batch_no": "2026032010", "updated_at": "2026-03-20T10:00:00"}'
        )
        context.redis_client.values["aredn:online_snapshot:run_lock"] = "stale-token"
        job = ArednOnlineSnapshotJob(context)

        action = await job._decide_next_action()

        self.assertEqual(action, "resume")
        self.assertNotIn("aredn:online_snapshot:run_lock", context.redis_client.values)

    async def test_recovery_waits_when_lock_still_exists_after_startup(self) -> None:
        context = TestV3Modules().build_context()
        context.redis_client.values["aredn:online_snapshot:state"] = (
            '{"status": "running", "batch_no": "2026032010", "updated_at": "2026-03-20T10:00:00"}'
        )
        context.redis_client.values["aredn:online_snapshot:run_lock"] = "active-token"
        job = ArednOnlineSnapshotJob(context)
        job._startup_recovery_pending = False

        action = await job._decide_next_action()

        self.assertEqual(action, "retry")


class TestArednGraphLinkMapping(unittest.TestCase):
    def test_map_graph_links_normalizes_hostname_and_deduplicates_bidirectional_edges(self) -> None:
        node_a = ArednNodeSnapshot(
            name="AA2CP-Brooklyn-NY-TUN",
            callsign="AA2CP",
            node_details={},
            tunnels={},
            lat=40.0,
            lon=-73.0,
            mlat=40.1,
            mlon=-73.1,
            latitude=40.1,
            longitude=-73.1,
            gridsquare="FN30",
            meshrf={},
            sysinfo={},
            interfaces=[],
            link_info={"10.1.1.2": {"hostname": "w2abc-node-1", "linkType": "RF"}},
            lastseen=1,
            firstseen=1,
            connections=1,
            batch_no="2026032010",
        )
        node_b = ArednNodeSnapshot(
            name="W2ABC-NODE-1",
            callsign="W2ABC",
            node_details={},
            tunnels={},
            lat=41.0,
            lon=-74.0,
            mlat=41.1,
            mlon=-74.1,
            latitude=41.1,
            longitude=-74.1,
            gridsquare="FN20",
            meshrf={},
            sysinfo={},
            interfaces=[],
            link_info={"10.1.1.1": {"hostname": "AA2CP-Brooklyn-NY-TUN.local.mesh", "linkType": "DtD"}},
            lastseen=1,
            firstseen=1,
            connections=1,
            batch_no="2026032010",
        )

        links = ArednRecordMapper.map_graph_links([node_a, node_b])

        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].src_unique_id, "AA2CP-Brooklyn-NY-TUN_2026032010")
        self.assertEqual(links[0].dst_unique_id, "W2ABC-NODE-1_2026032010")
        self.assertEqual(links[0].link_type, "DtD")


class TestBrandMeisterJobStartup(unittest.IsolatedAsyncioTestCase):
    async def test_job_runs_immediately_when_current_batch_status_is_missing(self) -> None:
        context = TestV3Modules().build_context()
        job = BrandMeisterDeviceMasterJob(context)

        action = await job._decide_next_action()

        self.assertEqual(action, "resume")
        await job.shutdown()

    async def test_job_waits_for_next_hour_when_current_batch_already_succeeded(self) -> None:
        context = TestV3Modules().build_context()
        context.redis_client.values["bm:task:status:device_master:2026032010"] = (
            '{"task_name":"device_master","batch_no":"2026032010","status":"SUCCESS"}'
        )
        job = BrandMeisterDeviceMasterJob(context)

        action = await job._decide_next_action()

        self.assertEqual(action, "sleep")
        await job.shutdown()

    async def test_job_continues_current_hour_when_batch_is_running(self) -> None:
        context = TestV3Modules().build_context()
        context.redis_client.values["bm:task:status:device_master:2026032010"] = (
            '{"task_name":"device_master","batch_no":"2026032010","status":"RUNNING"}'
        )
        job = BrandMeisterDeviceMasterJob(context)

        action = await job._decide_next_action()

        self.assertEqual(action, "resume")
        await job.shutdown()


class TestAppScheduler(unittest.IsolatedAsyncioTestCase):
    async def test_scheduler_isolates_interval_job_failures(self) -> None:
        interval_job = FakeIntervalJob()
        continuous_job = FakeContinuousJob()
        scheduler = AppScheduler([interval_job, continuous_job])

        scheduler_task = asyncio.create_task(scheduler.start())
        await asyncio.sleep(0.06)
        await scheduler.shutdown()
        await scheduler_task

        self.assertGreaterEqual(interval_job.run_count, 2)
        self.assertGreaterEqual(continuous_job.started, 1)
        self.assertTrue(interval_job.shutdown_called)
        self.assertTrue(continuous_job.shutdown_called)

        interval_state = scheduler.get_job_state("fake.interval")
        continuous_state = scheduler.get_job_state("fake.continuous")
        self.assertIsNotNone(interval_state)
        self.assertIsNotNone(interval_state.last_failure_at)
        self.assertIsNotNone(interval_state.last_success_at)
        self.assertEqual(interval_state.consecutive_failures, 0)
        self.assertIsNotNone(continuous_state.last_started_at)

    async def test_scheduler_records_timeout_failures(self) -> None:
        timeout_job = FakeTimeoutJob()
        scheduler = AppScheduler([timeout_job])

        scheduler_task = asyncio.create_task(scheduler.start())
        await asyncio.sleep(0.04)
        await scheduler.shutdown()
        await scheduler_task

        state = scheduler.get_job_state("fake.timeout")
        self.assertIsNotNone(state)
        self.assertIsNotNone(state.last_failure_at)
        self.assertIn("TimeoutError", state.last_error)
        self.assertTrue(timeout_job.shutdown_called)
