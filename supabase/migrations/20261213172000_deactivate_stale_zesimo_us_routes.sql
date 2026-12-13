-- Zesimo US package IDs (3363 / 7673 / 7677) return HTTP 422 "Package is not active".
-- Access usa-* routes are the live primary for US sellable ladders (5/10/20GB × 30d).
-- Keep Zesimo US rows inactive so checkout cannot re-select a dead SKU.

update public.plan_fulfillment_map
set
  is_active = false,
  notes = coalesce(notes, '') || ' [deactivated 2026-12-13: Zesimo package inactive — use Access usa-*]'
where catalog_key in ('us-5gb-30', 'us-10gb-30', 'us-20gb-30')
  and provider = 'zesimo'
  and is_active is distinct from false;
