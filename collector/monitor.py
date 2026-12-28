#!/usr/bin/env python3
"""Fetch public RSS feeds and retain aggregate, non-content monitoring data."""
from __future__ import annotations
import hashlib, html, json, re, sys, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCES,STATUS,SEEN=ROOT/"sources/feeds.json",ROOT/"data/collection-status.json",ROOT/"data/seen-hashes.json"
MAX_BYTES,TIMEOUT=2_000_000,20
USER_AGENT="ESHO-Public-RSS-Monitor/2.0 (+https://github.com/rashaahmed2022/eastern-sudan-humanitarian-observatory)"
GEO={
 "Gedaref":["gedaref","al gedaref","al qadarif","qadarif","القضارف"],
 "Kassala":["kassala","كسلا","new halfa","الحلفا الجديدة"],
 "Red Sea":["red sea state","port sudan","portsudan","البحر الأحمر","بورتسودان"],
 "Ethiopia":["ethiopia","ethiopian","gallabat","al-qallabat","إثيوبيا","اثيوبيا","القلابات"],
 "Eritrea":["eritrea","eritrean","إريتريا","اريتريا"],
 "Sudan — other/unspecified":["sudan","sudanese","السودان"]
}
TOPICS={
 "Displacement and mobility":["displacement","displaced","idp","refugee","returnee","flee","fled","migration","نازح","نزوح","لاجئ","لاجئون","فرار"],
 "Food security and nutrition":["food security","food insecurity","hunger","famine","malnutrition","nutrition","food assistance","market price","prices","الجوع","الغذاء","سوء التغذية","الأمن الغذائي","أسعار"],
 "Health and epidemics":["health","hospital","clinic","cholera","malaria","dengue","outbreak","epidemic","medicine","healthcare","الصحة","مستشفى","كوليرا","ملاريا","وباء"],
 "WASH":["water","sanitation","hygiene","drinking water","safe water","مياه","مياه الشرب","الصرف الصحي","النظافة"],
 "Protection":["protection","gbv","gender-based violence","child protection","exploitation","abuse","safeguarding","الحماية","العنف القائم على النوع","حماية الطفل"],
 "Education":["education","school","learning","التعليم","مدرسة","مدارس"],
 "Shelter and non-food items":["shelter","housing","non-food items","nfi","camp","مأوى","مخيم"],
 "Livelihoods and markets":["livelihood","agriculture","farm","harvest","cash","market","trade","سبل العيش","زراعة","حصاد","سوق"],
 "Humanitarian access and response":["humanitarian access","aid access","humanitarian response","aid delivery","humanitarian assistance","access constraints","مساعدات","وصول إنساني","استجابة إنسانية"]
}
CONTEXT=["sudan","gedaref","qadarif","kassala","red sea state","port sudan","ethiopia","ethiopian","eritrea","eritrean","gallabat","القضارف","كسلا","البحر الأحمر","بورتسودان","السودان","إثيوبيا","إريتريا","القلابات"]

def lname(tag): return tag.rsplit("}",1)[-1].lower()
def clean(value):
 value=re.sub(r"<[^>]+>"," ",value or "")
 return re.sub(r"\s+"," ",html.unescape(value)).strip()
def collect_text(el,names):
 values=[]
 for node in el.iter():
  if lname(node.tag) in names and node.text:
   value=clean(node.text)
   if value: values.append(value)
 return " ".join(values)
def parse_items(xml_bytes):
 root=ET.fromstring(xml_bytes); items=[]
 for node in root.iter():
  if lname(node.tag) not in {"item","entry"}: continue
  title=collect_text(node,{"title"})
  excerpt=collect_text(node,{"description","summary","content","encoded"})
  link=published=""
  for child in node:
   name=lname(child.tag)
   if name=="link":
    candidate=(child.attrib.get("href") or child.text or "").strip()
    if candidate and child.attrib.get("rel","alternate") in {"alternate",""}: link=candidate
   elif name in {"pubdate","published","updated","date"} and child.text: published=clean(child.text)
  if not link:
   for child in node:
    if lname(child.tag) in {"guid","id"} and child.text: link=child.text.strip(); break
  items.append({"title":title,"excerpt":excerpt,"link":link,"published":published})
 return items
def classify(text,mapping):
 normalized=text.casefold()
 return [label for label,terms in mapping.items() if any(term.casefold() in normalized for term in terms)]
def main():
 now=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00","Z")
 sources=json.loads(SOURCES.read_text(encoding="utf-8"))
 try: seen=set(json.loads(SEEN.read_text(encoding="utf-8")))
 except (FileNotFoundError,json.JSONDecodeError,TypeError): seen=set()
 results=[]; geo_total=Counter(); topic_total=Counter()
 total_entries=total_matches=total_new=0
 for source in sources:
  record={"name":source["name"],"publisher":source.get("publisher",""),"feed_url":source["feed_url"],"language":source.get("language","unspecified"),"status":"error","entries_checked":0,"keyword_matches":0,"new_unique_matches":0,"geography_tags":{},"topic_tags":{}}
  try:
   req=urllib.request.Request(source["feed_url"],headers={"User-Agent":USER_AGENT,"Accept":"application/rss+xml, application/atom+xml, application/xml, text/xml"})
   with urllib.request.urlopen(req,timeout=TIMEOUT) as response:
    body=response.read(MAX_BYTES+1)
    if len(body)>MAX_BYTES: raise ValueError("feed response exceeded size limit")
   local_seen=set(); geos=Counter(); topics=Counter()
   for item in parse_items(body):
    record["entries_checked"]+=1
    text=" ".join([item["title"],item["excerpt"]])
    if not any(term.casefold() in text.casefold() for term in CONTEXT): continue
    record["keyword_matches"]+=1
    geos.update(classify(text,GEO)); topics.update(classify(text,TOPICS))
    if item["link"]:
     digest=hashlib.sha256(item["link"].strip().encode("utf-8")).hexdigest()
     if digest not in seen and digest not in local_seen:
      record["new_unique_matches"]+=1; local_seen.add(digest); seen.add(digest)
   record["geography_tags"]=dict(geos); record["topic_tags"]=dict(topics); record["status"]="ok"
  except Exception as exc: record["error_type"]=type(exc).__name__
  total_entries+=record["entries_checked"]; total_matches+=record["keyword_matches"]; total_new+=record["new_unique_matches"]
  geo_total.update(record["geography_tags"]); topic_total.update(record["topic_tags"]); results.append(record)
 hashes=sorted(seen)[-10000:]; success=sum(1 for row in results if row["status"]=="ok")
 STATUS.write_text(json.dumps({
  "last_checked_utc":now,"collector":"public_rss_aggregate_monitor_v2",
  "source_count":len(sources),"successful_sources":success,
  "entries_checked_in_feed_snapshots":total_entries,"keyword_matches_in_feed_snapshots":total_matches,
  "new_unique_matches_since_previous_runs":total_new,"geography_tag_counts":dict(geo_total),
  "humanitarian_topic_tag_counts":dict(topic_total),
  "review_status":"Aggregate screening only. Individual titles, excerpts and URLs are not retained in this public repository. Counts are not verified findings.",
  "sources":results
 },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 SEEN.write_text(json.dumps(hashes,indent=2)+"\n",encoding="utf-8")
 print(f"ESHO RSS monitoring completed: {success}/{len(sources)} feeds successful; {total_entries} entries scanned; {total_matches} Sudan/Eastern Africa-context matches; {total_new} new unique links.")
 return 0 if success else 1
if __name__=="__main__": sys.exit(main())
