# 📡 Media Monitor — NLP Intelligence Dashboard

A full-stack web application that monitors company mentions across **news RSS feeds** and **Reddit**, runs an **NLP pipeline** (sentiment analysis, keyword extraction), and displays insights in a real-time dashboard.

> Built for a university **Natural Language Processing** subject.  
> Tech: **FastAPI + SQLite + React + Recharts + VADER + NLTK**

---

## 🗂️ Project Structure

```
media_monitor/
├── backend/
│   ├── main.py              ← FastAPI app (all API routes)
│   ├── database.py          ← SQLAlchemy ORM + SQLite setup
│   ├── nlp_pipeline.py      ← NLP: cleaning, tokenisation, VADER sentiment, keywords
│   ├── scrapers/
│   │   ├── rss_scraper.py   ← RSS/Atom feed scraper (Google News + 5 static feeds)
│   │   └── reddit_scraper.py← Reddit public JSON API scraper (no auth)
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── App.jsx           ← Root component + state management
    │   ├── components/
    │   │   ├── Header.jsx    ← Top bar with live clock
    │   │   ├── Sidebar.jsx   ← Company list + add form
    │   │   ├── Dashboard.jsx ← Analytics (charts, stats, sentiment)
    │   │   ├── MentionsTable.jsx ← Paginated mentions table
    │   │   └── WordCloud.jsx ← Keyword visualisation
    │   └── index.css         ← Global dark theme CSS
    └── package.json
```

---

## ⚡ Quick Start

### 1. Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --port 8000
```

The API will be live at **http://localhost:8000**  
Interactive docs at **http://localhost:8000/docs**

### 2. Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start React dev server
npm start
```

The dashboard opens at **http://localhost:3000**

---

## 🔧 Usage

1. **Add a company** in the sidebar (e.g., "Microsoft") with optional keywords (e.g., "MSFT,Azure,Copilot")
2. Click **↻ Scrape Now** to collect mentions immediately
3. View the dashboard: sentiment charts, mention trends, keyword cloud, mentions table
4. The scheduler auto-scrapes every **30 minutes** in the background

---

## 🧠 NLP Pipeline (Educational Notes)

Located in `backend/nlp_pipeline.py`:

### Step 1 — Text Cleaning
Removes URLs, HTML tags, @mentions, #hashtags, punctuation, and extra whitespace using **regex**.

### Step 2 — Tokenisation + Stopword Removal
Uses **NLTK** `word_tokenize` and the English stopwords corpus to extract meaningful tokens only.

### Step 3 — Sentiment Analysis (VADER)
**VADER (Valence Aware Dictionary and sEntiment Reasoner)** by Hutto & Gilbert (2014) is applied to the *original* text (preserving caps, punctuation, emoji for context).

Returns:
- `compound` score: −1.0 (most negative) to +1.0 (most positive)
- `pos`, `neu`, `neg` scores
- Label: `positive` (≥0.05), `negative` (≤−0.05), `neutral` (between)

### Step 4 — Keyword Extraction
Top-N most frequent meaningful tokens after stopword removal. Simple frequency-based approach — can be upgraded to **TF-IDF** or **KeyBERT** for a stronger result.

---

## 📡 Data Sources

| Source | Method | Auth needed? |
|--------|--------|-------------|
| Google News RSS | `feedparser` + query URL | No |
| Reuters / BBC / TechCrunch / HN | `feedparser` static feeds | No |
| Reddit (r/technology, r/stocks etc.) | Reddit public `.json` API | No |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `POST` | `/api/companies` | Add company to monitor |
| `GET` | `/api/companies` | List all companies |
| `DELETE` | `/api/companies/{id}` | Remove company |
| `POST` | `/api/scrape/{id}` | Trigger manual scrape |
| `GET` | `/api/mentions` | Get mentions (filterable) |
| `GET` | `/api/analytics/{id}` | Sentiment analytics + time-series |
| `GET` | `/api/keywords/{id}` | Top keywords |

---

## 🚀 Possible Extensions (Prototype → Full System)

- [ ] **Hugging Face Transformers** for better sentiment (e.g., `distilbert-base-uncased-finetuned-sst-2-english`)
- [ ] **BERTopic** or **LDA** for topic modelling
- [ ] **KeyBERT** for semantic keyword extraction
- [ ] **Twitter/X** via `snscrape` or Apify
- [ ] **Alert system** — email/Slack when negative spike detected
- [ ] **Export CSV** of mentions and analytics
- [ ] **TF-IDF** keyword scoring across the corpus
- [ ] **Named Entity Recognition** (spaCy) to auto-detect company aliases

---

## 📚 Libraries & Credits

- **FastAPI** — modern Python web framework
- **VADER** — rule-based sentiment analysis (Hutto & Gilbert, 2014)
- **NLTK** — tokenisation, stopwords
- **feedparser** — RSS/Atom parsing
- **SQLAlchemy** — ORM + SQLite
- **APScheduler** — background job scheduling
- **React + Recharts** — frontend dashboard
