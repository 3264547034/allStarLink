"""BrandMeister 批次状态。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BrandMeisterBatchState:
    task_name: str
    batch_no: str
    status: str
    expected_count: int = 0
    done_count: int = 0
    failed_count: int = 0
    last_error: str = ""
