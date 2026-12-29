#!/usr/bin/env python3
"""Collect relevant public RSS items and generate a readable ESHO monitoring report."""
from __future__ import annotations
import hashlib, html, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources" / "feeds.json"
STATUS = ROOT / "data" / "collection-status.json"
ARTICLES = ROOT / "data" / "articles.json"
REPORT = ROOT / "data" / "latest-report.json"
REPORT_MD = ROOT / "reports" / "latest.md"
RSS_FEED = ROOT / "feed.xml"
ARCHIVE_DIR = ROOT / "reports" / "archive"
SEEN = ROOT / "data" / "seen-hashes.json"
MAX_BYTES, TIMEOUT = 2_000_000, 8
MAX_ARTICLES, MAX_PER_FEED = 500, 40
USER_AGENT = "ESHO-Public-RSS-Observatory/3.0 (+https://github.com/rashaahmed2022/eastern-sudan-humanitarian-observatory)"

GEO = {
 "Gedaref": ["gedaref", "al gedaref", "al qadarif", "qadarif", "القضارف"],
 "Kassala": ["kassala", "كسلا", "new halfa", "الحلفا الجديدة"],
 "Red Sea": ["red sea state", "port sudan", "portsudan", "البحر الأحمر", "بورتسودان"],
 "Ethiopia": ["ethiopia", "ethiopian", "gallabat", "al-qallabat", "إثيوبيا", "اثيوبيا", "القلابات"],
 "Eritrea": ["eritrea", "eritrean", "إريتريا", "اريتريا"],
 "Sudan — other/unspecified": ["sudan", "sudanese", "السودان"]
}
TOPICS = {
 "Displacement and mobility": ["displacement", "displaced", "idp", "refugee", "returnee", "flee", "fled", "migration", "نازح", "نزوح", "لاجئ", "لاجئون", "فرار"],
 "Food security and nutrition": ["food security", "food insecurity", "hunger", "famine", "malnutrition", "nutrition", "food assistance", "market price", "prices", "الجوع", "الغذاء", "سوء التغذية", "الأمن الغذائي", "أسعار"],
 "Health and epidemics": ["health", "hospital", "clinic", "cholera", "malaria", "dengue", "outbreak", "epidemic", "medicine", "healthcare", "الصحة", "مستشفى", "كوليرا", "ملاريا", "وباء"],
 "WASH": ["water", "sanitation", "hygiene", "drinking water", "safe water", "مياه", "مياه الشرب", "الصرف الصحي", "النظافة"],
 "Protection": ["protection", "gbv", "gender-based violence", "child protection", "exploitation", "abuse", "safeguarding", "الحماية", "العنف القائم على النوع", "حماية الطفل"],
 "Education": ["education", "school", "learning", "التعليم", "مدرسة", "مدارس"],
 "Shelter and non-food items": ["shelter", "housing", "non-food items", "nfi", "camp", "مأوى", "مخيم"],
 "Livelihoods and markets": ["livelihood", "agriculture", "farm", "harvest", "cash", "market", "trade", "سبل العيش", "زراعة", "حصاد", "سوق"],
 "Humanitarian access and response": ["humanitarian access", "aid access", "humanitarian response", "aid delivery", "humanitarian assistance", "access constraints", "مساعدات", "وصول إنساني", "استجابة إنسانية"]
}
CONTEXT = ["sudan", "gedaref", "qadarif", "kassala", "red sea state", "port sudan", "ethiopia", "ethiopian", "eritrea", "eritrean", "gallabat", "القضارف", "كسلا", "البحر الأحمر", "بورتسودان", "السودان", "إثيوبيا", "إريتريا", "القلابات"]
SENSITIVE = ["troop movement", "troop deployment", "military convoy route", "weapon position", "military position", "coordinates of forces", "frontline coordinates", "unit positions", "deployment locations", "checkpoint coordinates", "route coordinates", "planned attack", "attack plan"]
EASTERN_CONFLICT_LOCATIONS = [
    "eastern sudan", "east sudan", "gedaref", "al gedaref", "al qadarif", "qadarif", "gadarif",
    "kassala", "port sudan", "portsudan", "red sea state", "gallabat", "al-qallabat", "qallabat", "metema",
    "sudan-ethiopia border", "ethiopia-sudan border", "sudan ethiopia border", "ethiopia sudan border",
    "sudan-eritrea border", "eritrea-sudan border", "eastern border of sudan",
    "شرق السودان", "شرقي السودان", "القضارف", "كسلا", "بورتسودان", "البحر الأحمر", "القلابات",
    "الحدود السودانية الإثيوبية", "الحدود الإثيوبية السودانية", "الحدود بين السودان وإثيوبيا", "الحدود الشرقية للسودان"
]
CONFLICT_SIGNALS = [
    "war", "conflict", "armed conflict", "attack", "attacks", "clash", "clashes", "fighting", "fighters",
    "paramilitary", "militia", "rsf", "saf", "sudanese armed forces", "sudanese army", "border incursion",
    "cross-border attack", "military operation", "military", "shelling", "airstrike", "air strike", "drone strike",
    "bombardment", "offensive", "security tensions", "escalation",
    "حرب", "الحرب", "نزاع", "النزاع", "اشتباك", "اشتباكات", "قتال", "هجوم", "هجمات", "قصف", "غارة", "غارات",
    "قوات الدعم السريع", "الدعم السريع", "القوات المسلحة السودانية", "الجيش السوداني", "ميليشيا", "مليشيا",
    "توتر أمني", "تصعيد", "تسلل مسلح", "هجوم مسلح", "الحدود"
]

