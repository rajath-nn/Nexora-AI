"""Grounded local AI shopping assistant using ProductRetriever, HybridRecommender, and optional FLAN-T5."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from src.assistant.retrieval import ProductRetriever
from src.config import ENABLE_FLAN_T5, FLAN_T5_MODEL_NAME, MODELS_DIR
from src.models.recommenders import HybridRecommender


class ShoppingAssistant:
    """Catalog-grounded local shopping assistant with template fallback."""

    def __init__(
        self,
        retriever: ProductRetriever | None = None,
        hybrid_recommender: HybridRecommender | None = None,
        hybrid_model_path: Path | str = MODELS_DIR / "hybrid_recommender.joblib",
        enable_llm: bool = ENABLE_FLAN_T5,
        llm_model_name: str = FLAN_T5_MODEL_NAME,
        max_new_tokens: int = 128,
    ) -> None:
        self.retriever = retriever if retriever is not None else ProductRetriever()
        self._hybrid_recommender = hybrid_recommender
        self.hybrid_model_path = Path(hybrid_model_path)
        self._hybrid_load_attempted = hybrid_recommender is not None

        self.enable_llm = enable_llm
        self.llm_model_name = llm_model_name
        self.max_new_tokens = max_new_tokens

        # Lazy-loaded only when enable_llm=True and ask() is invoked
        self._tokenizer: Any = None
        self._model: Any = None
        self._llm_failed: bool = False

    def _get_hybrid_recommender(self) -> HybridRecommender | None:
        if self._hybrid_recommender is not None:
            return self._hybrid_recommender
        if self._hybrid_load_attempted:
            return None
        self._hybrid_load_attempted = True
        if not self.hybrid_model_path.exists():
            return None
        try:
            self._hybrid_recommender = HybridRecommender.load(self.hybrid_model_path)
        except Exception:
            self._hybrid_recommender = None
        return self._hybrid_recommender

    def _ensure_llm_loaded(self) -> bool:
        if not self.enable_llm or self._llm_failed:
            return False
        if self._tokenizer is not None and self._model is not None:
            return True
        try:
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(self.llm_model_name)
            self._model = AutoModelForSeq2SeqLM.from_pretrained(self.llm_model_name)
            return True
        except Exception:
            self._llm_failed = True
            self._tokenizer = None
            self._model = None
            return False

    @staticmethod
    def _format_product_line(item: dict[str, Any]) -> str:
        code = item.get("StockCode", "N/A")
        desc = item.get("Description", "UNKNOWN PRODUCT")
        price = item.get("avg_unit_price")
        if price is not None:
            return f"- [{code}] {desc} (Avg. historical price: £{price:.2f})"
        return f"- [{code}] {desc}"

    def _build_template_answer(
        self,
        question: str,
        retrieved: list[dict[str, Any]],
        recommended: list[dict[str, Any]],
        customer_id: str | None,
    ) -> str:
        if not retrieved and not recommended:
            return (
                f"No matching products were found in the catalog for: '{question}'. "
                "Try different product keywords such as 'mug', 'lantern', 'bag', or 'candle'."
            )

        sections: list[str] = []
        if retrieved:
            lines = [self._format_product_line(item) for item in retrieved]
            sections.append("Catalog matches for your query:\n" + "\n".join(lines))
        else:
            sections.append(
                f"No direct catalog text matches were found for '{question}'."
            )

        if recommended:
            rec_lines = [
                f"- [{item.get('StockCode')}] {item.get('Description')} "
                f"({item.get('recommendation_reason', 'Recommended')})"
                for item in recommended
            ]
            reasons = [str(item.get("recommendation_reason", "")) for item in recommended]
            if any("Cold-start fallback: Popularity" in r for r in reasons):
                label = (
                    f"Cold-start popularity recommendations (no prior history for customer {customer_id}):"
                    if customer_id
                    else "Popular catalog recommendations:"
                )
            elif any("Cold-start fallback: Content similarity" in r for r in reasons):
                label = (
                    f"Cold-start content-similarity recommendations (no prior history for customer {customer_id}):"
                    if customer_id
                    else "Content-similarity recommendations:"
                )
            elif customer_id:
                label = f"Personalized recommendations for customer {customer_id}:"
            else:
                label = "Catalog recommendations:"
            sections.append(label + "\n" + "\n".join(rec_lines))

        return "\n\n".join(sections)

    @staticmethod
    def _is_grounded_output(
        text: str,
        retrieved: list[dict[str, Any]],
        recommended: list[dict[str, Any]],
    ) -> bool:
        """Conservatively verify generated text against retrieved/recommended catalog facts."""
        if not text or not text.strip():
            return False

        items = retrieved + recommended
        if not items:
            return False

        upper_text = text.upper()
        lower_text = text.lower()

        known_by_code: dict[str, dict[str, Any]] = {
            str(item["StockCode"]).strip().upper(): item
            for item in items
            if item.get("StockCode")
        }
        known_codes = set(known_by_code.keys())

        # 1. Reject unretrieved StockCodes (bracketed or 5-digit+ patterns)
        bracketed_codes = set(re.findall(r"\[([A-Z0-9]+)\]", upper_text))
        digit_codes = set(re.findall(r"\b\d{5}[A-Z]?\b", upper_text))
        mentioned_codes = bracketed_codes | digit_codes
        if mentioned_codes and not mentioned_codes.issubset(known_codes):
            return False

        # 2. Reject unsupported stock availability, inventory, or superlative claims
        forbidden_phrases = (
            "in stock",
            "out of stock",
            "available",
            "availability",
            "inventory",
            "units left",
            "stock level",
            "best-selling",
            "bestselling",
            "best seller",
            "bestseller",
        )
        if any(phrase in lower_text for phrase in forbidden_phrases):
            return False

        # 3. Reject unsupported currency amounts or price claims
        currency_matches = re.findall(r"(?:£|\$)\s*(\d+(?:\.\d+)?)", text)
        if "£" in text or "$" in text or currency_matches:
            known_prices = [
                float(item["avg_unit_price"])
                for item in items
                if item.get("avg_unit_price") is not None
            ]
            if not currency_matches or not known_prices or "historical" not in lower_text:
                return False
            for raw_amt in currency_matches:
                amt = float(raw_amt)
                if not any(abs(amt - kp) <= 0.01 for kp in known_prices):
                    return False

        # 4. Require exact catalog Description match for cited or referenced products
        matched_any_description = False
        for code, item in known_by_code.items():
            desc = str(item.get("Description", "")).strip().upper()
            desc_present = bool(desc) and desc in upper_text
            if code in mentioned_codes and not desc_present:
                return False
            if desc_present:
                matched_any_description = True

        return matched_any_description

    def _generate_llm_answer(
        self,
        question: str,
        retrieved: list[dict[str, Any]],
        recommended: list[dict[str, Any]],
    ) -> str | None:
        if not self._ensure_llm_loaded():
            return None

        context_lines = [self._format_product_line(item) for item in retrieved[:5]]
        if recommended:
            context_lines.append("Recommended:")
            context_lines.extend(self._format_product_line(item) for item in recommended[:3])

        prompt = (
            "You are a helpful shopping assistant. Answer the customer's question using ONLY "
            "the catalog products listed below. Do not invent prices, stock counts, or product codes.\n\n"
            f"Catalog:\n{chr(10).join(context_lines)}\n\n"
            f"Question: {question}\nAnswer:"
        )
        try:
            inputs = self._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=512)
            outputs = self._model.generate(**inputs, max_new_tokens=self.max_new_tokens)
            decoded = self._tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
            if self._is_grounded_output(decoded, retrieved, recommended):
                return decoded
            return None
        except Exception:
            return None

    @staticmethod
    def _classify_intent(question: str) -> str:
        """Classify user query into greeting, top_sold, general_catalog, or product_search."""
        normalized = re.sub(r"[^\w\s]", "", question.lower()).strip()
        words = normalized.split()
        greeting_phrases = {
            "hi",
            "hello",
            "hey",
            "good morning",
            "good afternoon",
            "good evening",
            "help",
        }
        if normalized in greeting_phrases or (len(words) <= 2 and words and words[0] in {"hi", "hello", "hey"}):
            return "greeting"

        top_sold_markers = (
            "most sold",
            "top selling",
            "top sold",
            "popular product",
            "popular item",
            "highest quantity",
            "best selling",
            "most popular",
        )
        if any(m in normalized for m in top_sold_markers):
            return "top_sold"

        catalog_markers = (
            "what products",
            "show catalog",
            "browse catalog",
            "list products",
            "what do you sell",
            "what is in the catalog",
        )
        if any(m in normalized for m in catalog_markers):
            return "general_catalog"

        return "product_search"

    def _get_top_sold_products(self, top_k: int) -> list[dict[str, Any]]:
        """Return top historical products by total_quantity_sold from the catalog DataFrame."""
        df = self.retriever.catalog_df
        if df.empty or "total_quantity_sold" not in df.columns:
            return []
        top_df = df.nlargest(top_k, "total_quantity_sold")
        rows: list[dict[str, Any]] = []
        for row in top_df.itertuples(index=False):
            item: dict[str, Any] = {
                "StockCode": str(row.StockCode),
                "Description": str(row.Description),
                "total_quantity_sold": int(row.total_quantity_sold),
                "similarity_score": 1.0,
            }
            if hasattr(row, "avg_unit_price") and row.avg_unit_price is not None:
                try:
                    val = float(row.avg_unit_price)
                    if val == val:  # not NaN
                        item["avg_unit_price"] = round(val, 2)
                except (TypeError, ValueError):
                    pass
            rows.append(item)
        return rows

    def ask(
        self,
        question: str,
        customer_id: str | None = None,
        top_k: int = 5,
    ) -> dict[str, Any]:
        """Answer a shopping question using catalog retrieval, optional recommendations, and local LLM/template."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError("question must be a non-empty string.")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
            raise ValueError(f"top_k must be a positive integer, got {top_k!r}.")
        if customer_id is not None and not isinstance(customer_id, str):
            raise ValueError("customer_id must be a string or None.")

        clean_cid = customer_id.strip() if customer_id is not None and customer_id.strip() else None
        intent = self._classify_intent(question)

        if intent == "greeting":
            recommended: list[dict[str, Any]] = []
            if clean_cid is not None:
                hybrid = self._get_hybrid_recommender()
                if hybrid is not None:
                    try:
                        recommended = hybrid.recommend(clean_cid, n=top_k)
                    except Exception:
                        recommended = []
            greeting_text = (
                "Hello! I am the NEXORA AI Catalog Assistant. "
                "You can ask me to search historical UCI catalog products by keyword "
                "(for example, 'white metal lantern' or 'regency cakestand'), "
                "ask for 'most sold products', or select a Customer ID for personalized recommendations."
            )
            if recommended:
                greeting_text += "\n\n" + self._build_template_answer(
                    question, [], recommended, clean_cid
                )
            return {
                "answer": greeting_text,
                "retrieved_products": [],
                "recommended_products": recommended,
                "retrieval_method": "intent_greeting",
                "llm_used": False,
                "fallback_used": True,
            }

        if intent in ("top_sold", "general_catalog"):
            retrieved = self._get_top_sold_products(top_k)
            retrieval_method = "catalog_popularity_sort" if retrieved else "tfidf"
            if not retrieved:
                search_res = self.retriever.search(question, top_k=top_k)
                retrieved = search_res["results"]
                retrieval_method = search_res["retrieval_method"]
        else:
            search_res = self.retriever.search(question, top_k=top_k)
            retrieved = search_res["results"]
            retrieval_method = search_res["retrieval_method"]

        recommended: list[dict[str, Any]] = []
        if clean_cid is not None:
            hybrid = self._get_hybrid_recommender()
            if hybrid is not None:
                try:
                    seed_code = retrieved[0]["StockCode"] if retrieved else None
                    recommended = hybrid.recommend(
                        clean_cid, n=top_k, seed_stock_code=seed_code
                    )
                except Exception:
                    recommended = []

        llm_used = False
        fallback_used = True
        answer: str | None = None

        if self.enable_llm and (retrieved or recommended):
            answer = self._generate_llm_answer(question, retrieved, recommended)
            if answer is not None:
                llm_used = True
                fallback_used = False

        if answer is None:
            answer = self._build_template_answer(question, retrieved, recommended, clean_cid)

        return {
            "answer": answer,
            "retrieved_products": retrieved,
            "recommended_products": recommended,
            "retrieval_method": retrieval_method,
            "llm_used": llm_used,
            "fallback_used": fallback_used,
        }
