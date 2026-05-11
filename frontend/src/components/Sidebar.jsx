import React, { useState } from 'react';
import './Sidebar.css';

const PRESETS = ['Microsoft', 'Google', 'Apple', 'OpenAI', 'Tesla', 'Meta'];

export default function Sidebar({ companies, selected, onSelect, onAdd, onDelete, onScrape, loading }) {
  const [name, setName]         = useState('');
  const [keywords, setKeywords] = useState('');
  const [expanded, setExpanded] = useState(false);

  const handleAdd = () => {
    onAdd(name, keywords);
    setName('');
    setKeywords('');
    setExpanded(false);
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <div className="sidebar-label">Monitored Companies</div>
        <div className="company-list">
          {companies.length === 0 && (
            <div className="sidebar-empty">No companies yet</div>
          )}
          {companies.map(c => (
            <div
              key={c.id}
              className={`company-item ${selected?.id === c.id ? 'active' : ''}`}
              onClick={() => onSelect(c)}
            >
              <div className="company-item-left">
                <div className="company-avatar">{c.name[0].toUpperCase()}</div>
                <div>
                  <div className="company-name">{c.name}</div>
                  {c.keywords && (
                    <div className="company-keywords">{c.keywords}</div>
                  )}
                </div>
              </div>
              <div className="company-actions" onClick={e => e.stopPropagation()}>
                <button
                  className="icon-btn scrape-btn"
                  title="Scrape now"
                  onClick={() => onScrape(c.id)}
                >▶</button>
                <button
                  className="icon-btn delete-btn"
                  title="Remove"
                  onClick={() => onDelete(c.id)}
                >✕</button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Add company form */}
      <div className="sidebar-section">
        <button
          className={`btn btn-ghost add-toggle ${expanded ? 'active' : ''}`}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? '✕ Cancel' : '+ Add Company'}
        </button>

        {expanded && (
          <div className="add-form fade-in">
            <div className="sidebar-label" style={{ marginBottom: 8 }}>Quick Add</div>
            <div className="presets">
              {PRESETS.map(p => (
                <button key={p} className="preset-chip" onClick={() => setName(p)}>{p}</button>
              ))}
            </div>
            <input
              className="input"
              placeholder="Company name"
              value={name}
              onChange={e => setName(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleAdd()}
            />
            <input
              className="input"
              placeholder="Extra keywords (comma-separated)"
              value={keywords}
              onChange={e => setKeywords(e.target.value)}
              style={{ marginTop: 8 }}
            />
            <button
              className="btn btn-primary"
              style={{ marginTop: 10, width: '100%' }}
              disabled={!name.trim() || loading}
              onClick={handleAdd}
            >
              {loading ? '…' : '▶ Start Monitoring'}
            </button>
          </div>
        )}
      </div>

      {selected && (
        <div className="sidebar-section sidebar-actions">
          <div className="sidebar-label">Actions — {selected.name}</div>
          <button
            className="btn btn-success"
            style={{ width: '100%' }}
            onClick={() => onScrape(selected.id)}
          >
            ↻ Scrape Now
          </button>
          <div className="sidebar-note">Auto-scrapes every 30 min</div>
        </div>
      )}
    </aside>
  );
}
