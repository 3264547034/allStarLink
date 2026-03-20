"""在线节点地理增强工具。"""

from __future__ import annotations

import json
import platform
from typing import Any

import redis.asyncio as redis

_CACHED_REVERSE_GEOCODER = None


def _default_resolver(coords: list[tuple[float, float]]) -> list[dict[str, Any]]:
    global _CACHED_REVERSE_GEOCODER

    if _CACHED_REVERSE_GEOCODER is None:
        import reverse_geocoder as rg

        _CACHED_REVERSE_GEOCODER = rg

    if platform.system().lower() == "windows":
        return _CACHED_REVERSE_GEOCODER.search(coords, mode=1)

    return _CACHED_REVERSE_GEOCODER.search(coords)


class GeoEnricher:
    """基于经纬度补充国家代码、大洲代码和城市名。"""

    GEO_CACHE_KEY_PREFIX = "geo:reverse"
    GEO_CACHE_TTL_SECONDS = 30 * 24 * 60 * 60

    def __init__(
        self,
        redis_client: redis.Redis | None = None,
        resolver=None,
    ) -> None:
        self.redis_client = redis_client
        self.resolver = resolver or _default_resolver

    async def enrich_nodes(self, nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        indexed_nodes: list[tuple[int, dict[str, Any], tuple[float, float]]] = []

        for index, node in enumerate(nodes):
            lat = node.get("latitude")
            lon = node.get("longitude")
            if not self._is_valid_coordinate(lat, lon):
                continue
            indexed_nodes.append((index, node, self._cache_key(lat, lon)))

        if not indexed_nodes:
            return nodes

        cached_results = await self._get_cached_results([cache_key for _, _, cache_key in indexed_nodes])

        missing_coords: list[tuple[float, float]] = []
        missing_items: list[tuple[int, dict[str, Any], tuple[float, float]]] = []

        for index, node, cache_key in indexed_nodes:
            cached = cached_results.get(cache_key)
            if cached is not None:
                nodes[index] = {
                    **node,
                    "geo_country_code": cached.get("geo_country_code", ""),
                    "continent": cached.get("continent", ""),
                    "city": cached.get("city", ""),
                }
                continue

            missing_coords.append((float(node["latitude"]), float(node["longitude"])))
            missing_items.append((index, node, cache_key))

        if not missing_coords:
            return nodes

        resolved = self.resolver(missing_coords)
        cache_updates: dict[tuple[float, float], dict[str, str]] = {}

        for (index, node, cache_key), result in zip(missing_items, resolved):
            lat = float(node["latitude"])
            lon = float(node["longitude"])
            enriched = {
                "geo_country_code": self._safe_string(result.get("cc")).upper(),
                "continent": self._continent_from_coordinates(lat, lon),
                "city": self._safe_string(result.get("name")),
            }
            cache_updates[cache_key] = enriched
            nodes[index] = {
                **node,
                **enriched,
            }

        await self._set_cached_results(cache_updates)
        return nodes

    async def _get_cached_results(
        self,
        cache_keys: list[tuple[float, float]],
    ) -> dict[tuple[float, float], dict[str, str]]:
        if not self.redis_client or not cache_keys:
            return {}

        redis_keys = [self._redis_cache_key(lat, lon) for lat, lon in cache_keys]
        values = await self.redis_client.mget(redis_keys)

        result: dict[tuple[float, float], dict[str, str]] = {}
        for cache_key, raw_value in zip(cache_keys, values):
            if not raw_value:
                continue
            try:
                payload = json.loads(raw_value)
            except (TypeError, ValueError, json.JSONDecodeError):
                continue
            if not isinstance(payload, dict):
                continue
            result[cache_key] = {
                "geo_country_code": self._safe_string(payload.get("geo_country_code")).upper(),
                "continent": self._safe_string(payload.get("continent")),
                "city": self._safe_string(payload.get("city")),
            }
        return result

    async def _set_cached_results(
        self,
        cache_updates: dict[tuple[float, float], dict[str, str]],
    ) -> None:
        if not self.redis_client or not cache_updates:
            return

        pipe = self.redis_client.pipeline()
        for (lat, lon), payload in cache_updates.items():
            pipe.set(
                self._redis_cache_key(lat, lon),
                json.dumps(payload, ensure_ascii=True),
                ex=self.GEO_CACHE_TTL_SECONDS,
            )
        await pipe.execute()

    @classmethod
    def _redis_cache_key(cls, lat: float, lon: float) -> str:
        return f"{cls.GEO_CACHE_KEY_PREFIX}:{lat:.4f}:{lon:.4f}"

    @staticmethod
    def _cache_key(lat: Any, lon: Any) -> tuple[float, float]:
        return (round(float(lat), 4), round(float(lon), 4))

    @staticmethod
    def _continent_from_coordinates(lat: float, lon: float) -> str:
        # 复用旧 realtime_etl 的经纬度分区思路，输出标准大洲代码。
        if 15 <= lat <= 85 and -180 <= lon <= -50:
            return "NA"
        if -56 <= lat <= 15 and -82 <= lon <= -34:
            return "SA"
        if 35 <= lat <= 72 and -10 <= lon <= 70:
            return "EU"
        if -11 <= lat <= 80 and 25 <= lon <= 180:
            return "AS"
        if -35 <= lat <= 38 and -18 <= lon <= 52:
            return "AF"
        if -48 <= lat <= -9 and 110 <= lon <= 180:
            return "OC"
        if lat < -60:
            return "AN"
        return ""

    @staticmethod
    def _is_valid_coordinate(lat: Any, lon: Any) -> bool:
        if lat is None or lon is None:
            return False
        try:
            lat_value = float(lat)
            lon_value = float(lon)
        except (TypeError, ValueError):
            return False
        return -90 <= lat_value <= 90 and -180 <= lon_value <= 180 and not (lat_value == 0.0 and lon_value == 0.0)

    @staticmethod
    def _safe_string(value: Any) -> str:
        if value is None:
            return ""
        return str(value)
