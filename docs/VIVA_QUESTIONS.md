# NEXORA AI — Project Review & Viva Preparation Guide

This guide maps where the **AI Shopping Assistant** lives across the codebase and compiles the key technical, ML, system-design, security, frontend, and methodology questions examiners typically ask during a project review or viva, with concise, codebase-verified answers.

---

## Part 1: Where the Chat Assistant Lives in the Project

| Layer | Exact File | Responsibility |
|---|---|---|
| **Frontend View (Primary Web UI)** | `frontend/assets/js/views/assistant.js` | Renders the `#assistant` workspace: settings rail (Guest / Catalog / Custom ID, Top-K `3/5/10`, Semantic Search, Local FLAN-T5, Clear Chat), message stream (`#nx-ast-stream`), compact `.nx-ast-product-row` results, metadata badges (`llm_used`, `fallback_used`, `retrieval_method`), `appState.assistantMessages` persistence, and `chatGeneration` race protection. |
| **Frontend Styling** | `frontend/assets/css/assistant.css` | Two-column workspace (`.nx-ast-workspace`), collapsible `<details>` rail on tablet/mobile (`<= 1024px`), message bubbles, and compact product rows with Light/Dark theme tokens. |
| **Frontend API Client & State** | `frontend/assets/js/api.js` (`assistantChat`), `frontend/assets/js/state.js` (`appState.assistantMessages`) | Sends `POST /api/assistant/chat` (30s timeout) and stores conversation history across route changes. |
| **FastAPI Router** | `src/api/routers/assistant.py` | Exposes `POST /api/assistant/chat`, initializes/caches the assistant via `get_or_create_assistant()`, enriches `retrieved_products` and `recommended_products` with product images, sanitizes JSON (`sanitize_json_value`), and returns `catalog_disclaimer` + `example_questions`. |
| **Request Validation Schema** | `src/api/schemas.py` (`AssistantChatRequest`) | Validates `question` (1–1000 chars, stripped non-empty), `customer_id`, `top_k` (`1..20`, default `5`), `use_semantic`, and `enable_llm`. |
| **Resource Caching / Thread Safety** | `src/api/dependencies.py` (`get_or_create_assistant`) | Thread-safe caching (`assistant_lock`) of `ShoppingAssistant` instances keyed by `(use_semantic, enable_llm)`. |
| **UI Service Adapter** | `src/ui/assistant_service.py` | `create_shopping_assistant()`, `process_assistant_query()`, `classify_recommendation_type()` (personalized vs. `cold_start_popularity` vs. `cold_start_content`), and `avg_unit_price` catalog enrichment. |
| **Core Assistant & Guardrails** | `src/assistant/chatbot.py` (`ShoppingAssistant`) | Intent classification (`greeting`, `top_sold`, `general_catalog`, `product_search`), `HybridRecommender` integration, lazy `google/flan-t5-small` loading, deterministic template builder (`_build_template_answer`), and hallucination/grounding validator (`_is_grounded_output`). |
| **Catalog Retrieval Engine** | `src/assistant/retrieval.py` (`ProductRetriever`) | Loads `data/processed/products.csv`, builds deterministic `TfidfVectorizer(stop_words="english", max_features=5000)` index, and optionally lazy-loads `SentenceTransformer` (`all-MiniLM-L6-v2`) for `0.5 * tfidf + 0.5 * semantic` scoring. |
| **Legacy Streamlit Page** | `pages/3_AI_Assistant.py` | Retained legacy Streamlit chat interface calling the same `src/ui/assistant_service.py` layer. |
| **Assistant Tests** | `tests/test_retrieval.py`, `tests/test_chatbot.py`, `tests/test_ai_assistant_page.py`, `tests/test_phase1043_assistant.py` | Unit, grounding, service, API, and frontend contract tests. |

---

## Part 2: Viva Questions & Codebase-Verified Answers

### Section A — Project Overview & System Architecture

**Q1. What is NEXORA AI and what problem does it solve?**
- NEXORA AI is an AI-Powered Next-Best-Action and Personalized Product Recommendation platform built on historical retail transactions (`UCI Online Retail`, Dec 2010 – Dec 2011) alongside synthetic session telemetry for sequential action prediction and SQLite-backed A/B experimentation.
- It unifies six workspaces: **Executive Overview (`#dashboard`)**, **Product Recommendations (`#recommendations`)**, **Next-Best-Action Predictor (`#next-action`)**, **AI Shopping Assistant (`#assistant`)**, **A/B Testing (`#ab-testing`)**, and **Model Evaluation (`#evaluation`)**.

