# Critical site events — triage runbook

**Admin UI:** `https://api.noorlink.co/admin/event-log?view=critical` (Operations → **Critical logs**)  
**Live JSON:** `/admin/critical-logs.json` (admin session required)

Events are stored in Supabase `ops_event_log`. Checkout/fulfillment paths call `report_critical_event()`; fulfillment failures also email ops via `notify_fulfillment_failure()`.

## Event types

| `event_type` | Typical cause | First actions |
| --- | --- | --- |
| `checkout_failed` | Stripe Checkout Session could not be created after order row exists | Check Stripe dashboard + Railway logs for `api.checkout_session`. Reconcile orphan `pending` order; customer retries checkout. |
| `checkout_order_failed` | DB/order create blew up before payment (Stripe/PayPal/express) | Supabase commerce tables/migrations; Railway `DATABASE_URL` / Supabase outage. |
| `payment_intent_failed` | Apple Pay / Google Pay PaymentIntent failed | Stripe keys, amount mismatch, radar block. |
| `fulfillment_failed` | Paid order — no QR/email | **Priority:** Admin → Fulfill order / `scripts/fulfill_order.py`. Check provider wallet (eSIM Access), map row, Saudi Access policy. |
| `topup_checkout_failed` | Top-up Stripe session or wallet fund after customer paid | Citrus wallet balance; retry pending top-up from admin. |
| `topup_payment_intent_failed` | Express top-up could not start | Same as payment intent; customer retries. |
| `security_internal_unauthorized` | Hit on `/api/test`, `/api/fulfillment/*`, etc. without `Authorization: Bearer CRON_SECRET` | Usually bots or health probes — **not** a customer outage. Filter full log by this type; fix callers that should use cron secret. |
| `security_*` (other) | Failed admin login, webhook rejected, order probe | Review IP; rotate creds if repeated. |

Severity `critical` or `error`, or the types above, appear on the **Critical logs** stream.

## Fulfillment failures (most common production impact)

1. Open order in admin by `order_number`.
2. **Provider health** (Finance): eSIM Access / Zesimo / Citrus configured and probed.
3. Confirm `plan_fulfillment_map` has an **active** row for the package (Saudi → Access policy).
4. Run manual fulfill or wait for webhook retry; confirm Resend delivery if QR issued but email failed (`context=fulfillment_email`).

## Noise / cooldown

Duplicate critical alerts for the same message are suppressed for **15 minutes** per `(event_type, message prefix)`.

## After fixing root cause

Resolve the underlying wallet/map/config issue before clearing ads traffic. Leave a note in the order metadata if you manually fulfilled.