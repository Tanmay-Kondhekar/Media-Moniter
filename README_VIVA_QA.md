# 🎓 NLP VIVA — Question & Answer Bank

> Covers general NLP theory + this project's context. Answers are concise — expand verbally.

---

## PART A — NLP Fundamentals

**Q1. What is NLP and what makes it hard?**
NLP is the field of making computers understand and generate human language. It's hard because language is ambiguous ("bank" = river bank or financial bank), context-dependent, full of sarcasm/idioms, and infinitely variable in grammar.

**Q2. What is tokenisation? What are its types?**
Splitting text into atomic units (tokens). Types:
- **Word tokenisation** — split on spaces/punctuation
- **Sentence tokenisation** — split into sentences (Punkt algorithm handles "Dr. Smith")
- **Subword tokenisation** — BPE, WordPiece (used in transformers) — handles unknown words
*In this project:* NLTK's `word_tokenize` (Punkt-based) is used.

**Q3. What is lemmatisation vs stemming?**
- **Stemming** — crude rule-based suffix removal. "running" → "run", "studies" → "studi" (may not be a real word). Fast but noisy. (Porter, Snowball stemmers)
- **Lemmatisation** — uses vocabulary + morphological analysis to return the dictionary base form. "better" → "good", "studies" → "study". Slower but accurate.
*In this project:* WordNetLemmatizer (NLTK) is used because accuracy matters more than speed for keyword quality.

**Q4. What are stopwords? Why remove them?**
High-frequency words carrying little semantic meaning: "the", "is", "and", "a". Removing them reduces noise, shrinks vocabulary, and makes TF-IDF/LDA focus on meaningful terms.
*In this project:* NLTK English stopwords + custom domain stopwords (e.g., "said", "report", "company").

**Q5. What is TF-IDF? Give the formula.**
Term Frequency–Inverse Document Frequency — a numerical statistic reflecting how important a word is to a document in a corpus.

`TF-IDF(t, d, D) = TF(t, d) × IDF(t, D)`
`TF(t,d) = count(t in d) / total_words(d)`
`IDF(t,D) = log(N / df(t))` where N = total docs, df(t) = docs containing t

High TF-IDF = word is frequent in this doc but rare globally → it's distinctive.
*In this project:* `sklearn.TfidfVectorizer` fitted on all mentions per company, then used to extract top keywords per article.

**Q6. What is sentiment analysis? What are its approaches?**
Classifying text's emotional tone (positive/neutral/negative).
- **Lexicon-based** — look words up in a sentiment dictionary (VADER, SentiWordNet). No training data needed.
- **ML-based** — train a classifier (Naive Bayes, SVM) on labelled data.
- **Deep learning** — fine-tuned transformers (BERT-based). State of art but needs GPU.
*In this project:* VADER (lexicon) + TextBlob (pattern) — both free, no training required.

**Q7. What is VADER and why is it suited for social media?**
Valence Aware Dictionary and sEntiment Reasoner. A rule-based model with a hand-crafted lexicon of ~7500 words with sentiment scores. Special rules handle:
- Capitalisation ("GREAT" > "great")
- Punctuation ("great!!!" > "great")
- Booster words ("very good" > "good")
- Negations ("not good")
- Slang ("lol", "meh", ":)")
Returns `compound` ∈ [−1, 1]. Standard thresholds: ≥0.05 positive, ≤−0.05 negative.

**Q8. What is TextBlob's approach to sentiment?**
Pattern-based — uses a pattern library where adjectives/adverbs have pre-assigned polarity and subjectivity scores. The sentence polarity is averaged across word scores with modifiers accounted for. Returns `polarity` [−1,1] and `subjectivity` [0,1] (0 = objective fact, 1 = personal opinion).

**Q9. What is topic modelling?**
Unsupervised technique to discover hidden thematic structure in a text corpus. Documents are modelled as mixtures of topics; topics are distributions over words. The model infers both without labelled data.

