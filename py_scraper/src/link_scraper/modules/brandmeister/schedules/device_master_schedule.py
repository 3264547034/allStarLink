"""BrandMeister device_master 调度配置。"""

from ....app.contracts import ScheduleSpec


def build_brandmeister_device_master_schedule(settings) -> ScheduleSpec:
    task_config = settings.brandmeister.tasks.device_master
    return ScheduleSpec(
        mode=task_config.mode,
        interval_seconds=task_config.interval_seconds,
        timeout_seconds=task_config.timeout_seconds,
        cooldown_seconds=task_config.cooldown_seconds,
        max_consecutive_failures=task_config.max_consecutive_failures,
    )
