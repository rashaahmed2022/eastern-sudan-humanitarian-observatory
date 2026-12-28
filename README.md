# Eastern Sudan Humanitarian Observatory (ESHO)

Independent multilingual monitoring and analysis of public humanitarian information relevant to Gedaref, Kassala and Red Sea State, with regional context from Ethiopia and Eritrea.

## Safety and editorial rules

- Public-source monitoring only. Do not bypass logins, paywalls, access controls, rate limits or publisher restrictions.
- Distinguish verified facts, official statements/claims, media reports, public narratives and unverified reports. Preserve attribution and uncertainty.
- Do not present rumours as facts or treat social media as representative of an entire community.
- Exclude military/tactical intelligence, troop or equipment movements, sensitive border routes, precise locations of vulnerable people, and identifying details that could put people at risk.
- Collection is not verification. Every public update requires explicit human approval.
- Only records in `data/approved.json` are shown in the public Updates section. Never commit raw or pending source records to this public repository.
- Do not add personal names, photos, biographies, private contact information or unrelated private-business information.

## What is automated now

The hourly GitHub Actions workflow checks a small initial set of public RSS feeds, counts feed entries and keyword matches, and stores only aggregate run status plus irreversible URL hashes used for cross-run deduplication. It does **not** save titles, article text, URLs of individual items, rumours, or candidate records. The website shows these aggregate monitoring results.

This is an initial monitoring heartbeat, **not yet a case-level analyst review queue**. A separate private review store and analyst interface are still needed before ESHO can retain candidate records for review. No AI translation or AI-generated analysis is performed by this workflow.

## Website deployment

GitHub Actions builds the public site from `index.html`, `assets/` and approved data, then deploys to GitHub Pages. The site is deliberately static and exposes only explicitly approved content.

## Languages

Arabic and English, with Amharic, Tigrinya and Afaan Oromo coverage when reliable public source material is available. Machine-assisted translation, when introduced, must be labelled and checked by a human.

## Geography

- Eastern Sudan: Gedaref, Kassala and Red Sea States.
- Cross-border context: Ethiopia and Eritrea.
- Wider Sudan only where directly relevant to Eastern Sudan or cross-border humanitarian impact.