def is_eastern_conflict_item(title: str, excerpt: str) -> bool:
    text = in_scope_text((title or "") + " " + (excerpt or ""))
    has_eastern_reference = any(term.casefold() in text for term in EASTERN_CONFLICT_LOCATIONS)
    # International headlines sometimes say "cross-border attack from Ethiopia"
    # without naming a town. The named neighbour plus an explicit border term
    # is accepted because this directly refers to Sudan's eastern/north-eastern frontier.
    names_eastern_neighbour = any(term in text for term in ("ethiopia", "ethiopian", "eritrea", "eritrean", "إثيوبيا", "اثيوبيا", "إريتريا", "اريتريا"))
    names_border_context = any(term in text for term in ("border", "cross-border", "frontier", "borderlands", "الحدود", "الحدودي"))
    names_sudan = any(term in text for term in ("sudan", "sudanese", "السودان"))
    has_eastern_reference = has_eastern_reference or (names_eastern_neighbour and names_border_context and names_sudan)
    # Short English tokens such as "war", "RSF" and "SAF" must match whole
    # words so that unrelated words (e.g. "towards") do not trigger the filter.
    def signal_present(term: str) -> bool:
        if term.casefold() in {"war", "rsf", "saf"}:
            return bool(re.search(r"\\b" + re.escape(term) + r"\\b", text, re.I))
        return term.casefold() in text
    has_conflict_signal = any(signal_present(term) for term in CONFLICT_SIGNALS)
    return has_eastern_reference and has_conflict_signal

def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()

def clean_text(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(value)).strip()

def child_text(element: ET.Element, names: set[str]) -> str:
    parts = []
    for node in element.iter():
        if local_name(node.tag) in names and node.text:
            value = clean_text(node.text)
            if value:
                parts.append(value)
    return " ".join(parts)

