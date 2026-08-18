"""app/services/analytics_service.py — aggregate analytics for charts and stats pages."""

from sqlalchemy import func, extract
from app.extensions import db, cache
from app.models import IPO, Subscription


@cache.memoize(timeout=120)
def sector_distribution():
    rows = (
        db.session.query(IPO.sector, func.count(IPO.id))
        .filter(IPO.sector.isnot(None))
        .group_by(IPO.sector)
        .order_by(func.count(IPO.id).desc())
        .all()
    )
    return {"labels": [r[0] for r in rows], "data": [r[1] for r in rows]}


@cache.memoize(timeout=120)
def listing_gains_top(limit=10):
    rows = (
        IPO.query.filter(IPO.listing_gain_pct.isnot(None))
        .order_by(IPO.listing_gain_pct.desc())
        .limit(limit)
        .all()
    )
    return {"labels": [r.company_name for r in rows], "data": [float(r.listing_gain_pct) for r in rows]}


@cache.memoize(timeout=120)
def monthly_ipo_counts():
    rows = (
        db.session.query(
            extract("year", IPO.issue_open_date).label("y"),
            extract("month", IPO.issue_open_date).label("m"),
            func.count(IPO.id),
        )
        .filter(IPO.issue_open_date.isnot(None))
        .group_by("y", "m")
        .order_by("y", "m")
        .all()
    )
    labels = [f"{int(r[0])}-{int(r[1]):02d}" for r in rows]
    values = [r[2] for r in rows]
    return {"labels": labels, "data": values}


def subscription_trend(ipo_id):
    rows = (
        Subscription.query.filter_by(ipo_id=ipo_id)
        .order_by(Subscription.day_number.asc())
        .all()
    )
    return {
        "labels": [f"Day {r.day_number}" for r in rows],
        "retail": [float(r.retail_times or 0) for r in rows],
        "qib": [float(r.qib_times or 0) for r in rows],
        "nii": [float(r.nii_times or 0) for r in rows],
        "overall": [float(r.overall_times or 0) for r in rows],
    }


@cache.memoize(timeout=120)
def summary_stats():
    avg_gain = db.session.query(func.avg(IPO.listing_gain_pct)).scalar()
    highest_gmp = IPO.query.order_by(IPO.gmp.desc()).first()
    lowest_gmp = IPO.query.filter(IPO.gmp.isnot(None)).order_by(IPO.gmp.asc()).first()

    most_subscribed = (
        db.session.query(IPO, func.max(Subscription.overall_times).label("max_sub"))
        .join(Subscription, Subscription.ipo_id == IPO.id)
        .group_by(IPO.id)
        .order_by(func.max(Subscription.overall_times).desc())
        .first()
    )

    return {
        "avg_listing_gain": round(float(avg_gain), 2) if avg_gain else 0,
        "highest_gmp_ipo": highest_gmp.company_name if highest_gmp else None,
        "highest_gmp_value": float(highest_gmp.gmp) if highest_gmp and highest_gmp.gmp else 0,
        "lowest_gmp_ipo": lowest_gmp.company_name if lowest_gmp else None,
        "lowest_gmp_value": float(lowest_gmp.gmp) if lowest_gmp and lowest_gmp.gmp else 0,
        "most_subscribed_ipo": most_subscribed[0].company_name if most_subscribed else None,
        "most_subscribed_value": float(most_subscribed[1]) if most_subscribed else 0,
    }
