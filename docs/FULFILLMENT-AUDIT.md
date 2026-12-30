# Fulfillment map audit (post–Telna retirement)

## Offline (CI / local)

```bash
cd noorlink-automation
python3 -m app.services.fulfillment_audit
python3 -m pytest tests/test_fulfillment_sellable_audit.py tests/test_telna_remap_manifest.py -q
```

This checks:

1. **23 Telna remaps** — each `provider_sku` exists in `ZESIMO_SKU_MAP` or Access static seeds.
2. **Regional templates** — every non–coming-soon plan in `REGIONAL_TEMPLATES` uses Access/Zesimo (never Telna).
3. **Resolver smoke** — synthetic `plan_fulfillment_map` (Zesimo map + static seeds + remaps) yields a live primary candidate for each template plan.

Warnings on resolver smoke are expected for **tier-2 countries** (e.g. France on the Europe template): checkout country is `France`, while EU regional rows use `regional-europe`. Those orders still fulfill via **checkout `metadata.fulfillment_plan`** plus **catalog cascade** when the map row does not match slug.

## Production Supabase (after migration `20261230120000`)

Run in SQL Editor:

### 1) No active Telna / WeConnect

```sql
select provider, count(*) as active_routes
from plan_fulfillment_map
where is_active and lower(provider) in ('telna', 'weconnect')
group by provider;
-- expect 0 rows
```

### 2) Remapped keys are live on Access / Zesimo

```sql
select catalog_key, provider, provider_sku, data_gb, validity_days, wholesale_cents, is_active
from plan_fulfillment_map
where catalog_key in (
  'eu-1gb-5','eu-3gb-7','eu-5gb-15',
  'as-1gb-5','as-3gb-7','as-5gb-15',
  'na-1gb-5','na-3gb-7','na-5gb-15',
  'gl-3gb-7','gl-5gb-15',
  'mx-1gb-5','mx-3gb-7','mx-5gb-15',
  'israel-1gb-5','israel-3gb-7','israel-5gb-15',
  'tunisia-1gb-5','tunisia-3gb-7','tunisia-5gb-15',
  'cyprus-1gb-5','cyprus-3gb-7','cyprus-5gb-15'
)
order by catalog_key;
-- expect provider in (esimaccess, zesimo), is_active = true
```

### 3) Every active route has credentials (manual)

- **Insights → Provider wallet probe** — Access + Zesimo `ok` with balance &gt; expected wholesale on busy SKUs.
- **Saudi / Umrah** — still Access (or Zesimo `sa-unlimited-*` only).

### 4) Spot-check provision

Admin **Fulfill order wizard** or complimentary probe on:

- Saudi 3GB/7 (Zesimo `10903`) — Instagram-style sale path
- `regional-europe` or France template basic (Zesimo `11701` or Access cascade)
- Mexico / Israel legacy `*-1gb-5` keys if still in catalog

## Fulfill-any-order checklist

| Rail | Requirement |
|------|----------------|
| eSIM Access | `ESIM_ACCESS_ACCESS_CODE` set; wallet funded |
| Zesimo | `ZESIMO_API_KEY` set; wallet funded |
| Citrus (PAYG / some regionals) | `CITRUS_API_KEY` optional unless top-up selected |
| Telna | **Retired** — must not appear on active map rows |