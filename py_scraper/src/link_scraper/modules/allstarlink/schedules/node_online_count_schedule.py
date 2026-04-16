"""`node_online_count` 任务的调度配置构建。"""

from ....app.contracts import ScheduleSpec


def build_node_online_count_schedule(settings) -> ScheduleSpec:
    """根据配置构建在线节点数任务的调度规则。"""

    task_config = settings.allstarlink.tasks.node_online_count
    return ScheduleSpec(
        mode=task_config.mode,
        interval_seconds=task_config.interval_seconds,
        timeout_seconds=task_config.timeout_seconds,
        cooldown_seconds=task_config.cooldown_seconds,
        max_consecutive_failures=task_config.max_consecutive_failures,
    )
