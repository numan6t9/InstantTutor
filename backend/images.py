"""Restrict uploads to three explicit raster decoders and discard all metadata."""

import pyvips
from fastapi import HTTPException

pyvips.cache_set_max(0)


def normalize(raw: bytes) -> bytes:
    if len(raw) > 5_000_000:
        raise HTTPException(413, "Maximum file size is 5 MB")
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        loader = pyvips.Image.pngload_buffer
    elif raw.startswith(b"\xff\xd8\xff"):
        loader = pyvips.Image.jpegload_buffer
    elif raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        loader = pyvips.Image.webpload_buffer
    else:
        raise HTTPException(422, "Choose a JPG, PNG or WebP image")
    try:
        image = loader(raw, access="sequential", fail_on="error")
        if (
            image.width * image.height > 12_000_000
            or max(image.width, image.height) > 16000
        ):
            raise HTTPException(413, "Image dimensions are too large")
        if image.get_typeof("n-pages") and image.get("n-pages") > 1:
            raise HTTPException(422, "Choose a still image")
        image = image.autorot()
        scale = 1800 / max(image.width, image.height)
        if scale < 1:
            image = image.resize(scale)
        return image.webpsave_buffer(Q=89, keep="none")
    except pyvips.Error:
        raise HTTPException(422, "Image could not be decoded") from None
