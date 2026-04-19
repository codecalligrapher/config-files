import os
import requests


def send_telegram(message: str):
    requests.post(
        f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
        json={
            "chat_id": os.environ["TELEGRAM_USER_ID"],
            "text": message,
            "parse_mode": "HTML",
        },
        timeout=10,
    )
