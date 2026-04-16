"""AREDN 任务运行态。"""

from dataclasses import dataclass


@dataclass
class ArednRuntimeState:
    current_batch_no: str | None = None
    lock_token: str | None = None
