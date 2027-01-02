from datetime import UTC, datetime

from httpx import ASGITransport, AsyncClient

from app.core.privacy import hash_visitor, is_bot_ua, parse_browser, rate_vital
from app.main import app


async def test_healthz_returns_ok() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_visitor_hash_is_deterministic_within_same_utc_day_and_rotates_next_day() -> None:
    day_one_am = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)
    day_one_pm = datetime(2026, 12, 28, 22, 30, tzinfo=UTC)
    day_two = datetime(2026, 12, 29, 0, 1, tzinfo=UTC)

    h1 = hash_visitor(
        secret_key="test-secret",
        site_id="site-1",
        client_ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131.0",
        now=day_one_am,
    )
    h2 = hash_visitor(
        secret_key="test-secret",
        site_id="site-1",
        client_ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131.0",
        now=day_one_pm,
    )
    h3 = hash_visitor(
        secret_key="test-secret",
        site_id="site-1",
        client_ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131.0",
        now=day_two,
    )

    assert len(h1) == 32
    assert h1 == h2
    assert h1 != h3


def test_vital_rating_thresholds() -> None:
    assert rate_vital("LCP", 1800) == "good"
    assert rate_vital("LCP", 3200) == "needs-improvement"
    assert rate_vital("LCP", 4500) == "poor"
    assert rate_vital("INP", 120) == "good"
    assert rate_vital("CLS", 0.05) == "good"
    assert rate_vital("CLS", 0.30) == "poor"


def test_bot_and_browser_detection() -> None:
    assert is_bot_ua("Googlebot/2.1") is True
    assert is_bot_ua("") is True
    assert is_bot_ua("Mozilla/5.0 (Windows NT 10.0) Chrome/131.0.0.0 Safari/537.36") is False
    assert parse_browser("Mozilla/5.0 Edg/131.0") == "Edge"
    assert parse_browser("Mozilla/5.0 Chrome/131.0 Safari/537.36") == "Chrome"
    assert parse_browser("Mozilla/5.0 Firefox/134.0") == "Firefox"
