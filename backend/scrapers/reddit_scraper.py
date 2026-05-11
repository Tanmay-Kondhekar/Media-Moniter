"""
scrapers/reddit_scraper.py — Pull public Reddit posts via Reddit's JSON API.

No API key or OAuth needed — we use the public .json endpoints
which Reddit exposes for unauthenticated read access.

Subreddits monitored (tech + finance/market sentiment sources):
  r/technology, r/tech, r/business, r/investing, r/stocks,
  r/wallstreetbets, r/worldnews, r/news

We search each subreddit's /search.json endpoint for the company name.
"""

import logging
import time
from datetime import datetime
from typing import Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

REDDIT_HEADERS = {
    "User-Agent": "MediaMonitorBot/1.0 (university NLP project; contact: student@university.edu)"
}

# Subreddits to search (balance: tech + market + general)
DEFAULT_SUBREDDITS: List[str] = [
    "technology",
    "tech",
    "business",
    "investing",
    "stocks",
    "worldnews",
    "news",
    "artificial",      # AI discussion
    "MachineLearning",
]

REQUEST_DELAY = 1.2   # seconds between requests (respect rate limits)
MAX_PER_SUB   = 10    # posts per subreddit per run


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _epoch_to_dt(epoch: float) -> datetime:
    try:
        return datetime.utcfromtimestamp(epoch)
    except Exception:
        return datetime.utcnow()


def _build_post_text(post_data: dict) -> str:
    """Combine title + selftext for NLP processing."""
    title    = post_data.get("title", "") or ""
    selftext = post_data.get("selftext", "") or ""
    if selftext in ("[deleted]", "[removed]", ""):
        return title
    return f"{title}. {selftext}"


def _search_subreddit(subreddit: str, query: str, limit: int = MAX_PER_SUB) -> List[dict]:
    """
    Search a subreddit for posts matching `query`.
    Returns raw post data dicts.
    """
    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        "q":          query,
        "restrict_sr": "1",      # restrict to this subreddit
        "sort":       "new",
        "limit":      limit,
        "t":          "week",    # posts from the past week
    }
    try:
        resp = requests.get(url, headers=REDDIT_HEADERS, params=params, timeout=10)
        if resp.status_code == 429:
            logger.warning(f"[Reddit] Rate limited on r/{subreddit} — backing off 10s")
            time.sleep(10)
            return []
        resp.raise_for_status()
        data = resp.json()
        return [child["data"] for child in data.get("data", {}).get("children", [])]
    except Exception as e:
        logger.error(f"[Reddit] Error searching r/{subreddit}: {e}")
        return []


# ---------------------------------------------------------------------------
# Main scraper function
# ---------------------------------------------------------------------------

def fetch_reddit_mentions(
    company_name: str,
    keywords: Optional[List[str]] = None,
    subreddits: Optional[List[str]] = None,
) -> List[Dict]:
    """
    Search Reddit for posts mentioning the target company.

    Args:
        company_name : Main search term (e.g. "Microsoft")
        keywords     : Extra terms (e.g. ["MSFT", "Azure"])
        subreddits   : Override default subreddit list

    Returns:
        List of dicts with post metadata + text for NLP.
    """
    subs = subreddits or DEFAULT_SUBREDDITS
    all_keywords = [company_name.lower()]
    if keywords:
        all_keywords += [k.lower() for k in keywords]

    # Use the company name as the primary search query
    query = company_name

    results: List[Dict] = []
    seen_urls: set = set()

    for subreddit in subs:
        logger.info(f"[Reddit] Searching r/{subreddit} for '{query}'")
        posts = _search_subreddit(subreddit, query, limit=MAX_PER_SUB)

        for post in posts:
            permalink = "https://reddit.com" + post.get("permalink", "")

            # Deduplicate
            if permalink in seen_urls:
                continue
            seen_urls.add(permalink)

            raw_text = _build_post_text(post)

            # Relevance filter
            if not any(kw in raw_text.lower() for kw in all_keywords):
                continue

            results.append({
                "source":       "reddit",
                "source_name":  f"r/{subreddit}",
                "title":        post.get("title", ""),
                "url":          permalink,
                "author":       f"u/{post.get('author', 'unknown')}",
                "published_at": _epoch_to_dt(post.get("created_utc", 0)),
                "raw_text":     raw_text,
            })

        time.sleep(REQUEST_DELAY)   # be polite

    logger.info(f"[Reddit] Collected {len(results)} posts for '{company_name}'")
    return results
