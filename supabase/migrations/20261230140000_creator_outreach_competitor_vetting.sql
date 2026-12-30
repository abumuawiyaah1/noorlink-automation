-- Competitor travel-eSIM vetting for creator outreach (mirrors noorlink-next outreach manifest v2)

alter table public.creator_outreach_contacts
  add column if not exists competitor_vet text not null default 'unknown'
    check (competitor_vet in ('clear', 'unknown', 'caution', 'blocked')),
  add column if not exists competitor_vet_at date,
  add column if not exists competitor_vet_evidence text not null default '',
  add column if not exists competitor_brands_found text[] not null default '{}';

create index if not exists creator_outreach_contacts_competitor_vet_idx
  on public.creator_outreach_contacts (competitor_vet);

comment on column public.creator_outreach_contacts.competitor_vet is
  'Rival travel-eSIM promo risk before gifted eSIM / affiliate offer.';

create table if not exists public.creator_outreach_competitor_policy (
  id smallint primary key default 1 check (id = 1),
  updated_at timestamptz not null default now(),
  summary text not null default '',
  brands jsonb not null default '[]'::jsonb,
  ig_handles jsonb not null default '[]'::jsonb,
  caption_markers jsonb not null default '[]'::jsonb,
  ig_search_line_short text not null default '',
  blog_search_terms text not null default '',
  steps jsonb not null default '[]'::jsonb,
  gift_allowed_risks text[] not null default array['clear', 'caution']::text[]
);

alter table public.creator_outreach_competitor_policy enable row level security;

comment on table public.creator_outreach_competitor_policy is
  'Singleton policy: travel eSIM brands and rules for creator gift outreach (synced from app defaults).';

-- Known wave-1 vetting backfill (safe if rows missing)
update public.creator_outreach_contacts
set
  competitor_vet = 'blocked',
  competitor_vet_at = coalesce(competitor_vet_at, date '2025-12-30'),
  competitor_vet_evidence = 'Holafly affiliate on muslimtravelgirl.com DIY Umrah guide.',
  competitor_brands_found = array['holafly']::text[]
where lower(trim(handle)) in ('@muslimtravelgirl', 'muslimtravelgirl');

update public.creator_outreach_contacts
set
  competitor_vet = 'clear',
  competitor_vet_at = coalesce(competitor_vet_at, date '2025-12-30'),
  competitor_vet_evidence = 'No rival travel-eSIM promo found Dec 2025 (full brand list).'
where lower(trim(handle)) in ('@saffiyah.travels', '@muslimsgotravel')
  and competitor_vet = 'unknown';