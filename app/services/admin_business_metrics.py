"""Business metrics for admin insights."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy import func, select

from app.db.engine import get_session_factory
from app.db.models import Order, SupportTicket
from app.services.admin_promo_insights import build_insider_performance, build_promo_performance
from app.services.admin_support_sla import sla_summary
from app.services.analytics_store import get_trending
from app.services.ops_event_log import email_analytics_summary, list_ops_events
from app.services.provider_balances import fetch_provider_balances_sync


def build_business_metrics(*, days: int = 30) -> Dict[str, Any]:
    factory = get_session_factory()
    since = datetime.now(timezone.utc) - timedelta(days=days)

    plans_by_country: Counter[str] = Counter()
    plans_by_name: Counter[str] = Counter()
    support_by_category: Counter[str] = Counter()
    order_count = 0

    if factory is not None:
        with factory() as session:
            orders = session.scalars(
                select(Order)
                .where(Order.created_at >= since)
                .where(Order.status.in_(("paid", "delivered", "active", "suspended", "expired")))
            ).all()
            order_count = len(orders)
            for order in orders:
                plans_by_country[order.country or "Unknown"] += 1
                plans_by_name[order.package_name or "Unknown"] += 1

            tickets = session.scalars(
                select(SupportTicket).where(SupportTicket.created_at >= since)
            ).all()
            for ticket in tickets:
                support_by_category[ticket.category or "other"] += 1

    recent_failures: List[Any] = []
    try:
        recent_failures = [
            e for e in list_ops_events(limit=50, event_type="fulfillment_failed")
        ]
    except Exception:
        recent_failures = []

    def _safe(label: str, fn):
        try:
            return fn()
        except Exception as exc:
            return {"error": f"{label}: {exc}"[:240]}

    balances: List[Any]
    try:
        balances = fetch_provider_balances_sync()
    except Exception as exc:
        balances = [{"provider": "all", "ok": False, "error": str(exc)[:200]}]

    promo = _safe("promo", lambda: build_promo_performance(days=days))
    if not isinstance(promo, dict):
        promo = {"error": "promo_performance invalid"}
    promo.setdefault("attribution_chart", [])
    promo.setdefault("insider_attribution", [])
    promo.setdefault("top_redeemed", [])

    insider = _safe("insider", build_insider_performance)
    if not isinstance(insider, dict):
        insider = {"recent_issues": []}
    insider.setdefault("recent_issues", [])

    email = _safe("email", email_analytics_summary)
    if not isinstance(email, dict):
        email = {"total_logged": 0}
    email.setdefault("total_logged", 0)

    sla = _safe("sla", sla_summary)
    if not isinstance(sla, dict):
        sla = {"waiting_over_24h": 0}
    sla.setdefault("waiting_over_24h", 0)

    try:
        trending = get_trending(limit=5)
    except Exception:
        trending = []
    if not isinstance(trending, list):
        trending = []

    return {
        "period_days": days,
        "orders_sold": order_count,
        "top_countries": plans_by_country.most_common(10),
        "top_plans": plans_by_name.most_common(10),
        "support_by_category": support_by_category.most_common(10),
        "trending_searches": trending,
        "email_analytics": email,
        "promo_performance": promo,
        "insider_performance": insider,
        "provider_balances": balances,
        "sla": sla,
        "recent_fulfillment_failures": recent_failures[:10],
    }
