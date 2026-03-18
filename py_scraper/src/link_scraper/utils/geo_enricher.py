"""在线节点地理增强工具。"""

from __future__ import annotations

from typing import Any, Callable


Resolver = Callable[[list[tuple[float, float]]], list[dict[str, Any]]]
_CACHED_REVERSE_GEOCODER = None


def _default_resolver(coords: list[tuple[float, float]]) -> list[dict[str, Any]]:
    global _CACHED_REVERSE_GEOCODER

    if _CACHED_REVERSE_GEOCODER is None:
        import reverse_geocoder as rg

        _CACHED_REVERSE_GEOCODER = rg

    # Windows 下默认多进程模式容易在子进程导入 scipy KDTree 时失败，这里固定单进程查询。
    return _CACHED_REVERSE_GEOCODER.search(coords, mode=1)


class GeoEnricher:
    """基于经纬度补充国家代码、大洲代码和城市名。"""

    def __init__(self, resolver: Resolver | None = None) -> None:
        self.resolver = resolver or _default_resolver

    def enrich_nodes(self, nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        coords: list[tuple[float, float]] = []
        indexed_nodes: list[tuple[int, dict[str, Any]]] = []

        for index, node in enumerate(nodes):
            lat = node.get("latitude")
            lon = node.get("longitude")
            if not self._is_valid_coordinate(lat, lon):
                continue
            coords.append((float(lat), float(lon)))
            indexed_nodes.append((index, node))

        if not coords:
            return nodes

        results = self.resolver(coords)
        for (index, node), result in zip(indexed_nodes, results):
            lat = float(node["latitude"])
            lon = float(node["longitude"])
            country_code = self._safe_string(result.get("cc")).upper()
            city = self._safe_string(result.get("name"))
            nodes[index] = {
                **node,
                "geo_country_code": country_code,
                "continent": self._continent_from_coordinates(lat, lon),
                "city": city,
            }

        return nodes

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
