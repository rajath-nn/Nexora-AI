# NEXORA AI — System Architecture

## 1. Application Architecture

NEXORA AI follows a layered modular architecture separating UI presentation, UI service adapters, core ML/NLP engines, and SQLite persistence:

- **Presentation Layer (`app.py`, `pages/1_*`–`5_*`)**: Streamlit multipage interface using shared dark-theme CSS (`src/ui/styles.py`), reusable KPI/header/chart components (`src/ui/components.py`), `@st.cache_data` for static CSV/JSON files, and `@st.cache_resource` for loaded `.joblib` models and assistant instances.
- **UI Service Layer (`src/ui/*_service.py`)**: Thin adapters (`recommendations_service.py`, `next_action_service.py`, `assistant_service.py`, `ab_testing_service.py`, `model_evaluation_service.py`) handling input validation, catalog enrichment, and safe error translation without duplicating ML logic.
- **Core Backend (`src/data/`, `src/models/`, `src/assistant/`, `src/utils/`)**: Pure-Python data pipelines, recommenders, evaluators, local NLP retrieval, and statistical A/B helpers.
- **Persistence Layer (`src/db/`)**: SQLite (`data/nexora.db`) with foreign-key enforcement (`PRAGMA foreign_keys = ON`), WAL mode, and parameterized queries for `experiments`, `ab_assignments`, `events`, `ab_outcomes`, and `model_runs`.

---

## 2. Data Pipeline Workflow

1. **Ingestion (`src/data/loader.py`)**: Reads `data/raw/Online Retail.xlsx` with string-typed `InvoiceNo` and `StockCode` and validates all 8 required UCI columns.
2. **Sequential Cleaning (`src/data/cleaner.py`)**: Filters rows sequentially (preventing double-counting in `cleaning_report.json`):
   - Missing `CustomerID` -> `C`-prefixed cancellations -> `Quantity <= 0` -> `UnitPrice <= 0` -> invalid `InvoiceDate` -> exact 6-column duplicates.
   - Retains `392,690` valid transactions from `541,909` raw rows.
3. **Feature Engineering (`src/data/feature_engineering.py`)**: Builds `products.csv` (`3,665` items), `customers.csv` (`4,338` customers), and `customer_product_interactions.csv` (`266,792` pairs).
4. **Synthetic Session Generation (`src/data/synthetic_sessions.py`)**: Generates `1,500` reproducible simulated sessions (`4,813` steps) with `SYN_CUST_XXXX` IDs and `is_synthetic=True` for Next-Best-Action demonstration.

---

## 3. Recommendation Workflow

1. **Chronological Split (`src/models/recommenders.py`)**: Sorts invoices by `InvoiceDate` and splits at the 80% invoice cutoff (`2011-10-27 14:22:00`), keeping whole invoices intact (`305,369` train / `87,321` test rows).
2. **Training-Only Model Fitting**:
   - **Popularity Baseline**: Ranked by `order_count`, `unique_customers`, and `total_quantity_sold`.
   - **Item-Based CF**: Sparse CSR matrix weighted by `log1p(purchase_frequency)` with sparse item-item cosine similarity.
   - **TruncatedSVD**: 50-component matrix factorization on the sparse training matrix.
   - **Content-Based**: `TfidfVectorizer` cosine similarity over normalized product descriptions.
   - **Hybrid**: Min-max normalizes component scores at inference time and combines them with weights `(cf=0.50, svd=0.30, content=0.20)`, excluding previously purchased items.
3. **Cold-Start Fallbacks**: Unseen customers fall back to TF-IDF item similarity (if a seed `StockCode` is supplied) or Popularity.

---

## 4. Next-Best-Action Workflow

1. **Session-Aware Split (`src/models/next_action.py`)**: Enforces `is_synthetic=True` on `synthetic_sessions.csv` and splits via `GroupShuffleSplit` grouped by `session_id` (`1,200` train / `300` test sessions) so no session spans both splits.
2. **Pipeline**: `SimpleImputer(strategy="median")` -> `StandardScaler()` -> `RandomForestClassifier(n_estimators=200, max_depth=12, class_weight="balanced")` over 8 numeric session-state features (`step_index`, `view_count`, `cart_count`, `previous_purchase_count`, `dwell_seconds`, `cart_size`, `price_ratio`, `session_duration`).
3. **Inference**: `predict_next_action()` validates inputs, returns predicted class, calibrated-free class probabilities across all 5 actions, confidence (`max(probs)`), and a suggested intervention.

---

## 5. AI Assistant Retrieval & Generation Workflow

