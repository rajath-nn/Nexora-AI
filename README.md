# NEXORA AI — Next-Best-Action Recommendation Engine

**Predict. Personalize. Recommend. Optimize.**

NEXORA AI is an end-to-end, local-first AI-Powered Next-Best-Action (NBA) and Personalized Recommendation Engine built for academic demonstration in AI & Data Science (not a production e-commerce platform). Its primary web application uses a **FastAPI** backend and an **HTML5, CSS3, and Vanilla JavaScript (ES6+)** frontend with **Plotly.js** visualizations, **SQLite** persistence, classical collaborative filtering, matrix factorization, TF-IDF content retrieval, a synthetic-session Next-Best-Action classifier, a catalog-grounded local AI shopping assistant, and a curated product image registry with local WebP/SVG assets—without relying on paid external APIs. The multipage **Streamlit** app (`app.py`, `pages/`) is retained as the legacy reference interface.

---

## Project Objectives

1. **Data Engineering**: Ingest, validate, and clean historical e-commerce transactions from the UCI Online Retail dataset while keeping raw and processed datasets strictly separate.
2. **Personalized Recommendations**: Implement and compare Popularity, Item-Based Collaborative Filtering, `TruncatedSVD` Matrix Factorization, TF-IDF Content-Based Filtering, and a weighted Hybrid Recommender with cold-start fallbacks.
3. **Next-Best-Action Prediction**: Train a `RandomForestClassifier` exclusively on clearly labelled synthetic browsing sessions (`is_synthetic=True`) to estimate next session actions and suggest interventions.
4. **Local AI Shopping Assistant**: Provide catalog-grounded product discovery via TF-IDF (plus optional lazy-loaded `SentenceTransformer` and `google/flan-t5-small`) with strict anti-hallucination fallbacks.
5. **Persistent A/B Experimentation**: Track sticky variant assignments and funnel events (`impression`, `click`, `add_to_cart`, `purchase`) in SQLite with two-proportion significance testing.
6. **Rigorous Offline Evaluation**: Evaluate recommendation models using chronological invoice-level train/test splitting (`Precision@K`, `Recall@K`, `NDCG@K`) and classification models using session-grouped splits (`Accuracy`, `F1`, confusion matrix).

---

## Technology Stack

- **Language & Environment**: Python 3.12.7 (`.venv`)
- **Primary Web Stack**: FastAPI, Uvicorn, HTML5, CSS3, Vanilla JavaScript (ES6+), locally bundled Plotly.js
- **Legacy Reference UI**: Streamlit (retained as a development/reference fallback)
- **Data & Image Processing**: Pandas, NumPy, OpenPyXL, Pillow
- **Machine Learning & Statistics**: Scikit-learn (`TfidfVectorizer`, `TruncatedSVD`, `RandomForestClassifier`), SciPy (`scipy.sparse`, `scipy.stats`), Joblib
- **Local NLP / Optional LLM**: `sentence-transformers` (`all-MiniLM-L6-v2`), `transformers` + `torch` (`google/flan-t5-small`)
- **Persistence & Config**: SQLite (`sqlite3`), `python-dotenv`
- **Testing**: `pytest`

---

## Architecture Overview

