"""Upload hardening and image preparation (SEC-01): magic bytes, size/pixel caps, re-encode."""

from __future__ import annotations

import hashlib
import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from bill_decoder.domain.errors import ImageRejectedError
from bill_decoder.domain.image import PreparedImage

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40_000_000
MIN_SIDE_PX = 200
TARGET_LONG_SIDE_PX = 2400  # big enough for small bill print, inside the API's image limits
_SMALL_LONG_SIDE_PX = 1200

_MAGIC: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "PNG"),
    (b"\xff\xd8\xff", "JPEG"),
)


def _sniff(raw: bytes) -> str | None:
    for magic, kind in _MAGIC:
        if raw.startswith(magic):
            return kind
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "WEBP"
    return None


class PillowImagePreparer:
    """Validate untrusted bytes, then decode, EXIF-rotate, resize and re-encode as PNG."""

    def prepare(self, raw: bytes) -> PreparedImage:
        """Return a safe PNG. Raises ImageRejectedError with the reason in the log message."""
        if len(raw) > MAX_UPLOAD_BYTES:
            raise ImageRejectedError(f"upload is {len(raw)} bytes, limit {MAX_UPLOAD_BYTES}")
        kind = _sniff(raw)
        if kind is None:
            raise ImageRejectedError("magic bytes are not PNG, JPEG or WEBP")
        image = self._decode(raw, kind)
        image = self._normalise(image)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        data = buffer.getvalue()
        return PreparedImage(
            data=data,
            media_type="image/png",
            sha256=hashlib.sha256(data).hexdigest(),
            width=image.width,
            height=image.height,
        )

    @staticmethod
    def _decode(raw: bytes, kind: str) -> Image.Image:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(raw), formats=[kind]) as probe:
                    if probe.width * probe.height > MAX_PIXELS:
                        raise ImageRejectedError(f"{probe.width}x{probe.height} exceeds pixel cap")
                    probe.verify()
                image = Image.open(io.BytesIO(raw), formats=[kind])
                image.load()
        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            ValueError,
            Image.DecompressionBombWarning,
            Image.DecompressionBombError,
        ) as error:
            raise ImageRejectedError(
                f"image could not be decoded: {type(error).__name__}"
            ) from error
        if min(image.size) < MIN_SIDE_PX:
            raise ImageRejectedError(f"image is too small ({image.width}x{image.height})")
        return image

    @staticmethod
    def _normalise(image: Image.Image) -> Image.Image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        long_side = max(image.size)
        if long_side > TARGET_LONG_SIDE_PX or long_side < _SMALL_LONG_SIDE_PX:
            scale = TARGET_LONG_SIDE_PX / long_side if long_side > TARGET_LONG_SIDE_PX else 2
            size = (round(image.width * scale), round(image.height * scale))
            image = image.resize(size, Image.Resampling.LANCZOS)
        return image
