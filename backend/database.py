"""
database.py — SQLite setup using SQLAlchemy ORM.
Creates all tables on first run; no migrations needed for prototype.
"""

from sqlalchemy import (
    create_engine, Column, Integer, String, Float,
    DateTime, Text, Boolean, ForeignKey
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./media_monitor.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # needed for SQLite + FastAPI threads
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# ---------------------------------------------------------------------------
# ORM Models
# ---------------------------------------------------------------------------

class MonitoredCompany(Base):
    """
    A company/topic the user wants to track.
    e.g. name='Microsoft', keywords='MSFT,Azure,Copilot'
    """
    __tablename__ = "monitored_companies"

    id           = Column(Integer, primary_key=True, index=True)
    name         = Column(String(100), unique=True, nullable=False)
    keywords     = Column(Text, default="")        # comma-separated extra keywords
    is_active    = Column(Boolean, default=True)
    created_at   = Column(DateTime, default=datetime.utcnow)

    mentions     = relationship("Mention", back_populates="company", cascade="all, delete-orphan")


class Mention(Base):
    """
    A single article / post / comment that mentions the target company.
    Stores raw text + NLP-enriched fields.
    """
    __tablename__ = "mentions"

    id              = Column(Integer, primary_key=True, index=True)
    company_id      = Column(Integer, ForeignKey("monitored_companies.id"), nullable=False)

    # Source metadata
    source          = Column(String(50))   # 'reddit', 'rss', 'web'
    source_name     = Column(String(200))  # subreddit name or feed name
    title           = Column(Text)
    url             = Column(String(500), unique=True)
    author          = Column(String(200), default="unknown")
    published_at    = Column(DateTime, default=datetime.utcnow)

    # Raw content
    raw_text        = Column(Text)

    # NLP Results
    clean_text      = Column(Text)
    sentiment_label = Column(String(20))   # positive / neutral / negative
    sentiment_score = Column(Float, default=0.0)   # VADER compound score -1..1
    pos_score       = Column(Float, default=0.0)
    neu_score       = Column(Float, default=0.0)
    neg_score       = Column(Float, default=0.0)
    keywords        = Column(Text, default="")     # comma-separated top keywords
    word_count      = Column(Integer, default=0)

    scraped_at      = Column(DateTime, default=datetime.utcnow)

    company = relationship("MonitoredCompany", back_populates="mentions")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_db():
    """FastAPI dependency — yields a DB session and closes it after request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables (idempotent)."""
    Base.metadata.create_all(bind=engine)
    print("[DB] Tables created / verified ✓")
