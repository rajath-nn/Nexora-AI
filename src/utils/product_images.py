"""Safe StockCode-based product image resolver and Pillow thumbnail utilities."""

from __future__ import annotations

import csv
from pathlib import Path, PurePosixPath
import re
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

from src.config import PRODUCT_IMAGE_MAPPING_PATH, PRODUCT_IMAGES_FILES_DIR

ALLOWED_IMAGE_EXTENSIONS: tuple[str, ...] = (".webp", ".jpg", ".jpeg", ".png")
ALLOWED_MATCH_TYPES: tuple[str, ...] = ("exact_sku", "category_fallback")
ALLOWED_VERIFIED_STATUSES: tuple[str, ...] = ("verified", "pending", "rejected")
REQUIRED_MAPPING_COLUMNS: tuple[str, ...] = (
    "StockCode",
    "image_filename",
    "match_type",
    "source",
    "license",
    "attribution",
    "verified_status",
)

PLACEHOLDER_IMAGE_URL = "/assets/images/placeholder.svg"
PRODUCT_IMAGES_URL_PREFIX = "/product-images"
MAX_THUMBNAIL_SIZE: tuple[int, int] = (400, 400)
MAX_INPUT_IMAGE_PIXELS: int = 4096 * 4096
SUPPORTED_THUMBNAIL_FORMATS: dict[str, str] = {
    "WEBP": ".webp",
    "JPEG": ".jpg",
    "PNG": ".png",
}

_SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def normalize_stock_code(stock_code: Any) -> str:
    """Normalize StockCode to a trimmed string, preserving leading zeros and letters."""
    if stock_code is None:
        return ""
    return str(stock_code).strip()


