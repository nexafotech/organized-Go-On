"""
API Router for Go-On Data Synchronization & Real-time Event Streaming.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from app.services.sync_bus import sync_bus
from app.models.user import User
from app.api.deps import get_current_user

router = APIRouter(prefix="/sync", tags=["synchronization"])

@router.get("/status")
def get_sync_status(
    last_version: int = Query(0, ge=0, description="Highest sync event ID previously received by client"),
    current_user: User = Depends(get_current_user),
):
    """
    Returns current global entity versions and any mutation events
    that occurred since `last_version`. Extremely lightweight (< 1ms).
    """
    return sync_bus.get_status(since_version=last_version)

@router.get("/stream")
async def stream_sync_events(
    request: Request,
    last_version: Optional[int] = Query(None, description="Last seen event version"),
    current_user: User = Depends(get_current_user),
):
    """
    Server-Sent Events (SSE) real-time event stream.
    Clients receive instant notifications upon any data mutation.
    Supports reconnection catch-up via `last_version` query param or `Last-Event-ID` header.
    """
    last_id = last_version
    if last_id is None:
        header_val = request.headers.get("last-event-id")
        if header_val and header_val.isdigit():
            last_id = int(header_val)
        else:
            last_id = 0

    return StreamingResponse(
        sync_bus.subscribe(since_version=last_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )

@router.post("/publish")
def manual_publish_sync(
    entity: str = Query(..., description="Entity name e.g. students, faculty, substitutions"),
    action: str = Query("UPDATE", description="Action e.g. CREATE, UPDATE, DELETE"),
    current_user: User = Depends(get_current_user)
):
    """Allows authenticated clients to request a global sync broadcast."""
    return sync_bus.publish(
        entity=entity,
        action=action,
        user_id=current_user.id
    )
