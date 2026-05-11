import React, { useState } from 'react';
import './MentionsTable.css';

function SentimentBadge({ label, score }) {
  if (!label) return null;
  const cls = `badge badge-${label}`;
  const icons = { positive: '▲', neutral: '◆', negative: '▼' };
  return (
    <span className={cls}>
      {icons[label] || ''} {label} {score != null ? `(${score.toFixed(2)})` : ''}
    </span>
  );
}

function SourceBadge({ source, sourceName }) {
  const cls = source === 'reddit' ? 'badge badge-reddit' : 'badge badge-rss';
  const icon = source === 'reddit' ? '⬡' : '⊞';
  return <span className={cls}>{icon} {sourceName || source}</span>;
}

function ScoreBar({ score }) {
  // score: -1 to +1
  const pct    = Math.round(((score + 1) / 2) * 100);
  const color  = score >= 0.05 ? '#00e676' : score <= -0.05 ? '#ff3b5c' : '#ffca28';
  return (
    <div className="score-bar-wrap" title={`Score: ${score?.toFixed(3)}`}>
      <div className="score-bar-bg">
        <div className="score-bar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  );
}

const PAGE_SIZE = 10;

export default function MentionsTable({ mentions }) {
  const [page, setPage] = useState(0);

  const total = mentions.length;
  const pages = Math.ceil(total / PAGE_SIZE);
  const slice = mentions.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);

  if (total === 0) {
    return <div className="mentions-empty">No mentions match the current filters.</div>;
  }

  return (
    <div className="mentions-wrap">
      <div className="mentions-count mono">{total} mentions</div>
      <div className="table-scroll">
        <table className="mentions-table">
          <thead>
            <tr>
              <th>Title / URL</th>
              <th>Source</th>
              <th>Sentiment</th>
              <th>Score</th>
              <th>Keywords</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            {slice.map(m => (
              <tr key={m.id} className={`mention-row mention-row-${m.sentiment_label || 'neutral'}`}>
                <td className="td-title">
                  <a href={m.url} target="_blank" rel="noreferrer" className="mention-link">
                    {m.title || m.url}
                  </a>
                  <span className="mention-author mono">— {m.author}</span>
                </td>
                <td className="td-source">
                  <SourceBadge source={m.source} sourceName={m.source_name} />
                </td>
                <td className="td-sentiment">
                  <SentimentBadge label={m.sentiment_label} score={m.sentiment_score} />
                </td>
                <td className="td-score">
                  <ScoreBar score={m.sentiment_score ?? 0} />
                </td>
                <td className="td-keywords">
                  {(m.keywords || '').split(',').filter(Boolean).slice(0, 4).map(k => (
                    <span key={k} className="kw-chip">{k.trim()}</span>
                  ))}
                </td>
                <td className="td-date mono">
                  {new Date(m.published_at).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {pages > 1 && (
        <div className="pagination">
          <button className="btn btn-ghost" disabled={page === 0} onClick={() => setPage(p => p - 1)}>← Prev</button>
          <span className="mono">{page + 1} / {pages}</span>
          <button className="btn btn-ghost" disabled={page >= pages - 1} onClick={() => setPage(p => p + 1)}>Next →</button>
        </div>
      )}
    </div>
  );
}
