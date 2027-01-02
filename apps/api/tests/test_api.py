import json
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.base import Base, get_db
from app.main import app


@pytest.fixture
async def api_client() -> AsyncIterator[AsyncClient]:
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
    await test_engine.dispose()


async def test_auth_sites_collect_overview_audit_and_live_token(api_client: AsyncClient) -> None:
    # 1. Register + session cookie check
    reg = await api_client.post(
        "/api/v1/auth/register",
        json={"email": "ambrish@example.com", "password": "strongpassword123"},
    )
    assert reg.status_code == 201
    assert "plainpulse_session" in api_client.cookies

    me = await api_client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "ambrish@example.com"

    # 2. Create a site
    created = await api_client.post(
        "/api/v1/sites",
        json={"name": "MoneySlate", "domain": "https://moneyslate.vercel.app/"},
    )
    assert created.status_code == 201
    site = created.json()
    assert site["domain"] == "moneyslate.vercel.app"
    assert site["public_key"].startswith("pp_live_")

    # 3. Collect pageview + Web Vital via text/plain (zero-preflight beacon)
    browser_headers = {
        "Content-Type": "text/plain",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/131.0.0.0 Safari/537.36",
    }
    pv_res = await api_client.post(
        "/api/v1/collect",
        content=json.dumps(
            {
                "type": "pageview",
                "site_key": site["public_key"],
                "path": "/dashboard?secret=stripme",
                "referrer_host": "github.com",
                "device_type": "desktop",
            }
        ),
        headers=browser_headers,
    )
    assert pv_res.status_code == 204

    vital_res = await api_client.post(
        "/api/v1/collect",
        content=json.dumps(
            {
                "type": "vital",
                "site_key": site["public_key"],
                "path": "/dashboard",
                "metric_name": "LCP",
                "value": 1420.0,
                "device_type": "desktop",
            }
        ),
        headers=browser_headers,
    )
    assert vital_res.status_code == 204

    # Bot hit should be silently dropped
    bot_res = await api_client.post(
        "/api/v1/collect",
        content=json.dumps(
            {
                "type": "pageview",
                "site_key": site["public_key"],
                "path": "/bot-trap",
                "device_type": "desktop",
            }
        ),
        headers={"Content-Type": "text/plain", "User-Agent": "Googlebot/2.1"},
    )
    assert bot_res.status_code == 204

    # 4. Overview reflects sanitized path, KPIs, and P75 LCP
    overview = await api_client.get(f"/api/v1/sites/{site['id']}/overview?window=7d")
    assert overview.status_code == 200
    data = overview.json()
    assert data["kpis"]["pageviews"] == 1
    assert data["kpis"]["unique_visitors"] == 1
    assert data["top_pages"] == [{"path": "/dashboard", "views": 1}]
    assert data["top_referrers"] == [{"referrer": "github.com", "views": 1}]
    lcp = next(v for v in data["vitals"] if v["metric"] == "LCP")
    assert lcp["p75"] == 1420.0
    assert lcp["rating"] == "good"

    # 5. Pulse Audit proof & SSE Live Token
    audit = await api_client.get(f"/api/v1/sites/{site['id']}/audit")
    assert audit.status_code == 200
    assert audit.json()["cookies_set"] == 0

    tok = await api_client.post(f"/api/v1/sites/{site['id']}/live-token")
    assert tok.status_code == 200
    assert len(tok.json()["token"]) > 20


async def test_guest_pulse_seeds_and_allows_unauthenticated_overview(
    api_client: AsyncClient,
) -> None:
    guest_res = await api_client.get("/api/v1/guest/site")
    assert guest_res.status_code == 200
    guest_site = guest_res.json()
    assert guest_site["is_demo"] is True

    overview = await api_client.get(f"/api/v1/sites/{guest_site['id']}/overview?window=7d")
    assert overview.status_code == 200
    assert overview.json()["kpis"]["pageviews"] == 180
