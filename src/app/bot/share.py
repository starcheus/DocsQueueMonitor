"""Helpers for invite / share deep links."""

from __future__ import annotations

import re
from urllib.parse import quote

# Campaign tags for tracked links: https://t.me/<bot>?start=src_<tag>
# Telegram allows A-Z a-z 0-9 _ - in start payloads (max 64 chars).
SOURCE_PREFIX = "src_"
_TAG_RE = re.compile(r"^[a-z0-9_-]{1,40}$")


def invite_start_payload(referrer_telegram_id: int) -> str:
    return f"ref_{referrer_telegram_id}"


def parse_invite_payload(payload: str | None) -> int | None:
    """Return referrer telegram_id from `/start ref_<id>`, else None."""
    if not payload:
        return None
    raw = payload.strip()
    if not raw.startswith("ref_"):
        return None
    value = raw[4:]
    if not value.isdigit():
        return None
    referrer_id = int(value)
    return referrer_id if referrer_id > 0 else None


def invite_bot_link(bot_username: str, referrer_telegram_id: int) -> str:
    username = bot_username.lstrip("@")
    return f"https://t.me/{username}?start={invite_start_payload(referrer_telegram_id)}"


def telegram_share_url(*, bot_username: str, referrer_telegram_id: int, text: str) -> str:
    """Open Telegram share sheet with invite link + prefilled message."""
    link = invite_bot_link(bot_username, referrer_telegram_id)
    return f"https://t.me/share/url?url={quote(link, safe='')}&text={quote(text, safe='')}"


def source_start_payload(tag: str) -> str:
    """Payload for a tracked campaign link, e.g. ``src_fb_budejovice``."""
    clean = tag.strip().lower()
    if not _TAG_RE.match(clean):
        raise ValueError(f"invalid source tag: {tag!r} (use a-z, 0-9, _ or -, max 40)")
    return f"{SOURCE_PREFIX}{clean}"


def source_bot_link(bot_username: str, tag: str) -> str:
    username = bot_username.lstrip("@")
    return f"https://t.me/{username}?start={source_start_payload(tag)}"


def parse_source_payload(payload: str | None) -> str | None:
    """Return campaign tag from ``/start src_<tag>``, else None."""
    if not payload:
        return None
    raw = payload.strip().lower()
    if not raw.startswith(SOURCE_PREFIX):
        return None
    tag = raw[len(SOURCE_PREFIX) :]
    return tag if _TAG_RE.match(tag) else None


def resolve_start_source(payload: str | None, *, self_telegram_id: int) -> str:
    """Map a /start payload to the value stored in ``users.source``.

    ``ref_<id>`` -> ``ref:<id>`` (not for self-invites), ``src_<tag>`` -> ``src:<tag>``,
    anything else -> ``telegram``.
    """
    referrer_id = parse_invite_payload(payload)
    if referrer_id is not None and referrer_id != self_telegram_id:
        return f"ref:{referrer_id}"
    tag = parse_source_payload(payload)
    if tag is not None:
        return f"src:{tag}"
    return "telegram"
