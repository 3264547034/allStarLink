"""BrandMeister device_master job。"""

from ..schedules.device_master_schedule import build_brandmeister_device_master_schedule
from ..services.device_master_service import BrandMeisterDeviceMasterService
from ._base import BrandMeisterBaseJob


class BrandMeisterDeviceMasterJob(BrandMeisterBaseJob):
    name = "brandmeister.device_master"
    task_name = "device_master"

    def __init__(self, context) -> None:
        super().__init__(
            context,
            build_brandmeister_device_master_schedule(context.settings),
            BrandMeisterDeviceMasterService(context),
        )
