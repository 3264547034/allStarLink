"""BrandMeister 状态码标准化。"""

from __future__ import annotations

from typing import Any

_STATUS_CODE_TO_TEXT = {
    0: "Not linked",
    1: "Slot 1 linked",
    2: "Slot 2 linked",
    3: "Both slots linked",
    4: "DMO",
}

_STATUS_TEXT_TO_CODE = {
    "not linked": 0,
    "slot 1 linked": 1,
    "slot one linked": 1,
    "slot 2 linked": 2,
    "slot two linked": 2,
    "slot 1 & 2 linked": 3,
    "both slots linked": 3,
    "linked in dmo mode": 4,
    "dmo": 4,
}


def standardize_status(status_code: Any, status_text: Any = None) -> tuple[int | None, str]:
    code: int | None = None
    try:
        if status_code is not None and status_code != "":
            code = int(status_code)
    except (TypeError, ValueError):
        code = None

    if code is None and status_text:
        code = _STATUS_TEXT_TO_CODE.get(str(status_text).strip().lower())

    if code is None:
        return None, ""

    return code, _STATUS_CODE_TO_TEXT.get(code, "")
