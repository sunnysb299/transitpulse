"""Shrink and re-encode the glasses photo before upload.
A 12MP photo is several MB; the model reads boards fine at ~1568 px on the long edge,
and a smaller upload is the cheapest latency win we control."""
import base64
import io

from PIL import Image, ImageOps

MAX_EDGE = 1568


def prepare(image_bytes: bytes, max_edge: int = MAX_EDGE, quality: int = 85) -> tuple[str, str]:
    """Return (media_type, base64_data)."""
    img = Image.open(io.BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img)  # respect camera rotation
    img = img.convert("RGB")
    img.thumbnail((max_edge, max_edge))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return "image/jpeg", base64.standard_b64encode(buf.getvalue()).decode("ascii")
