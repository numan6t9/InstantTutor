import pyvips
import pytest
from fastapi import HTTPException
from images import normalize


@pytest.mark.parametrize("ext", [".jpg", ".png", ".webp"])
def test_raster_upload(ext):
    raw = pyvips.Image.black(2000, 100).write_to_buffer(ext)
    output = pyvips.Image.webpload_buffer(normalize(raw))
    assert (output.width, output.height) == (1800, 90)


@pytest.mark.parametrize(
    "payload,code",
    [(b"<svg/>", 422), (b"\x89PNG\r\n\x1a\ninvalid", 422), (b"x" * 5000001, 413)],
)
def test_reject_malformed(payload, code):
    with pytest.raises(HTTPException) as ex:
        normalize(payload)
    assert ex.value.status_code == code
