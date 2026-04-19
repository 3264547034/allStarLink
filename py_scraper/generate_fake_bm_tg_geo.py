"""
为 BrandMeister TG 生成模拟经纬度并回写 Neo4j / MySQL。

用途：
1. 查询 Neo4j 中所有 `bm_talkgroup` 节点
2. 根据 `country` 字段为每个 TG 生成可复现的模拟经纬度
3. 回写 Neo4j 的 `bm_talkgroup.lat/lon`
4. 回写 MySQL 中的 `dim_bm_talkgroup` 与 `ods_bm_talkgroup_all_1h`

说明：
1. 这里生成的是“用于地图展示的模拟坐标”，不是实际地理位置
2. 同一国家的 TG 会被分布在同一片伪造区域内，避免全部重叠
3. 坐标生成是确定性的；同一 `country + tg_id` 多次执行会得到相同结果
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache

import reverse_geocoder as rg
from src.link_scraper.config.settings import Settings
from src.link_scraper.database.mysql_manager import RelationalStorageManager
from src.link_scraper.database.neo4j_manager import GraphStorageManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TalkgroupGeoRecord:
    tg_id: int
    country: str
    lat: float
    lon: float


def _stable_fraction(seed: str) -> float:
    """把字符串稳定映射到 0~1 的浮点区间。"""

    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:16], 16) / float(0xFFFFFFFFFFFFFFFF)


def _normalize_country(country: str | None) -> str:
    normalized = (country or "").strip().upper()
    if normalized in {"", "NULL"}:
        return "ZZ"
    if normalized == "GLOBAL":
        return "GL"
    return normalized[:2]


@lru_cache(maxsize=1)
def _load_country_centers() -> dict[str, tuple[float, float]]:
    """
    基于 reverse_geocoder 自带城市数据，按国家码聚合出近似中心点。

    说明：
    1. 这是离线数据，不依赖外部网络
    2. 这里求的是“国家近似中心”，用于地图展示足够
    3. 比纯散列更符合国家码和地理位置的一致性
    """

    geocoder = rg.RGeocoder(mode=1, verbose=False)
    grouped: dict[str, list[tuple[float, float]]] = {}
    for location in geocoder.locations:
        country = _normalize_country(location.get("cc"))
        if country == "ZZ":
            continue
        try:
            lat = float(location["lat"])
            lon = float(location["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        grouped.setdefault(country, []).append((lat, lon))

    centers: dict[str, tuple[float, float]] = {}
    for country, coords in grouped.items():
        lat_sum = sum(lat for lat, _ in coords)
        lon_sum = sum(lon for _, lon in coords)
        centers[country] = (
            round(lat_sum / len(coords), 6),
            round(lon_sum / len(coords), 6),
        )
    return centers


def _fallback_country_anchor(country: str) -> tuple[float, float]:
    """兜底散列锚点，仅在本地城市库没有该国家时使用。"""

    lat_seed = _stable_fraction(f"{country}:anchor:lat")
    lon_seed = _stable_fraction(f"{country}:anchor:lon")
    anchor_lat = -55.0 + lat_seed * 110.0
    anchor_lon = -160.0 + lon_seed * 320.0
    return round(anchor_lat, 6), round(anchor_lon, 6)


def _country_anchor(country: str) -> tuple[float, float]:
    country_centers = _load_country_centers()
    if country in country_centers:
        return country_centers[country]
    return _fallback_country_anchor(country)


def generate_fake_geo(country: str | None, tg_id: int) -> tuple[float, float]:
    """
    根据国家码和 TG 号生成可复现的模拟经纬度。

    规则：
    1. 先为国家码生成一个稳定锚点
    2. 再根据 TG 号在锚点附近做小范围偏移
    3. 保证同一国家的 TG 聚集显示，但不会完全重叠
    """

    normalized_country = _normalize_country(country)
    anchor_lat, anchor_lon = _country_anchor(normalized_country)

    lat_offset = (_stable_fraction(f"{normalized_country}:{tg_id}:lat") - 0.5) * 1.2
    lon_offset = (_stable_fraction(f"{normalized_country}:{tg_id}:lon") - 0.5) * 1.8

    lat = max(min(anchor_lat + lat_offset, 89.0), -89.0)
    lon = max(min(anchor_lon + lon_offset, 179.0), -179.0)
    return round(lat, 6), round(lon, 6)


class BrandMeisterTalkgroupGeoBackfill:
    def __init__(
        self,
        mysql_manager: RelationalStorageManager,
        neo4j_manager: GraphStorageManager,
    ) -> None:
        self.mysql_manager = mysql_manager
        self.neo4j_manager = neo4j_manager

    async def run(self) -> None:
        logger.info("开始查询 Neo4j 中的 BrandMeister TG 节点")
        talkgroups = await self._load_talkgroups_from_neo4j()
        if not talkgroups:
            logger.info("未查询到任何 bm_talkgroup 节点，无需处理")
            return

        logger.info("共查询到 %s 个 TG 节点，开始生成模拟经纬度", len(talkgroups))
        geo_records = [
            TalkgroupGeoRecord(
                tg_id=int(item["tg_id"]),
                country=str(item.get("country") or ""),
                lat=generate_fake_geo(item.get("country"), int(item["tg_id"]))[0],
                lon=generate_fake_geo(item.get("country"), int(item["tg_id"]))[1],
            )
            for item in talkgroups
        ]

        await self._update_neo4j(geo_records)
        await self._update_mysql(geo_records)
        logger.info("BrandMeister TG 模拟经纬度回填完成，处理数量=%s", len(geo_records))

    async def _load_talkgroups_from_neo4j(self) -> list[dict]:
        return await self.neo4j_manager.execute_read(
            """
            MATCH (tg:bm_talkgroup)
            RETURN tg.tg_id AS tg_id, tg.country AS country
            ORDER BY tg.tg_id
            """
        )

    async def _update_neo4j(self, geo_records: list[TalkgroupGeoRecord]) -> None:
        logger.info("开始回写 Neo4j bm_talkgroup 节点经纬度")
        await self.neo4j_manager.execute_write(
            """
            UNWIND $rows AS row
            MATCH (tg:bm_talkgroup {tg_id: row.tg_id})
            SET tg.lat = row.lat,
                tg.lon = row.lon,
                tg.update_time = row.updated_at
            """,
            rows=[
                {
                    "tg_id": record.tg_id,
                    "lat": record.lat,
                    "lon": record.lon,
                    "updated_at": datetime.now().isoformat(),
                }
                for record in geo_records
            ],
        )
        logger.info("Neo4j 回写完成，节点数量=%s", len(geo_records))

    async def _update_mysql(self, geo_records: list[TalkgroupGeoRecord]) -> None:
        dim_has_lat = await self._column_exists("dim_bm_talkgroup", "lat")
        dim_has_lon = await self._column_exists("dim_bm_talkgroup", "lon")
        ods_has_lat = await self._column_exists("ods_bm_talkgroup_all_1h", "lat")
        ods_has_lon = await self._column_exists("ods_bm_talkgroup_all_1h", "lon")

        if dim_has_lat and dim_has_lon:
            logger.info("开始回写 MySQL dim_bm_talkgroup 模拟经纬度")
            await self.mysql_manager.execute_many(
                """
                UPDATE dim_bm_talkgroup
                SET lat = :lat,
                    lon = :lon,
                    update_time = CURRENT_TIMESTAMP
                WHERE tg_id = :tg_id
                """,
                [
                    {"tg_id": record.tg_id, "lat": record.lat, "lon": record.lon}
                    for record in geo_records
                ],
            )
            logger.info("dim_bm_talkgroup 回写完成，记录数=%s", len(geo_records))
        else:
            logger.warning("dim_bm_talkgroup 缺少 lat/lon 字段，跳过 MySQL 当前态表更新")

        if ods_has_lat and ods_has_lon:
            logger.info("开始回写 MySQL ods_bm_talkgroup_all_1h 模拟经纬度")
            await self.mysql_manager.execute_many(
                """
                UPDATE ods_bm_talkgroup_all_1h
                SET lat = :lat,
                    lon = :lon,
                    update_time = CURRENT_TIMESTAMP
                WHERE tg_id = :tg_id
                """,
                [
                    {"tg_id": record.tg_id, "lat": record.lat, "lon": record.lon}
                    for record in geo_records
                ],
            )
            logger.info("ods_bm_talkgroup_all_1h 回写完成，记录数=%s", len(geo_records))
        else:
            logger.warning("ods_bm_talkgroup_all_1h 缺少 lat/lon 字段，跳过 MySQL 快照表更新")

    async def _column_exists(self, table_name: str, column_name: str) -> bool:
        rows = await self.mysql_manager.execute_query(
            """
            SELECT 1
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = :table_schema
              AND TABLE_NAME = :table_name
              AND COLUMN_NAME = :column_name
            LIMIT 1
            """,
            {
                "table_schema": self.mysql_manager.database,
                "table_name": table_name,
                "column_name": column_name,
            },
        )
        return bool(rows)


async def main() -> None:
    settings = Settings.load()
    mysql_manager = RelationalStorageManager(
        host=settings.mysql.host,
        user=settings.mysql.user,
        password=settings.mysql.password,
        database=settings.mysql.database,
        charset=settings.mysql.charset,
    )
    neo4j_manager = GraphStorageManager(
        uri=settings.neo4j.uri,
        user=settings.neo4j.user,
        password=settings.neo4j.password,
    )

    await mysql_manager.connect()
    await neo4j_manager.connect()

    try:
        backfill = BrandMeisterTalkgroupGeoBackfill(mysql_manager, neo4j_manager)
        await backfill.run()
    finally:
        await neo4j_manager.close()
        await mysql_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
