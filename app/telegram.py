"""Telegram bot: forward an offer (text or screenshot) to the bot and get the verdict back.

Uses the plain Bot API over HTTPS with a webhook, so it runs inside the same free Render web service.
"""
from __future__ import annotations

import html
import logging

from .config import get_settings
from .net import client
from .pipeline import CheckRequest, run_check
from .storage import record_check

log = logging.getLogger("interncheck.telegram")
_lang: dict[int, str] = {}  # chat_id -> "en" / "hi" (resets on restart; fine for a bot this simple)

HELP = (
    "<b>InternCheck</b> — internship fee-scam checker \U0001F6A9\n\n"
    "Forward me any internship offer (text or screenshot) and I'll check it for scam warning signs.\n\n"
    "/hindi — replies in Hindi\n/english — replies in English\n\n"
    "Remember: genuine internships never ask you to pay."
)


def _api(method: str) -> str:
    return f"https://api.telegram.org/bot{get_settings().telegram_bot_token}/{method}"


async def send(chat_id: int, text: str) -> None:
    try:
        await client().post(_api("sendMessage"), json={"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                                                        "disable_web_page_preview": True})
    except Exception as exc:
        log.warning("Telegram send failed: %s", exc)


async def _download_photo(photo_sizes: list[dict]) -> tuple[bytes, str] | None:
    file_id = max(photo_sizes, key=lambda p: p.get("file_size", 0))["file_id"]
    resp = await client().get(_api("getFile"), params={"file_id": file_id})
    path = resp.json().get("result", {}).get("file_path")
    if not path:
        return None
    data = await client().get(f"https://api.telegram.org/file/bot{get_settings().telegram_bot_token}/{path}")
    return data.content, "image/jpeg"


def format_verdict(result: dict, lang: str) -> str:
    v = result.get("verdict")
    if not v:
        return html.escape(result.get("message", "Sorry, I couldn't check that."))
    icon = {"high": "\U0001F534", "medium": "\U0001F7E0", "low": "\U0001F7E2"}[v["level"]]
    hi = lang == "hi"
    lines = [f"{icon} <b>{html.escape(v['headline_hi'] if hi else v['headline_en'])}</b>",
             f"{'जोखिम स्कोर' if hi else 'Risk score'}: <b>{v['score']}/100</b>", ""]
    top = v["signals"][:5]
    if top:
        lines.append("<b>" + ("क्यों:" if hi else "Why:") + "</b>")
        lines += [f"• {html.escape(s['label_hi'] if hi else s['label_en'])}" for s in top]
    elif v["trust_signals"]:
        lines += [f"✅ {html.escape(s['label_hi'] if hi else s['label_en'])}" for s in v["trust_signals"][:3]]
    if v["level"] != "low":
        lines += ["", "इंटर्नशिप के लिए कभी पैसे न दें। शिकायत: cybercrime.gov.in या 1930" if hi
                  else "Never pay for an internship. Report: cybercrime.gov.in or call 1930"]
    url = get_settings().public_url
    if url:
        lines += ["", f"{'पूरी रिपोर्ट' if hi else 'Full report with evidence'}: {url}"]
    return "\n".join(lines)


async def handle_update(update: dict) -> None:
    msg = update.get("message") or update.get("edited_message") or {}
    chat_id = msg.get("chat", {}).get("id")
    if not chat_id:
        return
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if text in {"/start", "/help"}:
        await send(chat_id, HELP)
        return
    if text in {"/hindi", "/english"}:
        _lang[chat_id] = "hi" if text == "/hindi" else "en"
        await send(chat_id, "ठीक है, अब मैं हिंदी में जवाब दूँगा।" if text == "/hindi" else "OK, replying in English.")
        return
    files = []
    if msg.get("photo"):
        photo = await _download_photo(msg["photo"])
        if photo:
            files.append((photo[0], photo[1], "telegram.jpg"))
    if not text and not files:
        await send(chat_id, "Send me the offer as text or a screenshot.")
        return
    lang = _lang.get(chat_id, "en")
    await send(chat_id, "\U0001F50D जाँच हो रही है…" if lang == "hi" else "\U0001F50D Checking this offer…")
    result = await run_check(CheckRequest(text=text, files=files, lang=lang))
    await record_check(result.get("facts"), (result.get("verdict") or {}).get("level"))
    await send(chat_id, format_verdict(result, lang))
