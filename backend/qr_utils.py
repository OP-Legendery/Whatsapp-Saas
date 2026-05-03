"""
QR code and Short link generation utilities.
"""

import secrets
import qrcode
import io
import base64
from typing import Optional


def generate_short_code(length: int = 6) -> str:
    """Generate a unique short code for URL shortening."""
    return secrets.token_urlsafe(length)[:length]


def generate_qr_code(data: str, size: int = 300) -> str:
    """Generate a QR code as a base64-encoded PNG string."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    img_bytes = buffer.getvalue()
    return base64.b64encode(img_bytes).decode("utf-8")


def generate_click_tracking_url(base_url: str, short_code: str, org_id: str) -> str:
    """Generate a click-tracking URL with embedded org metadata."""
    return f"{base_url}/track/{short_code}?org={org_id}"


def validate_short_code(code: str) -> bool:
    """Validate that a short code meets security requirements."""
    if len(code) < 4 or len(code) > 12:
        return False
    if not code.replace("-", "").replace("_", "").isalnum():
        return False
    return True