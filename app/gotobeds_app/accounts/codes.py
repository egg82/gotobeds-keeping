"""Transfer codes: eight characters of ALPHABET (about 40 bits), shown "ABCD-EFGH", working once within CODE_TTL_S. Stored
only as an HMAC-SHA256 of the code under a server key, so a copied database holds nothing to try without the key."""

import hashlib
import hmac
import re
import secrets

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no I, O, 0 or 1: nothing to misread
LENGTH = 8
_GAPS = re.compile(r"[\s\-]+")


def make() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))


def shown(code: str) -> str:
    half = LENGTH // 2
    return code[:half] + "-" + code[half:]


def normal(typed: str) -> str | None:
    """A code as stored: typed in any case with or without spaces and dashes; else None."""
    code = _GAPS.sub("", typed.strip()).upper()
    if len(code) != LENGTH or any(ch not in ALPHABET for ch in code):
        return None
    return code


def digest(key: bytes, code: str) -> bytes:
    return hmac.new(key, code.encode(), hashlib.sha256).digest()
