"""Load and refresh competitor vetting policy in Postgres."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy import select

from app.db.models.creator_outreach_policy import CreatorOutreachCompetitorPolicy
from app.services.creator_outreach_vetting import default_policy_dict


def _policy_dict(row: CreatorOutreachCompetitorPolicy) -> Dict[str, Any]:
    return {
        "updated_at": row.updated_at.isoformat() if row.updated_at else "",
        "summary": row.summary or "",
        "brands": list(row.brands or []),
        "ig_handles": list(row.ig_handles or []),
        "caption_markers": list(row.caption_markers or []),
        "ig_search_line_short": row.ig_search_line_short or "",
        "blog_search_terms": row.blog_search_terms or "",
        "steps": list(row.steps or []),
        "gift_allowed_risks": list(row.gift_allowed_risks or ["clear", "caution"]),
    }


def ensure_competitor_policy(session) -> Dict[str, Any]:
    """Upsert singleton policy row from code defaults if missing or stale brands empty."""
    defaults = default_policy_dict()
    row = session.get(CreatorOutreachCompetitorPolicy, 1)
    if row is None:
        row = CreatorOutreachCompetitorPolicy(
            id=1,
            summary=defaults["summary"],
            brands=defaults["brands"],
            ig_handles=defaults["ig_handles"],
            caption_markers=defaults["caption_markers"],
            ig_search_line_short=defaults["ig_search_line_short"],
            blog_search_terms=defaults["blog_search_terms"],
            steps=defaults["steps"],
            gift_allowed_risks=defaults["gift_allowed_risks"],
        )
        session.add(row)
        session.flush()
        return _policy_dict(row)

    if not row.brands:
        row.summary = defaults["summary"]
        row.brands = defaults["brands"]
        row.ig_handles = defaults["ig_handles"]
        row.caption_markers = defaults["caption_markers"]
        row.ig_search_line_short = defaults["ig_search_line_short"]
        row.blog_search_terms = defaults["blog_search_terms"]
        row.steps = defaults["steps"]
        row.gift_allowed_risks = defaults["gift_allowed_risks"]
        row.updated_at = datetime.now(timezone.utc)
        session.flush()
    return _policy_dict(row)


def refresh_competitor_policy(session) -> Dict[str, Any]:
    defaults = default_policy_dict()
    row = session.get(CreatorOutreachCompetitorPolicy, 1)
    if row is None:
        return ensure_competitor_policy(session)
    row.summary = defaults["summary"]
    row.brands = defaults["brands"]
    row.ig_handles = defaults["ig_handles"]
    row.caption_markers = defaults["caption_markers"]
    row.ig_search_line_short = defaults["ig_search_line_short"]
    row.blog_search_terms = defaults["blog_search_terms"]
    row.steps = defaults["steps"]
    row.gift_allowed_risks = defaults["gift_allowed_risks"]
    row.updated_at = datetime.now(timezone.utc)
    session.flush()
    return _policy_dict(row)


def get_competitor_policy(session) -> Dict[str, Any]:
    row = session.get(CreatorOutreachCompetitorPolicy, 1)
    if row is None:
        return ensure_competitor_policy(session)
    return _policy_dict(row)


def get_competitor_policy_standalone(session_factory) -> Dict[str, Any]:
    with session_factory() as session:
        policy = get_competitor_policy(session)
        session.commit()
        return policy