"""
main.py — FastAPI application entry point for Media Monitor.

Endpoints:
  POST /api/companies              → Add a company to monitor
  GET  /api/companies              → List all monitored companies
  DELETE /api/companies/{id}       → Remove a company
  POST /api/scrape/{company_id}    → Trigger a manual scrape
  GET  /api/mentions               → Get mentions (with filters)
  GET  /api/analytics/{company_id} → Sentiment analytics + time-series
  GET  /api/keywords/{company_id}  → Top keywords
  GET  /api/health                 → Health check

Run:
  uvicorn main:app --reload --port 8000
"""

import logging
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from apscheduler.schedulers.background import BackgroundScheduler

# Local modules
from database import init_db, get_db, MonitoredCompany, Mention
from nlp_pipeline import run_pipeline
from scrapers.rss_scraper import fetch_rss_mentions
from scrapers.reddit_scraper import fetch_reddit_mentions

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# APScheduler — runs periodic scrapes every 30 minutes
# ---------------------------------------------------------------------------
scheduler = BackgroundScheduler(timezone="UTC")


def scheduled_scrape_all():
    """Called by APScheduler every 30 min: scrape all active companies."""
    from database import SessionLocal
    db = SessionLocal()
    try:
        companies = db.query(MonitoredCompany).filter(MonitoredCompany.is_active == True).all()  # noqa: E712
        for company in companies:
            logger.info(f"[Scheduler] Auto-scraping: {company.name}")
            _do_scrape(company, db)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    scheduler.add_job(scheduled_scrape_all, "interval", minutes=30, id="auto_scrape")
    scheduler.start()
    logger.info("[App] Startup complete. Scheduler running ✓")
    yield
    # Shutdown
    scheduler.shutdown(wait=False)
    logger.info("[App] Shutdown complete.")


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Media Monitor API",
    description="NLP-powered company mention monitoring across news & Reddit",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # tighten for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Pydantic schemas (request / response)
# ---------------------------------------------------------------------------

class CompanyCreate(BaseModel):
    name:     str
    keywords: Optional[str] = ""   # comma-separated extras


class CompanyOut(BaseModel):
    id:         int
    name:       str
    keywords:   str
    is_active:  bool
    created_at: datetime

    class Config:
        from_attributes = True


class MentionOut(BaseModel):
    id:              int
    company_id:      int
    source:          str
    source_name:     str
    title:           str
    url:             str
    author:          str
    published_at:    datetime
    sentiment_label: Optional[str]
    sentiment_score: Optional[float]
    keywords:        Optional[str]
    word_count:      Optional[int]
    scraped_at:      datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Scraping helper (sync — called from background tasks)
# ---------------------------------------------------------------------------

def _do_scrape(company: MonitoredCompany, db: Session) -> int:
    """
    Scrape RSS + Reddit for a company, run NLP, persist new mentions.
    Returns the number of NEW mentions added.
    """
    kw_list = [k.strip() for k in (company.keywords or "").split(",") if k.strip()]

    raw_mentions: List[dict] = []
    raw_mentions += fetch_rss_mentions(company.name, kw_list)
    raw_mentions += fetch_reddit_mentions(company.name, kw_list)

    added = 0
    for item in raw_mentions:
        # Dedup by URL
        if db.query(Mention).filter(Mention.url == item["url"]).first():
            continue

        nlp = run_pipeline(item.get("raw_text") or item.get("title") or "")

        mention = Mention(
            company_id   = company.id,
            source       = item["source"],
            source_name  = item["source_name"],
            title        = item["title"],
            url          = item["url"],
            author       = item.get("author", "unknown"),
            published_at = item.get("published_at", datetime.utcnow()),
            raw_text     = item["raw_text"],
            **nlp,
        )
        db.add(mention)
        added += 1

    db.commit()
    logger.info(f"[Scrape] '{company.name}': {added} new mentions added.")
    return added


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}


# --- Companies ---

