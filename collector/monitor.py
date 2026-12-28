#!/usr/bin/env python3
"""Fetch approved public RSS feeds and save only aggregate, non-content monitoring data."""
from __future__ import annotations
import hashlib
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources" / "feeds.json"
STATUS = ROOT / "data" / "collection-status.json"
SEEN = ROOT / "data" / "seen-hashes.json"
MAX_BYTES = 2_000_000
TIMEOUT = 20
USER_AGENT = "ESHO-Public-RSS-Monitor/1.0 (+https://github.com/rashaahmed2022/eastern-sudan-humanitarian-observatory)"

KEYWORDS = [
    "sudan", "eastern sudan", "east sudan", "gedaref", "al gedaref", "al qadarif",
    "qadarif", "kassala", "red sea state", "port sudan", "halayeb", "halfa",
    "eritrea", "eritrean refugees", "ethiopia", "ethiopian refugees",
    "السودان", "شرق السودان", "القضارف", "كسلا", "البحر الأحمر", "بورتسودان",
    "إريتريا", "اريتريا", "إثيوبيا", "اثيوبيا", "لاجئون", "نازحون"
]

def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()

def child_text(element: ET.Element, names: set[str]) -> str:
    parts = []
    for node in element.iter():
        if local_name(node.tag) in names and node.text:
            parts.append(node.text.strip())
    return " ".join(parts)

def parse_items(xml_bytes: bytes):
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter():
        if local_name(node.tag) in {"item", "entry"}:
            text = child_text(node, {"title", "description", "summary", "content", "encoded", "category"})
            link = ""
            for child in node:
                if local_name(child.tag) == "link":
                    link = (child.attrib.get("href") or child.text or "").strip()
                    if link:
                        break
            if not link:
                for child in node:
                    if local_name(child.tag) in {"guid", "id"} and child.text:
                        link = child.text.strip()
                        break
            items.append((text, link))
    return items

def main() -> int:
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    try:
        prior_hashes = set(json.loads(SEEN.read_text(encoding="utf-8")))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        prior_hashes = set()

    next_hashes = set(prior_hashes)
    results = []
    total_entries = 0
    total_matches = 0
    total_new_matches = 0
    for source in sources:
        record = {
            "name": source["name"],
            "feed_url": source["feed_url"],
            "status": "error",
            "entries_checked": 0,
            "keyword_matches": 0,
            "new_unique_matches": 0
        }
        try:
            request = urllib.request.Request(source["feed_url"], headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"})
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError("feed response exceeded size limit")
            items = parse_items(body)
            local_seen = set()
            for text, link in items:
                record["entries_checked"] += 1
                normalized = text.casefold()
                if any(keyword.casefold() in normalized for keyword in KEYWORDS):
                    record["keyword_matches"] += 1
                    if link:
                        digest = hashlib.sha256(link.strip().encode("utf-8")).hexdigest()
                        if digest not in next_hashes and digest not in local_seen:
                            record["new_unique_matches"] += 1
                            local_seen.add(digest)
                            next_hashes.add(digest)
            record["status"] = "ok"
        except Exception as exc:
            # Keep diagnostics generic; never echo feed content into workflow logs.
            record["error_type"] = type(exc).__name__
        total_entries += record["entries_checked"]
        total_matches += record["keyword_matches"]
        total_new_matches += record["new_unique_matches"]
        results.append(record)

    # Retain only irreversible hashes; no feed content, titles or item URLs are stored.
    hash_list = sorted(next_hashes)
    if len(hash_list) > 5000:
        hash_list = hash_list[-5000:]
    STATUS.write_text(json.dumps({
        "last_checked_utc": now,
        "collector": "public_rss_aggregate_monitor_v1",
        "source_count": len(sources),
        "successful_sources": sum(1 for r in results if r["status"] == "ok"),
        "entries_checked_in_feed_snapshots": total_entries,
        "keyword_matches_in_feed_snapshots": total_matches,
        "new_unique_matches_since_previous_runs": total_new_matches,
        "review_status": "No candidate records are retained; human review of source material is required before adding any item to approved.json.",
        "sources": results
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    SEEN.write_text(json.dumps(hash_list, indent=2) + "\n", encoding="utf-8")

    print("ESHO feed monitor completed.")
    print(f"Feeds checked: {len(sources)}; successful: {sum(1 for r in results if r['status'] == 'ok')}")
    print(f"Entries checked: {total_entries}; keyword matches: {total_matches}; new unique matches: {total_new_matches}")
    if all(r["status"] != "ok" for r in results):
        print("No source feed was reachable.")
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
