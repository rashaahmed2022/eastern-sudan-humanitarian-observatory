// Public site: render aggregate feed-monitor status and explicitly approved updates only.
(async function () {
  const setText = (id, value) => {
    const node = document.getElementById(id);
    if (node) node.textContent = value;
  };
  try {
    const statusResponse = await fetch('./data/collection-status.json', { cache: 'no-store' });
    if (statusResponse.ok) {
      const status = await statusResponse.json();
      const good = Number(status.successful_sources || 0);
      const total = Number(status.source_count || 0);
      setText('feed-count', total ? good + ' / ' + total : '—');
      setText('entry-count', Number(status.entries_checked_in_feed_snapshots || 0).toLocaleString());
      setText('match-count', Number(status.keyword_matches_in_feed_snapshots || 0).toLocaleString());
      if (status.last_checked_utc) {
        setText('monitor-message', good > 0
          ? 'Public RSS monitoring completed. Keyword counts are screening indicators, not verified findings.'
          : 'The latest check could not reach any configured feed.');
        setText('checked-time', 'Last check: ' + status.last_checked_utc + ' · UTC');
      } else {
        setText('monitor-message', 'Waiting for the first scheduled feed check.');
      }
    }
  } catch (error) {
    setText('monitor-message', 'Monitoring status is temporarily unavailable.');
  }
  try {
    const response = await fetch('./data/approved.json', { cache: 'no-store' });
    if (!response.ok) return;
    const items = await response.json();
    if (!Array.isArray(items) || !items.length) return;
    const target = document.getElementById('updates-list');
    target.innerHTML = '';
    for (const item of items) {
      const article = document.createElement('article');
      article.className = 'update-card';
      const date = document.createElement('small');
      date.textContent = [item.date, item.source_type].filter(Boolean).join(' · ');
      const heading = document.createElement('h3');
      heading.textContent = item.title || 'Untitled update';
      const summary = document.createElement('p');
      summary.textContent = item.summary || '';
      const source = document.createElement('a');
      source.href = item.source_url || '#';
      source.textContent = item.source_name || 'Source';
      source.rel = 'noopener noreferrer';
      source.target = '_blank';
      article.append(date, heading, summary, source);
      target.append(article);
    }
  } catch (error) { /* Preserve the empty state if approved data is unavailable. */ }
})();