"""
Go-On Centralized Real-Time Data Synchronization Bus.
Maintains authoritative cross-panel event versioning, change notifications,
and Server-Sent Events (SSE) broadcasting for instant synchronization across:
- Super Admin Panel
- Principal Portal
- HOD Portal
- Faculty Portal
- Student Portal
"""

import asyncio
import json
import logging
import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("go_on.sync_bus")

class SyncBus:
    _instance: Optional["SyncBus"] = None

    def __new__(cls) -> "SyncBus":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_bus()
        return cls._instance

    def _init_bus(self) -> None:
        self.boot_id: str = uuid.uuid4().hex[:12]
        self.global_version: int = 1
        self.entity_versions: Dict[str, int] = {
            "students": 1,
            "faculty": 1,
            "classes": 1,
            "timetable": 1,
            "substitutions": 1,
            "attendance": 1,
            "class_advisors": 1,
            "support_tickets": 1,
            "departments": 1,
            "notifications": 1,
            "policies": 1,
            "holidays": 1,
            "biometrics": 1,
            "announcements": 1,
            "app_updates": 1,
        }
        self.event_history: deque = deque(maxlen=500)
        self.subscribers: Set[asyncio.Queue] = set()

    def get_server_time(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def get_status(self, since_version: int = 0) -> Dict[str, Any]:
        """
        Returns snapshot of current sync state and recent events
        since the specified version for instant client catch-up.
        """
        recent_events = [
            evt for evt in self.event_history
            if evt["id"] > since_version
        ]
        return {
            "boot_id": self.boot_id,
            "server_time": self.get_server_time(),
            "global_version": self.global_version,
            "versions": dict(self.entity_versions),
            "events": recent_events,
            "has_more": False,
        }

    def publish(
        self,
        entity: str,
        action: str,
        entity_id: Any = None,
        department: Optional[str] = None,
        class_id: Optional[int] = None,
        user_id: Optional[int] = None,
        **extra: Any
    ) -> Dict[str, Any]:
        """
        Publishes a data mutation event, increments versions,
        and broadcasts to all active SSE subscribers.
        """
        self.global_version += 1
        curr_entity_ver = self.entity_versions.get(entity, 0) + 1
        self.entity_versions[entity] = curr_entity_ver

        event_data = {
            "id": self.global_version,
            "entity": entity,
            "action": action.upper(),
            "entity_id": str(entity_id) if entity_id is not None else None,
            "entity_version": curr_entity_ver,
            "department": department,
            "class_id": class_id,
            "user_id": user_id,
            "timestamp": self.get_server_time(),
            **extra
        }

        self.event_history.append(event_data)
        logger.info(f"[SyncBus] Broadcast event #{self.global_version}: {entity} {action} (id={entity_id})")

        # Broadcast to active asyncio subscriber queues
        dead_queues = set()
        for q in list(self.subscribers):
            try:
                q.put_nowait(event_data)
            except Exception:
                dead_queues.add(q)
        if dead_queues:
            self.subscribers.difference_update(dead_queues)

        return event_data

    async def subscribe(self, since_version: int = 0):
        """
        Async generator yielding SSE events for streaming clients.
        Sends catch-up events first, then streams live events and periodic heartbeats.
        """
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self.subscribers.add(q)

        try:
            # 1. Send initial catch-up status
            init_status = self.get_status(since_version=since_version)
            yield f"event: init\ndata: {json.dumps(init_status)}\n\n"

            # 2. Replay missed events
            for evt in init_status.get("events", []):
                yield f"id: {evt['id']}\nevent: sync\ndata: {json.dumps(evt)}\n\n"

            # 3. Stream live events
            while True:
                try:
                    evt = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"id: {evt['id']}\nevent: sync\ndata: {json.dumps(evt)}\n\n"
                except asyncio.TimeoutError:
                    # Heartbeat keep-alive ping to prevent proxy connection termination
                    yield f": keepalive {self.get_server_time()}\n\n"
        finally:
            self.subscribers.discard(q)

# Global singleton instance
sync_bus = SyncBus()
