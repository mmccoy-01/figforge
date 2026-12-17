"""Tests for immutable uploaded asset handling."""

from pathlib import Path

import pytest
from PIL import Image

from figforge.assets import AssetStore, AssetValidationError


def test_png_upload_is_copied_without_changing_bytes(tmp_path: Path) -> None:
    source = tmp_path / "source image.png"
    Image.new("RGB", (37, 19), color=(18, 82, 74)).save(source, format="PNG")
    original_bytes = source.read_bytes()
    store = AssetStore(tmp_path / "assets")

    record = store.import_upload(source, original_filename=r"experiment\gel.png")

    stored = store.root / record.storage_filename
    assert stored.read_bytes() == original_bytes
    assert (record.width, record.height) == (37, 19)
    assert record.filename == "gel.png"
    assert record.mime_type == "image/png"
    assert record.url.startswith("/assets/")


def test_jpeg_uses_format_not_untrusted_extension(tmp_path: Path) -> None:
    source = tmp_path / "looks-like-a-png.png"
    Image.new("RGB", (20, 10), color="white").save(source, format="JPEG")
    store = AssetStore(tmp_path / "assets")

    record = store.import_upload(source, original_filename="blot.png")

    assert record.storage_filename.endswith(".jpg")
    assert record.mime_type == "image/jpeg"


def test_non_image_upload_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "notes.png"
    source.write_text("not an image", encoding="utf-8")
    store = AssetStore(tmp_path / "assets")

    with pytest.raises(AssetValidationError, match="not a readable image"):
        store.import_upload(source, original_filename=source.name)


def test_16_bit_tiff_keeps_source_and_creates_png_preview(tmp_path: Path) -> None:
    source = tmp_path / "high-dynamic-range.tiff"
    image = Image.new("I;16", (32, 12))
    for y in range(image.height):
        for x in range(image.width):
            image.putpixel((x, y), 1000 + x * 1700 + y * 23)
    image.save(source, format="TIFF")
    original_bytes = source.read_bytes()
    store = AssetStore(tmp_path / "assets")

    record = store.import_upload(source, original_filename="blot_16bit.tiff")

    stored_source = store.root / record.storage_filename
    preview = store.root / str(record.preview_filename)
    assert stored_source.read_bytes() == original_bytes
    assert record.storage_filename.endswith(".tif")
    assert record.mime_type == "image/tiff"
    assert record.source_url.endswith(".tif")
    assert record.url.endswith(".preview.png")
    assert preview.is_file()
    with Image.open(preview) as rendered:
        assert rendered.format == "PNG"
        assert rendered.size == image.size
        assert rendered.getextrema()[0] < rendered.getextrema()[1]


def test_16_bit_previews_record_their_range_and_can_share_one(tmp_path):
    from PIL import Image

    from figforge.assets import AssetStore

    def tiff(name, low, high):
        path = tmp_path / name
        img = Image.new("I;16", (2, 2))
        img.putdata([low, 500, 500, high])
        img.save(path)
        return path

    store = AssetStore(tmp_path / "assets")
    a, b = tiff("a.tif", 0, 1000), tiff("b.tif", 200, 60000)
    own_a = store.import_upload(a, original_filename="a.tif")
    own_b = store.import_upload(b, original_filename="b.tif")
    assert store.display_range(own_a) == (0.0, 1000.0) and store.display_range(own_b) == (200.0, 60000.0)
    pixel = lambda rec: Image.open(store.root / str(rec.preview_filename)).convert("L").getpixel((1, 0))
    assert pixel(own_a) != pixel(own_b)        # the same original value 500 looks different on its own scale
    shared = (0.0, 60000.0)
    s_a = store.import_upload(a, original_filename="a.tif", display_range=shared)
    s_b = store.import_upload(b, original_filename="b.tif", display_range=shared)
    assert pixel(s_a) == pixel(s_b) and store.display_range(s_a) == shared
