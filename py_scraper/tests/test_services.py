"""
node_topology 任务服务测试。
"""

import unittest
from datetime import datetime

from src.link_scraper.modules.allstarlink.models.domain import CanonicalNode, CanonicalNodeBundle
from src.link_scraper.modules.allstarlink.models.domain.node_list_snapshot import NodeListSnapshot
from src.link_scraper.modules.allstarlink.models.domain.node_online_list_item import NodeOnlineListItem
from src.link_scraper.modules.allstarlink.models.payload import AslNodeDetailsPayload
from src.link_scraper.modules.allstarlink.repositories.node_topology_repository import (
    NodeTopologyRepositories,
)
from src.link_scraper.modules.allstarlink.services.node_list_snapshot_service import NodeListSnapshotService
from src.link_scraper.modules.allstarlink.services.node_topology_worker import NodeTopologyWorker
from src.link_scraper.modules.allstarlink.services.node_topology_parse_service import (
    NodeTopologyParseService,
)
from src.link_scraper.modules.allstarlink.services.node_topology_service import (
    NodeTopologyOdsService,
    NodeTopologySyncService,
)


class FakeSourceMapper:
    def __init__(self, bundle):
        self.bundle = bundle
        self.calls = []

    def map_node_detail(self, payload, batch_no=None):
        self.calls.append((payload, batch_no))
        return self.bundle


class FakeGraphRepository:
    def __init__(self) -> None:
        self.calls = []

    async def upsert_node(self, node, preserve_counters=False, preserve_uptime=False):
        self.calls.append(("node", node.node_id, preserve_counters, preserve_uptime))

    async def upsert_topology(self, node_id, connections):
        self.calls.append(("topology", node_id, len(connections)))

    async def delete_node_by_unique_id(self, unique_id):
        self.calls.append(("delete", unique_id))
        return True


class FakeDimNodeRepository:
    def __init__(self) -> None:
        self.calls = []

    async def update_node(self, node, update_current_link_count=True):
        self.calls.append((node.node_id, update_current_link_count))


class FakeOdsRepository:
    def __init__(self) -> None:
        self.calls = []

    async def insert_detail(self, detail):
        self.calls.append(detail)


class FakeQueue:
    async def dequeue(self):
        return None

    async def is_batch_locked(self):
        return False

    async def get_size(self):
        return 0


class FakeRateLimiter:
    async def can_make_request(self):
        return True


class FakeSyncService:
    def __init__(self) -> None:
        self.calls = []

    async def sync_bundle(self, bundle):
        self.calls.append(bundle)


class FakeStandaloneOdsService:
    def __init__(self) -> None:
        self.calls = []

    async def write_bundle(self, bundle):
        self.calls.append(bundle)


class FakeSnapshotRepository:
    def __init__(self, summary=None) -> None:
        self.summary = summary
        self.updated = []

    async def get_last_summary(self):
        return self.summary

    async def update_status(self, batch_no, status):
        self.updated.append((batch_no, status))
        if self.summary:
            self.summary = NodeListSnapshot(
                source_name=self.summary.source_name,
                batch_no=self.summary.batch_no,
                status=status,
                captured_at=self.summary.captured_at,
                node_count=self.summary.node_count,
                connected_node_count=self.summary.connected_node_count,
            )
        return self.summary


class FakeNodeListSnapshotRepository:
    def __init__(self, geo_map=None) -> None:
        self.geo_map = geo_map or {}
        self.calls = []

    async def get_dim_nodes_geo_map(self, items):
        self.calls.append([item.node_id for item in items])
        return self.geo_map


