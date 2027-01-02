import hashlib
import hmac
from datetime import UTC, datetime
from typing import Literal

VitalMetric = Literal["LCP", "INP", "CLS"]
VitalRating = Literal["good", "needs-improvement", "poor"]

_BOT_TOKENS = (
    "bot",
    "crawler",
    "spider",
    "headless",
    "slurp",
    "bingpreview",
    "facebookexternalhit",
    "whatsapp",
    "curl/",
    "python-requests",
    "go-http-client",
    "lighthouse",
    "pingdom",
    "uptimerobot",
)

_VITAL_THRESHOLDS: dict[VitalMetric, tuple[float, float]] = {
    "LCP": (2500.0, 4000.0),
    "INP": (200.0, 500.0),
    "CLS": (0.1, 0.25),
}


def compute_daily_salt(secret_key: str, now: datetime | None = None) -> str:
    utc_day = (now or datetime.now(UTC)).strftime("%Y-%m-%d")
    return hmac.new(
        secret_key.encode("utf-8"),
        utc_day.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def hash_visitor(
    *,
    secret_key: str,
    site_id: str,
    client_ip: str,
    user_agent: str,
    now: datetime | None = None,
) -> str:
    daily_salt = compute_daily_salt(secret_key, now=now)
    raw = f"{daily_salt}|{site_id}|{client_ip}|{user_agent}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def is_bot_ua(user_agent: str | None) -> bool:
    if not user_agent:
        return True
    lowered = user_agent.lower()
    return any(token in lowered for token in _BOT_TOKENS)


def parse_browser(user_agent: str | None) -> str:
    if not user_agent:
        return "Other"
    ua = user_agent.lower()
    if "edg/" in ua or "edge/" in ua:
        return "Edge"
    if "chrome/" in ua and "chromium" not in ua:
        return "Chrome"
    if "firefox/" in ua:
        return "Firefox"
    if "safari/" in ua and "chrome/" not in ua:
        return "Safari"
    return "Other"


def rate_vital(metric: VitalMetric, value: float) -> VitalRating:
    good_max, poor_min = _VITAL_THRESHOLDS[metric]
    if value <= good_max:
        return "good"
    if value <= poor_min:
        return "needs-improvement"
    return "poor"