**Q2. Why did you migrate from Streamlit to a FastAPI + Vanilla JS architecture while keeping Streamlit?**
- **Performance & control:** FastAPI loads datasets and `.joblib` models once during server startup (`lifespan` in `src/api/main.py` via `load_app_resources()`), avoiding Streamlit full-script reruns on every interaction.
- **UI quality & responsiveness:** Vanilla HTML5/CSS3/ES Modules enable a custom design-token system (Light/Dark/System), responsive mobile drawer accessibility, and targeted DOM updates without heavy framework dependencies.
- **Layered separation:** Both frontends share the exact same `src/ui/*_service.py` and `src/models/` core logic, guaranteeing ML parity while preserving the legacy Streamlit app (`app.py`, `pages/`).

**Q3. How does the FastAPI backend prevent crashes or slow cold-starts per request?**
- In `src/api/main.py`, `lifespan` initializes `app.state.resources = load_app_resources()` once at startup.
- Heavy optional NLP models (`SentenceTransformer` `all-MiniLM-L6-v2` and `google/flan-t5-small`) are **lazy-loaded** only if requested (`use_semantic=True` or `enable_llm=True`) and cached in `AppResources.assistants` behind a `threading.Lock`.

---

### Section B — Data Engineering & Historical vs. Synthetic Separation

**Q4. Explain your UCI dataset cleaning pipeline. Why are steps sequential?**
- Implemented in `src/data/loader.py` and `src/data/cleaner.py`.
- Sequential filtering ensures exact, non-overlapping exclusion counts in `cleaning_report.json` (no double counting):
  1. Missing `CustomerID` (`135,080` rows removed)
  2. Cancelled invoices starting with `'C'` (`8,905` rows)
  3. Non-positive `Quantity <= 0`
  4. Non-positive `UnitPrice <= 0` (`40` rows)
  5. Invalid `InvoiceDate`
  6. Exact 6-column duplicates (`5,194` rows)
- From `541,909` raw rows, **`392,690` clean transactions** remain across **`4,338` customers**, **`3,665` products**, and **`18,532` invoices** (`266,792` customer-product pairs).

**Q5. Why does the project use synthetic sessions for Next-Best-Action, and how do you prevent data contamination?**
- The UCI Online Retail dataset only records completed invoices—it contains **no browsing, product-view, dwell-time, or cart-addition telemetry**.
- `src/data/synthetic_sessions.py` generates `1,500` reproducible synthetic sessions (`4,813` steps) tagged with `SYN_CUST_XXXX` IDs and `is_synthetic=True`.
- **Strict separation:** `src/models/next_action.py` enforces `is_synthetic=True` before training; SQLite `events` requires an `is_synthetic` flag (`0` or `1`); and `#evaluation` keeps Real UCI metrics and Synthetic Session metrics in strictly separate sections with explicit disclosures.

---

### Section C — Recommendation Algorithms & Evaluation

**Q6. How do the 5 recommendation models work, and how does the Hybrid model combine them?**
Implemented in `src/models/recommenders.py`:
1. **Popularity Baseline:** Ranks products by `order_count`, `unique_customers`, and `total_quantity_sold`.
2. **Item-Based Collaborative Filtering (ItemCF):** Builds a sparse CSR customer-product matrix weighted by `log1p(purchase_frequency)` and computes sparse item-item cosine similarity.
3. **TruncatedSVD:** 50-component matrix factorization on the sparse training interaction matrix.
4. **Content-Based:** `TfidfVectorizer` cosine similarity over normalized product descriptions.
5. **Hybrid Recommender:** Min-max normalizes component scores at inference time and blends them with fixed weights **`cf=0.50, svd=0.30, content=0.20`**, excluding items already purchased by the customer in training.

**Q7. Why did you use a chronological invoice split instead of a random train-test split?**
- A random split leaks future purchase patterns into the past and can split line items from the **same invoice** across both train and test sets.
- `chronological_train_test_split()` sorts invoices by `InvoiceDate` and splits at the 80% invoice cutoff (`2011-10-27 14:22:00`), keeping whole invoices intact (`305,369` train rows / `87,321` test rows).

