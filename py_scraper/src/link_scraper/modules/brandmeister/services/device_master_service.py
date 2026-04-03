"""BrandMeister device/master service。"""

from __future__ import annotations

from ....utils.geo_enricher import GeoEnricher
from ..repositories import BrandMeisterGraphRepository, BrandMeisterMySQLRepository
from ..source import BrandMeisterMapper, BrandMeisterRealtimeClient, BrandMeisterRestClient
from ..utils import batch_no_to_datetime


class BrandMeisterDeviceMasterService:
    """执行 BrandMeister 设备与服务器抓取。"""

    def __init__(self, context) -> None:
        self.context = context
        self.mapper = BrandMeisterMapper()
        self.realtime_client = BrandMeisterRealtimeClient(
            context.settings.brandmeister.source,
            context.settings.network,
        )
        self.rest_client = BrandMeisterRestClient(
            context.settings.brandmeister.source,
            context.settings.network,
        )
        self.mysql_repository = BrandMeisterMySQLRepository(context.relational_storage_manager)
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)
        self.geo_enricher = GeoEnricher(context.redis_client)

    async def capture_and_sync(self, batch_no: str) -> None:
        snapshot_time = batch_no_to_datetime(batch_no)
        list_payload = await self.realtime_client.fetch_repeater_hotspot_payload()
        terminal_payload = await self.realtime_client.fetch_terminal_payload()
        devices = self.mapper.map_realtime_devices(list_payload, terminal_payload, batch_no, snapshot_time)

        masters_payload = await self.rest_client.fetch_masters()
        detail_payloads: list[dict] = []
        connections_by_master: dict[int, int] = {}
        for master in masters_payload:
            master_id = master.get("id")
            if master_id is None:
                continue
            master_devices = await self.rest_client.fetch_devices_by_master(int(master_id))
            connections_by_master[int(master_id)] = len(master_devices)
            detail_payloads.extend(master_devices)

        self.mapper.merge_device_details(devices, detail_payloads)
        await self._enrich_devices(devices)
        masters = self.mapper.map_masters(masters_payload, batch_no, snapshot_time, connections_by_master)
        count_records = self._build_count_records(devices, batch_no, snapshot_time)

        await self.mysql_repository.persist_device_master_snapshot(devices, masters, count_records)
        await self.graph_repository.upsert_masters(masters)
        await self.graph_repository.upsert_devices(devices)
        await self.graph_repository.sync_device_master_edges(
            self.mapper.map_device_master_relations(devices)
        )

    async def close(self) -> None:
        await self.realtime_client.close()
        await self.rest_client.close()

    async def _enrich_devices(self, devices) -> None:
        candidates = [
            {
                "latitude": device.lat,
                "longitude": device.lon,
            }
            for device in devices
        ]
        enriched = await self.geo_enricher.enrich_nodes(candidates)
        for device, geo in zip(devices, enriched):
            geo_country = geo.get("geo_country_code", "")
            if geo_country:
                device.country = geo_country
            device.continent = geo.get("continent", "")
            if not device.city:
                device.city = geo.get("city", "")

    @staticmethod
    def _build_count_records(devices, batch_no: str, snapshot_time):
        counts = {1: 0, 2: 0, 3: 0}
        for device in devices:
            counts[device.device_type] = counts.get(device.device_type, 0) + 1
        return [
            {
                "batch_no": batch_no,
                "snapshot_time": snapshot_time,
                "device_type": device_type,
                "count": count,
            }
            for device_type, count in counts.items()
        ]
