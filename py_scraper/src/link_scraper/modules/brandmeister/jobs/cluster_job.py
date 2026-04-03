"""BrandMeister cluster job。"""

from ..schedules.cluster_schedule import build_brandmeister_cluster_schedule
from ..services.cluster_service import BrandMeisterClusterService
from ._base import BrandMeisterBaseJob


class BrandMeisterClusterJob(BrandMeisterBaseJob):
    name = "brandmeister.cluster"
    task_name = "cluster"

    def __init__(self, context) -> None:
        super().__init__(
            context,
            build_brandmeister_cluster_schedule(context.settings),
            BrandMeisterClusterService(context),
        )
