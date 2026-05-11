"""
nlp_pipeline.py — Core NLP processing pipeline.

Steps:
  1. Clean & normalise text  (regex)
  2. Tokenise + remove stopwords  (NLTK)
  3. Sentiment analysis  (VADER compound score → label)
  4. Keyword extraction  (TF-style top-N frequency after stopword removal)

Libraries used: NLTK, vaderSentiment  (lightweight, no GPU required)
"""

import re
import string
from collections import Counter
from typing import Dict, List, Tuple

import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# ---------------------------------------------------------------------------
# NLTK bootstrap — download resources once
# ---------------------------------------------------------------------------
_NLTK_RESOURCES = [
    ("tokenizers/punkt",      "punkt"),
    ("corpora/stopwords",     "stopwords"),
]

for path, pkg in _NLTK_RESOURCES:
    try:
        nltk.data.find(path)
    except (LookupError, OSError):
        print(f"[NLP] Downloading NLTK resource: {pkg}")
        nltk.download(pkg, quiet=True)

try:
    _STOP_WORDS: set = set(stopwords.words("english"))
except LookupError:
    # Keep API startup resilient if stopwords corpus is unavailable.
    _STOP_WORDS = set()

# Common web/social noise words to additionally strip
_EXTRA_NOISE = {
    "http", "https", "www", "com", "org", "co", "uk", "html",
    "said", "say", "says", "also", "new", "one", "will", "use",
    "can", "may", "get", "year", "time", "would", "could", "would",
    "make", "made", "used", "two", "like", "first", "last",
}
_STOP_WORDS.update(_EXTRA_NOISE)

# Initialise VADER once (loading it is ~100ms)
_vader = SentimentIntensityAnalyzer()


# ---------------------------------------------------------------------------
# 1. Text cleaning
# ---------------------------------------------------------------------------

_URL_PATTERN      = re.compile(r"https?://\S+|www\.\S+")
_MENTION_PATTERN  = re.compile(r"@\w+")
_HASHTAG_PATTERN  = re.compile(r"#\w+")
_SUBREDDIT_PAT    = re.compile(r"r/\w+")
_HTML_TAGS        = re.compile(r"<[^>]+>")
_MULTIPLE_SPACES  = re.compile(r"\s+")
_NON_ALPHA_NUM    = re.compile(r"[^a-zA-Z0-9\s]")


def clean_text(raw: str) -> str:
    """
    Remove noise from raw text:
    URLs, mentions, hashtags, HTML tags, punctuation, extra whitespace.
    Returns a lower-cased, clean string.
    """
    if not raw:
        return ""
    text = raw
    text = _URL_PATTERN.sub(" ", text)
    text = _HTML_TAGS.sub(" ", text)
    text = _MENTION_PATTERN.sub(" ", text)
    text = _HASHTAG_PATTERN.sub(" ", text)
    text = _SUBREDDIT_PAT.sub(" ", text)
    text = text.translate(str.maketrans("", "", string.punctuation))
    text = _NON_ALPHA_NUM.sub(" ", text)
    text = _MULTIPLE_SPACES.sub(" ", text)
    return text.strip().lower()


# ---------------------------------------------------------------------------
# 2. Tokenisation & stopword removal
# ---------------------------------------------------------------------------

def tokenise(text: str) -> List[str]:
    """
    Tokenise cleaned text and remove stopwords + very short tokens.
    Returns a list of meaningful word tokens.
    """
    try:
        tokens = word_tokenize(text)
    except LookupError:
        # Fallback tokenizer when punkt data is missing.
        tokens = re.findall(r"[A-Za-z]+", text)
    filtered = [
        tok for tok in tokens
        if tok.isalpha()
        and tok not in _STOP_WORDS
        and len(tok) > 2
    ]
    return filtered


# ---------------------------------------------------------------------------
# 3. Sentiment analysis  (VADER)
# ---------------------------------------------------------------------------

def analyse_sentiment(raw_text: str) -> Dict[str, float]:
    """
    Run VADER on the *original* (uncleaned) text — VADER leverages
    punctuation, caps, and emoji which we preserve here.

    Returns:
        compound  : -1.0 … +1.0  (overall score)
        pos       : 0.0 … 1.0
        neu       : 0.0 … 1.0
        neg       : 0.0 … 1.0
        label     : 'positive' | 'neutral' | 'negative'
    """
    if not raw_text or not raw_text.strip():
        return {"compound": 0.0, "pos": 0.0, "neu": 1.0, "neg": 0.0, "label": "neutral"}

    scores = _vader.polarity_scores(raw_text)
    compound = scores["compound"]

    # VADER thresholds (paper: Hutto & Gilbert, 2014)
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"

    return {
        "compound": round(compound, 4),
        "pos":      round(scores["pos"], 4),
        "neu":      round(scores["neu"], 4),
        "neg":      round(scores["neg"], 4),
        "label":    label,
    }


# ---------------------------------------------------------------------------
# 4. Keyword extraction  (top-N by frequency)
# ---------------------------------------------------------------------------

def extract_keywords(tokens: List[str], top_n: int = 10) -> List[str]:
    """
    Return the top_n most frequent meaningful tokens.
    Simple but effective for a prototype; upgrade to TF-IDF later.
    """
    if not tokens:
        return []
    counter = Counter(tokens)
    return [word for word, _ in counter.most_common(top_n)]


# ---------------------------------------------------------------------------
# 5. Full pipeline entry point
# ---------------------------------------------------------------------------

def run_pipeline(raw_text: str) -> Dict:
    """
    Run the complete NLP pipeline on a single piece of raw text.

    Returns a dict ready to be merged into a Mention ORM object:
        clean_text, sentiment_label, sentiment_score,
        pos_score, neu_score, neg_score, keywords, word_count
    """
    # Step 1: sentiment on raw text (preserves caps/punctuation/emoji)
    sentiment = analyse_sentiment(raw_text)

    # Step 2: clean + tokenise for keyword extraction
    cleaned   = clean_text(raw_text)
    tokens    = tokenise(cleaned)
    keywords  = extract_keywords(tokens, top_n=10)

    return {
        "clean_text":      cleaned,
        "sentiment_label": sentiment["label"],
        "sentiment_score": sentiment["compound"],
        "pos_score":       sentiment["pos"],
        "neu_score":       sentiment["neu"],
        "neg_score":       sentiment["neg"],
        "keywords":        ",".join(keywords),
        "word_count":      len(tokens),
    }


# ---------------------------------------------------------------------------
# 6. Batch helper for all unprocessed mentions
# ---------------------------------------------------------------------------

def batch_process_mentions(db, Mention):
    """
    Re-run NLP on any Mention rows that have no sentiment_label set.
    Useful for one-off reprocessing.
    """
    pending = db.query(Mention).filter(Mention.sentiment_label == None).all()  # noqa: E711
    print(f"[NLP] Batch processing {len(pending)} pending mentions …")
    for mention in pending:
        nlp_result = run_pipeline(mention.raw_text or mention.title or "")
        for key, val in nlp_result.items():
            setattr(mention, key, val)
    db.commit()
    print("[NLP] Batch processing complete ✓")
