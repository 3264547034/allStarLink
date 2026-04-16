"""BrandMeister device/master service。"""

from __future__ import annotations

import logging

from ....utils.geo_enricher import GeoEnricher
from ..repositories import BrandMeisterGraphRepository, BrandMeisterMySQLRepository
from ..source import BrandMeisterMapper, BrandMeisterRealtimeClient, BrandMeisterRestClient
from ..utils import batch_no_to_datetime

logger = logging.getLogger(__name__)


class BrandMeisterDeviceMasterService:
    """执行 BrandMeister 设备与服务器抓取。"""

    def __init__(self, context) -> None:
        self.context = context
        self.mapper = BrandMeisterMapper()
        self.realtime_client = BrandMeisterRealtimeClient(
            context.settings.brandmeister.source,
            context.settings.network,
            context.bm_device_master_rate_limiter,
        )
        self.rest_client = BrandMeisterRestClient(
            context.settings.brandmeister.source,
            context.settings.network,
            context.bm_device_master_rate_limiter,
        )
        self.mysql_repository = BrandMeisterMySQLRepository(context.relational_storage_manager)
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)
        self.geo_enricher = GeoEnricher(context.redis_client)

    async def capture_and_sync(self, batch_no: str) -> None:
        snapshot_time = batch_no_to_datetime(batch_no)
        try:
            logger.info("BrandMeister 设备主站任务：开始抓取基础设备与主站列表，batch_no=%s", batch_no)
            list_payload = await self.realtime_client.fetch_repeater_hotspot_payload()
            terminal_payload = await self.realtime_client.fetch_terminal_payload()
            devices = self.mapper.map_realtime_devices(
                list_payload,
                terminal_payload,
                batch_no,
                snapshot_time,
            )
            masters_payload = await self.rest_client.fetch_masters()
            logger.info(
                "BrandMeister 设备主站任务：基础数据抓取完成，batch_no=%s，设备数=%s，主站数=%s",
                batch_no,
                len(devices),
                len(masters_payload),
            )
        except Exception as exc:
            logger.error(
                "BrandMeister 设备主站任务执行失败：batch_no=%s，涉及节点=%s，涉及主站=%s，错误原因=%s",
                batch_no,
                "无",
                "无",
                exc,
                exc_info=True,
            )
            raise

        detail_payloads: list[dict] = []
        connections_by_master: dict[int, int] = {}
        logger.info("BrandMeister 设备主站任务：开始逐个抓取主站下设备详情，batch_no=%s", batch_no)
        for master in masters_payload:
            master_id = master.get("id")
            if master_id is None:
                continue
            try:
                master_devices = await self.rest_client.fetch_devices_by_master(int(master_id))
            except Exception as exc:
                logger.error(
                    "BrandMeister 设备主站任务执行失败：batch_no=%s，涉及主站=%s，错误原因=%s",
                    batch_no,
                    master_id,
                    exc,
                    exc_info=True,
                )
                raise
            connections_by_master[int(master_id)] = len(master_devices)
            detail_payloads.extend(master_devices)

        try:
            logger.info(
                "BrandMeister 设备主站任务：开始处理并落库，batch_no=%s，设备详情数=%s",
                batch_no,
                len(detail_payloads),
            )
            self.mapper.merge_device_details(devices, detail_payloads)
            await self._enrich_devices(devices)
            masters = self.mapper.map_masters(
                masters_payload,
                batch_no,
                snapshot_time,
                connections_by_master,
            )
            count_records = self._build_count_records(devices, batch_no, snapshot_time)

            await self.mysql_repository.persist_device_master_snapshot(devices, masters, count_records)
            await self.graph_repository.upsert_masters(masters)
            await self.graph_repository.upsert_devices(devices)
            await self.graph_repository.sync_device_master_edges(
                self.mapper.map_device_master_relations(devices)
            )
            logger.info(
                "BrandMeister 设备主站任务：处理完成，batch_no=%s，设备数=%s，主站数=%s",
                batch_no,
                len(devices),
                len(masters),
            )
        except Exception as exc:
            logger.error(
                "BrandMeister 设备主站任务执行失败：batch_no=%s，涉及节点=%s，涉及主站=%s，错误原因=%s",
                batch_no,
                self._summarize_device_ids(devices),
                self._summarize_master_ids(masters_payload),
                exc,
                exc_info=True,
            )
            raise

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

    @staticmethod
    def _summarize_device_ids(devices, limit: int = 5) -> str:
        node_ids = [str(device.node_id) for device in devices[:limit]]
        if not node_ids:
            return "无"
        if len(devices) > limit:
            return f"{', '.join(node_ids)} 等{len(devices)}个节点"
        return ", ".join(node_ids)

    @staticmethod
    def _summarize_master_ids(masters_payload: list[dict], limit: int = 5) -> str:
        master_ids = [
            str(master_id)
            for master_id in (item.get("id") for item in masters_payload)
            if master_id is not None
        ]
        if not master_ids:
            return "无"
        sample = master_ids[:limit]
        if len(master_ids) > limit:
            return f"{', '.join(sample)} 等{len(master_ids)}个主站"
        return ", ".join(sample)
