"""Verify Meta's signature against the original HTTP request body."""

import hashlib
import hmac


def verify_meta_signature(body: bytes, signature: str | None, app_secret: str) -> bool:
    if not app_secret or not signature:
        return False
    expected = "sha256=" + hmac.new(app_secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode("ascii"), signature.encode("utf-8"))
