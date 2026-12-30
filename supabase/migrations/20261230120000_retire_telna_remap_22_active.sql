-- Retire remaining live Telna fulfillment (22 storefront catalog_keys in prod audit Dec 2025).
-- Policy: primary esimaccess (country ME silent + Mexico); regional EU/AS/NA/Global → funded Zesimo twins.
-- Keeps catalog_key unchanged so orders + storefront metadata still resolve; updates data_gb/validity_days to match upstream SKU.
--
-- | catalog_key     | winner    | SKU        | GB / days |
-- |-----------------|-----------|------------|-----------|
-- | eu-1gb-5        | zesimo    | 11701      | 1 / 7     |
-- | eu-3gb-7        | zesimo    | 11705      | 3 / 30    |
-- | eu-5gb-15       | zesimo    | 11707      | 5 / 30    |
-- | as-1gb-5        | zesimo    | 11745      | 1 / 7     |
-- | as-3gb-7        | zesimo    | 11734      | 3 / 30    |
-- | as-5gb-15       | zesimo    | 11733      | 5 / 30    |
-- | na-1gb-5        | zesimo    | 580        | 1 / 7     |
-- | na-3gb-7        | zesimo    | 2290       | 3 / 30    |
-- | na-5gb-15       | zesimo    | 7063       | 5 / 30    |
-- | gl-3gb-7        | zesimo    | 11804      | 3 / 30    |
-- | gl-5gb-15       | zesimo    | 11806      | 5 / 30    |
-- | mx-1gb-5        | esimaccess| CKH518     | 1 / 7     |
-- | mx-3gb-7        | esimaccess| CKH645     | 5 / 30    |
-- | mx-5gb-15       | esimaccess| P84BJ7UTL  | 10 / 30   |
-- | israel-1gb-5    | esimaccess| CKH223     | 1 / 7     |
-- | israel-3gb-7    | esimaccess| CKH225     | 5 / 30    |
-- | israel-5gb-15   | esimaccess| CKH226     | 10 / 30   |
-- | tunisia-*       | esimaccess| KR001/003/004 | (same ladder) |
-- | cyprus-*        | esimaccess| CKH208/119/210 | (same ladder) |

-- 1) In-place remap of known active Telna storefront keys
update public.plan_fulfillment_map as m
set
  country_code = v.country_code,
  country_slug = v.country_slug,
  data_gb = v.data_gb,
  validity_days = v.validity_days,
  provider = v.provider,
  provider_sku = v.provider_sku,
  provider_slug = v.provider_slug,
  wholesale_cents = v.wholesale_cents,
  notes = coalesce(m.notes, '') || v.note_suffix,
  is_active = true,
  admin_approved = true,
  updated_at = now()
