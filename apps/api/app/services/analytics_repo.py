from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.privacy import VitalMetric, rate_vital
from app.db.models import Pageview, WebVital
from app.services.live_hub import live_hub

WindowType = Literal["24h", "7d", "30d"]
_WINDOW_DELTAS: dict[WindowType, timedelta] = {
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
    "30d": timedelta(days=30),
}
_METRICS: tuple[VitalMetric, ...] = ("LCP", "INP", "CLS")


def _percentile_75(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = 0.75 * (len(ordered) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(ordered) - 1)
    frac = pos - lo
    return ordered[lo] + (ordered[hi] - ordered[lo]) * frac


def _is_postgres(db: AsyncSession) -> bool:
    bind = db.get_bind()
    return bind.dialect.name == "postgresql"


async def get_site_overview(
    db: AsyncSession,
    site_id: UUID,
    window: WindowType,
) -> dict[str, Any]:
    since = datetime.now(UTC) - _WINDOW_DELTAS[window]

    kpi_stmt = select(
        func.count(Pageview.id),
        func.count(func.distinct(Pageview.visitor_hash)),
    ).where(Pageview.site_id == site_id, Pageview.created_at >= since)
    total_views, unique_visitors = (await db.execute(kpi_stmt)).one()
    views_per_visitor = round(total_views / unique_visitors, 2) if unique_visitors else 0.0

    timeseries = await _fetch_timeseries(db, site_id, window, since)
    vitals = await _fetch_vitals(db, site_id, since)

    top_pages_stmt = (
        select(Pageview.path, func.count(Pageview.id).label("views"))
        .where(Pageview.site_id == site_id, Pageview.created_at >= since)
        .group_by(Pageview.path)
        .order_by(func.count(Pageview.id).desc())
        .limit(10)
    )
    top_pages = [
        {"path": row.path, "views": row.views} for row in (await db.execute(top_pages_stmt)).all()
    ]

    ref_stmt = (
        select(Pageview.referrer_host, func.count(Pageview.id).label("views"))
        .where(Pageview.site_id == site_id, Pageview.created_at >= since)
        .group_by(Pageview.referrer_host)
        .order_by(func.count(Pageview.id).desc())
        .limit(10)
    )
    top_referrers = [
        {"referrer": row.referrer_host or "Direct", "views": row.views}
        for row in (await db.execute(ref_stmt)).all()
    ]

    dev_stmt = (
        select(Pageview.device_type, func.count(Pageview.id).label("views"))
        .where(Pageview.site_id == site_id, Pageview.created_at >= since)
        .group_by(Pageview.device_type)
        .order_by(func.count(Pageview.id).desc())
    )
    devices = [
        {"name": row.device_type, "views": row.views} for row in (await db.execute(dev_stmt)).all()
    ]

    browser_stmt = (
        select(Pageview.browser, func.count(Pageview.id).label("views"))
        .where(Pageview.site_id == site_id, Pageview.created_at >= since)
        .group_by(Pageview.browser)
        .order_by(func.count(Pageview.id).desc())
    )
    browsers = [
        {"name": row.browser, "views": row.views} for row in (await db.execute(browser_stmt)).all()
    ]

    return {
        "window": window,
        "kpis": {
            "unique_visitors": unique_visitors,
            "pageviews": total_views,
            "views_per_visitor": views_per_visitor,
            "active_visitors": live_hub.active_count(site_id),
        },
        "timeseries": timeseries,
        "vitals": vitals,
        "top_pages": top_pages,
        "top_referrers": top_referrers,
        "devices": devices,
        "browsers": browsers,
    }


async def _fetch_timeseries(
    db: AsyncSession,
    site_id: UUID,
    window: WindowType,
    since: datetime,
) -> list[dict[str, Any]]:
    granularity = "hour" if window == "24h" else "day"
    if _is_postgres(db):
        sql = text(
            """
            SELECT date_trunc(:granularity, created_at) AS bucket,
                   COUNT(id) AS pageviews,
                   COUNT(DISTINCT visitor_hash) AS unique_visitors
            FROM pageviews
            WHERE site_id = :site_id AND created_at >= :since
            GROUP BY bucket
            ORDER BY bucket ASC
            """
        )
        rows = (
            await db.execute(sql, {"granularity": granularity, "site_id": site_id, "since": since})
        ).all()
        return [
            {
                "bucket": row.bucket.isoformat(),
                "pageviews": int(row.pageviews),
                "unique_visitors": int(row.unique_visitors),
            }
            for row in rows
        ]

    # SQLite fallback for fast zero-DB CI tests
    stmt = select(Pageview.created_at, Pageview.visitor_hash).where(
        Pageview.site_id == site_id, Pageview.created_at >= since
    )
    buckets: dict[str, dict[str, Any]] = {}
    for created_at, vhash in (await db.execute(stmt)).all():
        dt = created_at.astimezone(UTC) if created_at.tzinfo else created_at.replace(tzinfo=UTC)
        key = (
            dt.strftime("%Y-%m-%dT%H:00:00+00:00")
            if granularity == "hour"
            else dt.strftime("%Y-%m-%dT00:00:00+00:00")
        )
        entry = buckets.setdefault(key, {"views": 0, "visitors": set()})
        entry["views"] += 1
        entry["visitors"].add(vhash)

    return [
        {
            "bucket": key,
            "pageviews": data["views"],
            "unique_visitors": len(data["visitors"]),
        }
        for key, data in sorted(buckets.items())
    ]


async def _fetch_vitals(
    db: AsyncSession,
    site_id: UUID,
    since: datetime,
) -> list[dict[str, Any]]:
    if _is_postgres(db):
        sql = text(
            """
            SELECT metric_name,
                   COUNT(id) AS samples,
                   PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY value) AS p75,
                   COUNT(*) FILTER (WHERE rating = 'good') AS good_cnt,
                   COUNT(*) FILTER (WHERE rating = 'needs-improvement') AS warn_cnt,
                   COUNT(*) FILTER (WHERE rating = 'poor') AS poor_cnt
            FROM web_vitals
            WHERE site_id = :site_id AND created_at >= :since
            GROUP BY metric_name
            """
        )
        rows = (await db.execute(sql, {"site_id": site_id, "since": since})).all()
        by_metric = {row.metric_name: row for row in rows}
        results: list[dict[str, Any]] = []
        for metric in _METRICS:
            row = by_metric.get(metric)
            if not row or row.samples == 0:
                results.append(_empty_vital(metric))
                continue
            p75_val = round(float(row.p75), 3 if metric == "CLS" else 1)
            samples = int(row.samples)
            results.append(
                {
                    "metric": metric,
                    "p75": p75_val,
                    "rating": rate_vital(metric, p75_val),
                    "samples": samples,
                    "good_pct": round(int(row.good_cnt) * 100.0 / samples, 1),
                    "warn_pct": round(int(row.warn_cnt) * 100.0 / samples, 1),
                    "poor_pct": round(int(row.poor_cnt) * 100.0 / samples, 1),
                }
            )
        return results

    # SQLite fallback for fast zero-DB CI tests
    stmt = select(WebVital.metric_name, WebVital.value, WebVital.rating).where(
        WebVital.site_id == site_id, WebVital.created_at >= since
    )
    grouped: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for m_name, val, rating in (await db.execute(stmt)).all():
        grouped[m_name].append((float(val), str(rating)))

    results = []
    for metric in _METRICS:
        items = grouped.get(metric, [])
        if not items:
            results.append(_empty_vital(metric))
            continue
        p75_raw = _percentile_75([v for v, _ in items])
        assert p75_raw is not None
        p75_val = round(p75_raw, 3 if metric == "CLS" else 1)
        samples = len(items)
        good_cnt = sum(1 for _, r in items if r == "good")
        warn_cnt = sum(1 for _, r in items if r == "needs-improvement")
        poor_cnt = sum(1 for _, r in items if r == "poor")
        results.append(
            {
                "metric": metric,
                "p75": p75_val,
                "rating": rate_vital(metric, p75_val),
                "samples": samples,
                "good_pct": round(good_cnt * 100.0 / samples, 1),
                "warn_pct": round(warn_cnt * 100.0 / samples, 1),
                "poor_pct": round(poor_cnt * 100.0 / samples, 1),
            }
        )
    return results


def _empty_vital(metric: VitalMetric) -> dict[str, Any]:
    return {
        "metric": metric,
        "p75": None,
        "rating": None,
        "samples": 0,
        "good_pct": 0.0,
        "warn_pct": 0.0,
        "poor_pct": 0.0,
    }
