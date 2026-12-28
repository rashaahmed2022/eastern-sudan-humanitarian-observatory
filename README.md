# Eastern Sudan Humanitarian Observatory (ESHO)

Independent multilingual monitoring and analysis of public humanitarian information relevant to Gedaref, Kassala and Red Sea State, with regional context from Ethiopia and Eritrea.

## Safety and editorial rules

- Public-source monitoring only. Do not bypass logins, paywalls, access controls, rate limits or publisher restrictions.
- Distinguish verified facts, official statements/claims, media reports, public narratives and unverified reports. Preserve attribution and uncertainty.
- Do not present rumours as facts or treat social media as representative of an entire community.
- Exclude military/tactical intelligence, troop or equipment movements, sensitive border routes, precise locations of vulnerable people, and identifying details that could put people at risk.
- Collection is not verification. Every public update requires explicit human approval.
- Only records in `data/approved.json` are displayed in the public Updates section. Do not commit unreviewed article excerpts or analyst notes to this public repository.
- Do not add personal names, photos, biographies, private contact information or unrelated private-business information.

## What is automated now

The hourly GitHub Actions workflow checks **13 public RSS feeds** from WHO/AFRO, UN News, FEWS NET and Médecins Sans Frontières. It records aggregate feed status, entries scanned, Sudan/Eastern Africa keyword matches, and preliminary geography/topic tag counts. It retains only irreversible hashes of item links for duplicate screening. It does **not** save individual article titles, excerpts or item URLs in this public repository.

A successful fetch or keyword match is a screening signal, not a verified humanitarian finding. Geography and topic tags are automated and can overlap or misclassify content.

## Current implementation limits

This is an automated monitoring and aggregate-classification stage, **not yet an article-level private analyst review queue**. A separate private repository and analyst interface are still required before ESHO can retain candidate article titles, dates, links and safe excerpts for review. The report generator and private queue have not yet been connected. No AI translation or AI-generated analysis is performed by this workflow.

## Website deployment

The public website is static and displays only explicitly approved content. Hourly RSS collection is a separate workflow from manual GitHub Pages publishing. The website has not been confirmed live on GitHub Pages until a Pages deployment run succeeds.

## Languages

Arabic and English, with Amharic, Tigrinya and Afaan Oromo coverage when reliable public-source material is available. Machine-assisted translation, when introduced, must be labelled and checked by a human.

## Geography

- Eastern Sudan: Gedaref, Kassala and Red Sea States.
- Cross-border context: Ethiopia and Eritrea.
- Wider Sudan only where directly relevant to Eastern Sudan or cross-border humanitarian impact.