@app.post("/api/companies", response_model=CompanyOut, status_code=201)
def add_company(payload: CompanyCreate, db: Session = Depends(get_db)):
    existing = db.query(MonitoredCompany).filter(
        func.lower(MonitoredCompany.name) == payload.name.lower()
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Company already monitored.")

    company = MonitoredCompany(name=payload.name.strip(), keywords=payload.keywords or "")
    db.add(company)
    db.commit()
    db.refresh(company)
    logger.info(f"[API] Added company: {company.name}")
    return company


@app.get("/api/companies", response_model=List[CompanyOut])
def list_companies(db: Session = Depends(get_db)):
    return db.query(MonitoredCompany).order_by(desc(MonitoredCompany.created_at)).all()


@app.delete("/api/companies/{company_id}", status_code=204)
def delete_company(company_id: int, db: Session = Depends(get_db)):
    company = db.get(MonitoredCompany, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")
    db.delete(company)
    db.commit()


# --- Manual scrape ---

@app.post("/api/scrape/{company_id}")
def trigger_scrape(
    company_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    company = db.get(MonitoredCompany, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    def _bg():
        from database import SessionLocal
        bdb = SessionLocal()
        try:
            c = bdb.get(MonitoredCompany, company_id)
            if not c:
                logger.warning(f"[Scrape] Company {company_id} no longer exists; skipping background scrape.")
                return
            _do_scrape(c, bdb)
        finally:
            bdb.close()

    background_tasks.add_task(_bg)
    return {"message": f"Scrape started for '{company.name}' (runs in background)"}


# --- Mentions ---

@app.get("/api/mentions", response_model=List[MentionOut])
def get_mentions(
    company_id: Optional[int]    = Query(None),
    source:     Optional[str]    = Query(None),
    sentiment:  Optional[str]    = Query(None),
    days:       int              = Query(7),
    limit:      int              = Query(50),
    offset:     int              = Query(0),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    q = db.query(Mention).filter(Mention.published_at >= since)

    if company_id:
        q = q.filter(Mention.company_id == company_id)
    if source:
        q = q.filter(Mention.source == source)
    if sentiment:
        q = q.filter(Mention.sentiment_label == sentiment)

    total = q.count()
    items = q.order_by(desc(Mention.published_at)).offset(offset).limit(limit).all()
    return items


# --- Analytics ---

@app.get("/api/analytics/{company_id}")
def get_analytics(
    company_id: int,
    days:       int = Query(30),
    db: Session = Depends(get_db),
):
    company = db.get(MonitoredCompany, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    since = datetime.utcnow() - timedelta(days=days)
    mentions = (
        db.query(Mention)
        .filter(Mention.company_id == company_id, Mention.published_at >= since)
        .all()
    )

    if not mentions:
        return {
            "company": company.name,
            "total":   0,
            "sentiment_distribution": {"positive": 0, "neutral": 0, "negative": 0},
            "avg_sentiment": 0.0,
            "time_series": [],
            "source_breakdown": {},
        }

    # Sentiment distribution
    dist = {"positive": 0, "neutral": 0, "negative": 0}
    for m in mentions:
        lbl = m.sentiment_label or "neutral"
        dist[lbl] = dist.get(lbl, 0) + 1

    # Average compound score
    scores = [m.sentiment_score for m in mentions if m.sentiment_score is not None]
    avg_score = round(sum(scores) / len(scores), 4) if scores else 0.0

    # Time-series: group by date, count + avg sentiment per day
    from collections import defaultdict
    daily: dict = defaultdict(
        lambda: {
            "count": 0,
            "score_sum": 0.0,
            "positive": 0,
            "neutral": 0,
            "negative": 0,
        }
    )
    for m in mentions:
        day = m.published_at.strftime("%Y-%m-%d")
        daily[day]["count"] += 1
        daily[day]["score_sum"] += (m.sentiment_score or 0.0)
        label = (m.sentiment_label or "neutral").lower()
        if label not in ("positive", "neutral", "negative"):
            label = "neutral"
        daily[day][label] += 1

    time_series = sorted([
        {
            "date":          day,
            "count":         v["count"],
            "avg_sentiment": round(v["score_sum"] / v["count"], 4),
            "positive":      v.get("positive", 0),
            "neutral":       v.get("neutral", 0),
            "negative":      v.get("negative", 0),
        }
        for day, v in daily.items()
    ], key=lambda x: x["date"])

    # Source breakdown
    source_counts: dict = defaultdict(int)
    for m in mentions:
        source_counts[m.source] += 1

    return {
        "company":                company.name,
        "total":                  len(mentions),
        "sentiment_distribution": dist,
        "avg_sentiment":          avg_score,
        "time_series":            time_series,
        "source_breakdown":       dict(source_counts),
    }


@app.get("/api/keywords/{company_id}")
def get_keywords(
    company_id: int,
    days:       int = Query(14),
    top_n:      int = Query(30),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    mentions = (
        db.query(Mention)
        .filter(Mention.company_id == company_id, Mention.published_at >= since)
        .all()
    )

    from collections import Counter
    counter: Counter = Counter()
    for m in mentions:
        if m.keywords:
            for kw in m.keywords.split(","):
                kw = kw.strip()
                if kw:
                    counter[kw] += 1

    return [{"word": w, "count": c} for w, c in counter.most_common(top_n)]