def validate_image_filename(filename: str) -> str:
    """Validate an image filename against traversal, URLs, paths, and extensions."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("image_filename must be a non-empty string.")
    clean = filename.strip()

    lowered = clean.lower()
    if lowered.startswith(("http://", "https://", "data:", "file:")):
        raise ValueError(f"Remote or URI image paths are not permitted: {clean!r}")
    if "\x00" in clean or "/" in clean or "\\" in clean or ":" in clean:
        raise ValueError(f"image_filename must be a plain filename without directories: {clean!r}")
    if ".." in clean or clean in {".", ".."}:
        raise ValueError(f"Path traversal tokens are not permitted in image_filename: {clean!r}")
    if Path(clean).is_absolute() or PurePosixPath(clean).is_absolute():
        raise ValueError(f"Absolute paths are not permitted: {clean!r}")
    if not _SAFE_FILENAME_RE.match(clean):
        raise ValueError(f"Unsupported characters in image_filename: {clean!r}")

    ext = Path(clean).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image extension {ext!r}. Allowed: {ALLOWED_IMAGE_EXTENSIONS}"
        )
    return clean


def resolve_safe_image_path(
    filename: str,
    images_dir: Path | str = PRODUCT_IMAGES_FILES_DIR,
) -> Path:
    """Resolve a validated filename inside images_dir and enforce directory containment."""
    clean = validate_image_filename(filename)
    base_dir = Path(images_dir).resolve()
    candidate = (base_dir / clean).resolve()
    if candidate.parent != base_dir or not candidate.is_relative_to(base_dir):
        raise ValueError(f"Resolved image path escapes configured directory: {candidate}")
    return candidate


def load_product_image_mapping(
    mapping_path: Path | str = PRODUCT_IMAGE_MAPPING_PATH,
    images_dir: Path | str = PRODUCT_IMAGES_FILES_DIR,
    *,
    strict_duplicates: bool = True,
) -> dict[str, dict[str, Any]]:
    """Load product_image_mapping.csv safely; missing file returns an empty mapping."""
    path = Path(mapping_path)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        fieldnames = reader.fieldnames or []
        missing_cols = [c for c in REQUIRED_MAPPING_COLUMNS if c not in fieldnames]
        if missing_cols:
            raise ValueError(
                f"Product image mapping CSV missing required columns: {missing_cols}"
            )

        mapping: dict[str, dict[str, Any]] = {}
        for line_num, row in enumerate(reader, start=2):
            code = normalize_stock_code(row.get("StockCode"))
            if not code:
                continue

            if code in mapping:
                if strict_duplicates:
                    raise ValueError(
                        f"Duplicate StockCode {code!r} found at line {line_num} of '{path}'."
                    )
                continue

            match_type = str(row.get("match_type") or "").strip().lower()
            verified_status = str(row.get("verified_status") or "").strip().lower()
            raw_filename = str(row.get("image_filename") or "").strip()

            if match_type not in ALLOWED_MATCH_TYPES:
                raise ValueError(
                    f"Invalid match_type {match_type!r} for StockCode {code!r}. "
                    f"Allowed: {ALLOWED_MATCH_TYPES}"
                )
            if verified_status not in ALLOWED_VERIFIED_STATUSES:
                raise ValueError(
                    f"Invalid verified_status {verified_status!r} for StockCode {code!r}. "
                    f"Allowed: {ALLOWED_VERIFIED_STATUSES}"
                )

            resolved_path: Path | None = None
            clean_filename = ""
            if raw_filename:
                resolved_path = resolve_safe_image_path(raw_filename, images_dir=images_dir)
                clean_filename = resolved_path.name

            mapping[code] = {
                "StockCode": code,
                "image_filename": clean_filename,
                "resolved_path": resolved_path,
                "match_type": match_type,
                "source": str(row.get("source") or "").strip(),
                "license": str(row.get("license") or "").strip(),
                "attribution": str(row.get("attribution") or "").strip() or None,
                "verified_status": verified_status,
            }

    return mapping


def get_product_image(
    stock_code: Any,
    description: str | None = None,
    *,
    mapping: dict[str, dict[str, Any]] | None = None,
    mapping_path: Path | str = PRODUCT_IMAGE_MAPPING_PATH,
    images_dir: Path | str = PRODUCT_IMAGES_FILES_DIR,
    url_prefix: str = PRODUCT_IMAGES_URL_PREFIX,
) -> dict[str, Any]:
    """Return image metadata for a StockCode, falling back cleanly to placeholder."""
    code = normalize_stock_code(stock_code)
    alt_text = (description or "").strip() or (f"Product {code}" if code else "Product image")

    fallback = {
        "image_url": PLACEHOLDER_IMAGE_URL,
        "image_alt": alt_text,
        "image_is_placeholder": True,
        "image_attribution": None,
        "image_match_type": "placeholder",
    }

    if not code:
        return fallback

    if mapping is None:
        try:
            mapping = load_product_image_mapping(
                mapping_path=mapping_path,
                images_dir=images_dir,
                strict_duplicates=False,
            )
        except Exception:
            return fallback

    entry = mapping.get(code)
    if not entry or entry.get("verified_status") != "verified":
        return fallback

    resolved_path: Path | None = entry.get("resolved_path")
    filename = entry.get("image_filename") or ""
    if resolved_path is None or not filename or not resolved_path.is_file():
        return fallback

    return {
        "image_url": f"{url_prefix.rstrip('/')}/{filename}",
        "image_alt": alt_text,
        "image_is_placeholder": False,
        "image_attribution": entry.get("attribution"),
        "image_match_type": entry.get("match_type", "exact_sku"),
    }


def enrich_products_with_images(
    items: list[dict[str, Any]],
    *,
    mapping: dict[str, dict[str, Any]] | None = None,
    mapping_path: Path | str = PRODUCT_IMAGE_MAPPING_PATH,
    images_dir: Path | str = PRODUCT_IMAGES_FILES_DIR,
) -> list[dict[str, Any]]:
    """Return copies of product dicts enriched with safe image metadata."""
    if not items:
        return []

    if mapping is None:
        try:
            mapping = load_product_image_mapping(
                mapping_path=mapping_path,
                images_dir=images_dir,
                strict_duplicates=False,
            )
        except Exception:
            mapping = {}

    enriched: list[dict[str, Any]] = []
    for item in items:
        copy_item = dict(item)
        img_meta = get_product_image(
            copy_item.get("StockCode"),
            description=str(copy_item.get("Description") or ""),
            mapping=mapping,
            mapping_path=mapping_path,
            images_dir=images_dir,
        )
        copy_item.update(img_meta)
        enriched.append(copy_item)
    return enriched


def create_product_thumbnail(
    source_path: Path | str,
    output_path: Path | str,
    *,
    max_size: tuple[int, int] = MAX_THUMBNAIL_SIZE,
    output_format: str = "WEBP",
    quality: int = 82,
) -> dict[str, Any]:
    """Validate an image with Pillow and write a bounded thumbnail without upscaling."""
    src = Path(source_path)
    dst = Path(output_path)

    if not src.is_file():
        raise FileNotFoundError(f"Source image file not found: '{src}'.")
    if src.suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported source image format {src.suffix!r}. Allowed: {ALLOWED_IMAGE_EXTENSIONS}"
        )
    if src.resolve() == dst.resolve():
        raise ValueError("output_path must differ from source_path to protect original files.")

    fmt = output_format.strip().upper()
    if fmt not in SUPPORTED_THUMBNAIL_FORMATS:
        raise ValueError(
            f"Unsupported output_format {fmt!r}. Allowed: {tuple(SUPPORTED_THUMBNAIL_FORMATS)}"
        )

    # First pass: verify file integrity and guard pixel dimensions
    try:
        with Image.open(src) as probe:
            probe.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError(f"Corrupted or unsupported image file '{src}': {exc}") from exc

    # Second pass: check header dimensions before EXIF transpose / full pixel load, then resize
    try:
        with Image.open(src) as img:
            raw_w, raw_h = img.size
            if raw_w <= 0 or raw_h <= 0 or (raw_w * raw_h) > MAX_INPUT_IMAGE_PIXELS:
                raise ValueError(
                    f"Image dimensions ({raw_w}x{raw_h}) exceed safe bounds."
                )

            img = ImageOps.exif_transpose(img)
            orig_w, orig_h = img.size

            if fmt == "JPEG" and img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            elif fmt == "WEBP" and img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
            elif fmt == "PNG" and img.mode not in ("RGB", "RGBA", "L", "LA"):
                img = img.convert("RGBA")

            max_w, max_h = max_size
            if orig_w > max_w or orig_h > max_h:
                img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

            out_w, out_h = img.size
            dst.parent.mkdir(parents=True, exist_ok=True)
            save_kwargs: dict[str, Any] = {}
            if fmt in ("WEBP", "JPEG"):
                save_kwargs["quality"] = quality
            img.save(dst, format=fmt, **save_kwargs)
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError(f"Failed to process image '{src}': {exc}") from exc

    return {
        "source_path": str(src),
        "output_path": str(dst),
        "format": fmt,
        "original_size": (orig_w, orig_h),
        "thumbnail_size": (out_w, out_h),
    }
