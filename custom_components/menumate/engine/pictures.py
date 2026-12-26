"""Egne billeder til opskrifterne: filnavne, adresser og kontrol af det, der bliver lagt op.

Et billede er valgfrit. Det er enten et link til en hjemmeside eller en fil, I selv har lagt op.
Filerne har tilfældige navne, for kortet kan ikke sende et login med, når det henter et billede."""

from __future__ import annotations

import base64
import binascii
import re
from typing import Any

PICTURES_URL = "/api/menumate/pictures"
MAX_PICTURE = 5_000_000
TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
_NAME = re.compile(r"[0-9a-f]{32}\.(?:jpg|png|webp)")


def web_url(value: Any) -> str:
    """Linket, hvis det er et almindeligt link til en hjemmeside. Ellers tom tekst."""
    text = str(value or "").strip()
    return text if re.match(r"https?://[^\s/]+", text, re.IGNORECASE) and len(text) < 2000 else ""


def is_picture_name(name: Any) -> bool:
    return isinstance(name, str) and _NAME.fullmatch(name) is not None


def picture_url(name: str) -> str:
    return f"{PICTURES_URL}/{name}"


def own_picture(value: Any) -> str:
    """Filnavnet, hvis billedet er et, I selv har lagt op. Ellers tom tekst."""
    base, _, name = str(value or "").strip().rpartition("/")
    return name if base == PICTURES_URL and is_picture_name(name) else ""


def clean_picture(value: Any) -> str:
    """Et link til en hjemmeside eller jeres eget billede. Alt andet er intet billede."""
    name = own_picture(value)
    return picture_url(name) if name else web_url(value)


def picture_type(data: bytes) -> str:
    """Endelsen ud fra indholdet, ikke navnet. Tom tekst, hvis det ikke er et billede."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return ""


def pack(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def unpack(value: Any) -> bytes | None:
    """Et billede fra en gemt fil. ``None``, hvis det er ødelagt eller for stort."""
    if not isinstance(value, str) or not value or len(value) > MAX_PICTURE * 4 // 3 + 4:
        return None
    try:
        data = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        return None
    return data if len(data) <= MAX_PICTURE and picture_type(data) else None