**Q10. Explain LDA (Latent Dirichlet Allocation).**
A generative probabilistic model:
- **Generative story:** To write a document, pick a topic mixture from Dirichlet(α); for each word, pick a topic from that mixture, then pick a word from Dirichlet(β) for that topic.
- **Inference (reverse):** Given observed documents, infer the latent topic-word and document-topic distributions.
- **Output:** K topics, each as a ranked word list. Each document gets a probability vector over topics.
- **Hyperparameters:** K (number of topics), α (document-topic sparsity), β (topic-word sparsity).
*In this project:* `sklearn.LatentDirichletAllocation`, K=5, online learning.

**Q11. What is RAKE (Rapid Automatic Keyword Extraction)?**
Unsupervised, single-document keyword extractor. Algorithm:
1. Split text into candidate phrases (split on stopwords and punctuation)
2. Score each word: `score = degree(w) / frequency(w)` — words co-occurring with many others score higher
3. Phrase score = sum of word scores
Fast, language-agnostic, no corpus needed. Used here as fallback before TF-IDF corpus is large enough.

**Q12. What is Named Entity Recognition (NER)?**
Identifying and classifying named entities in text: ORG (organisations), PERSON, GPE (geo-political entity = countries/cities), PRODUCT, DATE, etc.
*In this project:* spaCy `en_core_web_sm` — a CNN-based model trained on OntoNotes corpus.

**Q13. What is the bag-of-words (BoW) model?**
Represents text as an unordered set of word counts, ignoring grammar and word order. Simple but loses context ("not good" ≈ "good"). TF-IDF is a weighted BoW. LDA uses BoW (CountVectorizer DTM) as input.

**Q14. What is a Document-Term Matrix (DTM)?**
A matrix where rows = documents, columns = vocabulary words, values = word counts (or TF-IDF scores). Shape: [n_docs × vocab_size]. Very sparse (most entries are 0). Input to LDA and TF-IDF models.

**Q15. What is the difference between supervised and unsupervised NLP?**
- **Supervised:** Needs labelled training data. Examples: text classification, NER training, sentiment classification with labelled reviews.
- **Unsupervised:** No labels needed. Examples: LDA topic modelling, k-means clustering on TF-IDF vectors, word2vec embeddings.
*In this project:* VADER and TextBlob = unsupervised (lexicon-based). LDA = unsupervised. TF-IDF = unsupervised.

---

## PART B — Project-Specific Questions

**Q16. Walk me through the NLP pipeline in your project.**
1. **Preprocess** (preprocessor.py): HTML strip → URL remove → lowercase → non-alpha remove → NLTK tokenise → stopword removal → short token filter → WordNet lemmatise
2. **Sentiment** (sentiment.py): VADER on cleaned text → compound/pos/neu/neg scores; TextBlob → polarity/subjectivity; label assigned from VADER compound
3. **Keywords** (keywords.py): TF-IDF extractor on token string (or RAKE fallback) → top-N keywords with scores
4. **NER** (keywords.py): spaCy extracts ORG/PERSON/GPE entities from cleaned text
5. **Topics** (keywords.py): LDA modeller infers dominant topic index + top topic words
6. **Persist** (pipeline.py): All results stored in `nlp_results` table linked to the mention

**Q17. Why did you use both VADER and TextBlob instead of just one?**
VADER excels at informal, short social media text (Reddit posts) but can misread long formal news articles. TextBlob is calibrated for well-formed prose. Using both gives a cross-check signal — if both agree the sentiment is negative, we're more confident. VADER compound drives the final label since our corpus mixes both types.

**Q18. How do you handle the case where no TF-IDF model exists yet?**
RAKE is used as a single-document fallback. RAKE requires no corpus — it runs on one document by scoring candidate phrases based on word co-occurrence. Once enough mentions accumulate, `train_topic_model()` fits TF-IDF + LDA, and subsequent mentions use the corpus-level extractor.

**Q19. What are the thresholds for sentiment labels?**
Standard VADER thresholds:
- `compound ≥ 0.05` → **positive**
- `compound ≤ −0.05` → **negative**
- otherwise → **neutral**
These are configurable in `SentimentAnalyser.__init__()`.

**Q20. How does your system detect negative sentiment spikes (alerts)?**
The `/api/analysis/{id}/alerts` endpoint queries `nlp_results` where `vader_compound ≤ −0.5` (strongly negative, configurable). Results are sorted by compound score (most negative first). The threshold −0.5 was chosen because VADER's own documentation classifies compound ≤ −0.05 as negative and ≤ −0.5 as strongly negative.