**Q8. Explain the evaluation metrics (`Precision@10`, `Recall@10`, `NDCG@10`) and why `1,915` customers were evaluated.**
- From `src/models/evaluation.py` and `data/processed/recommendation_evaluation_report.json`:
  - Total unique customers in the test window: **`2,005`**.
  - Because all recommenders exclude previously bought training items (`seen_train`), **`90` customers** who bought *only* previously seen items have zero novel relevant items (`test_items - seen_train = ∅`) and are excluded from novel-item ranking averages (`excluded_customers_no_new_items = 90`).
  - The remaining **`1,915` eligible customers** (`1,512` warm-start + `403` cold-start) are evaluated.
- **Best Model (`Hybrid`, `K=10`):** `NDCG@10 = 0.0877`, `Precision@10 = 0.0717`, `Recall@10 = 0.0495` (outperforming TruncatedSVD `0.0750`, ContentBased `0.0568`, ItemCF `0.0564`, and Popularity `0.0423`).
- `NDCG@10` rewards putting relevant items **higher** in the top-10 list using logarithmic rank discounting, unlike `Precision@10` or `Recall@10`.

**Q9. How do you handle the cold-start problem?**
- If a `customer_id` has no training interaction history (`NEW_CUST_001` or one of the `403` unseen test users):
  - **With a `seed_stock_code`:** Falls back to Content-Based TF-IDF similarity (`Cold-start fallback: Content similarity`).
  - **Without a seed product:** Falls back to the Popularity Baseline (`Cold-start fallback: Popularity`).
- Both UI and API label fallback responses transparently (`is_fallback: true`).

---

### Section D — Next-Best-Action Predictor

**Q10. How is the Next-Best-Action model trained, and why was `GroupShuffleSplit` used?**
- Implemented in `src/models/next_action.py`.
- Splits `synthetic_sessions.csv` via `GroupShuffleSplit` grouped by `session_id` (`1,200` train / `300` test sessions) so steps from the same browsing session never leak across train and test sets.
- Uses an sklearn `Pipeline`: `SimpleImputer(strategy="median")` → `StandardScaler()` → `RandomForestClassifier(n_estimators=200, max_depth=12, class_weight="balanced")` over 8 numeric session features (`step_index`, `view_count`, `cart_count`, `previous_purchase_count`, `dwell_seconds`, `cart_size`, `price_ratio`, `session_duration`).
- **Metrics:** Achieves `0.2649` accuracy (`0.2492` macro F1) vs. a `0.2410` majority-class baseline (`VIEW_PRODUCT`), reflecting the stochastic nature of the synthetic generator.

---

### Section E — AI Shopping Assistant (Retrieval, LLM & Grounding)

**Q11. Walk through the end-to-end flow when a user sends a message in the AI Shopping Assistant.**
1. User submits a query in `frontend/assets/js/views/assistant.js` → calls `POST /api/assistant/chat` (`question`, `customer_id`, `top_k`, `use_semantic`, `enable_llm`).
2. `src/api/routers/assistant.py` gets/caches a `ShoppingAssistant` instance and calls `process_assistant_query()`.
3. `ShoppingAssistant._classify_intent()` routes between `greeting`, `top_sold` / `general_catalog` (direct catalog popularity sort), and `product_search`.
4. `ProductRetriever.search()` computes `TfidfVectorizer` cosine similarity over `products.csv`. If `use_semantic=True`, `all-MiniLM-L6-v2` embeddings are blended as `0.5 * tfidf_scores + 0.5 * sem_scores` (`hybrid_tfidf_semantic`).
5. If a `customer_id` is given, `HybridRecommender.recommend()` fetches personalized (or cold-start fallback using `retrieved[0]["StockCode"]` as seed) suggestions.
6. Response generation uses deterministic catalog-grounded templates by default, or `google/flan-t5-small` if `enable_llm=True`.
7. Router enriches products with curated image metadata (`enrich_products_with_images`) and returns sanitized JSON.