from (values
  ('eu-1gb-5', null::text, 'regional-europe', 1.0::numeric, 7, 'zesimo', '11701', 'zesimo-eu-1gb-7d', 252, ' | remapped Telna→Zesimo EU 1GB/7d'),
  ('eu-3gb-7', null, 'regional-europe', 3.0, 30, 'zesimo', '11705', 'zesimo-eu-3gb-30d', 420, ' | remapped Telna→Zesimo EU 3GB/30d'),
  ('eu-5gb-15', null, 'regional-europe', 5.0, 30, 'zesimo', '11707', 'zesimo-eu-5gb-30d', 602, ' | remapped Telna→Zesimo EU 5GB/30d'),
  ('as-1gb-5', null, 'regional-asia-pacific', 1.0, 7, 'zesimo', '11745', 'zesimo-as-1gb-7d', 210, ' | remapped Telna→Zesimo Asia 1GB/7d'),
  ('as-3gb-7', null, 'regional-asia-pacific', 3.0, 30, 'zesimo', '11734', 'zesimo-as-3gb-30d', 322, ' | remapped Telna→Zesimo Asia 3GB/30d'),
  ('as-5gb-15', null, 'regional-asia-pacific', 5.0, 30, 'zesimo', '11733', 'zesimo-as-5gb-30d', 434, ' | remapped Telna→Zesimo Asia 5GB/30d'),
  ('na-1gb-5', null, 'regional-north-america', 1.0, 7, 'zesimo', '580', 'zesimo-na-1gb-7d', 182, ' | remapped Telna→Zesimo NA 1GB/7d'),
  ('na-3gb-7', null, 'regional-north-america', 3.0, 30, 'zesimo', '2290', 'zesimo-na-3gb-30d', 785, ' | remapped Telna→Zesimo NA 3GB/30d'),
  ('na-5gb-15', null, 'regional-north-america', 5.0, 30, 'zesimo', '7063', 'zesimo-na-5gb-30d', 1175, ' | remapped Telna→Zesimo NA 5GB/30d'),
  ('gl-3gb-7', null, 'regional-global', 3.0, 30, 'zesimo', '11804', 'zesimo-global-3gb-30d', 938, ' | remapped Telna→Zesimo Global 3GB/30d'),
  ('gl-5gb-15', null, 'regional-global', 5.0, 30, 'zesimo', '11806', 'zesimo-global-5gb-30d', 1470, ' | remapped Telna→Zesimo Global 5GB/30d'),
  ('mx-1gb-5', 'MX', 'mexico', 1.0, 7, 'esimaccess', 'CKH518', 'esimaccess-mexico-1-7', 155, ' | remapped Telna→Access Mexico 1GB/7d'),
  ('mx-3gb-7', 'MX', 'mexico', 5.0, 30, 'esimaccess', 'CKH645', 'esimaccess-mexico-5-30', 749, ' | remapped Telna→Access Mexico 5GB/30d'),
  ('mx-5gb-15', 'MX', 'mexico', 10.0, 30, 'esimaccess', 'P84BJ7UTL', 'esimaccess-mexico-10-30', 1366, ' | remapped Telna→Access Mexico 10GB/30d'),
  ('israel-1gb-5', 'IL', 'israel', 1.0, 7, 'esimaccess', 'CKH223', 'esimaccess-israel-1-7', 90, ' | remapped Telna ME→Access Israel 1GB/7d'),
  ('israel-3gb-7', 'IL', 'israel', 5.0, 30, 'esimaccess', 'CKH225', 'esimaccess-israel-5-30', 425, ' | remapped Telna ME→Access Israel 5GB/30d'),
  ('israel-5gb-15', 'IL', 'israel', 10.0, 30, 'esimaccess', 'CKH226', 'esimaccess-israel-10-30', 636, ' | remapped Telna ME→Access Israel 10GB/30d'),
  ('tunisia-1gb-5', 'TN', 'tunisia', 1.0, 7, 'esimaccess', 'KR001', 'esimaccess-tunisia-1-7', 95, ' | remapped Telna ME→Access Tunisia 1GB/7d'),
  ('tunisia-3gb-7', 'TN', 'tunisia', 5.0, 30, 'esimaccess', 'KR003', 'esimaccess-tunisia-5-30', 423, ' | remapped Telna ME→Access Tunisia 5GB/30d'),
  ('tunisia-5gb-15', 'TN', 'tunisia', 10.0, 30, 'esimaccess', 'KR004', 'esimaccess-tunisia-10-30', 772, ' | remapped Telna ME→Access Tunisia 10GB/30d'),
  ('cyprus-1gb-5', 'CY', 'cyprus', 1.0, 7, 'esimaccess', 'CKH208', 'esimaccess-cyprus-1-7', 57, ' | remapped Telna ME→Access Cyprus 1GB/7d'),
  ('cyprus-3gb-7', 'CY', 'cyprus', 5.0, 30, 'esimaccess', 'CKH119', 'esimaccess-cyprus-5-30', 238, ' | remapped Telna ME→Access Cyprus 5GB/30d'),
  ('cyprus-5gb-15', 'CY', 'cyprus', 10.0, 30, 'esimaccess', 'CKH210', 'esimaccess-cyprus-10-30', 428, ' | remapped Telna ME→Access Cyprus 10GB/30d')
) as v(catalog_key, country_code, country_slug, data_gb, validity_days, provider, provider_sku, provider_slug, wholesale_cents, note_suffix)
where m.catalog_key = v.catalog_key
  and lower(m.provider) = 'telna';

-- 2) Deactivate any remaining active Telna / WeConnect fulfillment rows
update public.plan_fulfillment_map
set
  is_active = false,
  notes = coalesce(notes, '') || ' | retired Telna/WeConnect (post-22 remap)',
  updated_at = now()
where is_active = true
  and lower(provider) in ('telna', 'weconnect');

-- 3) Cascade warehouse — no new provisions via catalog cache
update public.provider_catalog_products
set is_active = false, updated_at = now()
where is_active = true
  and lower(provider) in ('telna', 'weconnect');

-- Verify (expect 0 rows)
-- select count(*) from public.plan_fulfillment_map where is_active and lower(provider) in ('telna','weconnect');