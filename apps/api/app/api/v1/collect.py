import json
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from app.api.deps import DbSession
from app.core.config import settings
from app.core.privacy import VitalMetric, hash_visitor, is_bot_ua, parse_browser, rate_vital
from app.db.models import Pageview, Site, WebVital
from app.services.live_hub import live_hub

router = APIRouter(prefix="/api/v1", tags=["collect"])


class CollectPayload(BaseModel):
    type: Literal["pageview", "vital"]
    site_key: str = Field(min_length=4, max_length=64)
    path: str = Field(min_length=1, max_length=512)
    referrer_host: str | None = Field(default=None, max_length=255)
    device_type: Literal["desktop", "mobile", "tablet"] = "desktop"
    metric_name: VitalMetric | None = None
    value: float | None = Field(default=None, ge=0.0, le=120000.0)


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


@router.post("/collect", status_code=status.HTTP_204_NO_CONTENT)
async def collect_event(request: Request, db: DbSession) -> Response:
    user_agent = request.headers.get("user-agent")
    if is_bot_ua(user_agent):
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    raw_body = await request.body()
    if not raw_body or len(raw_body) > 4096:
        return Response(status_code=status.HTTP_400_BAD_REQUEST)

    try:
        payload = CollectPayload.model_validate(json.loads(raw_body.decode("utf-8")))
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationError):
        return Response(status_code=status.HTTP_400_BAD_REQUEST)

    site = await db.scalar(select(Site).where(Site.public_key == payload.site_key))
    if not site:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    clean_path = payload.path.split("?")[0].split("#")[0] or "/"
    if not clean_path.startswith("/"):
        clean_path = f"/{clean_path}"

    now = datetime.now(UTC)

    if payload.type == "pageview":
        visitor_hash = hash_visitor(
            secret_key=settings.secret_key,
            site_id=str(site.id),
            client_ip=_client_ip(request),
            user_agent=user_agent or "",
            now=now,
        )
        pv = Pageview(
            site_id=site.id,
            visitor_hash=visitor_hash,
            path=clean_path,
            referrer_host=payload.referrer_host,
            device_type=payload.device_type,
            browser=parse_browser(user_agent),
            created_at=now,
        )
        db.add(pv)
        await db.commit()

        live_hub.publish(
            site.id,
            {
                "type": "pageview",
                "path": clean_path,
                "device_type": payload.device_type,
                "referrer_host": payload.referrer_host or "Direct",
                "timestamp": now.isoformat(),
            },
            visitor_hash=visitor_hash,
        )
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    if payload.metric_name is None or payload.value is None:
        return Response(status_code=status.HTTP_400_BAD_REQUEST)

    rating = rate_vital(payload.metric_name, payload.value)
    vital = WebVital(
        site_id=site.id,
        path=clean_path,
        metric_name=payload.metric_name,
        value=payload.value,
        rating=rating,
        device_type=payload.device_type,
        created_at=now,
    )
    db.add(vital)
    await db.commit()

    live_hub.publish(
        site.id,
        {
            "type": "vital",
            "path": clean_path,
            "metric_name": payload.metric_name,
            "value": payload.value,
            "rating": rating,
            "device_type": payload.device_type,
            "timestamp": now.isoformat(),
        },
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
