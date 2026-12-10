"""兼容空实现：原国内平台 Web 私信自动化已随海外精简版移除。"""
from __future__ import annotations

from typing import Any, Awaitable, Callable


class XhsDmAutomation:
    def __init__(self, cfg: Any, browser: Any):
        self.cfg = cfg
        self.browser = browser
        self._wake_callback: Callable[[int, str], Awaitable[Any]] | None = None

    def set_wake_callback(
        self, callback: Callable[[int, str], Awaitable[Any]] | None
    ) -> None:
        self._wake_callback = callback

    async def poll_once(self) -> None:
        return None

    async def stop_all(self) -> None:
        return None

    def status_snapshot(self, account_id: int | None = None) -> dict[str, Any]:
        return {"enabled": False, "realtime": False}
