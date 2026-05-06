"""`node_detail_backfill` 任务的调度配置。"""

from ....app.contracts import ScheduleSpec


def build_node_detail_backfill_schedule(settings) -> ScheduleSpec:
    """根据配置构建 `node_detail_backfill` 的调度规则。"""

    task_config = settings.allstarlink.tasks.node_detail_backfill
    return ScheduleSpec(
        mode=task_config.mode,
        interval_seconds=task_config.consume_interval_seconds,
        timeout_seconds=task_config.timeout_seconds,
        cooldown_seconds=task_config.cooldown_seconds,
        max_consecutive_failures=task_config.max_consecutive_failures,
    )

