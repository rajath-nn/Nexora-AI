"""API integration tests for Phase 9.3 product image enrichment and static serving."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from src.api.main import app
from src.db.database import init_db
from src.ui.recommendations_service import generate_recommendations
from src.utils.product_images import (
    PLACEHOLDER_IMAGE_URL,
    load_product_image_mapping,
)


def _make_webp(path: Path, size: tuple[int, int] = (80, 80)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color=(37, 99, 235)).save(path, format="WEBP")
    return path


def _assert_safe_image_fields(item: dict) -> None:
    for key in (
        "image_url",
        "image_alt",
        "image_is_placeholder",
        "image_attribution",
        "image_match_type",
    ):
        assert key in item
    url = item["image_url"]
    assert isinstance(url, str) and url.startswith("/")
    assert not url.startswith(("http://", "https://", "file://"))
    assert ":\\" not in url and ".." not in url


@pytest.fixture(scope="module")
def api_client(tmp_path_factory: pytest.TempPathFactory):
    db_file = tmp_path_factory.mktemp("img_api_db") / "nexora_img_api.db"
    with TestClient(app) as client:
        app.state.db_path = db_file
        init_db(db_file)
        yield client
    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")


def test_dashboard_top_products_enriched_and_fields_preserved(api_client: TestClient) -> None:
    resp = api_client.get("/api/dashboard/analytics")
    assert resp.status_code == 200
    data = resp.json()
    top_products = data["top_products"]
    assert len(top_products) == 10
    for item in top_products:
        assert "StockCode" in item
        assert "Description" in item
        assert "total_quantity_sold" in item
        _assert_safe_image_fields(item)


def test_recommendations_and_history_enriched_without_changing_scores_or_ranking(
    api_client: TestClient,
) -> None:
    cid = str(app.state.resources.customers_df["CustomerID"].iloc[0])

    # History endpoint
    hist_resp = api_client.get("/api/recommendations", params={"customer_id": cid})
    assert hist_resp.status_code == 200
    hist_data = hist_resp.json()
    assert hist_data["customer_id"] == cid
    for row in hist_data["recent_purchases"]:
        assert {"StockCode", "Description", "purchase_frequency", "total_quantity", "total_spend"} <= set(row)
        _assert_safe_image_fields(row)

    # Recommendation POST endpoint vs direct backend service
    direct = generate_recommendations(
        hybrid_model=app.state.resources.hybrid_model,
        customer_id=cid,
        model_name="Hybrid",
        top_n=8,
        products_df=app.state.resources.products_df,
    )
    api_resp = api_client.post(
        "/api/recommendations",
        json={"customer_id": cid, "model_name": "Hybrid", "top_n": 8},
    )
    assert api_resp.status_code == 200
    api_recs = api_resp.json()["recommendations"]
    assert len(api_recs) == len(direct["recommendations"])

    for base, enriched in zip(direct["recommendations"], api_recs):
        assert enriched["StockCode"] == base["StockCode"]
        assert enriched["rank"] == base["rank"]
        assert enriched["Description"] == base["Description"]
        assert enriched["model_used"] == base["model_used"]
        assert enriched["recommendation_reason"] == base["recommendation_reason"]
        if "recommendation_score" in base:
            assert enriched["recommendation_score"] == pytest.approx(base["recommendation_score"])
        _assert_safe_image_fields(enriched)


def test_assistant_retrieved_and_recommended_products_enriched(api_client: TestClient) -> None:
    cid = str(app.state.resources.customers_df["CustomerID"].iloc[0])
    resp = api_client.post(
        "/api/assistant/chat",
        json={
            "question": "white metal lantern or tealight holder",
            "customer_id": cid,
            "top_k": 5,
            "use_semantic": False,
            "enable_llm": False,
        },
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["retrieved_products"]
    assert payload["recommended_products"]

    for item in payload["retrieved_products"]:
        assert "StockCode" in item and "Description" in item
        _assert_safe_image_fields(item)
    for item in payload["recommended_products"]:
        assert "StockCode" in item and "Description" in item
        _assert_safe_image_fields(item)


def test_temporary_mapping_states_exact_fallback_pending_rejected_missing_and_unmapped(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    img_dir = tmp_path / "images"
    exact_file = _make_webp(img_dir / "exact_sku_item.webp")
    cat_file = _make_webp(img_dir / "category_item.webp")

    top_codes = [
        str(c)
        for c in app.state.resources.products_df.nlargest(5, "total_quantity_sold")["StockCode"].tolist()
    ]
    c_exact, c_cat, c_missing, c_pending, c_rejected = top_codes

    csv_path = tmp_path / "mapping.csv"
    csv_path.write_text(
        "\n".join(
            [
                "StockCode,image_filename,match_type,source,license,attribution,verified_status",
                f"{c_exact},{exact_file.name},exact_sku,Test Studio,CC0,Studio A,verified",
                f"{c_cat},{cat_file.name},category_fallback,Wikimedia Commons,CC BY 4.0,Author B,verified",
                f"{c_missing},missing_file.webp,exact_sku,Test Studio,CC0,Studio C,verified",
                f"{c_pending},{exact_file.name},exact_sku,Test Studio,CC0,Studio D,pending",
                f"{c_rejected},{exact_file.name},exact_sku,Test Studio,CC0,Studio E,rejected",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    temp_mapping = load_product_image_mapping(csv_path, images_dir=img_dir)
    original_mapping = app.state.resources.product_image_mapping
    try:
        app.state.resources.product_image_mapping = temp_mapping
        resp = api_client.get("/api/dashboard/analytics")
        assert resp.status_code == 200
        by_code = {item["StockCode"]: item for item in resp.json()["top_products"]}

        # Exact SKU verified
        assert by_code[c_exact]["image_url"] == f"/product-images/{exact_file.name}"
        assert by_code[c_exact]["image_is_placeholder"] is False
        assert by_code[c_exact]["image_match_type"] == "exact_sku"
        assert by_code[c_exact]["image_attribution"] == "Studio A"

        # Category fallback verified
        assert by_code[c_cat]["image_url"] == f"/product-images/{cat_file.name}"
        assert by_code[c_cat]["image_is_placeholder"] is False
        assert by_code[c_cat]["image_match_type"] == "category_fallback"
        assert by_code[c_cat]["image_attribution"] == "Author B"

        # Missing file, pending, rejected -> placeholder
        for code in (c_missing, c_pending, c_rejected):
            assert by_code[code]["image_url"] == PLACEHOLDER_IMAGE_URL
            assert by_code[code]["image_is_placeholder"] is True
            assert by_code[code]["image_match_type"] == "placeholder"
            assert by_code[code]["image_attribution"] is None

        # Unmapped product (6th..10th) -> placeholder
        unmapped_code = next(k for k in by_code if k not in top_codes)
        assert by_code[unmapped_code]["image_url"] == PLACEHOLDER_IMAGE_URL
        assert by_code[unmapped_code]["image_is_placeholder"] is True
        assert by_code[unmapped_code]["image_match_type"] == "placeholder"
    finally:
        app.state.resources.product_image_mapping = original_mapping


def test_missing_or_empty_mapping_gracefully_serves_placeholders(api_client: TestClient) -> None:
    original_mapping = app.state.resources.product_image_mapping
    try:
        app.state.resources.product_image_mapping = {}
        resp = api_client.get("/api/dashboard/analytics")
        assert resp.status_code == 200
        for item in resp.json()["top_products"]:
            assert item["image_url"] == PLACEHOLDER_IMAGE_URL
            assert item["image_is_placeholder"] is True
            assert item["image_match_type"] == "placeholder"
    finally:
        app.state.resources.product_image_mapping = original_mapping


def test_static_product_image_and_placeholder_content_types(api_client: TestClient) -> None:
    # Placeholder SVG
    ph = api_client.get(PLACEHOLDER_IMAGE_URL)
    assert ph.status_code == 200
    assert "image/svg+xml" in ph.headers.get("content-type", "")

    # Verified static product image from curated registry
    mapping = load_product_image_mapping()
    first_verified = next(rec for rec in mapping.values() if rec["verified_status"] == "verified")
    img_resp = api_client.get(f"/product-images/{first_verified['image_filename']}")
    assert img_resp.status_code == 200
    assert img_resp.headers.get("content-type", "").startswith("image/")


def test_startup_mapping_failure_falls_back_to_empty_dict_and_logs_safely(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:
    import src.api.dependencies as deps

    def _raise_bad_csv(*_args, **_kwargs):
        raise ValueError(r"Simulated failure at C:\secret\private\mapping.csv")

    monkeypatch.setattr(deps, "load_product_image_mapping", _raise_bad_csv)
    with caplog.at_level("WARNING"):
        res = deps.load_app_resources(db_path=tmp_path / "startup_fallback.db")

    assert res.product_image_mapping == {}
    assert "product_image_mapping" in res.load_errors
    assert r"C:\secret" not in res.load_errors["product_image_mapping"]
    assert any("Product image mapping registry failed to load" in rec.message for rec in caplog.records)
    assert all(r"C:\secret" not in rec.message for rec in caplog.records)


def test_cached_empty_mapping_does_not_reread_csv_on_requests(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.utils.product_images as pi

    def _fail_if_reread(*_args, **_kwargs):
        raise AssertionError("load_product_image_mapping should not be called when cached mapping is {}")

    original_mapping = app.state.resources.product_image_mapping
    try:
        app.state.resources.product_image_mapping = {}
        monkeypatch.setattr(pi, "load_product_image_mapping", _fail_if_reread)
        resp = api_client.get("/api/dashboard/analytics")
        assert resp.status_code == 200
        assert all(item["image_is_placeholder"] is True for item in resp.json()["top_products"])
    finally:
        app.state.resources.product_image_mapping = original_mapping


def test_retained_images_have_complete_licensing_docs_and_curated_quality() -> None:
    from src.config import PRODUCT_IMAGES_FILES_DIR, PROJECT_ROOT

    mapping = load_product_image_mapping()
    verified = {k: v for k, v in mapping.items() if v["verified_status"] == "verified"}
    pending = {k: v for k, v in mapping.items() if v["verified_status"] == "pending"}

    # 235 verified through Phase 9.6.2 + Phase 9.7 catalog expansion
    # (41 pending promoted + 2,073 new category-fallback mappings) = 2349; 1 pending
    assert len(verified) == 2349
    assert len(pending) == 1

    # Verify newly mapped recommendation items 23308, 22909, and 6 highlighted Phase 9.6.2 SKUs
    expected_new = {
        "23308": "cat_cupcake_cases.webp",
        "22909": "cat_paper_napkins.webp",
        "23208": "cat_soft_lunch_bag.webp",
        "21733": "cat_hanging_heart_tealight.webp",
        "23241": "cat_spice_storage_tins.webp",
        "22722": "cat_spice_storage_tins.webp",
        "21243": "cat_ceramic_plate.webp",
        "22139": "cat_ceramic_tea_set.webp",
    }
    for code, fname in expected_new.items():
        assert verified[code]["image_filename"] == fname

    # Phase 9.7: tissue packs promoted from pending with a licensed category photo
    for code in ("22616", "21985"):
        assert code in verified
        assert verified[code]["image_filename"] == "cat_tissues.webp"

    assert "22489" in verified
    assert verified["22489"]["image_filename"] == "cat_crayons.webp"

    retained_files = sorted(
        p.name for p in PRODUCT_IMAGES_FILES_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".webp"
    )
    assert len(retained_files) == 66

    report_text = (PROJECT_ROOT / "docs" / "PRODUCT_IMAGE_CATALOG_REPORT.md").read_text(encoding="utf-8")
    for fname in retained_files:
        assert f"`{fname}`" in report_text
    assert "Resized to max 400 × 400 and converted/re-encoded to WebP" in report_text
    assert "https://commons.wikimedia.org/wiki/File:" in report_text
    assert "https://creativecommons.org/" in report_text

    for rec in verified.values():
        assert rec["source"].startswith("https://commons.wikimedia.org/wiki/File:")
        assert rec["license"] != ""
        assert rec["attribution"] is not None


def test_static_product_images_404_and_no_directory_escape(api_client: TestClient) -> None:
    missing_resp = api_client.get("/product-images/nonexistent_sku_item.webp")
    assert missing_resp.status_code == 404

    escape_resp = api_client.get("/product-images/../product_image_mapping.csv")
    assert escape_resp.status_code in (400, 404)
    assert "StockCode" not in escape_resp.text


def test_recommendations_for_14646_include_newly_mapped_23308_and_22909(
    api_client: TestClient,
) -> None:
    resp = api_client.post(
        "/api/recommendations",
        json={"customer_id": "14646", "model_name": "Hybrid", "top_n": 10},
    )
    assert resp.status_code == 200
    by_code = {rec["StockCode"]: rec for rec in resp.json()["recommendations"]}
    expected_urls = {
        "23308": "/product-images/cat_cupcake_cases.webp",
        "23241": "/product-images/cat_spice_storage_tins.webp",
        "22722": "/product-images/cat_spice_storage_tins.webp",
        "23208": "/product-images/cat_soft_lunch_bag.webp",
        "21243": "/product-images/cat_ceramic_plate.webp",
        "21733": "/product-images/cat_hanging_heart_tealight.webp",
        "23202": "/product-images/cat_tote_bag.webp",
        "22909": "/product-images/cat_paper_napkins.webp",
        "22952": "/product-images/cat_cupcake_cases.webp",
        "22139": "/product-images/cat_ceramic_tea_set.webp",
    }
    for code, expected_url in expected_urls.items():
        assert by_code[code]["image_url"] == expected_url
        assert by_code[code]["image_is_placeholder"] is False
        assert by_code[code]["image_match_type"] == "category_fallback"
