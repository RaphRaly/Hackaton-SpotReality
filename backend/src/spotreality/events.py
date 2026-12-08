"""Event bus: every event pushed to the screens, validated against docs/events.schema.json.

An event that does not match the schema raises: the contract is enforced, not hoped for.
"""

import asyncio
import json
import threading
import time
import uuid
from pathlib import Path
from typing import Literal

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "events.schema.json"
_VALIDATOR = Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))

Side = Literal["dana", "insurer"]


class EventBus:
    def __init__(self, side: Side, history: int = 500) -> None:
        self.side = side
        self._seq = 0
        self._history: list[dict] = []
        self._max = history
        self._lock = threading.Lock()
        self._subscribers: dict[asyncio.Queue, asyncio.AbstractEventLoop] = {}

    def publish(self, type_: str, payload: dict) -> dict:
        with self._lock:
            event = {
                "id": uuid.uuid4().hex,
                "seq": self._seq,
                "ts": time.time(),
                "side": self.side,
                "type": type_,
                "payload": payload,
            }
            _VALIDATOR.validate(event)
            self._seq += 1
            self._history.append(event)
            del self._history[: -self._max]
            for queue, loop in self._subscribers.items():
                loop.call_soon_threadsafe(queue.put_nowait, event)
        return event

    @property
    def history(self) -> list[dict]:
        with self._lock:
            return list(self._history)

    def clear(self) -> None:
        with self._lock:
            self._history.clear()

    async def stream(self):
        """SSE stream: replays the history, then follows live events."""
        queue: asyncio.Queue = asyncio.Queue()
        with self._lock:
            self._subscribers[queue] = asyncio.get_running_loop()
            history = list(self._history)
        try:
            yield ": connected\n\n"
            for event in history:
                yield _sse(event)
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    yield _sse(event)
                except TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            with self._lock:
                self._subscribers.pop(queue, None)


def _sse(event: dict) -> str:
    return f"id: {event['id']}\ndata: {json.dumps(event)}\n\n"
