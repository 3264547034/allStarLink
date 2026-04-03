"""BrandMeister talkgroup job。"""

from ..schedules.talkgroup_schedule import build_brandmeister_talkgroup_schedule
from ..services.talkgroup_service import BrandMeisterTalkgroupService
from ._base import BrandMeisterBaseJob


class BrandMeisterTalkgroupJob(BrandMeisterBaseJob):
    name = "brandmeister.talkgroup"
    task_name = "talkgroup"

    def __init__(self, context) -> None:
        super().__init__(
            context,
            build_brandmeister_talkgroup_schedule(context.settings),
            BrandMeisterTalkgroupService(context),
        )
