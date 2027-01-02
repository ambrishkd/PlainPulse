import asyncio
import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from app.api.deps import AccessibleSite
from app.core.security import create_live_token, verify_live_token
from app.services.live_hub import live_hub

router = APIRouter(prefix="/api/v1/sites", tags=["live"])


@router.post("/{site_id}/live-token")
async def mint_live_token(site: AccessibleSite) -> dict[str, str]:
    return {"token": create_live_token(site.id)}


@router.get("/{site_id}/live")
async def live_stream(
    site_id: UUID,
    request: Request,
    token: str = Query(min_length=10),
) -> StreamingResponse:
    if not verify_live_token(token, site_id):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid live token")

    queue = live_hub.subscribe(site_id)

    async def event_generator() -> AsyncIterator[str]:
        try:
            init_payload = json.dumps(
                {"type": "connected", "active_visitors": live_hub.active_count(site_id)}
            )
            yield f"data: {init_payload}\n\n"

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=25.0)
                    yield f"data: {json.dumps(event)}\n\n"
                except TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            live_hub.unsubscribe(site_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
