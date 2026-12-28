// ESHO reader-facing report renderer. Text is inserted as text, never trusted HTML.
(function () {
  const byId = id => document.getElementById(id);
  const node = (tag, cls, text) => {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text !== undefined && text !== null) item.textContent = String(text);
    return item;
  };
  const clear = el => { while (el && el.firstChild) el.removeChild(el.firstChild); };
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
      const label = node("span", "breakdown-label", row.name);
      const value = node("strong", "breakdown-value", row.count);
      const bar = node("div", "breakdown-track");
      const fill = node("div", "breakdown-fill");
      fill.style.width = (100 * (Number(row.count) || 0) / max) + "%";
      bar.append(fill);
      line.append(label, value);
      target.append(line, bar);
    });
  }
  function renderArticle(item, container) {
    const card = node("article", "article-card");
    const metaParts = [item.published_date || "Date not supplied by publisher", item.publisher || item.source_feed || "Public source"];
    card.append(node("p", "article-meta", metaParts.join(" · ")));
    const heading = node("h3", "article-title");
    const link = node("a", "", item.title || "Untitled source item");
    link.href = item.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    heading.append(link);
    card.append(heading);
    card.append(node("span", "review-label", "PRELIMINARY — REQUIRES ANALYST REVIEW"));
    if (item.excerpt) card.append(node("p", "article-excerpt", item.excerpt));
    const tags = node("div", "tag-list");
    (item.geography || []).forEach(tag => tags.append(node("span", "tag geo-tag", tag)));
    (item.topics || []).forEach(tag => tags.append(node("span", "tag", tag)));
    if (tags.childNodes.length) card.append(tags);
    card.append(node("p", "article-note", item.automated_note || "Automated screening match. Please read the original source."));
    const sourceLink = node("a", "source-link", "Read original source ↗");
    sourceLink.href = item.url;
    sourceLink.target = "_blank";
    sourceLink.rel = "noopener noreferrer";
    card.append(sourceLink);
    container.append(card);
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
        if (banner) banner.firstChild.textContent = report.editorial_status;
      }
      const generated = report.generated_at_utc ? new Date(report.generated_at_utc).toLocaleString("en-GB", { timeZone: "UTC", dateStyle: "medium", timeStyle: "short" }) + " UTC" : "Time not available";
      const date = byId("report-date");
      if (date) date.textContent = "Generated " + generated + " · Reporting window: " + (report.reporting_window || "latest available feed items");
      const title = byId("report-title");
      if (title) title.textContent = report.title || "Eastern Sudan Humanitarian Monitor";
      if (byId("metric-feeds")) byId("metric-feeds").textContent = (report.successful_sources ?? status.successful_sources ?? "—") + " / " + (report.source_count ?? status.source_count ?? "—");
      if (byId("metric-scanned")) byId("metric-scanned").textContent = Number(report.entries_scanned || 0).toLocaleString();
      if (byId("metric-items")) byId("metric-items").textContent = Number(report.unique_article_count || 0).toLocaleString();
      const overview = byId("report-overview");
      if (overview) {
        clear(overview);
        overview.append(node("h3", "", "Executive overview"));
        overview.append(node("p", "", report.overview || "No overview is available for this collection run."));
        overview.append(node("p", "report-caveat", "These are items selected by an automated keyword screen. They do not represent a count of incidents or affected people."));
      }
      renderBreakdown(byId("geo-breakdown"), report.geography || []);
      renderBreakdown(byId("topic-breakdown"), report.topics || []);
      const articles = byId("articles-list");
      if (articles) {
        clear(articles);
        const items = Array.isArray(report.items) ? report.items : [];
        if (!items.length) {
          articles.append(node("p", "no-data", "No recent items matched the current geographic screen."));
        } else {
          items.forEach(item => renderArticle(item, articles));
        }
      }
      if (byId("monitor-message")) byId("monitor-message").textContent =
        (status.successful_sources || report.successful_sources || 0) + " of " +
        (status.source_count || report.source_count || 0) +
        " public feeds were reachable in the latest completed run.";
    } catch (error) {
      const overview = byId("report-overview");
      showError(overview, "The latest report could not be loaded. Please check back after the next scheduled collection.");
      showError(byId("articles-list"), "Source items are temporarily unavailable.");
    }
  }
  load();
})();