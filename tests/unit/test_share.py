"""Invite / share link helpers."""

from __future__ import annotations

from app.bot.share import (
    invite_bot_link,
    invite_start_payload,
    parse_invite_payload,
    parse_source_payload,
    resolve_start_source,
    source_bot_link,
    telegram_share_url,
)


def test_invite_payload_roundtrip() -> None:
    assert invite_start_payload(252142674) == "ref_252142674"
    assert parse_invite_payload("ref_252142674") == 252142674
    assert parse_invite_payload("ref_0") is None
    assert parse_invite_payload("spam") is None
    assert parse_invite_payload(None) is None


def test_invite_bot_link() -> None:
    assert (
        invite_bot_link("Docs_Queue_Monitor_bot", 42)
        == "https://t.me/Docs_Queue_Monitor_bot?start=ref_42"
    )
    assert invite_bot_link("@Docs_Queue_Monitor_bot", 42).startswith(
        "https://t.me/Docs_Queue_Monitor_bot"
    )


def test_telegram_share_url_contains_link_and_text() -> None:
    url = telegram_share_url(
        bot_username="Docs_Queue_Monitor_bot",
        referrer_telegram_id=42,
        text="Hello bot",
    )
    assert url.startswith("https://t.me/share/url?")
    assert "Docs_Queue_Monitor_bot" in url
    assert "ref_42" in url
    assert "Hello" in url


def test_source_link_and_parse() -> None:
    assert (
        source_bot_link("@Docs_Queue_Monitor_bot", "fb_budejovice")
        == "https://t.me/Docs_Queue_Monitor_bot?start=src_fb_budejovice"
    )
    assert parse_source_payload("src_fb_budejovice") == "fb_budejovice"
    assert parse_source_payload("SRC_FB-Praha") == "fb-praha"
    assert parse_source_payload("src_") is None
    assert parse_source_payload("src_bad tag") is None
    assert parse_source_payload("ref_42") is None


def test_source_link_rejects_bad_tag() -> None:
    import pytest

    with pytest.raises(ValueError):
        source_bot_link("bot", "with space")


def test_resolve_start_source() -> None:
    assert resolve_start_source(None, self_telegram_id=1) == "telegram"
    assert resolve_start_source("garbage", self_telegram_id=1) == "telegram"
    assert resolve_start_source("ref_42", self_telegram_id=1) == "ref:42"
    assert resolve_start_source("ref_42", self_telegram_id=42) == "telegram"
    assert resolve_start_source("src_fb_praha", self_telegram_id=1) == "src:fb_praha"