1. **Catalog Retrieval (`src/assistant/retrieval.py`)**: `ProductRetriever` loads `products.csv` once and fits a deterministic `TfidfVectorizer` index. Optional `SentenceTransformer` (`all-MiniLM-L6-v2`) is lazy-loaded only if `use_semantic=True`, falling back to TF-IDF if unavailable.
2. **Grounded Generation (`src/assistant/chatbot.py`)**: `ShoppingAssistant.ask()` retrieves matching products, optionally fetches `HybridRecommender` suggestions for a `customer_id`, and either formats a deterministic catalog-grounded template (default) or invokes lazy-loaded `google/flan-t5-small` when `NEXORA_ENABLE_FLAN_T5=true`.
3. **Hallucination Guard**: `_is_grounded_output()` rejects unretrieved `StockCode`s, stock/availability claims, unverified prices, and mismatched descriptions, falling back to `_build_template_answer()`.

---

## 6. A/B Testing & Analytics Workflow

1. **Sticky Assignment (`src/utils/ab_testing.py`)**: `assign_customer_variant()` hashes `experiment_name:customer_id` with SHA-256 and persists assignments in `ab_assignments`.
2. **Atomic Funnel Logging**: `log_ab_event()` writes to `events` and `ab_outcomes` in a single SQLite transaction (`commit` on success, `rollback` on failure). `log_demo_ab_event()` enforces impression-first ordering.
3. **Statistical Analysis**: `compute_ab_metrics()` aggregates unique exposed/clicking/cart/purchasing customers and revenue filtered by `is_synthetic`, running a two-proportion z-test (or Fisher's exact test for small samples `< 30`) with 95% Wald confidence intervals.

---

## 7. Product Image Infrastructure & API Enrichment (`src/utils/product_images.py`)

1. **Storage & Registry**: Curated product thumbnails live under `data/product_images/images/` (16 bounded `≤ 400×400` WebP thumbnails) and are indexed by `data/product_images/product_image_mapping.csv` (`StockCode`, `image_filename`, `match_type`, `source`, `license`, `attribution`, `verified_status`). Sales statistics used to prioritize the top 100 products originate from historical UCI Online Retail transactions (December 2010–December 2011); see [PRODUCT_IMAGE_CATALOG_REPORT.md](PRODUCT_IMAGE_CATALOG_REPORT.md).
2. **Source, Licensing & Verification Semantics**: All curated images are sourced from Wikimedia Commons under documented open licenses (`CC0`, `Public domain`, `CC BY 2.0/2.5/4.0`, `CC BY-SA 4.0`) with author attribution recorded in the registry. Allowed `match_type` values are `exact_sku` and `category_fallback`; allowed `verified_status` values are `verified`, `pending`, and `rejected`. Only `verified` entries whose validated filename resolves strictly inside `data/product_images/images/` are served. Category-level fallbacks are never labeled as exact SKU photos.
3. **API Enrichment & Static Serving**: `src/api/dependencies.py` loads the mapping once at startup (`strict_duplicates=False`), and `src/api/main.py` mounts `data/product_images/images/` at `/product-images` alongside `/assets`. `enrich_products_with_images()` appends `image_url`, `image_alt`, `image_is_placeholder`, `image_attribution`, and `image_match_type` to:
   - `GET /api/dashboard/analytics` (`top_products`)
   - `GET /api/recommendations` (`recent_purchases`)
   - `POST /api/recommendations` (`recommendations`, preserving scores and ranking)
   - `POST /api/assistant/chat` (`retrieved_products` and `recommended_products`)
4. **Security & Placeholder Fallback**: `validate_image_filename()` and `resolve_safe_image_path()` reject `..`, directory separators, absolute paths, remote URIs, symlinks escaping `data/product_images/images/`, and non-whitelisted extensions (`.webp`, `.jpg`, `.jpeg`, `.png`). Unmapped, `pending`, `rejected`, or missing image files degrade gracefully to `frontend/assets/images/placeholder.svg` (`/assets/images/placeholder.svg`).
5. **Thumbnail Processing**: `create_product_thumbnail()` validates image integrity via Pillow (`verify()` then reopen), enforces `MAX_INPUT_IMAGE_PIXELS` (`4096 × 4096`) before EXIF orientation transposition, downscales to at most `400 × 400` without upscaling, and protects original source files.
6. **Known Coverage Limitations & Coverage Report** (placeholders excluded from coverage):
   - **Total catalog products (`data/processed/products.csv`)**: `3,665`
   - **Verified `exact_sku` images**: `0` (`0.00%` of catalog — 2010–2011 wholesale SKU photos are not scraped from proprietary sites)
   - **Verified `category_fallback` images**: `2,349` (`64.09%` of catalog; `99%` of audited top-100 products)
   - **Pending in registry**: `53` (remaining `3,565` catalog products are unmapped)
   - **Rejected in registry**: `0` (2 initial candidates failed visual inspection and were removed prior to registration; 13 questionable category matches were returned to `pending` and 1 crayons image was replaced with a verified alternative)
