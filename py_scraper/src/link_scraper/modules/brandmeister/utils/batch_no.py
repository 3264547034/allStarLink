"""BrandMeister 批次号辅助函数。"""

from __future__ import annotations

from datetime import datetime, timedelta


def batch_no_to_datetime(batch_no: str) -> datetime:
    return datetime.strptime(str(batch_no), "%Y%m%d%H")


def previous_batch_no(batch_no: str) -> str:
    return (batch_no_to_datetime(batch_no) - timedelta(hours=1)).strftime("%Y%m%d%H")