**Q12. How do you prevent LLM hallucinations in the Shopping Assistant?**
- `ShoppingAssistant._is_grounded_output()` (`src/assistant/chatbot.py` lines 130–202) acts as a strict verification gate before returning any FLAN-T5 output:
  1. **Code verification:** Extracts bracketed `[CODE]` and 5-digit `StockCode`s and rejects any code not present in `retrieved + recommended`.
  2. **Claim blocking:** Rejects forbidden live/unverified phrases (`"in stock"`, `"out of stock"`, `"available"`, `"inventory"`, `"units left"`, `"best seller"`, etc.).
  3. **Price verification:** If `£` or `$` appears, verifies every currency figure matches an `avg_unit_price` in the retrieved context within `0.01` AND requires `"historical"` in the text.
  4. **Description matching:** Requires at least one exact catalog `Description` match and rejects mismatched descriptions for cited codes.
- If any check fails (or model loading fails/times out), it transparently falls back to `_build_template_answer()` with `llm_used: false, fallback_used: true`.

---

### Section F — A/B Testing & SQLite Persistence

**Q13. How does your A/B testing system ensure sticky assignment and statistical validity?**
- **Deterministic Sticky Bucketing (`src/utils/ab_testing.py`):** Hashes `experiment_name:customer_id` via **SHA-256** and maps consistently to a variant, persisting the assignment in `ab_assignments` (`PRIMARY KEY (customer_id, experiment_name)`).
- **Atomic Funnel Logging:** `log_ab_event()` records to `events` and `ab_outcomes` inside a single SQLite transaction (`commit` / `rollback`), enforcing impression-first ordering in demo mode.
- **Hypothesis Testing (`compute_ab_metrics`):** Uses a **two-proportion z-test** for larger samples and **Fisher's exact test** when sample sizes are `< 30`, with 95% Wald confidence intervals.

**Q14. How is SQLite configured for integrity and concurrency?**
- `src/db/database.py` defines 5 normalized tables (`experiments`, `ab_assignments`, `events`, `ab_outcomes`, `model_runs`) with indexes and cascading/nulling foreign keys.
- Every connection enables `PRAGMA foreign_keys = ON;` and `PRAGMA journal_mode = WAL;` (Write-Ahead Logging) with a 30s busy timeout and deterministic cleanup via `managed_connection()`.

---

### Section G — Security, Product Images, Frontend & Accessibility

**Q15. How did you handle product images securely without scraping proprietary sites?**
- Implemented in `src/utils/product_images.py`.
- Stores 16 curated open-license WebP thumbnails (from Wikimedia Commons under CC0/CC-BY/PD) under `data/product_images/images/`, indexed by `data/product_images/product_image_mapping.csv` (`47` verified `category_fallback` mappings, `0` unverified claims of `exact_sku`).
- **Security checks:** `validate_image_filename()` and `resolve_safe_image_path()` reject `..`, slashes, absolute paths, remote URLs, symlinks escaping `images/`, and extensions outside `.webp/.jpg/.jpeg/.png`; Pillow checks `MAX_INPUT_IMAGE_PIXELS` (`4096×4096`) before EXIF transpose and downscales cleanly to `<= 400×400`.
- On the frontend, `resolveSafeImageUrl()` in `components.js` rejects `http:`, `https:`, `data:`, `javascript:`, `file:`, and `..`, degrading safely to `/assets/images/placeholder.svg`.

**Q16. How did you protect the frontend against XSS, race conditions, and memory leaks?**
- **XSS Prevention:** Zero `.innerHTML` anywhere in `frontend/assets/js/`—all DOM nodes use `document.createElement` + `.textContent` via `el()` in `components.js`.
- **Race Conditions:**
  - `recommendations.js` uses `profileRequestSeq` and `recRequestSeq` (`reqId`) + `.isConnected` guards so out-of-order responses never overwrite newer selections.
  - `assistant.js` uses `chatGeneration` + `isSending` + `.isConnected` guards so clicking **Clear Chat** cancels pending appends.
- **Chart Memory Safety:** `charts.js` disconnects previous `ResizeObserver`s before re-plotting and purges all Plotly instances + observers inside `cleanupCharts()` on every route transition (`router.js`).

