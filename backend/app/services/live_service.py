import asyncio
import json
import logging
from typing import Set

logger = logging.getLogger(__name__)

class LiveEventManager:
    def __init__(self):
        self.subscribers: Set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue()
        self.subscribers.add(q)
        logger.info(f"Client subscribed to live updates. Active count: {len(self.subscribers)}")
        return q

    def unsubscribe(self, q: asyncio.Queue):
        if q in self.subscribers:
            self.subscribers.remove(q)
            logger.info(f"Client unsubscribed from live updates. Active count: {len(self.subscribers)}")

    async def broadcast(self, event_type: str, payload: dict):
        if not self.subscribers:
            return
        msg = {
            "type": event_type,
            "payload": payload,
        }
        json_data = json.dumps(msg)
        for q in list(self.subscribers):
            try:
                q.put_nowait(json_data)
            except Exception as e:
                logger.warning(f"Error sending live update to client: {e}")

live_manager = LiveEventManager()
