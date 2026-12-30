-- Allow X as creator outreach platform (parity with noorlink-next CRM)

alter table public.creator_outreach_contacts
  drop constraint if exists creator_outreach_contacts_platform_check;

alter table public.creator_outreach_contacts
  add constraint creator_outreach_contacts_platform_check
  check (platform in ('instagram', 'x', 'tiktok', 'youtube', 'email', 'other'));