"""BatchManager tests."""

import unittest
from datetime import datetime

from src.link_scraper.utils.batch_manager import BatchManager


class FakeRedisClient:
    def __init__(self) -> None:
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value, **kwargs):
        if kwargs.get("nx") and key in self.values:
            return False
        self.values[key] = value
        return True


class TestBatchManager(unittest.IsolatedAsyncioTestCase):
    async def test_manager_uses_only_hour_scoped_keys(self) -> None:
        redis_client = FakeRedisClient()
        manager = BatchManager(redis_client)
        now = datetime(2026, 3, 25, 17, 30, 0)

        batch_no = await manager.get_or_create_current_hour_batch_no(now)
        current = await manager.get_current_batch_no(now)

        self.assertEqual(batch_no, "2026032517")
        self.assertEqual(current, "2026032517")
        self.assertEqual(redis_client.values, {"batch:hour:2026032517": "2026032517"})
