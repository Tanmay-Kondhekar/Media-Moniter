import React, { useState, useEffect, useContext, useCallback } from 'react';
import axios from 'axios';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, Legend
} from 'recharts';
import { ApiContext } from '../App';
import MentionsTable from './MentionsTable';
import WordCloud from './WordCloud';
import './Dashboard.css';

const COLORS = { positive: '#00e676', neutral: '#ffca28', negative: '#ff3b5c' };
const DAYS_OPTIONS = [7, 14, 30];

function StatCard({ label, value, sub, color, icon }) {
  return (
    <div className="stat-card fade-in">
      <div className="stat-icon" style={{ color }}>{icon}</div>
      <div className="stat-value mono" style={{ color }}>{value}</div>
      <div className="stat-label">{label}</div>
      {sub && <div className="stat-sub">{sub}</div>}
    </div>
  );
}

function SentimentGauge({ score }) {
  // score: -1 to +1
  const pct = Math.round(((score + 1) / 2) * 100);
  const color = score >= 0.05 ? '#00e676' : score <= -0.05 ? '#ff3b5c' : '#ffca28';
  const label = score >= 0.05 ? 'POSITIVE' : score <= -0.05 ? 'NEGATIVE' : 'NEUTRAL';
  return (
    <div className="gauge-wrap">
      <div className="gauge-bar-bg">
        <div
          className="gauge-bar-fill"
          style={{ width: `${pct}%`, background: color }}
        />
        <div className="gauge-marker" style={{ left: `${pct}%` }} />
      </div>
      <div className="gauge-labels">
        <span style={{ color: '#ff3b5c' }}>Negative</span>
        <span style={{ color }}>Avg Score: <strong>{score.toFixed(3)}</strong> — <strong>{label}</strong></span>
        <span style={{ color: '#00e676' }}>Positive</span>
      </div>
    </div>
  );
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="chart-tooltip">
      <div className="tooltip-date">{label}</div>
      {payload.map(p => (
        <div key={p.name} style={{ color: p.color }}>
          {p.name}: <strong>{p.value}</strong>
        </div>
      ))}
    </div>
  );
}

