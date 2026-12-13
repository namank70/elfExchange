"""Callback-only asyncio loop for ASGI tests in restricted Windows environments.

No socket I/O is allowed. This is test support, never an application server loop.
"""
import asyncio
import selectors
import time


class MemorySelector(selectors.SelectSelector):
    def select(self, timeout=None):
        if self._readers or self._writers:
            raise RuntimeError("The in-process test loop does not support socket I/O")
        if timeout:
            time.sleep(min(timeout, 0.005))
        return []


class MemoryLoop(asyncio.SelectorEventLoop):
    def __init__(self):
        super().__init__(selector=MemorySelector())

    def _make_self_pipe(self):
        self._ssock = self._csock = None

    def _close_self_pipe(self):
        pass

    def _write_to_self(self):
        pass

    def _run_once(self):
        self.call_later(0.005, lambda: None)
        super()._run_once()


class MemoryPolicy(asyncio.DefaultEventLoopPolicy):
    _loop_factory = MemoryLoop
