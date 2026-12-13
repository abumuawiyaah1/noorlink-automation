-- Allow 100% (complimentary) promo codes for Ads QA and staff grants.
alter table public.promo_codes
  drop constraint if exists promo_codes_discount_check;

alter table public.promo_codes
  add constraint promo_codes_discount_check check (
    (percent_off is not null and percent_off > 0 and percent_off <= 100)
    or (amount_off_cents is not null and amount_off_cents > 0)
  );

-- Raise existing Ads Purchase QA code to a true complimentary wipe.
update public.promo_codes
set
  percent_off = 100,
  amount_off_cents = null,
  admin_approved = true,
  is_active = true,
  label = coalesce(nullif(trim(label), ''), 'Ads Purchase QA (100%)')
where upper(code) = 'TEST-ADS-100';
