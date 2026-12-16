"""Regression tests for Phase 9.4.2 Next-Best-Action preset validation and favicon route."""

from __future__ import annotations

from decimal import Decimal
import re

from fastapi.testclient import TestClient

from src.api.main import app
from src.config import PROJECT_ROOT
from src.ui.next_action_service import SCENARIO_PRESETS


def _extract_js_field_specs() -> dict[str, dict[str, float | bool]]:
    src = (
        PROJECT_ROOT / "frontend" / "assets" / "js" / "views" / "next-action.js"
    ).read_text(encoding="utf-8")

    # Match each { key: '...', ... } object in FIELD_SPECS
    pattern = re.compile(
        r"key:\s*'([^']+)'[^}]*?min:\s*([0-9.]+)[^}]*?max:\s*([0-9.]+)[^}]*?step:\s*([0-9.]+)[^}]*?integer:\s*(true|false)",
        re.DOTALL,
    )
    specs: dict[str, dict[str, float | bool]] = {}
    for key, min_v, max_v, step_v, int_v in pattern.findall(src):
        specs[key] = {
            "min": float(min_v),
            "max": float(max_v),
            "step": float(step_v),
            "integer": int_v == "true",
        }
    return specs


def test_all_four_nba_presets_satisfy_html5_input_constraints() -> None:
    specs = _extract_js_field_specs()
    assert len(specs) == 8

    for preset_name, values in SCENARIO_PRESETS.items():
        for key, raw_val in values.items():
            spec = specs[key]
            val = Decimal(str(raw_val))
            min_d = Decimal(str(spec["min"]))
            max_d = Decimal(str(spec["max"]))
            step_d = Decimal(str(spec["step"]))

            assert min_d <= val <= max_d, f"{preset_name}.{key}={val} out of [{min_d}, {max_d}]"
            if spec["integer"]:
                assert val == int(val), f"{preset_name}.{key}={val} must be integer"

            # HTML5 stepMismatch check: (value - min) must be an exact multiple of step
            steps_from_min = (val - min_d) / step_d
            assert steps_from_min == int(steps_from_min), (
                f"{preset_name}.{key}={val} fails HTML5 step={step_d} from min={min_d}"
            )


def test_all_four_presets_predict_and_invalid_values_rejected_and_favicon_ok(
    tmp_path_factory,
) -> None:
    db_file = tmp_path_factory.mktemp("p942_db") / "nexora_p942.db"
    with TestClient(app) as client:
        app.state.db_path = db_file

        # Favicon returns 204 instead of 404
        fav = client.get("/favicon.ico")
        assert fav.status_code == 204

        # Existing routes remain intact
        assert client.get("/").status_code == 200
        assert client.get("/assets/images/placeholder.svg").status_code == 200

        # Every preset submits cleanly
        for preset_name, payload in SCENARIO_PRESETS.items():
            resp = client.post("/api/next-action/predict", json=payload)
            assert resp.status_code == 200, f"Preset {preset_name} failed: {resp.text}"
            data = resp.json()
            assert data["predicted_action"] in data["probabilities"]
            assert abs(sum(data["probabilities"].values()) - 1.0) < 1e-6

        # Invalid values remain rejected
        bad_payload = dict(SCENARIO_PRESETS["Browsing Session"])
        bad_payload["price_ratio"] = 0.0
        assert client.post("/api/next-action/predict", json=bad_payload).status_code in (400, 422)

        bad_payload["price_ratio"] = 1.2
        bad_payload["step_index"] = 0
        assert client.post("/api/next-action/predict", json=bad_payload).status_code in (400, 422)

    if hasattr(app.state, "db_path"):
        delattr(app.state, "db_path")