def parse_date(raw: str) -> str:
    if not raw:
        return ""
    try:
        dt = parsedate_to_datetime(raw)
    except Exception:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def parse_items(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter():
        if local_name(node.tag) not in {"item", "entry"}:
            continue
        title = child_text(node, {"title"})
        excerpt = child_text(node, {"description", "summary", "content", "encoded"})
        link, published = "", ""
        for child in node:
            name = local_name(child.tag)
            if name == "link":
                candidate = (child.attrib.get("href") or child.text or "").strip()
                if candidate and child.attrib.get("rel", "alternate") in {"alternate", ""}:
                    link = candidate
            elif name in {"pubdate", "published", "updated", "date", "issued"} and child.text:
                published = clean_text(child.text)
        if not link:
            for child in node:
                if local_name(child.tag) in {"guid", "id"} and child.text:
                    link = child.text.strip()
                    break
        items.append({"title": title, "excerpt": excerpt, "link": link, "published_raw": published})
    return items

def in_scope_text(text: str) -> str:
    # South Sudan is outside ESHO's agreed geographic scope.
    return re.sub(r"\bsouth\s+sudan(?:ese)?\b", " ", text.casefold())

def classify(text: str, mapping: dict) -> list[str]:
    normalized = in_scope_text(text)
    return [label for label, terms in mapping.items() if any(term.casefold() in normalized for term in terms)]

def safe_item(item: dict) -> bool:
    text = (item.get("title", "") + " " + item.get("excerpt", "")).casefold()
    excerpt = item.get("excerpt", "")
    if any(term in text for term in SENSITIVE):
        return False
    if re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", excerpt, re.I):
        return False
    # Exclude explicitly labelled personal contact numbers, not ordinary
    # humanitarian statistics such as displacement, caseload or funding totals.
    if re.search(r"\b(tel|telephone|phone|mobile|whatsapp|contact)\b.{0,24}(?:\+?\d[\d .()\-]{7,}\d)", excerpt, re.I):
        return False
    # Screen coordinate-like strings from public excerpts.
    if re.search(r"\b\d{1,2}\.\d{3,}\s*[,/]\s*\d{1,3}\.\d{3,}\b", excerpt):
        return False
    return True

def source_type(publisher: str) -> str:
    p = publisher.casefold()
    if "united nations" in p or "who" in p:
        return "UN / intergovernmental source"
    if "fews" in p:
        return "Food security monitoring source"
    if "médecins" in p or "medecins" in p or "msf" in p:
        return "Humanitarian medical organisation"
    return "Public information source"

def article_note(geo: list[str], topics: list[str]) -> str:
    where = ", ".join(geo) if geo else "Sudan / Eastern Africa context"
    what = ", ".join(topics) if topics else "humanitarian context (topic not classified)"
    return f"Automated screening identified possible relevance to {where}, with topic signals for {what}. This is a discovery label, not independent verification."

def build_markdown(report: dict) -> str:
    lines = [
        f"# {report['title']}",
        "",
        f"**Generated:** {report['generated_at_utc']}  ",
        f"**Sources:** {report['successful_sources']} of {report['source_count']} feeds reachable  ",
        f"**Screened items:** {report['unique_article_count']} distinct feed items",
        "",
        "> **PRELIMINARY — REQUIRES ANALYST REVIEW.** This report is automatically generated from public RSS feeds. Headlines, geography and topic labels are discovery aids, not verified findings. Read the original source and check its date and context before relying on a claim.",
        "",
        "## Overview",
        "",
        report["overview"],
        "",
        "## What the monitored feeds are covering",
        "",
        "### Geographic references",
        ""
    ]
    if report["geography"]:
        lines += [f"- **{x['name']}:** {x['count']} item tags" for x in report["geography"]]
    else:
        lines.append("No geographic tags were generated in this snapshot.")
    lines += ["", "### Humanitarian topics", ""]
    if report["topics"]:
        lines += [f"- **{x['name']}:** {x['count']} item tags" for x in report["topics"]]
    else:
        lines.append("No humanitarian topic tags were generated in this snapshot.")
    lines += ["", "## Recent source items", ""]
    if report["items"]:
        for item in report["items"]:
            date = item.get("published_date") or "Date not provided by feed"
            geo = ", ".join(item["geography"]) if item["geography"] else "Not specifically identified"
            topics = ", ".join(item["topics"]) if item["topics"] else "Not classified"
            lines += [
                f"### {item['title']}",
                "",
                f"**Editorial status:** Requires analyst review  ",
                f"**Publisher:** {item['publisher']}  ",
                f"**Published:** {date}  ",
                f"**Geographic tags:** {geo}  ",
                f"**Topic tags:** {topics}  ",
                f"**Source:** {item['url']}",
                "",
                ("> " + item["excerpt"]) if item.get("excerpt") else "",
                item["automated_note"],
                ""
            ]
    else:
        lines += ["No Sudan / Eastern Africa-related items were found in the current feed snapshot.", ""]
    lines += ["", "## Eastern Sudan current-conflict updates", ""]
    lines.append("This is a separate, narrow watchlist: an item must mention an Eastern Sudan location or the Sudan–Ethiopia/Eritrea border context and contain a conflict-related signal. Publisher origin is shown for international coverage; country of publication is shown for regional coverage. This filter is automated and may miss relevant reports or include false positives.")
    lines.append("")
    if report.get("conflict_updates"):
        for item in report["conflict_updates"]:
            origin = item.get("publisher_region") or item.get("source_country") or "Regional / international"
            lines.append("- **[" + item["title"] + "](" + item["url"] + ")** — " + item.get("publisher", "Publisher not supplied") + " (" + origin + "); " + (item.get("published_date") or "date not supplied") + ". PRELIMINARY — REQUIRES ANALYST REVIEW.")
    else:
        lines.append("No items met the strict Eastern Sudan conflict filter in this collection snapshot.")
    lines += ["", "## Sources monitored", ""]
    for source in report["sources"]:
        state = "reachable" if source["status"] == "ok" else "unavailable at this check"
        lines.append(
            f"- **{source['publisher']}** ({source['language']}; {source['source_type']}): "
            f"{state}; {source['matches']} matching feed entries. "
            f"[Publisher website]({source['website_url']}) · [RSS feed]({source['feed_url']})."
        )
        if source.get("source_note"):
            lines.append(f"  - Coverage note: {source['source_note']}")
    lines += [
        "## Interpretation and limitations",
        "",
        "This report summarises what selected publishers included in their RSS feeds at the time of collection. It does not measure the full humanitarian situation, population needs, incident prevalence or response coverage. Feed selection is incomplete and English-language feeds are currently over-represented. Multiple tags can apply to one item, and keyword classification can produce false positives or miss relevant reporting.",
        "",
        "ESHO does not automatically verify the claims in source items. The report preserves publisher attribution and links to the original material. It excludes items whose feed text matched a small set of sensitive operational-information patterns, but automated screening cannot guarantee that every item is safe or accurate.",
        "",
        "## Method",
        "",
        f"This snapshot screened {report['entries_scanned']} entries across {report['source_count']} configured public RSS feeds. {report['successful_sources']} feeds were reachable. Matching items were deduplicated by source URL. The report is refreshed by the ESHO scheduled workflow.",
        ""
    ]
    return "\n".join(lines)

def markdown_to_html(markdown_text: str) -> str:
    def inline(text: str) -> str:
        value = html.escape(text)
        value = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
                       r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', value)
        value = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", value)
        return value

    output = []
    in_list = False
    for raw in markdown_text.splitlines():
        line = raw.strip()
        if line.startswith("- "):
            if not in_list:
                output.append("<ul>")
                in_list = True
            output.append("<li>" + inline(line[2:]) + "</li>")
            continue
        if in_list:
            output.append("</ul>")
            in_list = False
        if not line:
            continue
        if line.startswith("### "):
            output.append("<h3>" + inline(line[4:]) + "</h3>")
        elif line.startswith("## "):
            output.append("<h2>" + inline(line[3:]) + "</h2>")
        elif line.startswith("# "):
            output.append("<h1>" + inline(line[2:]) + "</h1>")
        elif line.startswith("> "):
            output.append("<blockquote><p>" + inline(line[2:]) + "</p></blockquote>")
        else:
            output.append("<p>" + inline(line) + "</p>")
    if in_list:
        output.append("</ul>")
    return "\n".join(output)

def build_archive_html(report_markdown: str, report_day: str) -> str:
    body = markdown_to_html(report_markdown)
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>ESHO Humanitarian Monitoring Report — " + html.escape(report_day) + "</title>"
        "<style>body{font:16px/1.75 system-ui,sans-serif;max-width:900px;margin:40px auto;padding:0 20px;color:#20343a}"
        "h1,h2,h3{line-height:1.25}a{color:#176b67}blockquote{border-left:3px solid #d4a85d;padding-left:16px;color:#596b70}"
        "li{margin:5px 0}.status{background:#fff3dc;padding:12px 16px;font-weight:700;color:#795323}</style>"
        "</head><body><p class='status'>PRELIMINARY — REQUIRES ANALYST REVIEW</p>"
        + body +
        "<hr><p>Eastern Sudan Humanitarian Observatory · <a href='https://rashaahmed2022.github.io/eastern-sudan-humanitarian-observatory/'>ESHO homepage</a></p>"
        "</body></html>"
    )

