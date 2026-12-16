# NEXORA AI — Academic Limitations & Methodological Disclosures

1. **UCI Online Retail Historical Dataset Limitations**
   - The dataset (`Online Retail.xlsx`, Dec 2010 – Dec 2011) contains completed UK-heavy wholesale and retail invoice transactions only.
   - It does **not** include product impressions, page views, dwell times, cart additions, live stock levels, or current retail prices. Historical average unit prices (`avg_unit_price`) are displayed strictly as historical averages.
   - `135,080` raw rows lacked `CustomerID` and were excluded from personalized modeling, along with `8,905` cancellations, `40` non-positive prices, and `5,194` exact duplicates.

2. **Synthetic Browsing-Session Limitations**
   - Because UCI Online Retail has no browsing telemetry, `synthetic_sessions.csv` (`4,813` steps across `1,500` sessions) was generated using a stochastic heuristic transition policy (`src/data/synthetic_sessions.py`).
   - All synthetic rows use `SYN_CUST_XXXX` identifiers and `is_synthetic=True`. They demonstrate pipeline mechanics and must **not** be interpreted as observed customer behavior.

3. **Modest Next-Action Classifier Performance**
   - On the `300` held-out synthetic test sessions (`1,004` rows), the `RandomForestClassifier` achieves **0.2649 accuracy** (`0.2492` macro F1) compared to a **0.2410 majority-class baseline** (`VIEW_PRODUCT`).
   - This modest lift reflects the high stochasticity of the synthetic transition generator across 5 action classes. Predicted confidence (`max(predict_proba)`) is an uncalibrated model estimate, not a guaranteed outcome.

4. **Offline Recommendation Evaluation vs. Business Conversion**
   - Offline evaluation (`Hybrid` `NDCG@10 = 0.0877`, `Precision@10 = 0.0717`, `Recall@10 = 0.0495` across `1,915` evaluated test customers) measures **novel-item discovery** on a chronological split.
   - `90` test customers who only repurchased training-period items were excluded from novel-item ranking averages, and `403` unseen test customers relied on cold-start fallbacks.
   - Offline ranking metrics do **not** prove live e-commerce revenue lift or real-world conversion improvements.

5. **Local `google/flan-t5-small` Assistant Limitations**
   - `google/flan-t5-small` is a lightweight local Seq2Seq model (~300 MB) designed for constrained CPU execution, not a general-purpose commercial conversational LLM.
   - First-time use with `NEXORA_ENABLE_FLAN_T5=true` requires internet access once to cache Hugging Face weights; otherwise (and by default), the assistant operates offline using TF-IDF retrieval and deterministic catalog-grounded templates.

6. **A/B Testing Demonstration vs. Production Experimentation**
   - The A/B Testing dashboard demonstrates sticky SHA-256 bucketing, SQLite funnel logging, and two-proportion / Fisher exact statistical tests.
   - Results computed from manually logged demonstration events (`is_synthetic=True`) illustrate statistical tooling only and do not constitute randomized production evidence of causal uplift.