export default function Dashboard({ company }) {
  const API = useContext(ApiContext);
  const [analytics, setAnalytics] = useState(null);
  const [keywords, setKeywords]   = useState([]);
  const [mentions, setMentions]   = useState([]);
  const [days, setDays]           = useState(14);
  const [loadingA, setLoadingA]   = useState(false);
  const [filter, setFilter]       = useState({ sentiment: '', source: '' });

  const load = useCallback(async () => {
    setLoadingA(true);
    try {
      const [ana, kws, ments] = await Promise.all([
        axios.get(`${API}/api/analytics/${company.id}?days=${days}`),
        axios.get(`${API}/api/keywords/${company.id}?days=${days}&top_n=40`),
        axios.get(`${API}/api/mentions?company_id=${company.id}&days=${days}&limit=50`
          + (filter.sentiment ? `&sentiment=${filter.sentiment}` : '')
          + (filter.source    ? `&source=${filter.source}` : '')),
      ]);
      setAnalytics(ana.data);
      setKeywords(kws.data);
      setMentions(ments.data);
    } catch (e) {
      console.error('Dashboard load error:', e);
    } finally {
      setLoadingA(false);
    }
  }, [API, company.id, days, filter]);

  useEffect(() => { load(); }, [load]);

  if (!analytics && loadingA) {
    return <div className="dash-loading">Loading analytics…</div>;
  }

  const dist   = analytics?.sentiment_distribution || {};
  const pieData = [
    { name: 'Positive', value: dist.positive || 0, color: COLORS.positive },
    { name: 'Neutral',  value: dist.neutral  || 0, color: COLORS.neutral  },
    { name: 'Negative', value: dist.negative || 0, color: COLORS.negative },
  ].filter(d => d.value > 0);

  const avgSentiment = analytics?.avg_sentiment ?? 0;
  const srcBreak = analytics?.source_breakdown || {};

  return (
    <div className="dashboard fade-in">
      {/* Top bar */}
      <div className="dash-topbar">
        <div>
          <h1 className="dash-title">{company.name}</h1>
          <div className="dash-subtitle mono">
            Monitoring {analytics?.total ?? 0} mentions
            {company.keywords && ` · Keywords: ${company.keywords}`}
          </div>
        </div>
        <div className="dash-controls">
          <span className="dash-controls-label mono">Range:</span>
          {DAYS_OPTIONS.map(d => (
            <button
              key={d}
              className={`btn btn-ghost ${days === d ? 'active-range' : ''}`}
              onClick={() => setDays(d)}
            >
              {d}d
            </button>
          ))}
          <button className="btn btn-primary" onClick={load} disabled={loadingA}>
            {loadingA ? '…' : '↻ Refresh'}
          </button>
        </div>
      </div>

      {analytics?.total === 0 ? (
        <div className="no-data-notice">
          <p>No mentions yet for <strong>{company.name}</strong> in the past {days} days.</p>
          <p>Click <strong>↻ Scrape Now</strong> in the sidebar to collect data.</p>
        </div>
      ) : (
        <>
          {/* Stat row */}
          <div className="stat-row">
            <StatCard label="Total Mentions"    value={analytics?.total ?? 0}         icon="◎" color="var(--accent-cyan)"  sub={`Last ${days} days`} />
            <StatCard label="Positive"          value={dist.positive ?? 0}            icon="▲" color="var(--positive)"     sub={`${analytics?.total ? Math.round((dist.positive/analytics.total)*100) : 0}%`} />
            <StatCard label="Neutral"           value={dist.neutral  ?? 0}            icon="◆" color="var(--neutral)"      sub={`${analytics?.total ? Math.round((dist.neutral/analytics.total)*100) : 0}%`} />
            <StatCard label="Negative"          value={dist.negative ?? 0}            icon="▼" color="var(--negative)"     sub={`${analytics?.total ? Math.round((dist.negative/analytics.total)*100) : 0}%`} />
            <StatCard label="Reddit Posts"      value={srcBreak.reddit ?? 0}          icon="⬡" color="#ff6432"            />
            <StatCard label="News Articles"     value={srcBreak.rss ?? 0}             icon="⊞" color="var(--accent-blue)" />
          </div>

          {/* Sentiment gauge */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-title">Overall Sentiment Score</div>
            <SentimentGauge score={avgSentiment} />
          </div>

          {/* Charts row */}
          <div className="charts-row">
            {/* Time-series */}
            <div className="card chart-card-lg">
              <div className="card-title">Mention Volume + Sentiment Over Time</div>
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={analytics?.time_series || []} margin={{ top: 5, right: 10, bottom: 0, left: -20 }}>
                  <defs>
                    <linearGradient id="gradPos" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#00e676" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#00e676" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gradNeg" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#ff3b5c" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#ff3b5c" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="gradNeu" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#ffca28" stopOpacity={0.2} />
                      <stop offset="95%" stopColor="#ffca28" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="date" tick={{ fill: '#8a9ab0', fontSize: 10 }} tickLine={false} />
                  <YAxis tick={{ fill: '#8a9ab0', fontSize: 10 }} tickLine={false} axisLine={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Area type="monotone" dataKey="positive" name="Positive" stroke="#00e676" fill="url(#gradPos)" strokeWidth={2} />
                  <Area type="monotone" dataKey="neutral"  name="Neutral"  stroke="#ffca28" fill="url(#gradNeu)" strokeWidth={2} />
                  <Area type="monotone" dataKey="negative" name="Negative" stroke="#ff3b5c" fill="url(#gradNeg)" strokeWidth={2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>

            {/* Pie */}
            <div className="card chart-card-sm">
              <div className="card-title">Sentiment Distribution</div>
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%" cy="50%"
                    innerRadius={55} outerRadius={90}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {pieData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} stroke="transparent" />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v, n) => [v, n]} contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 6 }} />
                  <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 11, fontFamily: 'Space Mono' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Avg sentiment line */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-title">Average Sentiment Score Trend</div>
            <ResponsiveContainer width="100%" height={150}>
              <AreaChart data={analytics?.time_series || []} margin={{ top: 5, right: 10, bottom: 0, left: -20 }}>
                <defs>
                  <linearGradient id="gradSentiment" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor="#00d4ff" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#00d4ff" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
                <XAxis dataKey="date" tick={{ fill: '#8a9ab0', fontSize: 10 }} tickLine={false} />
                <YAxis domain={[-1, 1]} tick={{ fill: '#8a9ab0', fontSize: 10 }} tickLine={false} axisLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Area type="monotone" dataKey="avg_sentiment" name="Avg Score" stroke="#00d4ff" fill="url(#gradSentiment)" strokeWidth={2} dot={{ fill: '#00d4ff', r: 3 }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Word cloud */}
          {keywords.length > 0 && (
            <div className="card" style={{ marginBottom: 20 }}>
              <div className="card-title">Top Keywords</div>
              <WordCloud words={keywords} />
            </div>
          )}

          {/* Mentions table */}
          <div className="card">
            <div className="card-title" style={{ justifyContent: 'space-between' }}>
              <span>Recent Mentions</span>
              <div className="table-filters">
                <select
                  className="filter-select"
                  value={filter.sentiment}
                  onChange={e => setFilter(f => ({ ...f, sentiment: e.target.value }))}
                >
                  <option value="">All sentiment</option>
                  <option value="positive">Positive</option>
                  <option value="neutral">Neutral</option>
                  <option value="negative">Negative</option>
                </select>
                <select
                  className="filter-select"
                  value={filter.source}
                  onChange={e => setFilter(f => ({ ...f, source: e.target.value }))}
                >
                  <option value="">All sources</option>
                  <option value="rss">RSS / News</option>
                  <option value="reddit">Reddit</option>
                </select>
              </div>
            </div>
            <MentionsTable mentions={mentions} />
          </div>
        </>
      )}
    </div>
  );
}
