"""Pydantic v2 request and response schemas for NEXORA AI FastAPI endpoints."""

from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    db_ok: bool
    models_loaded: dict[str, bool]
    datasets_loaded: dict[str, bool]
    errors: dict[str, str] = Field(default_factory=dict)


class RecommendationRequest(BaseModel):
    customer_id: str = Field(..., min_length=1, max_length=128)
    model_name: str = Field(default="Hybrid", min_length=1, max_length=64)
    top_n: int = Field(default=10, ge=1, le=50)
    seed_stock_code: str | None = Field(default=None, max_length=64)
    log_impressions: bool = False
    session_id: str | None = Field(default=None, max_length=128)

    @field_validator("customer_id")
    @classmethod
    def _strip_customer_id(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("customer_id must be a non-empty string.")
        return clean


class NextActionPredictRequest(BaseModel):
    step_index: int = Field(..., ge=1, le=500)
    view_count: int = Field(..., ge=0, le=1000)
    cart_count: int = Field(..., ge=0, le=500)
    previous_purchase_count: int = Field(..., ge=0, le=10000)
    dwell_seconds: float = Field(..., ge=0.0, le=86400.0)
    cart_size: int = Field(..., ge=0, le=500)
    price_ratio: float = Field(..., gt=0.0, le=1000.0)
    session_duration: float = Field(..., ge=0.0, le=86400.0)

    @field_validator("dwell_seconds", "price_ratio", "session_duration")
    @classmethod
    def _check_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Numeric feature must be finite.")
        return float(v)


class AssistantChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    customer_id: str | None = Field(default=None, max_length=128)
    top_k: int = Field(default=5, ge=1, le=20)
    use_semantic: bool = False
    enable_llm: bool = False

    @field_validator("question")
    @classmethod
    def _strip_question(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("question must be a non-empty string.")
        return clean


class ExperimentCreateRequest(BaseModel):
    experiment_name: str = Field(..., min_length=1, max_length=128)
    description: str = Field(default="", max_length=500)
    variants: list[str] = Field(default_factory=lambda: ["control", "treatment"], min_length=2)

    @field_validator("experiment_name")
    @classmethod
    def _strip_exp_name(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("experiment_name must be a non-empty string.")
        return clean


class ExperimentAssignRequest(BaseModel):
    experiment_name: str = Field(..., min_length=1, max_length=128)
    customer_id: str = Field(..., min_length=1, max_length=128)
    forced_variant: str | None = Field(default=None, max_length=128)

    @field_validator("experiment_name", "customer_id")
    @classmethod
    def _strip_required(cls, v: str) -> str:
        clean = v.strip()
        if not clean:
            raise ValueError("Field must be a non-empty string.")
        return clean


class ExperimentEventRequest(BaseModel):
    experiment_name: str = Field(..., min_length=1, max_length=128)
    customer_id: str = Field(..., min_length=1, max_length=128)
    event_type: str = Field(..., min_length=1, max_length=32)
    is_synthetic: bool = True
    session_id: str | None = Field(default=None, max_length=128)
    stock_code: str | None = Field(default=None, max_length=64)
    revenue: float = Field(default=0.0, ge=0.0)

    @field_validator("revenue")
    @classmethod
    def _check_finite_revenue(cls, v: float) -> float:
        if not math.isfinite(v) or v < 0.0:
            raise ValueError("revenue must be a finite non-negative number.")
        return float(v)
