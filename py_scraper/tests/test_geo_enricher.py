"""地理增强工具测试。"""

import asyncio
import unittest

from src.link_scraper.utils.geo_enricher import GeoEnricher


class TestGeoEnricher(unittest.TestCase):
    def test_enrich_nodes_sets_country_continent_and_city(self) -> None:
        enricher = GeoEnricher(
            redis_client=None,
            resolver=lambda coords: [
                {"cc": "US", "name": "New York"},
                {"cc": "CA", "name": "Toronto"},
            ]
        )
        nodes = [
            {"node_id": 1, "latitude": 40.7, "longitude": -74.0},
            {"node_id": 2, "latitude": 43.6, "longitude": -79.3},
        ]

        result = asyncio.run(enricher.enrich_nodes(nodes))

        self.assertEqual(result[0]["geo_country_code"], "US")
        self.assertEqual(result[0]["continent"], "NA")
        self.assertEqual(result[0]["city"], "New York")
        self.assertEqual(result[1]["geo_country_code"], "CA")
        self.assertEqual(result[1]["continent"], "NA")
        self.assertEqual(result[1]["city"], "Toronto")