**Q17. What accessibility (WCAG) and responsive engineering practices were implemented?**
- **WCAG AA Contrast:** Corrected dark primary buttons (`#5b53d6`, `5.75:1`, hover `#4e46c8`, `6.92:1`) and light muted text (`#59606d`, `5.58:1`) in `variables.css`.
- **Keyboard & Screen Readers:** Mobile drawer focus management moves focus to `#nx-main` (`preventScroll: true`) *before* applying `aria-hidden="true"` and `inert` to `#nx-sidebar`; uses `aria-pressed` on mode/theme buttons, `role="log"` + `aria-live="polite"` in `#assistant`, and semantic `<details>` disclosures.
- **Responsive Breakpoints:** Tested with `0px` horizontal overflow (`scrollWidth <= innerWidth`) across `1440×900`, `1280×800`, `1024×768`, `768×1024`, `540×900`, and `390×844` in Light and Dark themes.

---

### Section H — Honest Limitations (Crucial Viva Talking Points)

If an examiner asks *"What are the limitations of your project?"*, cite these directly from `docs/LIMITATIONS.md`:
1. **Offline vs. Online Lift:** `NDCG@10 = 0.0877` measures historical novel-item ranking—it does **not** prove real-world revenue or conversion lift without a live randomized A/B test.
2. **Synthetic Browsing Telemetry:** Next-Best-Action and demo A/B events use simulated data (`is_synthetic=True`) because UCI Online Retail lacks clickstream logs.
3. **Lightweight Local LLM:** `google/flan-t5-small` (~300 MB) is CPU-bound (first-time loading can hit the 30s frontend timeout) and less capable than cloud LLMs, which is why the deterministic catalog-grounded template fallback exists.
4. **Partial Product Image Coverage:** `2,349` of `3,665` catalog products (`64.09%`, `99%` of top-100) have curated category-fallback thumbnails; the rest display the safe SVG placeholder.

4. **Partial Product Image Coverage:** `2,349` of `3,665` catalog products (`64.09%`, `99%` of top-100) have curated category-fallback thumbnails; the rest display the safe SVG placeholder.

---

## Part 3: Formulas, Vector Databases, LLMs & Conceptual Questions (Outside the Repo)

Examiners often go beyond what is written in your files to test underlying ML, NLP, LLM, and statistical fundamentals. Below are the exact formulas and conceptual questions most likely to come up, connected back to NEXORA AI.

---

### Section I — Mathematical Formulas (Classification, Ranking, Regression & NLP)

**Q18. Write the formulas for Accuracy, Precision, Recall, and F1-Score.**
Using confusion-matrix counts — True Positives ($TP$), False Positives ($FP$), True Negatives ($TN$), False Negatives ($FN$):

- **Accuracy** (overall correctness; misleading under heavy class imbalance):
  $$\text{Accuracy} = \frac{TP + TN}{TP + TN + FP + FN}$$
- **Precision** (of all items predicted positive, how many are actually positive? Minimizes *false alarms*):
  $$\text{Precision} = \frac{TP}{TP + FP}$$
- **Recall / Sensitivity** (of all actual positives, how many did the model catch? Minimizes *missed detections*):
  $$\text{Recall} = \frac{TP}{TP + FN}$$
- **F1-Score** (harmonic mean of Precision and Recall; penalizes extreme imbalance between them):
  $$\text{F1} = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}} = \frac{2TP}{2TP + FP + FN}$$
- **Macro F1 vs. Weighted F1:** Macro F1 averages F1 equally across all classes regardless of class frequency (so rare actions like `PURCHASE` carry equal weight to `VIEW_PRODUCT` in Next-Best-Action, giving `0.2492` macro F1 vs. `0.2649` accuracy). Weighted F1 weights each class by its support count.

**Q19. Write the exact ranking formulas used in your recommender evaluation (`Precision@K`, `Recall@K`, `NDCG@K`).**
As implemented in `src/models/metrics.py` for top-$K$ deduplicated recommendations $R_{1:K}$ and novel ground-truth set $G$:

- **$\text{Precision}@K$** (fraction of the top-$K$ recommended slots that are relevant):
  $$\text{Precision}@K = \frac{|R_{1:K} \cap G|}{K}$$
