"""
scrapers/rss_scraper.py — Fetch articles from public RSS / Atom feeds.

Feeds included (all free, no API key):
  - Google News  (query-based, per company search)
  - Reuters      (technology section)
  - BBC Business
  - TechCrunch
  - Hacker News  (top stories via algolia)

For each company query we build a Google News RSS URL so results are
actually relevant to the searched company — no need for extra filtering.
"""

import hashlib
import logging
from datetime import datetime
from typing import List, Dict, Optional
from email.utils import parsedate_to_datetime

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Static feeds (always scraped; filtered by keyword on ingest)
# ---------------------------------------------------------------------------

STATIC_FEEDS: Dict[str, str] = {
    "Reuters Technology": "https://feeds.reuters.com/reuters/technologyNews",
    "BBC Business":       "https://feeds.bbci.co.uk/news/business/rss.xml",
    "TechCrunch":         "https://techcrunch.com/feed/",
    "Hacker News":        "https://hnrss.org/frontpage",
    "CNBC Tech":          "https://www.cnbc.com/id/19854910/device/rss/rss.html",
    "Ars Technica":       "https://feeds.arstechnica.com/arstechnica/technology-lab",
}


def google_news_rss_url(query: str) -> str:
    """Build a Google News RSS URL for a keyword query."""
    import urllib.parse
    q = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _parse_date(entry) -> datetime:
    """Try to extract a datetime from a feedparser entry."""
    for field in ("published_parsed", "updated_parsed", "created_parsed"):
        val = getattr(entry, field, None)
        if val:
            try:
                return datetime(*val[:6])
            except Exception:
                pass
    return datetime.utcnow()


def _entry_text(entry) -> str:
    """
    Extract the best available text from a feedparser entry.
    Priority: summary → content → title
    Strips HTML tags.
    """
    for field in ("summary", "content"):
        val = getattr(entry, field, None)
        if val:
            raw = val[0].value if isinstance(val, list) else val
            return BeautifulSoup(raw, "html.parser").get_text(separator=" ", strip=True)
    return getattr(entry, "title", "") or ""


def _stable_id(url: str) -> str:
    """Generate a short stable hash for deduplication."""
    return hashlib.md5(url.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Main scraper function
# ---------------------------------------------------------------------------

def fetch_rss_mentions(
    company_name: str,
    keywords: Optional[List[str]] = None,
    max_per_feed: int = 15,
) -> List[Dict]:
    """
    Fetch and filter RSS entries for a given company.

    Args:
        company_name : Primary search term (e.g. "Microsoft")
        keywords     : Additional keywords (e.g. ["MSFT", "Azure"])
        max_per_feed : Maximum entries to pull from each feed

    Returns:
        List of dicts, each representing one article mention.
    """
    all_keywords = [company_name.lower()]
    if keywords:
        all_keywords += [k.lower() for k in keywords]

    results: List[Dict] = []

    # 1. Google News targeted feed (most relevant)
    feeds_to_scrape = {
        f"Google News – {company_name}": google_news_rss_url(company_name),
        **STATIC_FEEDS,
    }

    for feed_name, feed_url in feeds_to_scrape.items():
        try:
            logger.info(f"[RSS] Fetching: {feed_name}")
            parsed = feedparser.parse(feed_url, agent="MediaMonitor/1.0")

            if parsed.bozo and not parsed.entries:
                logger.warning(f"[RSS] Failed to parse {feed_name}: {parsed.bozo_exception}")
                continue

            for entry in parsed.entries[:max_per_feed]:
                title   = getattr(entry, "title", "") or ""
                url     = getattr(entry, "link", "")  or ""
                body    = _entry_text(entry)
                raw_text = f"{title}. {body}".strip()

                # Filter: must mention at least one keyword
                raw_lower = raw_text.lower()
                if not any(kw in raw_lower for kw in all_keywords):
                    continue

                results.append({
                    "source":       "rss",
                    "source_name":  feed_name,
                    "title":        title,
                    "url":          url,
                    "author":       getattr(entry, "author", "unknown") or "unknown",
                    "published_at": _parse_date(entry),
                    "raw_text":     raw_text,
                })

        except Exception as e:
            logger.error(f"[RSS] Error scraping {feed_name}: {e}")

    logger.info(f"[RSS] Collected {len(results)} mentions for '{company_name}'")
    return results