class TestServices(unittest.IsolatedAsyncioTestCase):
    def build_bundle(self) -> CanonicalNodeBundle:
        now = datetime(2026, 3, 13, 10, 0, 0)
        primary = CanonicalNode(
            node_id="2105",
            callsign="KJ7OMO",
            source_name="allstarlink",
            node_type="allstarlink",
            lat=40.5545,
            lon=-74.4601,
            apprptuptime=240706,
            total_keyups=21,
            total_tx_time=92,
            last_seen=now,
            active=True,
            updated_at=now,
            node_rank="Hub",
            features=["PRIDE Multi-mode HUB"],
            tone=None,
            location_desc="kimberlychase.com",
            hardware_type="Infrastructure",
            connections=1,
            batch_no="202603130001",
        )
        linked = CanonicalNode(
            node_id="520580",
            callsign="REMOTE",
            source_name="allstarlink",
            node_type="allstarlink",
            lat=32.6686,
            lon=-114.5991,
            apprptuptime=None,
            total_keyups=None,
            total_tx_time=None,
            last_seen=now,
            active=True,
            updated_at=now,
            node_rank="Repeater",
            features=[],
            tone=110.9,
            location_desc=None,
            hardware_type="Embedded Node",
            connections=None,
            batch_no="202603130001",
            record_kind="stub",
            data_completeness="partial",
        )
        return CanonicalNodeBundle(
            primary_node=primary,
            linked_nodes=[linked],
            connections=[],
            raw_payload={
                "stats": {
                    "user_node": {
                        "name": 2105,
                        "callsign": "KJ7OMO",
                        "node_frequency": "PRIDE Multi-mode HUB",
                        "node_tone": "kimberlychase.com",
                        "ipaddr": "209.222.4.140",
                        "is_nnx": "No",
                        "access_webtransceiver": "1",
                        "access_telephoneportal": "1",
                        "access_functionlist": "0",
                        "access_reverseautopatch": "1",
                        "server": {
                            "Affiliation": "Pride Radio Network",
                            "SiteName": "Pride Radio Network Hub",
                            "Latitude": "40.5545",
                            "Logitude": "-74.4601",
                            "udpport": 4569,
                        },
                    },
                    "data": {
                        "apprptvers": "3.7.1",
                        "totalkeyups": "21",
                        "totaltxtime": "92",
                        "seqno": "9645",
                        "timeouts": "0",
                        "apprptuptime": "240706",
                        "totalexecdcommands": "0",
                        "nodes": "",
                        "linkedNodes": [{"name": 520580}],
                    },
                }
            },
        )

    def build_repositories(self) -> NodeTopologyRepositories:
        return NodeTopologyRepositories(
            graph=FakeGraphRepository(),
            dim_node=FakeDimNodeRepository(),
            ods=FakeOdsRepository(),
        )

    def test_parse_service_delegates_to_mapper(self) -> None:
        bundle = self.build_bundle()
        mapper = FakeSourceMapper(bundle)
        service = NodeTopologyParseService(mapper)

        result = service.parse_node_detail({"x": 1}, "202603130001")

        self.assertIs(result, bundle)
        self.assertEqual(mapper.calls, [({"x": 1}, "202603130001")])

    async def test_sync_service_preserves_expected_write_order(self) -> None:
        repositories = self.build_repositories()
        service = NodeTopologySyncService(repositories)

        await service.sync_bundle(self.build_bundle())

        self.assertEqual(repositories.graph.calls[0][0], "node")
        self.assertEqual(repositories.graph.calls[0][1], "2105")
        self.assertEqual(repositories.graph.calls[1][0], "node")
        self.assertEqual(repositories.graph.calls[1][1], "520580")
        self.assertEqual(repositories.graph.calls[0], ("node", "2105", False, False))
        self.assertEqual(repositories.graph.calls[1], ("node", "520580", False, True))
        self.assertEqual(repositories.graph.calls[2], ("node", "520580", True, True))
        self.assertEqual(repositories.dim_node.calls[0], ("2105", True))
        self.assertEqual(repositories.dim_node.calls[1], ("520580", False))

    async def test_ods_service_writes_repository_record(self) -> None:
        repositories = self.build_repositories()
        service = NodeTopologyOdsService(repositories)

        await service.write_bundle(self.build_bundle())

        self.assertEqual(len(repositories.ods.calls), 1)
        self.assertEqual(repositories.ods.calls[0].node_id, 2105)

    async def test_worker_accepts_payload_model(self) -> None:
        bundle = self.build_bundle()
        mapper = FakeSourceMapper(bundle)
        parse_service = NodeTopologyParseService(mapper)
        sync_service = FakeSyncService()
        ods_service = FakeStandaloneOdsService()
        repositories = self.build_repositories()

        worker = NodeTopologyWorker(
            redis_queue=FakeQueue(),
            network_config=type("Config", (), {"request_delay_min": 0.0, "request_delay_max": 0.0})(),
            rate_limiter=FakeRateLimiter(),
            fetch_service=None,
            parse_service=parse_service,
            sync_service=sync_service,
            ods_service=ods_service,
            repositories=repositories,
        )

        payload = AslNodeDetailsPayload.from_dict(bundle.raw_payload)
        await worker._update_databases(payload)

        self.assertEqual(len(sync_service.calls), 1)
        self.assertEqual(len(ods_service.calls), 1)
        self.assertIs(sync_service.calls[0], bundle)
        self.assertIs(ods_service.calls[0], bundle)

    async def test_worker_marks_summary_success_when_queue_drained(self) -> None:
        snapshot_repository = FakeSnapshotRepository(
            NodeListSnapshot(
                source_name="allstarlink",
                batch_no="202603130001",
                status="running",
                captured_at=datetime(2026, 3, 13, 10, 0, 0),
                node_count=1,
                connected_node_count=1,
            )
        )
        worker = NodeTopologyWorker(
            redis_queue=FakeQueue(),
            network_config=type("Config", (), {"request_delay_min": 0.0, "request_delay_max": 0.0})(),
            rate_limiter=FakeRateLimiter(),
            fetch_service=None,
            parse_service=None,
            sync_service=None,
            ods_service=None,
            repositories=self.build_repositories(),
            snapshot_repository=snapshot_repository,
        )
        worker.set_batch_no("202603130001")

        await worker.process_queue()

        self.assertEqual(snapshot_repository.updated, [("202603130001", "success")])

    async def test_node_list_snapshot_service_skips_geo_update_when_values_unchanged(self) -> None:
        service = NodeListSnapshotService.__new__(NodeListSnapshotService)
        service.repository = FakeNodeListSnapshotRepository(
            {
                1001: {
                    "latitude": 39.1,
                    "longitude": 116.2,
                    "country": "CN",
                    "continent": "Asia",
                    "city": "Beijing",
                }
            }
        )

        items = [
            NodeOnlineListItem(
                node_id=1001,
                batch_no="2026041015",
                callsign="BG1AAA",
                frequency="438.500",
                tone="88.5",
                location="Beijing",
                country="China",
                site_name="Site",
                affiliation="Club",
                connections=3,
                latitude=39.1,
                longitude=116.2,
                geo_country_code="CN",
                continent="Asia",
                city="Beijing",
            )
        ]

        changed_items = await service._filter_geo_changed_items(items)

        self.assertEqual(changed_items, [])
        self.assertEqual(service.repository.calls, [[1001]])

    async def test_node_list_snapshot_service_keeps_only_geo_changed_items(self) -> None:
        service = NodeListSnapshotService.__new__(NodeListSnapshotService)
        service.repository = FakeNodeListSnapshotRepository(
            {
                1001: {
                    "latitude": 39.1,
                    "longitude": 116.2,
                    "country": "CN",
                    "continent": "Asia",
                    "city": "Beijing",
                },
                1002: {
                    "latitude": 31.2,
                    "longitude": 121.5,
                    "country": "CN",
                    "continent": "Asia",
                    "city": "Shanghai",
                },
            }
        )

        items = [
            NodeOnlineListItem(
                node_id=1001,
                batch_no="2026041015",
                callsign="BG1AAA",
                frequency="438.500",
                tone="88.5",
                location="Beijing",
                country="China",
                site_name="Site",
                affiliation="Club",
                connections=3,
                latitude=39.1,
                longitude=116.2,
                geo_country_code="CN",
                continent="Asia",
                city="Beijing",
            ),
            NodeOnlineListItem(
                node_id=1002,
                batch_no="2026041015",
                callsign="BG4BBB",
                frequency="439.500",
                tone="88.5",
                location="Shanghai",
                country="China",
                site_name="Site",
                affiliation="Club",
                connections=4,
                latitude=31.25,
                longitude=121.5,
                geo_country_code="CN",
                continent="Asia",
                city="Shanghai",
            ),
            NodeOnlineListItem(
                node_id=1003,
                batch_no="2026041015",
                callsign="BG7CCC",
                frequency="430.500",
                tone="88.5",
                location="Shenzhen",
                country="China",
                site_name="Site",
                affiliation="Club",
                connections=2,
                latitude=22.54,
                longitude=114.06,
                geo_country_code="CN",
                continent="Asia",
                city="Shenzhen",
            ),
        ]

        changed_items = await service._filter_geo_changed_items(items)

        self.assertEqual([item.node_id for item in changed_items], [1002, 1003])
