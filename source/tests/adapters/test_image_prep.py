import io

import pytest
from PIL import Image

from bill_decoder.adapters.image_prep import (
    MAX_UPLOAD_BYTES,
    TARGET_LONG_SIDE_PX,
    PillowImagePreparer,
)
from bill_decoder.domain.errors import ImageRejectedError


def _image_bytes(size: tuple[int, int], fmt: str = "PNG") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "white").save(buffer, format=fmt)
    return buffer.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "WEBP"])
def test_supported_formats_are_reencoded_as_png(fmt: str) -> None:
    prepared = PillowImagePreparer().prepare(_image_bytes((1300, 1800), fmt))
    assert prepared.media_type == "image/png"
    assert prepared.data.startswith(b"\x89PNG")
    assert len(prepared.sha256) == 64


def test_same_input_gives_same_hash() -> None:
    raw = _image_bytes((1300, 1800))
    assert PillowImagePreparer().prepare(raw).sha256 == PillowImagePreparer().prepare(raw).sha256


def test_large_images_are_downscaled() -> None:
    prepared = PillowImagePreparer().prepare(_image_bytes((3000, 4000)))
    assert max(prepared.width, prepared.height) == TARGET_LONG_SIDE_PX


def test_small_screenshots_are_upscaled() -> None:
    prepared = PillowImagePreparer().prepare(_image_bytes((700, 980)))
    assert (prepared.width, prepared.height) == (1400, 1960)


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"PK\x03\x04 a zip file",
        b"%PDF-1.7",
        b"<svg onload=alert(1)>",
        b"\x89PNG\r\n\x1a\n corrupted body",
        b"\xff\xd8\xff truncated jpeg",
    ],
)
def test_non_images_and_corrupt_files_are_rejected(raw: bytes) -> None:
    with pytest.raises(ImageRejectedError):
        PillowImagePreparer().prepare(raw)


def test_tiny_image_is_rejected() -> None:
    with pytest.raises(ImageRejectedError, match="too small"):
        PillowImagePreparer().prepare(_image_bytes((1, 1)))


def test_oversized_upload_is_rejected_before_decoding() -> None:
    with pytest.raises(ImageRejectedError, match="limit"):
        PillowImagePreparer().prepare(b"\x89PNG\r\n\x1a\n" + b"0" * MAX_UPLOAD_BYTES)


def test_decompression_bomb_is_rejected() -> None:
    bomb = _image_bytes((9000, 9000))  # 81 MP of white compresses to a few hundred KB
    with pytest.raises(ImageRejectedError):
        PillowImagePreparer().prepare(bomb)