```text
NEXORA_AI/
├── frontend/                           # Primary HTML5, CSS3 & Vanilla JS frontend
│   ├── index.html                      # Application shell & 6-view navigation
│   └── assets/
│       ├── css/                        # Modular design tokens & view stylesheets
│       ├── js/                         # ES6+ API client, safe DOM components, charts & views
│       └── images/                     # Local SVG placeholder (placeholder.svg)
├── app.py                              # Legacy Streamlit Home Dashboard (retained fallback)
├── pages/                              # Legacy Streamlit multipage views
│   ├── 1_Recommendations.py
│   ├── 2_Next_Best_Action.py
│   ├── 3_AI_Assistant.py
│   ├── 4_AB_Testing.py
│   └── 5_Model_Evaluation.py
├── src/
│   ├── config.py                       # Paths, RANDOM_SEED=42, .env settings
│   ├── api/                            # Primary FastAPI backend
│   │   ├── main.py                     # App entrypoint, CORS, static mounts & /favicon.ico
│   │   ├── dependencies.py             # Startup dataset, model & image-mapping cache
│   │   ├── schemas.py                  # Pydantic v2 request/response models
│   │   └── routers/                    # health, dashboard, recommendations, next_action, assistant, experiments, evaluation
│   ├── db/                             # SQLite schema (database.py) & CRUD (repository.py)
│   ├── data/                           # loader.py, cleaner.py, feature_engineering.py, synthetic_sessions.py
│   ├── models/                         # recommenders.py, next_action.py, metrics.py, evaluation.py
│   ├── assistant/                      # retrieval.py, chatbot.py
│   ├── utils/                          # ab_testing.py, io.py, product_images.py
│   └── ui/                             # Legacy/shared service adapters (*_service.py)
├── data/
│   ├── raw/                            # UCI Online Retail.xlsx (unmodified raw input, 2010–2011)
│   ├── processed/                      # Cleaned CSVs, synthetic sessions, evaluation JSON/CSVs
│   ├── product_images/                 # Curated WebP thumbnails (images/) & product_image_mapping.csv
│   └── nexora.db                       # SQLite database (events, experiments, assignments)
├── models/                             # Saved .joblib artifacts (hybrid, svd, next_action_rf)
├── docs/
│   ├── ARCHITECTURE.md                 # Detailed system & workflow architecture
│   ├── LIMITATIONS.md                  # Academic limitations & methodological disclosures
│   └── PRODUCT_IMAGE_CATALOG_REPORT.md # Top-100 audit & 16-image licensing/attribution registry
├── tests/                              # 115 collected pytest tests (114 passed, 1 skipped on Windows symlink permissions)
├── .env.example                        # Optional local AI configuration flags
└── requirements.txt                    # Python dependencies
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed component workflows and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for academic limitations.

---

## Premium Motion Layer (Frontend)

The vanilla-JS frontend (no build step) carries a dark-first premium motion system in `frontend/assets/js/premium-motion.js` + `frontend/assets/js/hero3d.js`, styled by `frontend/assets/css/premium-motion.css` (loaded last, layered over the Liquid Glass theme):

- **Three.js hero** (`hero3d.js`): additive particle commerce sphere (1,200 points, indigo→cyan→teal) with wireframe cores and an orbit ring on the Dashboard; mouse parallax, scroll-linked spin, pauses off-screen, single static frame under `prefers-reduced-motion`, fully disposed on route change.
- **GSAP + ScrollTrigger + Lenis** (lazy CDN, progressive enhancement): staggered blur/fade reveals for cards/charts as you scroll, smooth (buttery) scrolling, a gradient scroll-progress bar, and aurora-orb parallax. If the CDN is unreachable, an IntersectionObserver fallback provides the same reveals so content is never stuck hidden.
- **React-Bits-style effects** (ported to vanilla): BlurText page/hero titles, shiny gradient text, spotlight-border cards, subtle tilt on KPI/product cards, magnetic primary buttons, technique marquee, animated count-up metrics and meter fills.
- **Dark-first**: first visits open in the dark premium theme (saved Light/Dark/System preference always wins).

Everything respects `prefers-reduced-motion`, touch devices skip tilt/magnetic effects, and no API, route, or test contract changed.

---

## Setup & Installation

```powershell
# 1. Activate the existing Python 3.12.7 virtual environment
.\.venv\Scripts\Activate.ps1

# 2. (If setting up fresh) Install dependencies
pip install -r requirements.txt

