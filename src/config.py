import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

HTTP_PROXY = os.getenv("HTTP_PROXY", "").strip() or None
HTTPS_PROXY = os.getenv("HTTPS_PROXY", "").strip() or None

# Prefer HTTPS_PROXY, fallback to HTTP_PROXY
PROXY_URL = HTTPS_PROXY or HTTP_PROXY

TASKS_FILE = os.getenv("TASKS_FILE", "tasks.json")
STATE_FILE = os.getenv("STATE_FILE", "data/state.json")

