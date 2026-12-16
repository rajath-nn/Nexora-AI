"""Tests for Phase 6.2.4 A/B Testing page and service helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from src.config import PROJECT_ROOT
from src.ui.ab_testing_service import (
    assign_variant_for_customer,
    create_new_experiment,
    get_experiment_metrics,
    get_overview_stats,
    list_experiments,
    log_demo_ab_event,
)


def test_ab_testing_page_imports_cleanly() -> None:
    page_path = PROJECT_ROOT / "pages" / "4_AB_Testing.py"
    assert page_path.exists()
    spec = importlib.util.spec_from_file_location("ab_testing_page", str(page_path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert hasattr(module, "main")


def test_experiment_creation_listing_and_validation(tmp_path: Path) -> None:
    db_file = tmp_path / "ab_page.db"
    assert list_experiments(db_file) == []
    overview_empty = get_overview_stats(db_file)
    assert overview_empty["total_experiments"] == 0

    created = create_new_experiment(
        "hybrid_vs_pop",
        description="Test hybrid vs popularity",
        variants=("control", "treatment"),
        db_path=db_file,
    )
    assert created["experiment_name"] == "hybrid_vs_pop"

    # Duplicate experiment rejected
    with pytest.raises(ValueError, match="already exists"):
        create_new_experiment("hybrid_vs_pop", db_path=db_file)

    # Invalid variants rejected
    with pytest.raises(ValueError, match="at least two distinct"):
        create_new_experiment("bad_exp", variants=("only_one",), db_path=db_file)

    exps = list_experiments(db_file)
    assert len(exps) == 1
    assert get_overview_stats(db_file)["active_experiments"] == 1


def test_sticky_assignment_impression_first_and_metrics(tmp_path: Path) -> None:
    db_file = tmp_path / "ab_page.db"
    create_new_experiment("exp_1", db_path=db_file)

    # Empty experiment metrics
    empty_metrics = get_experiment_metrics("exp_1", is_synthetic=True, db_path=db_file)
    assert empty_metrics["variants"]["control"]["exposed_customers"] == 0
    assert empty_metrics["comparison"]["statistical_test"]["p_value"] is None

    # Sticky assignment
    a1 = assign_variant_for_customer("exp_1", "SYN_CUST_0001", forced_variant="treatment", db_path=db_file)
    assert a1["was_existing"] is False
    assert a1["variant"] == "treatment"

    a2 = assign_variant_for_customer("exp_1", "SYN_CUST_0001", forced_variant="control", db_path=db_file)
    assert a2["was_existing"] is True
    assert a2["variant"] == "treatment"

    # Impression-first enforcement: click before impression must fail
    with pytest.raises(ValueError, match="Log an impression first"):
        log_demo_ab_event("exp_1", "SYN_CUST_0001", "click", is_synthetic=True, db_path=db_file)

    # Log valid synthetic funnel
    log_demo_ab_event("exp_1", "SYN_CUST_0001", "impression", is_synthetic=True, db_path=db_file)
    log_demo_ab_event("exp_1", "SYN_CUST_0001", "click", is_synthetic=True, db_path=db_file)
    log_demo_ab_event("exp_1", "SYN_CUST_0001", "add_to_cart", is_synthetic=True, db_path=db_file)
    log_demo_ab_event("exp_1", "SYN_CUST_0001", "purchase", is_synthetic=True, revenue=42.50, db_path=db_file)

    # Log real event for another customer
    assign_variant_for_customer("exp_1", "17850", forced_variant="control", db_path=db_file)
    log_demo_ab_event("exp_1", "17850", "impression", is_synthetic=False, db_path=db_file)

    synth_metrics = get_experiment_metrics("exp_1", is_synthetic=True, db_path=db_file)
    assert synth_metrics["variants"]["treatment"]["exposed_customers"] == 1
    assert synth_metrics["variants"]["treatment"]["ctr"] == pytest.approx(1.0)
    assert synth_metrics["variants"]["treatment"]["purchase_conversion_rate"] == pytest.approx(1.0)
    assert synth_metrics["variants"]["treatment"]["total_revenue"] == pytest.approx(42.50)
    assert synth_metrics["variants"]["control"]["exposed_customers"] == 0

    real_metrics = get_experiment_metrics("exp_1", is_synthetic=False, db_path=db_file)
    assert real_metrics["variants"]["control"]["exposed_customers"] == 1
    assert real_metrics["variants"]["treatment"]["exposed_customers"] == 0

    overview = get_overview_stats(db_file)
    assert overview["synthetic_ab_events"] == 4
    assert overview["real_ab_events"] == 1


def test_missing_experiment_error(tmp_path: Path) -> None:
    db_file = tmp_path / "ab_page.db"
    with pytest.raises(ValueError, match="does not exist"):
        get_experiment_metrics("nonexistent_exp", db_path=db_file)


def test_kpi_consistency_and_rerun_flash_messages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify overview KPIs stay consistent with performance metrics and flash messages appear once."""
    db_file = tmp_path / "ab_kpi.db"

    # 1. Initial overview
    ov0 = get_overview_stats(db_file)
    assert ov0["total_experiments"] == 0
    assert ov0["total_assignments"] == 0
    assert ov0["total_ab_events"] == 0

    # 2. Create experiment
    create_new_experiment("kpi_exp", db_path=db_file)
    ov1 = get_overview_stats(db_file)
    assert ov1["total_experiments"] == 1

    # 3. Assign customer -> overview assigned count increases immediately
    assign_variant_for_customer("kpi_exp", "SYN_CUST_0001", forced_variant="control", db_path=db_file)
    ov2 = get_overview_stats(db_file)
    assert ov2["total_assignments"] == 1

    # 4. Log impression -> overview event count & performance table both show 1
    log_demo_ab_event("kpi_exp", "SYN_CUST_0001", "impression", is_synthetic=True, db_path=db_file)
    ov3 = get_overview_stats(db_file)
    metrics = get_experiment_metrics("kpi_exp", is_synthetic=True, db_path=db_file)
    assert ov3["total_ab_events"] == 1
    assert ov3["synthetic_ab_events"] == 1
    assert int(metrics["variants_df"]["impressions"].sum()) == 1

    # 5. Verify page flash-message keys are distinct and st.rerun is called only on success
    page_path = PROJECT_ROOT / "pages" / "4_AB_Testing.py"
    source = page_path.read_text(encoding="utf-8")
    assert "_FLASH_CREATE_KEY" in source
    assert "_FLASH_ASSIGN_KEY" in source
    assert "_FLASH_LOG_KEY" in source
    assert source.count("st.session_state.pop(") == 3
    assert source.count("st.rerun()") == 3

