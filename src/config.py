"""Central configuration and reproducible seed utilities for NEXORA AI."""

from __future__ import annotations

import os
import random
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR: Path = PROJECT_ROOT / "data"
RAW_DATA_DIR: Path = DATA_DIR / "raw"
PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
PRODUCT_IMAGES_DIR: Path = DATA_DIR / "product_images"
PRODUCT_IMAGES_FILES_DIR: Path = PRODUCT_IMAGES_DIR / "images"
PRODUCT_IMAGE_MAPPING_PATH: Path = PRODUCT_IMAGES_DIR / "product_image_mapping.csv"
MODELS_DIR: Path = PROJECT_ROOT / "models"
DB_PATH: Path = Path(os.getenv("NEXORA_DB_PATH", str(DATA_DIR / "nexora.db")))

RANDOM_SEED: int = int(os.getenv("NEXORA_RANDOM_SEED", "42"))

# Optional local AI model configuration (no paid APIs)
EMBEDDING_MODEL_NAME: str = os.getenv("NEXORA_EMBED_MODEL", "all-MiniLM-L6-v2")
ENABLE_FLAN_T5: bool = os.getenv("NEXORA_ENABLE_FLAN_T5", "false").strip().lower() in {
    "1",
    "true",
    "yes",
}
FLAN_T5_MODEL_NAME: str = os.getenv("NEXORA_FLAN_MODEL", "google/flan-t5-small")
ALLOW_FORCED_VARIANT: bool = os.getenv("NEXORA_ALLOW_FORCED_VARIANT", "false").strip().lower() in {
    "1",
    "true",
    "yes",
}

VALID_EVENT_TYPES: tuple[str, ...] = (
    "impression",
    "click",
    "view",
    "add_to_cart",
    "purchase",
    "exit",
)
VALID_AB_OUTCOME_TYPES: tuple[str, ...] = (
    "impression",
    "click",
    "add_to_cart",
    "purchase",
)
VALID_DATASET_SCOPES: tuple[str, ...] = (
    "real_uci",
    "synthetic_sessions",
    "hybrid_eval",
)


def ensure_directories() -> None:
    """Create required project data and model directories if missing."""
    for directory in (DATA_DIR, RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def set_global_seed(seed: int = RANDOM_SEED) -> int:
    """Set reproducible random seeds across Python and NumPy (if available)."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    return seed
