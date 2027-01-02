import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.privacy import VitalMetric, rate_vital
from app.core.security import hash_password
from app.db.models import Pageview, Site, User, WebVital

DEMO_EMAIL = "guest-demo@plainpulse.local"
DEMO_PUBLIC_KEY = "pp_demo_moneyslate"


async def ensure_demo_site(db: AsyncSession) -> Site:
    existing = await db.scalar(select(Site).where(Site.public_key == DEMO_PUBLIC_KEY))
    if existing:
        count = await db.scalar(
            select(func.count(Pageview.id)).where(Pageview.site_id == existing.id)
        )
        if count and count > 0:
            return existing
        await _seed_telemetry(db, existing)
        return existing

    user = await db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if not user:
        user = User(email=DEMO_EMAIL, password_hash=hash_password("guest-demo-locked-account"))
        db.add(user)
        await db.flush()

    site = Site(
        owner_id=user.id,
        name="MoneySlate (Guest Demo)",
        domain="moneyslate.vercel.app",
        public_key=DEMO_PUBLIC_KEY,
        is_demo=True,
    )
    db.add(site)
    await db.flush()
    await _seed_telemetry(db, site)
    return site


async def _seed_telemetry(db: AsyncSession, site: Site) -> None:
    rng = random.Random(42)
    now = datetime.now(UTC)
    paths = ["/", "/dashboard", "/transactions", "/analytics", "/guest", "/settings"]
    path_weights = [30, 28, 20, 10, 8, 4]
    refs = [None, "github.com", "linkedin.com", "google.com", "x.com"]
    ref_weights = [45, 28, 15, 8, 4]
    devices = ["desktop", "mobile", "tablet"]
    dev_weights = [68, 27, 5]
    browsers = ["Chrome", "Safari", "Firefox", "Edge"]
    browser_weights = [62, 22, 10, 6]

    pageviews: list[Pageview] = []
    for _ in range(180):
        hours_ago = rng.uniform(0.2, 24 * 6.8)
        ts = now - timedelta(hours=hours_ago)
        visitor_id = f"{rng.randint(1, 55):032x}"
        pageviews.append(
            Pageview(
                site_id=site.id,
                visitor_hash=visitor_id,
                path=rng.choices(paths, weights=path_weights, k=1)[0],
                referrer_host=rng.choices(refs, weights=ref_weights, k=1)[0],
                device_type=rng.choices(devices, weights=dev_weights, k=1)[0],
                browser=rng.choices(browsers, weights=browser_weights, k=1)[0],
                created_at=ts,
            )
        )

    vitals: list[WebVital] = []
    vital_specs: list[tuple[VitalMetric, float, float]] = [
        ("LCP", 1450.0, 420.0),
        ("INP", 88.0, 35.0),
        ("CLS", 0.06, 0.04),
    ]
    for metric, mean, spread in vital_specs:
        for _ in range(36):
            hours_ago = rng.uniform(0.2, 24 * 6.8)
            raw_val = max(0.01 if metric == "CLS" else 15.0, rng.gauss(mean, spread))
            val = round(raw_val, 3 if metric == "CLS" else 1)
            vitals.append(
                WebVital(
                    site_id=site.id,
                    path=rng.choices(paths, weights=path_weights, k=1)[0],
                    metric_name=metric,
                    value=val,
                    rating=rate_vital(metric, val),
                    device_type=rng.choices(devices, weights=dev_weights, k=1)[0],
                    created_at=now - timedelta(hours=hours_ago),
                )
            )

    db.add_all(pageviews)
    db.add_all(vitals)
    await db.commit()
