# Creator vetting — travel eSIM competitors (Postgres)

Before a **gifted eSIM**, **affiliate code**, or **paid post**, confirm the creator is not promoting **any** rival travel eSIM brand.

**Admin hub:** Marketing → **Creator outreach** → **Competitor eSIM vet** (saved on `creator_outreach_contacts`).

**Policy row:** `creator_outreach_competitor_policy` (singleton) — brand lists, IG search line, steps. Refresh via **Refresh competitor policy from code** (syncs `app/services/creator_outreach_vetting.py`).

## Brands (not only Holafly / Airalo)

Airalo, Holafly, Nomad, Saily, GigSky, Maya, Ubigi, AloSIM, Yesim, Jetpac, SimLocal, Keepgo, Flexiroam, Roamless, Instabridge, Truely, Airhub, BNESIM, RedteaGO, Dent, eTravelSIM, WorldSIM, KnowRoaming, Orange Holiday, Vodafone Travel.

## Migration

Run: `supabase/migrations/20261230140000_creator_outreach_competitor_vetting.sql`

## Enforcement

Gifted templates (`gifted_collab`, `follow_up`, `group_trip_code`) are **blocked** in the admin hub and API when `competitor_vet` is `unknown` or `blocked`.

Parity with website CRM: `noorlink-next` `lib/outreach-vetting.ts` (keep in sync when adding brands).