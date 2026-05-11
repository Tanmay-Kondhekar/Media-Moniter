# 📡 Media Monitor — Codebase & NLP Concepts Guide

## Project Overview
A full-stack system that scrapes news RSS feeds + Reddit, runs an NLP pipeline on each article/post, and displays sentiment trends, keyword clouds, and topic clusters in a React dashboard.

---

## Architecture at a Glance

```
User Browser (React)
      ↕  REST API (JSON)
FastAPI Backend (Python)
      ↕
PostgreSQL DB ←── Background Scheduler (APScheduler)
                         ↕
               Scrapers (RSS + Reddit)
                         ↕
               NLP Pipeline (NLTK · VADER · TextBlob · sklearn)
```

---

## File-by-File Breakdown

### Backend

| File | What it does |
|------|-------------|
| `config.py` | All settings loaded from `.env` — DB URL, Reddit keys, scrape interval |
| `database.py` | SQLAlchemy engine + `get_db()` FastAPI dependency for DB sessions |
| `models.py` | ORM tables: `Company`, `Mention`, `NLPResult`, `TopicModel` |
| `main.py` | FastAPI app — registers routers, runs startup (create tables → load NLP models → start scheduler) |
| `scheduler.py` | APScheduler fires scrape+NLP job every 30 min; LDA retraining at 2 AM |
| `scrapers/rss_scraper.py` | Parses RSS feeds with `feedparser`; extracts full article body via `newspaper3k`; keyword-filters entries |
| `scrapers/reddit_scraper.py` | PRAW Reddit client; searches subreddits for company mentions |
| `nlp/preprocessor.py` | Full text cleaning pipeline (see NLP section below) |
| `nlp/sentiment.py` | Dual-engine sentiment: VADER + TextBlob; produces label + scores |
| `nlp/keywords.py` | TF-IDF corpus-level extraction + RAKE single-doc fallback + spaCy NER + LDA topic model |
| `nlp/pipeline.py` | Orchestrator — calls preprocessor → sentiment → keywords → NER → persists `NLPResult` |
| `routers/companies.py` | CRUD endpoints for tracked companies + manual scrape trigger |
| `routers/mentions.py` | Paginated, filterable mention listing |
| `routers/analysis.py` | Dashboard data: summary stats, sentiment trend, top keywords, source breakdown, alerts, topics |

### Frontend

| File | What it does |
|------|-------------|
| `services/api.js` | Axios client — all API calls in one place |
| `App.jsx` | Root — holds selected company state, routes between views |
| `Sidebar.jsx` | Company list + view navigation |
| `Dashboard.jsx` | KPI cards + triggers all chart queries |
| `SentimentTrendChart.jsx` | Recharts stacked area chart — pos/neu/neg per day |
| `SourcePieChart.jsx` | Donut chart — RSS vs Reddit breakdown |
| `WordCloudPanel.jsx` | react-wordcloud driven by TF-IDF keyword scores |
| `MentionsTable.jsx` | Paginated table with expand-row NLP details |
| `AlertsPanel.jsx` | Negative-spike alerts (VADER ≤ −0.5) |
| `TopicsPanel.jsx` | LDA topics as keyword tag clouds + weight bar charts |

---

## The NLP Pipeline — Step by Step

Every scraped article/post flows through `nlp/pipeline.py → process_mention()`:

### Step 1 — Text Preprocessing (`nlp/preprocessor.py`)

```
Raw HTML text
  → Strip HTML tags          (<p>Hello</p> → "Hello")
  → Remove URLs              (https://... → "")
  → Remove @mentions/#tags
  → Lowercase
  → Remove non-alphabetic    ("$5bn deal!" → "bn deal")
  → Tokenise (NLTK Punkt)    ("bn deal" → ["bn", "deal"])
  → Remove stopwords         (NLTK list + custom domain words)
  → Remove short tokens      (len < 3)
  → Lemmatise (WordNet)      ("running" → "run", "companies" → "company")
  → Output: cleaned_text (string) + tokens (list)
```

**Why lemmatise?** Reduces vocabulary size so "invest", "investing", "invested" all map to "invest" — better for TF-IDF and LDA.

**Why two outputs?**
- `cleaned_text` → fed to sentiment analysers (they need readable sentences)
- `tokens` → fed to keyword/topic models (they need normalised bag-of-words)

---

### Step 2 — Sentiment Analysis (`nlp/sentiment.py`)

Two engines run in parallel:

#### VADER (Valence Aware Dictionary and sEntiment Reasoner)
- **Type:** Rule-based lexicon
- **Best for:** Short social-media text, headlines, Reddit posts
- **Handles:** Capitalisation ("GREAT"), punctuation ("!!!"), slang ("lol", "meh")
- **Output:** `compound` score in [−1, 1] + `pos`, `neu`, `neg` proportions
- **Label rule:**  compound ≥ 0.05 → positive | ≤ −0.05 → negative | else → neutral

#### TextBlob
- **Type:** Pattern-based (trained on movie reviews)
- **Best for:** Formal news prose with complete sentences
- **Output:** `polarity` [−1, 1] + `subjectivity` [0, 1]

