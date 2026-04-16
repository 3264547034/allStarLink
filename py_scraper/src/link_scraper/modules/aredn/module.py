"""AREDN source 模块注册入口。"""

from ...app.context import AppContext
from ...app.contracts import ScheduledJob
from .jobs.online_snapshot_job import ArednOnlineSnapshotJob


class ArednModule:
    """AREDN 数据源模块。"""

    name = "aredn"

    def build_jobs(self, context: AppContext) -> list[ScheduledJob]:
        jobs: list[ScheduledJob] = []
        if context.settings.aredn.tasks.online_snapshot.enabled:
            jobs.append(ArednOnlineSnapshotJob(context))
        return jobs
