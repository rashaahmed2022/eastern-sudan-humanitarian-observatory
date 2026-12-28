# ESHO public RSS source register

ESHO checks the following public RSS feeds hourly. A publisher is shown in every source card and attached to every captured article in the reader-facing report. The report identifies each source's language and source category.

## Sudan — Arabic and English

| Publisher | Language | Source category | Feed |
|---|---|---|---|
| Radio Dabanga | Arabic | Independent Sudanese media | [RSS](https://www.dabangasudan.org/ar/feed/) |
| Sudanile | Arabic | Sudanese non-profit online newspaper | [RSS](https://sudanile.com/feed/) |
| Darfur24 | Arabic | Independent Sudanese media | [RSS](https://darfur24.com/feed/) |
| Alrakoba | Arabic | Sudanese online news publisher | [RSS](https://www.alrakoba.net/feed/) |
| Sudan Tribune | English | Sudanese digital news outlet | [RSS](https://sudantribune.com/feed) |
| Sudan Horizon | English | Sudanese news publisher | [RSS](https://sudanhorizon.com/feed/) |

## Ethiopia

| Publisher | Language | Source category | Feed |
|---|---|---|---|
| Addis Standard | English | Ethiopian independent news publication | [RSS](https://addisstandard.com/feed/) |
| Ethiopian Monitor | English | Ethiopian news publisher | [RSS](https://ethiopianmonitor.com/feed/) |
| Borkena | English | Ethiopian news and commentary outlet | [RSS](https://borkena.com/feed/) |
| Addis Fortune | English | Ethiopian business newspaper | [RSS](https://addisfortune.news/feed/) |
| FEWS NET — Ethiopia | English | Food-security early-warning source | [RSS](https://fews.net/taxonomy/term/534/feed) |

## Eritrea

| Publisher | Language | Source category | Feed |
|---|---|---|---|
| Shabait — Eritrea Ministry of Information | English | Official Eritrean state media | [RSS](https://shabait.com/feed/) |
| Asmarino Independent Media | English / multilingual | Eritrean diaspora media | [RSS](https://asmarino.com/?format=feed&type=rss) |
| FEWS NET — Horn of Africa | English | Food-security early-warning source | [RSS](https://fews.net/taxonomy/term/616/feed) |

Shabait is an official state publisher and is labelled as such. Asmarino is a diaspora publication; its commentary is not treated as official information. Ethiopia/Eritrea stories are included when they concern those countries or the wider cross-border humanitarian context relevant to Eastern Sudan.

## International humanitarian and health sources

| Publisher | Language | Source category | Feed |
|---|---|---|---|
| WHO Regional Office for Africa — Emergencies | English | Intergovernmental | [RSS](https://www.afro.who.int/rss/emergencies.xml) |
| WHO Regional Office for Africa — Featured News | English | Intergovernmental | [RSS](https://www.afro.who.int/rss/featured-news.xml) |
| UN News — Africa | English | Intergovernmental | [RSS](https://news.un.org/feed/subscribe/en/news/region/africa/feed/rss.xml) |
| FEWS NET — Sudan | English | Food-security early warning | [RSS](https://fews.net/taxonomy/term/538/feed) |
| FEWS NET — Horn of Africa | English | Food-security early warning | [RSS](https://fews.net/taxonomy/term/616/feed) |
| Médecins Sans Frontières — country and topic feeds | English | Humanitarian medical organisation | [MSF RSS directory](https://www.msf.org/rss) |

## How ESHO uses these sources

- The feed collector checks public RSS endpoints and stores article title, publication date, publisher, original URL, a short feed-provided excerpt, language, preliminary geographic tags and humanitarian-topic tags.
- The collector removes duplicate URLs and filters for ESHO's geographic scope: Gedaref, Kassala, Red Sea State, relevant Sudan-wide coverage, Ethiopia and Eritrea.
- South Sudan-only articles are excluded from Sudan matching.
- Official/state media, independent outlets, diaspora publications, humanitarian organisations and food-security monitors are labelled separately. Their claims are not treated as equivalent.
- The public report is automatically generated and explicitly marked **PRELIMINARY — REQUIRES ANALYST REVIEW**. ESHO does not independently verify the claims in each article.
- Publisher-provided RSS excerpts are kept short and attributed. Readers are directed to the original source for full context.
- No login, paywall, rate-limit or robots restriction is bypassed. Feeds that stop responding are shown as unavailable in the source register.

## Sources without a verified RSS endpoint

Official websites such as the Sudan News Agency (SUNA) and the Ethiopian News Agency (ENA) may provide useful official statements and notices. They are not described as automatically collected until a working, publicly accessible feed endpoint is verified and added to the collector.

## Substack distribution

ESHO generates a public RSS feed at [feed.xml](../feed.xml). It can be opened in an RSS reader or used with Substack's post-import feature. This RSS feed is not a live automatic publisher connection to Substack; publication to a Substack newsletter still requires the publication's own import/publishing workflow.
