"""source factory 与配置切换测试。"""

import os
import unittest

from src.link_scraper.config.settings import Settings
from src.link_scraper.modules.allstarlink.source import (
    AllStarLinkClient,
    AllStarLinkMapper,
    AllStarLinkParser,
)
from src.link_scraper.modules.aredn.source import (
    ArednClient,
    ArednMapper,
    ArednParser,
)
from src.link_scraper.sources import build_source_components


class TestSourceFactory(unittest.TestCase):
    """验证 source 装配与配置切换是否生效。"""

    def test_build_allstarlink_components(self) -> None:
        settings = Settings.load()

        components = build_source_components("allstarlink", settings)

        self.assertIsInstance(components.client, AllStarLinkClient)
        self.assertIsInstance(components.parser, AllStarLinkParser)
        self.assertIsInstance(components.mapper, AllStarLinkMapper)

    def test_build_aredn_components(self) -> None:
        settings = Settings.load()

        components = build_source_components("aredn", settings)

        self.assertIsInstance(components.client, ArednClient)
        self.assertIsInstance(components.parser, ArednParser)
        self.assertIsInstance(components.mapper, ArednMapper)

    def test_build_unknown_source_raises(self) -> None:
        settings = Settings.load()

        with self.assertRaises(ValueError):
            build_source_components("unknown_source", settings)

    def test_settings_reads_source_name_from_env(self) -> None:
        original = os.environ.get("SOURCE_NAME")
        os.environ["SOURCE_NAME"] = "aredn"
        try:
            settings = Settings.load()
            self.assertEqual(settings.source_name, "aredn")
        finally:
            if original is None:
                os.environ.pop("SOURCE_NAME", None)
            else:
                os.environ["SOURCE_NAME"] = original

    def test_settings_reads_aredn_task_overrides_from_env(self) -> None:
        originals = {
            "AREDN_ENABLED": os.environ.get("AREDN_ENABLED"),
            "AREDN_ONLINE_SNAPSHOT_ENABLED": os.environ.get("AREDN_ONLINE_SNAPSHOT_ENABLED"),
            "AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS": os.environ.get("AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS"),
            "AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS": os.environ.get("AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS"),
        }
        os.environ["AREDN_ENABLED"] = "true"
        os.environ["AREDN_ONLINE_SNAPSHOT_ENABLED"] = "true"
        os.environ["AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS"] = "120"
        os.environ["AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS"] = "9"
        try:
            settings = Settings.load()
            self.assertTrue(settings.aredn.enabled)
            self.assertTrue(settings.aredn.tasks.online_snapshot.enabled)
            self.assertEqual(settings.aredn.tasks.online_snapshot.timeout_seconds, 120.0)
            self.assertEqual(settings.aredn.tasks.online_snapshot.cooldown_seconds, 9.0)
        finally:
            for key, value in originals.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_settings_reads_enabled_modules_from_env(self) -> None:
        original = os.environ.get("ENABLED_MODULES")
        os.environ["ENABLED_MODULES"] = "allstarlink,aredn"
        try:
            settings = Settings.load()
            self.assertEqual(settings.enabled_modules, ("allstarlink", "aredn"))
        finally:
            if original is None:
                os.environ.pop("ENABLED_MODULES", None)
            else:
                os.environ["ENABLED_MODULES"] = original

    def test_settings_defaults_to_all_modules_enabled(self) -> None:
        original_enabled = os.environ.get("ENABLED_MODULES")
        original_source = os.environ.get("SOURCE_NAME")
        try:
            os.environ.pop("ENABLED_MODULES", None)
            os.environ.pop("SOURCE_NAME", None)
            settings = Settings.load()
            self.assertEqual(settings.enabled_modules, ("allstarlink", "aredn", "brandmeister"))
        finally:
            if original_enabled is None:
                os.environ.pop("ENABLED_MODULES", None)
            else:
                os.environ["ENABLED_MODULES"] = original_enabled

            if original_source is None:
                os.environ.pop("SOURCE_NAME", None)
            else:
                os.environ["SOURCE_NAME"] = original_source
