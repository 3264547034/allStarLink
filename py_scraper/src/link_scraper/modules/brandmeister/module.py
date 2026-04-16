"""BrandMeister 模块注册入口。"""

from ...app.context import AppContext
from ...app.contracts import ScheduledJob
from .jobs.cluster_job import BrandMeisterClusterJob
from .jobs.device_master_job import BrandMeisterDeviceMasterJob
from .jobs.talkgroup_job import BrandMeisterTalkgroupJob


class BrandMeisterModule:
    """BrandMeister 数据源模块。"""

    name = "brandmeister"

    def build_jobs(self, context: AppContext) -> list[ScheduledJob]:
        jobs: list[ScheduledJob] = []
        task_settings = context.settings.brandmeister.tasks

        if task_settings.device_master.enabled:
            jobs.append(BrandMeisterDeviceMasterJob(context))

        if task_settings.cluster.enabled:
            jobs.append(BrandMeisterClusterJob(context))

        if task_settings.talkgroup.enabled:
            jobs.append(BrandMeisterTalkgroupJob(context))

        return jobs
