import React, { useMemo } from 'react';
import './WordCloud.css';

const PALETTE = [
  '#00d4ff', '#00e676', '#ffca28', '#ff6432',
  '#4488ff', '#ff3b5c', '#aa88ff', '#44ddcc',
];

export default function WordCloud({ words }) {
  const processed = useMemo(() => {
    if (!words || words.length === 0) return [];
    const maxCount = Math.max(...words.map(w => w.count), 1);
    const minCount = Math.min(...words.map(w => w.count), 0);
    const range = maxCount - minCount || 1;
    return words.map((w, i) => {
      const norm   = (w.count - minCount) / range;          // 0..1
      const size   = Math.round(10 + norm * 26);            // 10..36px
      const weight = norm > 0.6 ? 700 : norm > 0.3 ? 600 : 400;
      const color  = PALETTE[i % PALETTE.length];
      const opacity = 0.6 + norm * 0.4;
      return { ...w, size, weight, color, opacity };
    });
  }, [words]);

  if (processed.length === 0) {
    return <div className="wc-empty">No keywords extracted yet.</div>;
  }

  return (
    <div className="word-cloud">
      {processed.map((w, i) => (
        <span
          key={w.word}
          className="wc-word"
          style={{
            fontSize:    `${w.size}px`,
            fontWeight:  w.weight,
            color:       w.color,
            opacity:     w.opacity,
            animationDelay: `${i * 0.03}s`,
          }}
          title={`"${w.word}" — ${w.count} occurrence${w.count !== 1 ? 's' : ''}`}
        >
          {w.word}
        </span>
      ))}
    </div>
  );
}