# 3. Optional: copy .env.example to .env to configure local FLAN-T5 / embeddings
Copy-Item .env.example .env
```

---

## Dataset & Model Pipeline Commands

1. **Dataset**: Place `Online Retail.xlsx` (UCI Machine Learning Repository) in `data/raw/Online Retail.xlsx`.
2. **Initialize SQLite Database**:
   ```powershell
   .\.venv\Scripts\python.exe -m src.db.database
   ```
3. **Run Data Cleaning, Feature Engineering & Synthetic Session Generation**:
   ```powershell
   .\.venv\Scripts\python.exe -m src.data.loader
   ```
   Generates `transactions_clean.csv` (`392,690` rows), `products.csv` (`3,665` products), `customers.csv` (`4,338` customers), `customer_product_interactions.csv` (`266,792` pairs), `cleaning_report.json`, and `synthetic_sessions.csv` (`4,813` rows).
4. **Train & Evaluate Recommendation Models** (saves `models/hybrid_recommender.joblib` & `models/svd_recommender.joblib`):
   ```powershell
   .\.venv\Scripts\python.exe -m src.models.evaluation
   ```
5. **Train & Evaluate Next-Best-Action Classifier** (saves `models/next_action_rf.joblib`):
   ```powershell
   .\.venv\Scripts\python.exe -m src.models.next_action
   ```

---

## Running the Application & Tests

- **Start the Primary Web Application (FastAPI + HTML/CSS/JS)**:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --workers 1
  ```
  Then open `http://127.0.0.1:8000` in your browser. (`--workers 1` is recommended so the in-memory ML models and UCI datasets are loaded once per process.)
- **Legacy Streamlit Fallback Application**:
  ```powershell
  .\.venv\Scripts\streamlit.exe run app.py
  ```
- **Run the Complete Test Suite**:
  ```powershell
  .\.venv\Scripts\pytest.exe -v --basetemp=.pytest_cache/tmp
  ```

---

## Real vs. Synthetic Data Separation

- **Real UCI Data (`is_synthetic = False`, `real_uci`)**: `Online Retail.xlsx` contains historical completed purchase transactions (December 2010–December 2011) only—no views, dwell times, or cart events. Cancellations (`InvoiceNo` starting with `C`), non-positive quantities/prices, missing `CustomerID`s, and exact 6-column duplicates are excluded before building `transactions_clean.csv`, `products.csv`, `customers.csv`, and `customer_product_interactions.csv`. Historical prices and sales quantities do not represent live inventory or current retail pricing.
- **Synthetic Sessions (`is_synthetic = True`, `synthetic_sessions`)**: `src/data/synthetic_sessions.py` generates clearly labelled simulated browsing/cart sessions (`SYN_CUST_XXXX` IDs, `SYNTH_SXXXXXX` sessions, `is_synthetic=True`) solely to demonstrate and evaluate Next-Best-Action classification. Real and synthetic datasets, evaluation metrics, and SQLite `events` are never mixed.
- **Demonstration Scope**: NEXORA AI is an academic college-project demonstration and not a production e-commerce platform.

---

## Product Image Catalog & Coverage (Phase 9.3)

- **Registry & Storage**: `data/product_images/product_image_mapping.csv` indexes curated, openly licensed Wikimedia Commons images stored locally as bounded `≤ 400×400` WebP thumbnails in `data/product_images/images/` and served via `/product-images`.
- **Exact SKU vs. Category Fallback**: Proprietary 2010–2011 UCI wholesale product photos are never scraped. Verified entries are explicitly labeled `category_fallback` (`exact_sku`: `0`, `0.00%`; `category_fallback`: `2,349`, `64.09%` of the `3,665`-product catalog across `66` distinct Wikimedia Commons WebP thumbnails; `pending`: `1`; `rejected`: `0`). Unmapped, pending, or missing items fall back gracefully to `/assets/images/placeholder.svg` without affecting model scores or rankings. See [docs/PRODUCT_IMAGE_CATALOG_REPORT.md](docs/PRODUCT_IMAGE_CATALOG_REPORT.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
