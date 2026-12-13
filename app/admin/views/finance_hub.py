from __future__ import annotations

import asyncio
import logging
from typing import Dict, List

from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from sqladmin import BaseView, expose

from app.admin.audit import write_audit_log
from app.admin.nav_catalog import FINANCE_CATEGORY
from app.admin.roles import ROLE_ADMIN, ROLE_FINANCE, ROLE_SUPPORT, has_role, session_role, session_username
from app.admin.views.base import _client_ip
from app.db.engine import get_session_factory
from app.services.admin_document_vault import can_view_documents
from app.services.admin_finance import (
    build_finance_snapshot,
    build_finance_snapshot_support,
    export_commissions_csv,
    export_orders_csv,
)
from app.services.admin_monthly_summary import send_monthly_summary_email
from app.services.admin_daily_summary import send_daily_summary_email
from app.services.admin_weekly_summary import send_weekly_summary_email
from app.services.provider_balances import fetch_provider_balances, wallet_rows_for_template
from app.services.stripe_mode import stripe_mode_info

logger = logging.getLogger(__name__)


class FinanceHubView(BaseView):
    name = "Finance"
    icon = "fa-solid fa-chart-line"
    category = FINANCE_CATEGORY

    def is_accessible(self, request: Request) -> bool:
        return has_role(request, (ROLE_ADMIN, ROLE_SUPPORT, ROLE_FINANCE))

    def is_visible(self, request: Request) -> bool:
        return self.is_accessible(request)

    # Secondary routes first — sqladmin sets view.identity from the *last* @expose
    @expose("/finance/export/orders.csv", identity="finance-export-orders", methods=["GET"])
    async def export_orders(self, request: Request):
        if not has_role(request, (ROLE_ADMIN,)):
            return RedirectResponse("/admin", status_code=302)
        days = int(request.query_params.get("days", "90"))
        return Response(
            content=export_orders_csv(days=days),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=noorlink-orders.csv"},
        )

    @expose("/finance/export/commissions.csv", identity="finance-export-commissions", methods=["GET"])
    async def export_commissions(self, request: Request):
        if not has_role(request, (ROLE_ADMIN,)):
            return RedirectResponse("/admin", status_code=302)
        return Response(
            content=export_commissions_csv(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=noorlink-commissions.csv"},
        )

    @expose("/finance", identity="finance-hub", methods=["GET", "POST"])
    async def hub(self, request: Request):
        days = int(request.query_params.get("days", "30"))
        read_only = not has_role(request, (ROLE_ADMIN,))
        # Never block Finance page load on upstream provider APIs.
        provider_balances: List[Dict[str, str]] = []

        try:
            summary = (
                build_finance_snapshot_support(days=days)
                if read_only
                else build_finance_snapshot(days=days)
            )
        except Exception as exc:
            logger.exception("Finance snapshot failed")
            summary = {
                "revenue_cents": 0,
                "margin_cents": 0,
                "margin_pct": 0,
                "order_count": 0,
                "refunded_count": 0,
                "affiliate_liability_cents": 0,
                "pending_fulfillment": 0,
                "by_country": {},
            }
            request.session["flash_error"] = f"Finance snapshot error: {str(exc)[:180]}"

        if request.method == "POST" and not read_only:
            form = await request.form()
            action = str(form.get("action") or "")
            if action == "probe_wallets":
                try:
                    raw = await asyncio.wait_for(fetch_provider_balances(), timeout=25)
                    provider_balances = wallet_rows_for_template(raw)
                    request.session["flash_success"] = "Provider wallets refreshed."
                    # Keep balances in session so a GET redirect still shows them.
                    request.session["finance_provider_balances"] = provider_balances
                    return RedirectResponse(
                        request.url_for("admin:finance-hub") + f"?days={days}",
                        status_code=302,
                    )
                except Exception as exc:
                    logger.warning("Finance wallet probe failed: %s", exc)
                    request.session["flash_error"] = (
                        f"Wallet probe failed: {str(exc)[:180]}"
                    )
                    return RedirectResponse(
                        request.url_for("admin:finance-hub") + f"?days={days}",
                        status_code=302,
                    )
            elif action == "send_daily":
                result = send_daily_summary_email(force=True)
                if result.get("sent"):
                    request.session["flash_success"] = (
                        f"Daily brief emailed to {result['sent']} recipient(s)."
                    )
                else:
                    request.session["flash_error"] = (
                        result.get("error") or result.get("skipped") or "Could not send daily brief."
                    )
            elif action == "send_weekly":
                result = send_weekly_summary_email(force=True)
                if result.get("sent"):
                    request.session["flash_success"] = (
                        f"Weekly scorecard emailed to {result['sent']} recipient(s)."
                    )
                else:
                    request.session["flash_error"] = (
                        result.get("error") or result.get("skipped") or "Could not send weekly scorecard."
                    )
            elif action == "send_monthly":
                result = send_monthly_summary_email(force=True)
                if result.get("sent"):
                    request.session["flash_success"] = (
                        f"Monthly review emailed to {result['sent']} recipient(s)."
                    )
                else:
                    request.session["flash_error"] = (
                        result.get("error") or result.get("skipped") or "Could not send monthly review."
                    )

        cached = request.session.pop("finance_provider_balances", None)
        if isinstance(cached, list):
            provider_balances = cached

        return await self.templates.TemplateResponse(
            request,
            "finance_hub.html",
            {
                "summary": summary,
                "days": days,
                "read_only": read_only,
                "show_documents": can_view_documents(session_role(request)),
                "stripe_mode": stripe_mode_info(),
                "provider_balances": provider_balances,
                "flash_success": request.session.pop("flash_success", None),
                "flash_error": request.session.pop("flash_error", None),
            },
        )