def main() -> int:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    now_iso = now.isoformat().replace("+00:00", "Z")
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    try:
        prior_articles = json.loads(ARTICLES.read_text(encoding="utf-8"))
        if not isinstance(prior_articles, list):
            prior_articles = []
    except (FileNotFoundError, json.JSONDecodeError):
        prior_articles = []
    article_map = {a.get("url"): a for a in prior_articles if a.get("url")}
    try:
        prior_hashes = set(json.loads(SEEN.read_text(encoding="utf-8")))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        prior_hashes = set()

    results = []
    seen_this_run = set()
    geo_counts, topic_counts = Counter(), Counter()
    current_articles = []
    conflict_articles = []
    total_entries = total_matches = total_new = 0

    for source in sources:
        record = {
            "name": source["name"], "publisher": source.get("publisher", source["name"]),
            "feed_url": source["feed_url"],
            "website_url": source.get("website_url", source["feed_url"]),
            "language": source.get("language", "unspecified"),
            "source_type": source.get("source_type") or source_type(source.get("publisher", source["name"])),
            "source_note": source.get("source_note", ""),
            "source_country": source.get("source_country", ""),
            "publisher_region": source.get("publisher_region", ""),
            "international_monitoring": bool(source.get("international_monitoring", False)),
            "conflict_monitoring": bool(source.get("conflict_monitoring", False)),
            "status": "error", "entries_checked": 0, "keyword_matches": 0,
            "unsafe_items_skipped": 0
        }
        try:
            request = urllib.request.Request(source["feed_url"], headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"
            })
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("feed response exceeded size limit")
            items = parse_items(body)[:MAX_PER_FEED]
            for item in items:
                record["entries_checked"] += 1
                title = clean_text(item.get("title", ""))[:300]
                excerpt = clean_text(item.get("excerpt", ""))[:3000]
                searchable = " ".join((title, excerpt))
                if not title or not any(term.casefold() in in_scope_text(searchable) for term in CONTEXT):
                    continue
                record["keyword_matches"] += 1
                item_for_safety = {"title": title, "excerpt": excerpt}
                if not safe_item(item_for_safety):
                    record["unsafe_items_skipped"] += 1
                    continue
                url = item.get("link", "").strip()
                if not url.startswith(("https://", "http://")):
                    continue
                digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
                if digest not in prior_hashes and digest not in seen_this_run:
                    total_new += 1
                seen_this_run.add(digest)
                geography = classify(searchable, GEO)
                if "Sudan — other/unspecified" in geography and any(g in geography for g in ("Gedaref", "Kassala", "Red Sea")):
                    geography.remove("Sudan — other/unspecified")
                topics = classify(searchable, TOPICS)
                date_iso = parse_date(item.get("published_raw", ""))
                published_date = date_iso[:10] if date_iso else ""
                article = {
                    "id": digest[:16],
                    "title": title,
                    "excerpt": excerpt[:420],
                    "published_raw": item.get("published_raw", ""),
                    "published_utc": date_iso,
                    "published_date": published_date,
                    "publisher": record["publisher"],
                    "source_feed": record["name"],
                    "source_type": record["source_type"],
                    "source_note": record["source_note"],
                    "source_country": record["source_country"],
                    "publisher_region": record["publisher_region"],
                    "international_monitoring": record["international_monitoring"],
                    "conflict_monitoring": record["conflict_monitoring"],
                    "source_website": record["website_url"],
                    "language": record["language"],
                    "url": url,
                    "geography": geography,
                    "topics": topics,
                    "automated_note": article_note(geography, topics),
                    "editorial_status": "PRELIMINARY — REQUIRES ANALYST REVIEW",
                    "collected_at_utc": now_iso
                }
                article_map[url] = article
                current_articles.append(article)
                if record["conflict_monitoring"] and is_eastern_conflict_item(title, excerpt):
                    article["update_stream"] = "international" if record["international_monitoring"] else "regional"
                    conflict_articles.append(article)
                geo_counts.update(geography)
                topic_counts.update(topics)
            record["status"] = "ok"
        except Exception as exc:
            record["error_type"] = type(exc).__name__
        total_entries += record["entries_checked"]
        total_matches += record["keyword_matches"]
        results.append(record)

    all_articles = list(article_map.values())
    def sort_key(article):
        return article.get("published_utc") or article.get("collected_at_utc") or ""
    all_articles.sort(key=sort_key, reverse=True)
    all_articles = all_articles[:MAX_ARTICLES]
    current_articles_by_url = {a["url"]: a for a in current_articles}
    snapshot_articles = list(current_articles_by_url.values())
    snapshot_articles.sort(key=sort_key, reverse=True)
    cutoff = now - timedelta(days=90)
    report_articles = [
        article for article in snapshot_articles
        if not article.get("published_utc")
        or datetime.fromisoformat(article["published_utc"].replace("Z", "+00:00")) >= cutoff
    ]
    geography_counts, topic_counts_snapshot = Counter(), Counter()
    for article in report_articles:
        geography_counts.update(article["geography"])
        topic_counts_snapshot.update(article["topics"])
    successful = sum(1 for row in results if row["status"] == "ok")
    conflict_by_url = {a["url"]: a for a in conflict_articles}
    conflict_updates = list(conflict_by_url.values())
    conflict_updates.sort(key=sort_key, reverse=True)
    report = {
        "title": "Eastern Sudan Humanitarian Monitor",
        "editorial_status": "PRELIMINARY — REQUIRES ANALYST REVIEW",
        "generated_at_utc": now_iso,
        "reporting_window": "Items published in the last 90 days, plus entries without a publication date",
        "source_count": len(sources),
        "successful_sources": successful,
        "entries_scanned": total_entries,
        "keyword_matches": total_matches,
        "unique_article_count": len(report_articles),
        "conflict_update_count": len(conflict_updates),
        "conflict_updates": conflict_updates[:60],
        "geography": [{"name": k, "count": v} for k, v in geography_counts.most_common()],
        "topics": [{"name": k, "count": v} for k, v in topic_counts_snapshot.most_common()],
        "sources": [{
            "name": r["name"], "publisher": r["publisher"], "website_url": r["website_url"],
            "feed_url": r["feed_url"], "language": r["language"], "source_type": r["source_type"],
            "source_note": r["source_note"], "source_country": r["source_country"],
            "publisher_region": r["publisher_region"], "international_monitoring": r["international_monitoring"],
            "conflict_monitoring": r["conflict_monitoring"], "status": r["status"],
            "entries_checked": r["entries_checked"], "matches": r["keyword_matches"],
            "unsafe_items_skipped": r["unsafe_items_skipped"]
        } for r in results],
        "overview": (
            f"The {successful} reachable feeds returned {total_entries} entries in this snapshot. "
            f"{len(report_articles)} distinct recent items matched ESHO's Sudan and Eastern Africa relevance screen. "
            "These items point to subjects and places covered by the monitored publishers; they are not a count of humanitarian incidents or affected people."
        ),
        "items": report_articles[:60]
    }
    STATUS.write_text(json.dumps({
        "last_checked_utc": now_iso,
        "collector": "public_rss_article_monitor_v3",
        "source_count": len(sources),
        "successful_sources": successful,
        "entries_checked_in_feed_snapshots": total_entries,
        "keyword_matches_in_feed_snapshots": total_matches,
        "unique_relevant_items_in_snapshot": len(report_articles),
        "eastern_sudan_conflict_updates_in_snapshot": len(conflict_updates),
        "new_unique_matches_since_previous_runs": total_new,
        "geography_tag_counts": dict(geography_counts),
        "humanitarian_topic_tag_counts": dict(topic_counts_snapshot),
        "review_status": "Automatically generated public-source monitoring report. Article links and headlines are published with preliminary keyword tags; no claims are independently verified.",
        "sources": results
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ARTICLES.write_text(json.dumps(all_articles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_MD.parent.mkdir(parents=True, exist_ok=True)
    REPORT_MD.write_text(build_markdown(report), encoding="utf-8")
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    (ARCHIVE_DIR / f"{now.date().isoformat()}.md").write_text(build_markdown(report), encoding="utf-8")

    # Create a reader-friendly daily HTML page and a full-content RSS feed for Substack import.
    report_html_path = ARCHIVE_DIR / f"{now.date().isoformat()}.html"
    report_html_path.write_text(build_archive_html(build_markdown(report), now.date().isoformat()), encoding="utf-8")
    rss_items = []
    for path in sorted(ARCHIVE_DIR.glob("*.md"), reverse=True)[:30]:
        day = path.stem
        report_markdown = path.read_text(encoding="utf-8")
        archive_html = ARCHIVE_DIR / f"{day}.html"
        if not archive_html.exists():
            archive_html.write_text(build_archive_html(report_markdown, day), encoding="utf-8")
        pub_date = datetime.fromisoformat(day).replace(tzinfo=timezone.utc).strftime("%a, %d %b %Y 00:00:00 GMT")
        title = f"ESHO Humanitarian Monitoring Report — {day}"
        link = f"https://rashaahmed2022.github.io/eastern-sudan-humanitarian-observatory/reports/archive/{day}.html"
        summary = "Automatically generated public-source report. PRELIMINARY — REQUIRES ANALYST REVIEW."
        html_content = build_archive_html(report_markdown, day).replace("]]>", "]]]]><![CDATA[>")
        rss_items.append(
            "<item><title>" + html.escape(title) + "</title>"
            "<link>" + html.escape(link) + "</link>"
            "<guid isPermaLink='false'>esho-report-" + day + "</guid>"
            "<pubDate>" + pub_date + "</pubDate>"
            "<description>" + html.escape(summary) + "</description>"
            "<content:encoded><![CDATA[" + html_content + "]]></content:encoded></item>"
        )
    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
        '<title>Eastern Sudan Humanitarian Observatory — Reports</title>'
        '<link>https://rashaahmed2022.github.io/eastern-sudan-humanitarian-observatory/</link>'
        '<description>Daily full-content humanitarian monitoring reports. Preliminary; requires analyst review.</description>'
        '<language>en</language>' + "".join(rss_items) + '</channel></rss>'
    )
    RSS_FEED.write_text(feed + "\n", encoding="utf-8")
    SEEN.write_text(json.dumps(sorted(set(prior_hashes) | seen_this_run)[-10000:], indent=2) + "\n", encoding="utf-8")

    print(f"ESHO report generated at {now_iso}")
    print(f"Feeds successful: {successful}/{len(sources)}")
    print(f"Entries scanned: {total_entries}; matching items: {len(snapshot_articles)}; new item links: {total_new}")
    print(f"Report items published to data/latest-report.json: {len(report['items'])}")
    return 0 if successful else 1

if __name__ == "__main__":
    sys.exit(main())