**Why both?** VADER alone misreads formal text; TextBlob alone misreads slang. The VADER compound is used for labelling (it's more robust for mixed corpora), while TextBlob provides a cross-check signal shown in the UI.

---

### Step 3 — Keyword Extraction (`nlp/keywords.py`)

#### TF-IDF (Term Frequency–Inverse Document Frequency)
- **Formula:** `TF-IDF(t, d, D) = TF(t,d) × log(N / df(t))`
- **TF:** how often word `t` appears in document `d`
- **IDF:** penalises words common across all documents (e.g. "the", "said")
- **Result:** Words that are frequent in THIS article but rare globally = distinguishing keywords
- **Implementation:** `sklearn.TfidfVectorizer` fitted on the whole company corpus
- **Fallback (single doc):** RAKE — scores phrases by `degree / frequency` ratio

#### Named Entity Recognition (NER)
- Uses spaCy `en_core_web_sm`
- Extracts ORG, PERSON, GPE (location), PRODUCT entities
- Stored in `NLPResult.named_entities` for filtering/display

---

### Step 4 — Topic Modelling (`nlp/keywords.py → LDATopicModeller`)

**LDA (Latent Dirichlet Allocation)**

A generative probabilistic model that assumes:
1. Each **document** is a mixture of K latent topics
2. Each **topic** is a distribution over vocabulary words

**Training:**
- Input: all token strings for a company (corpus)
- `CountVectorizer` → document-term matrix (DTM)
- `LatentDirichletAllocation` (sklearn) fitted on DTM
- Outputs K topic vectors (each = word weights)

**Inference:**
- For each new mention: `lda.transform(doc)` → topic probability vector
- `argmax` → dominant topic index

**Hyperparameters:**
- `n_topics = 5` (configurable in `config.py`)
- `max_iter = 20`, `learning_method = 'online'` (incremental — scales to large corpora)

**Why LDA not BERTopic?** LDA is interpretable, runs on CPU, no GPU needed, and is a core NLP algorithm taught in university courses. BERTopic uses transformers for better clustering but requires more resources.

---

## Data Flow (End to End)

```
1. User adds "Microsoft" via UI
   → POST /api/companies/  → Company row created in DB

2. Scheduler fires (or user clicks "Scrape Now")
   → scrape_all_feeds_for_company()
       → feedparser.parse(rss_url)
       → keyword filter: "microsoft" in title/summary?
       → newspaper3k.Article(url).parse() → full body
       → INSERT INTO mentions

   → scrape_reddit_for_company()
       → praw.Reddit().subreddit("technology").search("microsoft")
       → INSERT INTO mentions

3. process_unprocessed_mentions()
   → For each unprocessed Mention:
       preprocessor.process(raw_text)         → cleaned_text, tokens
       sentiment_analyser.analyse(cleaned)    → SentimentResult
       tfidf_extractor.extract(token_str)     → keywords
       extract_named_entities(cleaned)        → entities
       lda_modeller.get_dominant_topic(...)   → topic_idx
       INSERT INTO nlp_results

4. Dashboard queries /api/analysis/{id}/...
   → Aggregated SQL queries on nlp_results
   → React renders charts
```

---

## Database Schema (Simplified)

```
companies          mentions              nlp_results
──────────         ────────────          ─────────────────────
id (PK)            id (PK)               id (PK)
name               company_id (FK)       mention_id (FK, unique)
keywords (JSON)    source_type           cleaned_text
rss_feeds (JSON)   source_name           tokens (JSON)
subreddits (JSON)  url (unique)          vader_compound
is_active          title                 vader_pos/neu/neg
                   raw_text              textblob_polarity
                   author                textblob_subjectivity
                   published_at          sentiment_label
                   is_processed          top_keywords (JSON)
                                         named_entities (JSON)
                                         dominant_topic
                                         topic_keywords (JSON)
```

---

## Key Libraries & Why Each Was Chosen

| Library | Role | Why |
|---------|------|-----|
| `feedparser` | RSS parsing | Handles RSS 1/2 + Atom; robust against malformed feeds |
| `praw` | Reddit API | Official Python wrapper; handles OAuth + rate limits |
| `newspaper3k` | Full article extraction | Removes boilerplate (nav/ads); extracts body text |
| `nltk` | Tokenisation, stopwords, lemmatisation | Standard academic NLP toolkit |
| `vaderSentiment` | Sentiment (social media) | Purpose-built for short informal text; no training needed |
| `textblob` | Sentiment (formal text) | Simple API; good on news prose |
| `scikit-learn` | TF-IDF + LDA | Battle-tested ML; no GPU needed |
| `rake-nltk` | Single-doc keywords | Fast fallback before corpus is large enough for TF-IDF |
| `spacy` | NER | State-of-art NER with small pre-trained model |
| `apscheduler` | Background jobs | Lightweight; integrates cleanly with FastAPI |
| `sqlalchemy` | ORM | Type-safe DB access; supports PostgreSQL |
| `fastapi` | REST API | Async, auto-docs (Swagger), Pydantic validation |
| `recharts` | Charts | Composable React charts; no external API |

---

## How to Run (Quick Start)

```bash
# 1. Database
createdb media_monitor

# 2. Backend
cd backend
cp .env.example .env        # fill in DB URL + Reddit credentials
pip install -r requirements.txt
python -m nltk.downloader punkt stopwords wordnet averaged_perceptron_tagger
python -m spacy download en_core_web_sm
uvicorn main:app --reload   # → http://localhost:8000/docs

# 3. Frontend
cd frontend
npm install
npm run dev                 # → http://localhost:3000
```

---

## Reddit API Setup (Free)
1. Go to https://www.reddit.com/prefs/apps
2. Click "Create app" → choose **script**
3. Copy `client_id` (under app name) and `client_secret` into `.env`
