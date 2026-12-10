# -*- coding: utf-8 -*-
"""账号私信实时事件 SSE 订阅管理器。"""
from __future__ import annotations

import asyncio
from typing import Dict


class ImReceiverManager:
    def __init__(self, browser):
        self.browser = browser
        self._accts: Dict[int, dict] = {}

    async def subscribe(self, account_id: int) -> asyncio.Queue:
        st = self._accts.get(account_id)
        if not st:
            st = {"queues": set()}
            self._accts[account_id] = st
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        st["queues"].add(q)
        return q

    def unsubscribe(self, account_id: int, q: asyncio.Queue):
        st = self._accts.get(account_id)
        if not st:
            return
        st["queues"].discard(q)
        if not st["queues"]:
            self._accts.pop(account_id, None)

    async def stop_account(self, account_id: int):
        self._accts.pop(account_id, None)

    async def stop_all(self):
        self._accts.clear()

    def publish(self, account_id: int, event: dict) -> None:
        """向订阅中的 SSE 客户端推送账号私信事件。"""
        st = self._accts.get(account_id)
        if not st:
            return
        for queue in list(st["queues"]):
            try:
                queue.put_nowait(event)
            except Exception:
                pass
