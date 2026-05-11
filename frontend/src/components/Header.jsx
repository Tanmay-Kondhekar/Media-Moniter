import React, { useState, useEffect } from 'react';
import './Header.css';

export default function Header() {
  const [time, setTime] = useState(new Date());

  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  return (
    <header className="header">
      <div className="header-left">
        <div className="header-logo">
          <span className="logo-icon">◉</span>
          <span className="logo-text">MEDIA<span className="logo-accent">MONITOR</span></span>
        </div>
        <span className="header-tag">NLP Intelligence Dashboard</span>
      </div>
      <div className="header-right">
        <div className="live-indicator">
          <span className="live-dot" />
          <span>LIVE</span>
        </div>
        <div className="header-time mono">
          {time.toUTCString().replace('GMT', 'UTC')}
        </div>
      </div>
    </header>
  );
}
