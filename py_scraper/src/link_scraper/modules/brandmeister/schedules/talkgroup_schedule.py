"""BrandMeister talkgroup 调度配置。"""

from ....app.contracts import ScheduleSpec


def build_brandmeister_talkgroup_schedule(settings) -> ScheduleSpec:
    task_config = settings.brandmeister.tasks.talkgroup
    return ScheduleSpec(
        mode=task_config.mode,
        interval_seconds=task_config.interval_seconds,
        timeout_seconds=task_config.timeout_seconds,
        cooldown_seconds=task_config.cooldown_seconds,
        max_consecutive_failures=task_config.max_consecutive_failures,
    )
