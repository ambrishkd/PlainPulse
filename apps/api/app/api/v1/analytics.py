from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Query

from app.api.deps import AccessibleSite, DbSession
from app.services.analytics_repo import WindowType, get_site_overview

router = APIRouter(prefix="/api/v1/sites", tags=["analytics"])


@router.get("/{site_id}/overview")
async def site_overview(
    site: AccessibleSite,
    db: DbSession,
    window: Annotated[WindowType, Query()] = "7d",
) -> dict[str, Any]:
    return await get_site_overview(db, site.id, window)


@router.get("/{site_id}/audit")
async def site_audit(site: AccessibleSite) -> dict[str, Any]:
    now = datetime.now(UTC)
    next_rotation = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "site_name": site.name,
        "domain": site.domain,
        "cookies_set": 0,
        "pii_fields_stored": [],
        "ip_storage": "Never stored or logged (discarded immediately after in-memory SHA-256 hash)",
        "hash_formula": "SHA256(HMAC(SERVER_SECRET, UTC_YYYY_MM_DD) | site_id | ip | ua)[:32]",
        "next_salt_rotation_utc": next_rotation.isoformat(),
        "sample_sanitized_payload": {
            "type": "pageview",
            "site_key": site.public_key,
            "path": "/dashboard",
            "referrer_host": "github.com",
            "device_type": "desktop",
        },
    }
