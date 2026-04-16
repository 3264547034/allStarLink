"""
Application bootstrap for the V3 modular runtime.
"""

import asyncio
import logging
import os
import signal
import sys
from typing import List

from ..config.settings import Settings
from ..modules.allstarlink.module import AllStarLinkModule
from ..modules.aredn.module import ArednModule
from ..modules.brandmeister.module import BrandMeisterModule
from .container import AppContainer
from .contracts import SourceModule
from .scheduler import AppScheduler
from .task_registry import TaskRegistry

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

    logging.getLogger("link_scraper").setLevel(log_level)


def load_modules(settings: Settings) -> List[SourceModule]:
    """按配置加载启用的 source module。"""
    modules: list[SourceModule] = []
    enabled_module_factories = {
        "allstarlink": lambda: AllStarLinkModule() if settings.allstarlink.enabled else None,
        "aredn": lambda: ArednModule() if settings.aredn.enabled else None,
        "brandmeister": lambda: BrandMeisterModule() if settings.brandmeister.enabled else None,
    }

    for module_name in settings.enabled_modules:
        module_factory = enabled_module_factories.get(module_name)
        if module_factory is None:
            raise ValueError(f"Unsupported source module: {module_name}")

        module = module_factory()
        if module is None:
            logger.info("模块 %s 已声明但未启用，跳过注册", module_name)
            continue

        modules.append(module)

    if not modules:
        raise ValueError("No source modules enabled")

    return modules


def apply_runtime_overrides(
    settings: Settings,
    rate_limit: int | None = None,
    delay_max: float | None = None,
    delay_min: float | None = None,
    cooldown: int | None = None,
) -> Settings:
    if rate_limit is not None:
        settings.allstarlink.network.rate_limit = rate_limit
    if delay_max is not None:
        settings.allstarlink.network.request_delay_max = delay_max
    if delay_min is not None:
        settings.allstarlink.network.request_delay_min = delay_min
    if cooldown is not None:
        settings.allstarlink.network.cooldown_429 = cooldown
    return settings


async def run_application(
    rate_limit: int | None = None,
    delay_max: float | None = None,
    delay_min: float | None = None,
    cooldown: int | None = None,
) -> None:
    configure_logging()
    settings = apply_runtime_overrides(
        Settings.load(),
        rate_limit=rate_limit,
        delay_max=delay_max,
        delay_min=delay_min,
        cooldown=cooldown,
    )

    container = AppContainer(settings)
    context = await container.build_context()
    registry = TaskRegistry()

    for module in load_modules(settings):
        registry.register_module(module, context)

    scheduler = AppScheduler(registry.jobs)
    stop_event = asyncio.Event()

    def handle_signal(signum, frame) -> None:
        logger.info("Received signal %s, shutting down", signum)
        stop_event.set()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    scheduler_task = asyncio.create_task(scheduler.start(), name="app-scheduler")
    stop_task = asyncio.create_task(stop_event.wait(), name="app-stop-wait")

    try:
        done, pending = await asyncio.wait(
            {scheduler_task, stop_task},
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

        for task in done:
            if task is scheduler_task:
                await task
    finally:
        await scheduler.shutdown()
        await container.close_context(context)