**Q21. What preprocessing steps could hurt sentiment analysis and how do you handle it?**
Removing punctuation before VADER would lose "!!!" emphasis. Solution: run VADER on `cleaned_text` (which preserves sentence structure) NOT on the token list (which strips punctuation). Tokens are only used for TF-IDF and LDA.

**Q22. What are the limitations of LDA in your project?**
- Bag-of-words: loses word order and context ("not good" ≠ "good" distinction lost)
- Fixed K: must pre-specify number of topics
- Needs enough data: fewer than K documents → model fails
- Topics can be hard to interpret ("topic 3 = apple microsoft google" — what theme is that?)
- Alternative: BERTopic uses sentence embeddings so topics are more coherent, but needs GPU.

**Q23. How does the scheduler work and why is it important?**
APScheduler's `BackgroundScheduler` runs in a separate thread. Two jobs:
- **Scrape + NLP job:** every 30 minutes → fetches new articles/posts → runs NLP pipeline
- **LDA retraining:** every night at 2 AM → re-trains topic model on full corpus
Without scheduling, users would have to manually trigger scrapes. Automation makes it a real monitoring system.

**Q24. How do you avoid scraping duplicate articles?**
The `url` column in `mentions` has a `UNIQUE` constraint. When a scraper tries to insert an already-seen URL, PostgreSQL raises `IntegrityError`, which the scraper catches and rolls back silently.

**Q25. What is subjectivity in TextBlob and why is it useful?**
Subjectivity [0,1] measures how opinion-based vs fact-based text is. 0 = pure objective statement ("Microsoft reported $50bn revenue"), 1 = pure opinion ("Microsoft is absolutely amazing"). For a media monitor, high subjectivity + negative polarity = opinionated attack rather than factual reporting — a different kind of alert.

---

## PART C — Advanced / Trick Questions

**Q26. VADER gave a positive score but the article is actually negative. Why?**
Common causes: (a) The article quotes a positive statement within a negative context; (b) Sarcasm — "Oh great, another data breach" — VADER doesn't detect sarcasm; (c) Mixed sentiment article where positive phrases outweigh negative ones numerically. Solution: aspect-based sentiment analysis, which your project notes as an optional advanced feature.

**Q27. What is the difference between precision and recall in the context of sentiment classification?**
If you build a classifier to detect "negative" mentions:
- **Precision** = of all mentions flagged negative, how many were truly negative? (avoid false alarms)
- **Recall** = of all truly negative mentions, how many did we catch? (avoid missing crises)
For a media monitor, high recall is more important — missing a PR crisis is worse than a few false alerts.

**Q28. What is word2vec and how does it differ from TF-IDF?**
Word2vec learns dense vector representations where semantically similar words are close in vector space ("king" − "man" + "woman" ≈ "queen"). TF-IDF produces sparse vectors where each dimension is a vocabulary word. TF-IDF captures importance; word2vec captures meaning/relationships. This project uses TF-IDF (simpler, interpretable) — word2vec would enable semantic keyword grouping.

**Q29. What is transfer learning in NLP?**
Pre-train a large model (BERT, GPT) on a massive corpus to learn general language representations, then fine-tune on a small task-specific dataset. Instead of training from scratch (which needs huge data + compute), you reuse learned knowledge. Example: fine-tune BERT on 500 labelled news headlines for sentiment → outperforms VADER without millions of examples.

**Q30. If you had more time, what NLP improvements would you make?**
1. **Aspect-Based Sentiment Analysis (ABSA)** — sentiment per entity ("Microsoft's CEO" negative, "Microsoft's product" positive) rather than whole-document sentiment
2. **BERTopic** — transformer-based topic model, more coherent topics than LDA
3. **Fine-tuned BERT** for sentiment — more accurate than VADER on financial/tech news
4. **Zero-shot classification** (HuggingFace) — classify mentions into custom categories without labelled data
5. **Named entity linking** — link "MSFT", "Microsoft Corp", "Microsoft" to the same entity

---

*Good luck tomorrow! Remember: explain what each component does, why you chose it, and what the output means.*
