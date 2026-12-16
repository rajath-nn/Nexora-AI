"""Unit tests for Phase 9.2 product image infrastructure, security, and Pillow utilities."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
import pytest

from src.config import PRODUCT_IMAGE_MAPPING_PATH, PRODUCT_IMAGES_FILES_DIR, PROJECT_ROOT
from src.utils.product_images import (
    PLACEHOLDER_IMAGE_URL,
    create_product_thumbnail,
    enrich_products_with_images,
    get_product_image,
    load_product_image_mapping,
    resolve_safe_image_path,
    validate_image_filename,
)


def _write_mapping_csv(path: Path, rows: list[str]) -> Path:
    header = "StockCode,image_filename,match_type,source,license,attribution,verified_status"
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8")
    return path


def _make_png(path: Path, size: tuple[int, int] = (120, 80), color: tuple[int, int, int] = (79, 70, 229)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", size, color=color)
    img.save(path, format="PNG")
    return path


def test_repo_infrastructure_and_registry_valid() -> None:
    assert PRODUCT_IMAGES_FILES_DIR.is_dir()
    assert PRODUCT_IMAGE_MAPPING_PATH.is_file()
    placeholder = PROJECT_ROOT / "frontend" / "assets" / "images" / "placeholder.svg"
    assert placeholder.is_file()
    mapping = load_product_image_mapping()
    assert len(mapping) == 2350
    verified = [rec for rec in mapping.values() if rec["verified_status"] == "verified"]
    assert len(verified) > 0
    for rec in verified:
        assert rec["resolved_path"] is not None
        assert rec["resolved_path"].is_file()
        assert rec["match_type"] in ("exact_sku", "category_fallback")


def test_valid_verified_mapping_and_leading_zero_preservation(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    _make_png(img_dir / "00012.png")
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        ["00012,00012.png,exact_sku,local_curated,CC0,Test Author,verified"],
    )

    mapping = load_product_image_mapping(csv_path, img_dir)
    assert "00012" in mapping
    assert "12" not in mapping

    res = get_product_image("00012", description="VINTAGE MUG", mapping=mapping)
    assert res["image_url"] == "/product-images/00012.png"
    assert res["image_alt"] == "VINTAGE MUG"
    assert res["image_is_placeholder"] is False
    assert res["image_attribution"] == "Test Author"
    assert res["image_match_type"] == "exact_sku"


def test_missing_mapping_csv_and_missing_image_file(tmp_path: Path) -> None:
    assert load_product_image_mapping(tmp_path / "does_not_exist.csv", tmp_path / "images") == {}

    img_dir = tmp_path / "images"
    img_dir.mkdir(parents=True)
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        ["85123A,missing_file.webp,exact_sku,local_curated,CC0,,verified"],
    )
    mapping = load_product_image_mapping(csv_path, img_dir)
    res = get_product_image("85123A", description="LANTERN", mapping=mapping)
    assert res["image_url"] == PLACEHOLDER_IMAGE_URL
    assert res["image_is_placeholder"] is True
    assert res["image_match_type"] == "placeholder"


def test_pending_rejected_and_missing_stock_code(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    _make_png(img_dir / "pend.png")
    _make_png(img_dir / "rej.png")
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        [
            "P001,pend.png,exact_sku,local_curated,CC0,,pending",
            "R001,rej.png,category_fallback,local_curated,CC0,,rejected",
        ],
    )
    mapping = load_product_image_mapping(csv_path, img_dir)

    for code in ("P001", "R001", "", None, "UNKNOWN_SKU"):
        res = get_product_image(code, mapping=mapping)
        assert res["image_url"] == PLACEHOLDER_IMAGE_URL
        assert res["image_is_placeholder"] is True


def test_duplicate_stock_code_rejected(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    _make_png(img_dir / "a.png")
    _make_png(img_dir / "b.png")
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        [
            "85123A,a.png,exact_sku,local_curated,CC0,,verified",
            "85123A,b.png,exact_sku,local_curated,CC0,,verified",
        ],
    )
    with pytest.raises(ValueError, match="Duplicate StockCode"):
        load_product_image_mapping(csv_path, img_dir)


@pytest.mark.parametrize(
    "bad_name",
    [
        "../secret.png",
        "..\\secret.png",
        "subdir/img.png",
        "/etc/passwd.png",
        "C:\\temp\\img.png",
        "https://example.com/img.png",
        "image.svg",
        "script.exe",
        "bad\x00.png",
    ],
)
def test_unsafe_filenames_and_extensions_rejected(tmp_path: Path, bad_name: str) -> None:
    with pytest.raises(ValueError):
        validate_image_filename(bad_name)
    with pytest.raises(ValueError):
        resolve_safe_image_path(bad_name, images_dir=tmp_path)


def test_enrich_products_preserves_original_fields(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    _make_png(img_dir / "85123A.png")
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        ["85123A,85123A.png,category_fallback,local_curated,CC0,Studio,verified"],
    )
    mapping = load_product_image_mapping(csv_path, img_dir)

    items = [
        {"StockCode": "85123A", "Description": "HEART HOLDER", "recommendation_score": 0.91, "rank": 1},
        {"StockCode": "99999", "Description": "UNMAPPED ITEM", "recommendation_score": 0.42, "rank": 2},
    ]
    enriched = enrich_products_with_images(items, mapping=mapping)
    assert len(enriched) == 2
    assert enriched[0]["recommendation_score"] == 0.91
    assert enriched[0]["rank"] == 1
    assert enriched[0]["image_url"] == "/product-images/85123A.png"
    assert enriched[0]["image_match_type"] == "category_fallback"
    assert enriched[0]["image_is_placeholder"] is False

    assert enriched[1]["recommendation_score"] == 0.42
    assert enriched[1]["image_url"] == PLACEHOLDER_IMAGE_URL
    assert enriched[1]["image_is_placeholder"] is True


def test_pillow_thumbnail_bounds_no_upscale_and_error_handling(tmp_path: Path) -> None:
    large_src = _make_png(tmp_path / "src" / "large.png", size=(800, 600))
    large_dst = tmp_path / "out" / "large.webp"
    info = create_product_thumbnail(large_src, large_dst)
    assert info["original_size"] == (800, 600)
    assert info["thumbnail_size"][0] <= 400 and info["thumbnail_size"][1] <= 400
    assert info["thumbnail_size"] == (400, 300)
    assert large_dst.is_file()

    small_src = _make_png(tmp_path / "src" / "small.png", size=(120, 80))
    small_dst = tmp_path / "out" / "small.webp"
    small_info = create_product_thumbnail(small_src, small_dst)
    assert small_info["thumbnail_size"] == (120, 80)

    corrupt = tmp_path / "src" / "corrupt.png"
    corrupt.write_bytes(b"not a real png")
    with pytest.raises(ValueError, match="Corrupted or unsupported"):
        create_product_thumbnail(corrupt, tmp_path / "out" / "corrupt.webp")

    svg_file = tmp_path / "src" / "icon.svg"
    svg_file.write_text("<svg></svg>", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported source image format"):
        create_product_thumbnail(svg_file, tmp_path / "out" / "icon.webp")

    with pytest.raises(ValueError, match="must differ from source_path"):
        create_product_thumbnail(small_src, small_src)


def test_strict_duplicates_false_retains_first_mapping(tmp_path: Path) -> None:
    img_dir = tmp_path / "images"
    _make_png(img_dir / "first.png")
    _make_png(img_dir / "second.png")
    csv_path = _write_mapping_csv(
        tmp_path / "mapping.csv",
        [
            "85123A,first.png,exact_sku,local_curated,CC0,First Author,verified",
            "85123A,second.png,category_representative,local_curated,CC0,Second Author,verified",
        ],
    )
    mapping = load_product_image_mapping(csv_path, img_dir, strict_duplicates=False)
    assert len(mapping) == 1
    assert mapping["85123A"]["image_filename"] == "first.png"
    assert mapping["85123A"]["match_type"] == "exact_sku"
    assert mapping["85123A"]["attribution"] == "First Author"


def test_exif_orientation_applied_to_thumbnail(tmp_path: Path) -> None:
    from PIL import Image

    src = tmp_path / "src" / "rotated.jpg"
    src.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (120, 60), color=(20, 140, 220))
    exif = img.getexif()
    exif[0x0112] = 6  # Rotate 90 degrees CW (270 CCW) -> swaps 120x60 to 60x120
    img.save(src, format="JPEG", exif=exif)

    dst = tmp_path / "out" / "rotated.webp"
    info = create_product_thumbnail(src, dst)
    assert info["original_size"] == (60, 120)
    assert info["thumbnail_size"] == (60, 120)
    with Image.open(dst) as out_img:
        assert out_img.size == (60, 120)


def test_symlink_outside_images_dir_rejected(tmp_path: Path) -> None:
    images_dir = tmp_path / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    outside_file = tmp_path / "outside.webp"
    outside_file.write_bytes(b"outside")

    symlink_path = images_dir / "escape.webp"
    try:
        symlink_path.symlink_to(outside_file)
    except OSError as exc:
        pytest.skip(f"Symlink creation unavailable on this platform: {exc}")

    with pytest.raises(ValueError, match="resolves outside"):
        resolve_safe_image_path("escape.webp", images_dir=images_dir)


def test_oversized_image_rejected_before_exif_transpose(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PIL import ImageOps

    oversized = _make_png(tmp_path / "src" / "oversized.png", size=(4097, 4097))
    dst = tmp_path / "out" / "oversized.webp"

    def _fail_if_called(*_args, **_kwargs):
        raise AssertionError("ImageOps.exif_transpose should not be called on oversized images")

    monkeypatch.setattr(ImageOps, "exif_transpose", _fail_if_called)

    with pytest.raises(ValueError, match="exceed safe bounds"):
        create_product_thumbnail(oversized, dst)
    assert not dst.exists()
