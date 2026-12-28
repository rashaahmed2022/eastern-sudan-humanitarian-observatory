# Initial public RSS source register

Feeds were selected because their publishers expose public RSS endpoints. This initial source list is deliberately small and should be expanded after a source-by-source review.

| Publisher | Feed | Scope / caveat |
|---|---|---|
| WHO Regional Office for Africa | https://www.afro.who.int/rss/emergencies.xml | Regional health emergency updates; not specific to Eastern Sudan. |
| WHO Regional Office for Africa | https://www.afro.who.int/rss/featured-news.xml | WHO/AFRO headlines and releases; screen for Sudan and cross-border relevance. |
| UN News | https://news.un.org/feed/subscribe/en/news/region/africa/feed/rss.xml | Africa region feed; screen for Sudan and Eastern Sudan relevance. |

The collector stores no article text, headline, item URL, or personal details. It stores aggregate feed counts and SHA-256 hashes of matching item links solely to avoid counting the same public item repeatedly across scheduled checks.

Before adding a feed, verify that it is a publisher-provided public feed and observe its terms, rate limits and robots/access rules. Do not use restricted social-media scraping.
