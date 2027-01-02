import asyncio
import time
from collections import defaultdict
from typing import Any
from uuid import UUID


class LiveHub:
    WINDOW_SECONDS = 300.0
    MAX_QUEUE_SIZE = 50

    def __init__(self) -> None:
        self._subscribers: dict[UUID, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)
        self._active: dict[UUID, dict[str, float]] = defaultdict(dict)

    def _prune(self, site_id: UUID, now: float) -> None:
        cutoff = now - self.WINDOW_SECONDS
        visitors = self._active.get(site_id)
        if not visitors:
            return
        stale = [vh for vh, ts in visitors.items() if ts < cutoff]
        for vh in stale:
            del visitors[vh]

    def active_count(self, site_id: UUID) -> int:
        self._prune(site_id, time.monotonic())
        return len(self._active.get(site_id, {}))

    def subscribe(self, site_id: UUID) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=self.MAX_QUEUE_SIZE)
        self._subscribers[site_id].add(queue)
        return queue

    def unsubscribe(self, site_id: UUID, queue: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(site_id)
        if subs:
            subs.discard(queue)
            if not subs:
                self._subscribers.pop(site_id, None)

    def publish(
        self,
        site_id: UUID,
        event: dict[str, Any],
        visitor_hash: str | None = None,
    ) -> None:
        now = time.monotonic()
        if visitor_hash:
            self._active[site_id][visitor_hash] = now
        self._prune(site_id, now)

        payload = {**event, "active_visitors": len(self._active.get(site_id, {}))}
        for queue in list(self._subscribers.get(site_id, ())):
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                pass


live_hub = LiveHub()