- **$\text{Recall}@K$** (fraction of the user's relevant held-out items captured in top-$K$):
  $$\text{Recall}@K = \frac{|R_{1:K} \cap G|}{|G|}$$
- **$\text{DCG}@K$ & $\text{NDCG}@K$** (Normalized Discounted Cumulative Gain with binary relevance $rel_i \in \{0, 1\}$ at 1-based rank $i = 1, \dots, K$):
  $$\text{DCG}@K = \sum_{i=1}^{K} \frac{rel_i}{\log_2(i + 1)}, \qquad \text{IDCG}@K = \sum_{i=1}^{\min(|G|, K)} \frac{1}{\log_2(i + 1)}, \qquad \text{NDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$
  *Why NDCG?* Precision@K and Recall@K treat a hit at rank 1 and rank 10 identically, whereas $\text{NDCG}@K$ gives higher credit when relevant items appear at the top (rank 1 has weight $1/\log_2 2 = 1.0$, rank 10 has $1/\log_2 11 \approx 0.289$).

**Q20. Write the formulas for MAE and RMSE (used in your TruncatedSVD reconstruction error).**
From `src/models/metrics.py`:
$$\text{MAE} = \frac{1}{n}\sum_{i=1}^{n}|y_i - \hat{y}_i|, \qquad \text{RMSE} = \sqrt{\frac{1}{n}\sum_{i=1}^{n}(y_i - \hat{y}_i)^2}$$
- **Difference:** RMSE squares errors before averaging, so it penalizes **large outliers** much more heavily than MAE (`RMSE = 0.5911` vs. `MAE = 0.5427` in `recommendation_evaluation_report.json`).

**Q21. Explain TF-IDF and Cosine Similarity mathematically.**
- **TF-IDF** (Term Frequency–Inverse Document Frequency, used in both Content-Based recommendations and `ProductRetriever`):
  $$\text{TF-IDF}(t, d) = \text{TF}(t, d) \times \log\left(\frac{1 + N}{1 + \text{df}(t)}\right) + 1$$
  *(Common words like `"set"` or `"vintage"` that appear in many product descriptions get down-weighted; rare descriptive words like `"cakestand"` or `"lantern"` get higher weight.)*
- **Cosine Similarity** between two vectors $\mathbf{a}$ and $\mathbf{b}$:
  $$\cos(\theta) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\| \, \|\mathbf{b}\|}$$
  *Why Cosine instead of Euclidean distance?* Cosine measures **angle (directional semantic overlap)** rather than magnitude, so a 3-word product title and an 8-word description match fairly regardless of length. When vectors are L2-normalized ($\|\mathbf{a}\| = \|\mathbf{b}\| = 1$, as in `ProductRetriever`), cosine similarity simplifies directly to the dot product $\mathbf{a} \cdot \mathbf{b}$.

---

### Section J — Vector Databases & Embeddings (Outside-the-Repo Questions)

**Q22. What is a Vector Database, and what are the different types of Vector Databases?**
A **Vector Database** stores high-dimensional dense numerical embeddings (produced by models like `all-MiniLM-L6-v2` into 384-D vectors) along with metadata, and uses **Approximate Nearest Neighbor (ANN)** indexes for fast similarity search at scale.

**Main Categories / Types of Vector Stores:**
1. **In-Memory Vector Search Libraries (Libraries, not full DB servers):**
   - **FAISS** (Meta), **Annoy** (Spotify), **hnswlib**, **ScaNN** (Google).
   - *Pros:* Blazing fast C++/SIMD speed, zero external server. *Cons:* No built-in CRUD persistence, metadata filtering, replication, or horizontal sharding.
2. **Dedicated / Native Vector Databases:**
   - **Milvus**, **Qdrant**, **Pinecone** (managed SaaS), **Weaviate**, **ChromaDB**.
   - *Pros:* Built specifically for vector indexing + metadata filtering, persistence, hybrid sparse+dense search, and distributed scaling to millions/billions of vectors.
3. **Traditional SQL / NoSQL / Search Engines with Vector Extensions:**
   - **pgvector** (PostgreSQL extension), **Redis Stack (RediSearch)**, **Elasticsearch / OpenSearch**, **MongoDB Atlas Vector Search**.
   - *Pros:* Keeps relational/transactional ACID data and vectors in one database (no sync lag).

**Q23. What indexing algorithms do Vector Databases use internally?**
- **Flat / Brute-Force (`IndexFlatIP` / `IndexFlatL2`):** Exact comparison with every vector ($O(N \cdot d)$). 100% recall; ideal under ~50k vectors.
- **HNSW (Hierarchical Navigable Small World):** Multi-layer proximity graph; very fast sub-millisecond queries and high recall (~95–99%), higher RAM footprint.
- **IVF (Inverted File Index):** Partitions vector space into $k$-means clusters (Voronoi cells) and searches only the nearest `nprobe` clusters.
- **PQ (Product Quantization):** Compresses high-dimensional vectors into compact sub-vector codes to cut RAM usage by 4x–32x with minor recall trade-off.

**Q24. Why did NEXORA AI use in-memory `numpy` matrix multiplication instead of Pinecone, Milvus, or FAISS?**
- `products.csv` contains **`3,665` products**. At 384 dimensions (`float32`), the entire embedding matrix (`3665 × 384 × 4` bytes) is only **~5.4 MB** in RAM.
- Exact matrix dot product (`self._semantic_embeddings @ q_emb[0]`) executes in sub-millisecond time with **100% exact recall** (no ANN approximation error), zero external cloud/DB cost, and easy hybrid blending (`0.5 * tfidf + 0.5 * semantic`). If the catalog scaled to **1M+ SKUs**, migrating to **Qdrant**, **Milvus**, or **pgvector** with **HNSW** indexing would be the natural upgrade.

---

### Section K — Large Language Models (Temperature, Sampling, RAG & Architectures)

**Q25. What is `temperature` in an LLM, and how does it affect output?**
During next-token generation, the model outputs raw logits $z_i$ over its vocabulary. **Temperature ($T > 0$)** scales those logits inside the **softmax** function before sampling:
$$P_i = \frac{\exp(z_i / T)}{\sum_j \exp(z_j / T)}$$
- **Low Temperature ($T \to 0$, e.g., `0.0`–`0.2`):** Sharpens the probability distribution—the highest-probability token dominates. Outputs are deterministic, factual, concise, and reproducible (best for catalog QA, SQL/code generation, extraction).
- **Medium Temperature ($T \approx 0.5$–`0.7`):** Balanced fluency and variety.
- **High Temperature ($T > 1.0$, e.g., `1.2`–`1.5`):** Flattens the distribution so low-probability tokens get picked more often. Outputs become more creative/diverse, but **hallucination and off-topic risk rise sharply**.
- **In NEXORA AI:** `self._model.generate(**inputs, max_new_tokens=self.max_new_tokens)` (`src/assistant/chatbot.py` line 226) uses Transformers' default **greedy decoding** (`do_sample=False`, effectively $T = 0$), which guarantees deterministic answers that are far less likely to invent prices or stock codes before hitting `_is_grounded_output()`.

**Q26. What are `Top-K` sampling, `Top-P` (Nucleus) sampling, and `max_new_tokens` in LLMs?**
- **Top-K Sampling (LLM decoding):** Restricts token sampling to only the $K$ highest-probability next tokens (e.g., $K = 50$), preventing absurd tail tokens. *(Note: in NEXORA's retriever UI, `top_k` means top-$K$ retrieved products, whereas in LLM decoding it means top-$K$ candidate vocabulary tokens.)*
- **Top-P (Nucleus) Sampling:** Picks the smallest set of top tokens whose cumulative probability $\ge P$ (e.g., $P = 0.9$). Unlike fixed Top-K, Top-P dynamically widens when the model is uncertain and narrows when it is confident.
- **`max_new_tokens`:** Caps how many tokens the LLM may generate (`128` in `ShoppingAssistant`) to bound latency and prevent runaway generation.

**Q27. What is RAG (Retrieval-Augmented Generation), and why use RAG instead of fine-tuning?**
- **RAG** retrieves factual records from an external knowledge store at query time and injects them into the LLM prompt so the answer is grounded in verified context.
- **NEXORA's local RAG pipeline:** `ProductRetriever` (TF-IDF + optional `all-MiniLM-L6-v2`) fetches catalog rows → `ShoppingAssistant._generate_llm_answer()` injects up to 5 retrieved + 3 recommended items into the FLAN-T5 prompt → `_is_grounded_output()` verifies no hallucinations occurred.
- **RAG vs. Fine-Tuning:** Fine-tuning updates model weights (expensive, hard to keep prices/catalog updated, still hallucinates facts). RAG updates instantaneously when `products.csv` changes and enables strict citation/grounding checks.

**Q28. Explain the architectural difference between `FLAN-T5` (Encoder-Decoder) and `GPT / Llama` (Decoder-Only).**
- **Encoder-Decoder (Seq2Seq, e.g., T5 / FLAN-T5):** Uses a bidirectional encoder to build contextual representations of the entire input prompt (`Catalog + Question`), then an autoregressive decoder generates the answer via cross-attention. `google/flan-t5-small` (~80M params, ~300 MB) is instruction-tuned across many tasks and fits comfortably on CPU without a GPU.
- **Decoder-Only (Causal LM, e.g., GPT, Llama, Mistral):** Processes prompt + completion in one autoregressive causal-attention stack. Usually larger (billions of parameters) and better at open-ended reasoning, but requires significantly more VRAM/compute.

**Q29. What is Embeddings / Semantic Search vs. Keyword (Lexical) Search?**
- **Lexical Search (`TfidfVectorizer`):** Matches exact normalized words/tokens. Fast and precise for exact SKUs or rare terms (`"cakestand"`), but misses synonyms (`"crimson tote"` won't match `"RED RETROSPOT JUMBO BAG"`).
- **Semantic Search (`all-MiniLM-L6-v2`):** Maps text into a continuous 384-D vector space where similar meanings cluster together (`"coffee mug"` matches `"tea cup"`).
- **Hybrid Retrieval (used in NEXORA):** Combines `0.5 * tfidf_scores + 0.5 * sem_scores` to get both exact keyword precision and semantic recall.

---

### Section L — General ML, Recommender & Statistical Viva Questions

**Q30. What is Matrix Factorization (`TruncatedSVD`), and why use `TruncatedSVD` instead of standard `PCA`?**
- Standard **PCA** mean-centers every feature column first (`X - mean(X)`), which destroys sparsity—turning millions of zeros in a user-item interaction matrix into dense non-zero values and exhausting memory.
- **`TruncatedSVD`** decomposes a sparse CSR interaction matrix $R \approx U_k \Sigma_k V_k^T$ directly in sparse format into $k=50$ latent preference factors without mean-centering.

**Q31. Why did you choose `RandomForestClassifier` for Next-Best-Action, and what does `class_weight="balanced"` do?**
- **Random Forest** builds an ensemble of $200$ decorrelated decision trees via **bagging** (bootstrap sampling + random feature subsets per split) capped at `max_depth=12` to reduce variance and prevent overfitting on small tabular datasets (`4,813` synthetic steps).
- **`class_weight="balanced"`** automatically scales each class's loss weight inversely proportional to its frequency ($w_c = \frac{N}{K \cdot n_c}$), preventing the model from ignoring minority classes like `PURCHASE` or `ADD_TO_CART` and simply predicting the majority class (`VIEW_PRODUCT`).

**Q32. Explain the Two-Proportion Z-Test vs. Fisher's Exact Test in your A/B Testing module.**
- **Null Hypothesis ($H_0$):** Conversion rate of Control equals Treatment ($p_A = p_B$).
- **Two-Proportion Z-Test (`src/utils/ab_testing.py`):** Tests difference between two sample proportions using a pooled standard error under normal approximation; valid when sample sizes are large enough (NEXORA switches at $n \ge 30$ with non-zero variance).
- **Fisher's Exact Test:** Computes exact hypergeometric p-values without normal-approximation assumptions when sample sizes are small (`< 30`), avoiding inflated false positives in early demo experiments.
- **p-value & Confidence Interval:** If $p < 0.05$, we reject $H_0$ at 95% confidence (note: statistical significance on small/synthetic demo samples does not prove real-world causality).

---

### Section M — Quick Verification Commands (For Live Demo / Viva)

- **Start FastAPI Server:**
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
  ```
- **Run Full Test Suite (`123 passed, 1 skipped`):**
  ```powershell
  .\.venv\Scripts\pytest.exe -v --basetemp=.pytest_cache/tmp
  ```
- **Validate All Frontend JS Modules:**
  ```powershell
  python -c "import subprocess, pathlib; [subprocess.run(['node', '--check', str(f)], check=True) for f in pathlib.Path('frontend/assets/js').rglob('*.js')]"
  ```
