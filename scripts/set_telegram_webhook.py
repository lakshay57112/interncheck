"""Point your Telegram bot at the deployed app.

Usage (after deploying and setting the env vars on Render):
    python scripts/set_telegram_webhook.py https://your-app.onrender.com
"""
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

if len(sys.argv) != 2:
    sys.exit("Usage: python scripts/set_telegram_webhook.py https://your-app.onrender.com")

token = os.getenv("TELEGRAM_BOT_TOKEN")
secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
if not token:
    sys.exit("Set TELEGRAM_BOT_TOKEN in your .env first")

url = sys.argv[1].rstrip("/") + "/telegram/webhook"
payload = {"url": url, "allowed_updates": ["message", "edited_message"]}
if secret:
    payload["secret_token"] = secret
resp = httpx.post(f"https://api.telegram.org/bot{token}/setWebhook", json=payload, timeout=20)
print(resp.json())
