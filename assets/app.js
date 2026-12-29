// ESHO public reader interface. All source content is inserted as text, not trusted HTML.
(function () {
  const byId = id => document.getElementById(id);
  const node = (tag, cls, text) => {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text !== undefined && text !== null) item.textContent = String(text);
    return item;
  };
  const clear = el => { while (el && el.firstChild) el.removeChild(el.firstChild); };
  const safeLink = (label, href, cls) => {
    const link = node("a", cls || "", label);
    link.href = href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  };
  const showError = (target, message) => {
    if (!target) return;
    clear(target);
    target.append(node("p", "load-error", message));
  };
  function renderBreakdown(target, rows) {
    if (!target) return;
    clear(target);
    if (!rows || !rows.length) {
      target.append(node("p", "no-data", "No relevant tags were generated in this report."));
      return;
    }
    const max = Math.max(1, ...rows.map(row => Number(row.count) || 0));
    rows.forEach(row => {
      const line = node("div", "breakdown-row");
      line.append(node("span", "breakdown-label", row.name));
      line.append(node("strong", "breakdown-value", row.count));
      const bar = node("div", "breakdown-track");
      const fill = node("div", "breakdown-fill");
      fill.style.width = (100 * (Number(row.count) || 0) / max) + "%";
      bar.append(fill);
      target.append(line, bar);
    });
  }
  function renderArticle(item, container) {
    const card = node("article", "article-card");
    const metaParts = [
      item.published_date || "Date not supplied by publisher",
      item.publisher || item.source_feed || "Public source",
      item.language || ""
    ].filter(Boolean);
    card.append(node("p", "article-meta", metaParts.join(" · ")));
    const heading = node("h3", "article-title");
    heading.append(safeLink(item.title || "Untitled source item", item.url));
    card.append(heading);
    card.append(node("span", "review-label", item.editorial_status || "PRELIMINARY — REQUIRES ANALYST REVIEW"));
    if (item.excerpt) card.append(node("p", "article-excerpt", item.excerpt));
    const tags = node("div", "tag-list");
    (item.geography || []).forEach(tag => tags.append(node("span", "tag geo-tag", tag)));
    (item.topics || []).forEach(tag => tags.append(node("span", "tag", tag)));
    if (tags.childNodes.length) card.append(tags);
    if (item.source_type) card.append(node("p", "source-class", item.source_type));
    if (item.source_note) card.append(node("p", "article-note", item.source_note));
    card.append(node("p", "article-note", item.automated_note || "Automated screening match. Please read the original source."));
    card.append(safeLink("Read original source ↗", item.url, "source-link"));
    container.append(card);
  }
  function renderSources(target, sources) {
    if (!target) return;
    clear(target);
    if (!Array.isArray(sources) || !sources.length) {
      target.append(node("p", "no-data", "No source register is available in this report."));
      return;
    }
    sources.forEach(source => {
      const card = node("article", "source-card");
      const header = node("div", "source-card-head");
      header.append(node("h3", "", source.publisher || source.name));
      header.append(node("span", source.status === "ok" ? "source-state online" : "source-state offline",
        source.status === "ok" ? "Feed reached" : "Feed unavailable"));
      card.append(header);
      card.append(node("p", "source-kind", [source.language, source.publisher_region || source.source_country, source.source_type].filter(Boolean).join(" · ")));
      if (source.source_note) card.append(node("p", "source-description", source.source_note));
      const stats = node("p", "source-stats",
        Number(source.entries_checked || 0).toLocaleString() + " entries scanned · " +
        Number(source.matches || 0).toLocaleString() + " keyword matches");
      card.append(stats);
      const links = node("div", "source-links");
      if (source.website_url) links.append(safeLink("Publisher website ↗", source.website_url));
      if (source.feed_url) links.append(safeLink("RSS feed ↗", source.feed_url));
      card.append(links);
      target.append(card);
    });
  }
  function renderConflictUpdates(target, items, stream) {
    if (!target) return;
    clear(target);
    const selected = (Array.isArray(items) ? items : [])
      .filter(item => item.update_stream === stream);
    if (!selected.length) {
      target.append(node("p", "no-data", stream === "international"
        ? "No qualifying international reports were found in the latest collection."
        : "No qualifying reports from Sudan, Ethiopia, Eritrea or Egypt were found in the latest collection."));
      return;
    }
    const order = stream === "international"
      ? ["Europe", "Americas", "Asia"]
      : ["Sudan", "Ethiopia", "Eritrea", "Egypt"];
    const groups = new Map();
    selected.forEach(item => {
      const key = stream === "international"
        ? (item.publisher_region || "Other")
        : (item.source_country || "Other");
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(item);
    });
    const keys = [...order.filter(key => groups.has(key)), ...[...groups.keys()].filter(key => !order.includes(key)).sort()];
    keys.forEach(key => {
      const section = node("section", "conflict-group");
      const heading = node("div", "conflict-group-heading");
      heading.append(node("h4", "", key));
      heading.append(node("span", "conflict-count", groups.get(key).length + " item(s)"));
      section.append(heading);
      groups.get(key).slice(0, 20).forEach(item => {
        const card = node("article", "conflict-card");
        const origin = stream === "international" ? (item.publisher_region || "International") : (item.source_country || "Regional");
        const meta = [item.published_date || "Date not supplied", item.publisher || "Publisher not supplied", origin].filter(Boolean);
        card.append(node("p", "article-meta", meta.join(" · ")));
        const h = node("h5", "conflict-title");
        h.append(safeLink(item.title || "Untitled source item", item.url));
        card.append(h);
        card.append(node("span", "review-label", "PRELIMINARY — REQUIRES ANALYST REVIEW"));
        if (item.excerpt) card.append(node("p", "article-excerpt", item.excerpt));
        card.append(safeLink("Read original source ↗", item.url, "source-link"));
        section.append(card);
      });
      target.append(section);
    });
  }

  async function load() {
    try {
      const [reportResponse, statusResponse] = await Promise.all([
        fetch("./data/latest-report.json?v=" + Date.now(), { cache: "no-store" }),
        fetch("./data/collection-status.json?v=" + Date.now(), { cache: "no-store" })
      ]);
      if (!reportResponse.ok) throw new Error("The latest report is not available yet.");
      const report = await reportResponse.json();
      const status = statusResponse.ok ? await statusResponse.json() : {};
      if (report.editorial_status) {
        const banner = byId("report-status");
        if (banner && banner.firstChild) banner.firstChild.textContent = report.editorial_status;
      }
      const generated = report.generated_at_utc
        ? new Date(report.generated_at_utc).toLocaleString("en-GB", { timeZone: "UTC", dateStyle: "medium", timeStyle: "short" }) + " UTC"
        : "Time not available";
      if (byId("report-date")) byId("report-date").textContent =
        "Generated " + generated + " · Reporting window: " + (report.reporting_window || "latest available feed items");
      if (byId("report-title")) byId("report-title").textContent = report.title || "Eastern Sudan Humanitarian Monitor";
      if (byId("metric-feeds")) byId("metric-feeds").textContent =
        (report.successful_sources ?? status.successful_sources ?? "—") + " / " +
        (report.source_count ?? status.source_count ?? "—");
      if (byId("metric-scanned")) byId("metric-scanned").textContent = Number(report.entries_scanned || 0).toLocaleString();
      if (byId("metric-items")) byId("metric-items").textContent = Number(report.unique_article_count || 0).toLocaleString();
      const overview = byId("report-overview");
      if (overview) {
        clear(overview);
        overview.append(node("h3", "", "Executive overview"));
        overview.append(node("p", "", report.overview || "No overview is available for this collection run."));
        overview.append(node("p", "report-caveat",
          "These are source items selected by an automated screen. They are not verified incidents, population counts or a measurement of need."));
      }
      renderBreakdown(byId("geo-breakdown"), report.geography || []);
      renderBreakdown(byId("topic-breakdown"), report.topics || []);
      const articles = byId("articles-list");
      if (articles) {
        clear(articles);
        const items = Array.isArray(report.items) ? report.items : [];
        if (!items.length) articles.append(node("p", "no-data", "No recent items matched the current geographic screen."));
        else items.forEach(item => renderArticle(item, articles));
      }
      renderSources(byId("sources-list"), report.sources || []);
      const conflictUpdates = Array.isArray(report.conflict_updates) ? report.conflict_updates : [];
      renderConflictUpdates(byId("international-conflict-updates"), conflictUpdates, "international");
      renderConflictUpdates(byId("regional-conflict-updates"), conflictUpdates, "regional");
      if (byId("monitor-message")) byId("monitor-message").textContent =
        (status.successful_sources || report.successful_sources || 0) + " of " +
        (status.source_count || report.source_count || 0) +
        " public feeds were reachable in the latest completed run.";
    } catch (error) {
      showError(byId("report-overview"), "The latest report could not be loaded. Please check again after the next scheduled collection.");
      showError(byId("articles-list"), "Source items are temporarily unavailable.");
      showError(byId("sources-list"), "The publisher register is temporarily unavailable.");
      showError(byId("international-conflict-updates"), "International conflict updates are temporarily unavailable.");
      showError(byId("regional-conflict-updates"), "Regional conflict updates are temporarily unavailable.");
    }
  }
  load();
})();