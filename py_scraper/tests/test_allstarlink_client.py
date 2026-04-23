"""AllStarLink client tests."""

import unittest

import aiohttp

from src.link_scraper.config.settings import AllStarLinkSourceConfig, NetworkRuntimeConfig
from src.link_scraper.modules.allstarlink.source.client import AllStarLinkClient


class FakeResponse:
    def __init__(self, status, payload=None, json_error=None) -> None:
        self.status = status
        self._payload = payload
        self._json_error = json_error

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def json(self):
        if self._json_error:
            raise self._json_error
        return self._payload


class FakeSession:
    def __init__(self, responses) -> None:
        self.responses = list(responses)
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append(("post", url, kwargs))
        return self.responses.pop(0)

    async def close(self):
        return None


class TestAllStarLinkClient(unittest.IsolatedAsyncioTestCase):
    async def test_fetch_node_list_retries_on_payload_error(self) -> None:
        client = AllStarLinkClient(
            source_config=AllStarLinkSourceConfig(
                node_details_url="https://example.com/details",
                node_online_list_url="https://example.com/list",
                asl_node_online_map_url="https://example.com/map",
                asl_online_count_url="https://example.com/count",
            ),
            network_config=NetworkRuntimeConfig(
                rate_limit=10,
                rate_limit_window=60,
                max_retries=3,
                retry_backoff=0,
                cooldown_429=1,
                request_delay_min=0,
                request_delay_max=0,
                request_timeout_seconds=60,
                proxy_url="http://47.99.202.22:7890",
                proxy_enabled=True,
            ),
        )
        client.session = FakeSession(
            [
                FakeResponse(
                    200,
                    json_error=aiohttp.ClientPayloadError("Response payload is not completed"),
                ),
                FakeResponse(
                    200,
                    payload={
                        "data": [[2105, "KJ7OMO", 1]],
                    },
                ),
            ]
        )

        payload = await client.fetch_node_list()

        self.assertIsNotNone(payload)
        self.assertEqual(len(payload.rows), 1)
        self.assertEqual(len(client.session.calls), 2)
        self.assertEqual(
            client.session.calls[0][2]["proxy"],
            "http://47.99.202.22:7890",
        )
