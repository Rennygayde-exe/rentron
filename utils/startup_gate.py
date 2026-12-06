"""Ensure Discord readiness setup runs only once per process."""

import asyncio
from collections.abc import Awaitable, Callable


class StartupGate:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._done = False
        self._error: Exception | None = None

    async def run_once(self, setup: Callable[[], Awaitable[None]]) -> None:
        async with self._lock:
            if self._error is not None:
                raise self._error
            if self._done:
                return
            try:
                await setup()
            except Exception as exc:
                self._error = exc
                raise
            self._done = True
