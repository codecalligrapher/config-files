import requests
import json
import os


# os.environ['TELEGRAM_BOT_TOKEN'] =

TELEGRAM_BOT_TOKEN = "8583229683:AAH4mOmwQSCFnWdPT2li_pkvVNq8byvKQnw"
TELEGRAM_USER_ID = 6737229765

SIZE = "10"  # change this

SEARCHES = [
    "adizero boston 13",
    "adizero adios pro 4",
    "adizero evo sl",
]

PRIORITY_KEYWORDS = ["boston 13", "adios pro 4", "evo sl"]

API_URL = "https://www.adidas.com/api/plp/content-engine"  # update with exact URL from devtools

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.adidas.com/us/search",
    "Origin": "https://www.adidas.com",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}


def fetch_all_pages(session, query: str) -> list[dict]:
    products = []
    page = 0

    while True:
        resp = session.get(
            API_URL,
            params={"q": query, "page": page},
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()

        batch = data.get("products", [])
        products.extend(batch)

        pagination = data.get("pagination", {})
        if page >= pagination.get("totalPages", 1) - 1:
            break
        page += 1

    return products


def is_priority(name: str) -> bool:
    name = name.lower()
    return any(k in name for k in PRIORITY_KEYWORDS)


def find_sales() -> list[dict]:
    session = requests.Session()
    # Prime session cookies with a page visit first
    session.get(
        "https://www.adidas.com/us/search?q=boston+13", headers=HEADERS, timeout=15
    )

    seen = set()
    sales = []

    for query in SEARCHES:
        try:
            items = fetch_all_pages(session, query)
        except Exception as e:
            print(f"Failed for '{query}': {e}")
            continue

        for item in items:
            pid = item.get("ec_product_id")
            if not pid or pid in seen:
                continue
            seen.add(pid)

            price = float(item.get("ec_price") or 0)
            sale_price = item.get("ec_promo_price")

            if not sale_price:
                continue  # not on sale

            sale_price = float(sale_price)
            if sale_price >= price:
                continue  # promo price isn't actually lower

            discount_pct = round((1 - sale_price / price) * 100)
            name = item.get("ec_name", "Unknown")

            sales.append(
                {
                    "name": name,
                    "price": price,
                    "sale_price": sale_price,
                    "discount_pct": discount_pct,
                    "url": f"https://www.adidas.com/us/{pid}.html",
                    "priority": is_priority(name),
                    "badge": item.get("additionalFields", {}).get("badge", ""),
                }
            )

    sales.sort(key=lambda x: (not x["priority"], -x["discount_pct"]))
    return sales


def send_telegram(message: str):
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
        json={
            "chat_id": TELEGRAM_USER_ID,
            "text": message,
            "parse_mode": "HTML",
        },
        timeout=10,
    )


def format_message(sales: list[dict], size: str) -> str:
    if not sales:
        return "👟 No Adidas sales found right now."

    lines = [f"👟 <b>Adidas Sales — Size {size}</b>\n"]
    for s in sales:
        flag = "⭐ " if s["priority"] else ""
        badge = f" [{s['badge']}]" if s["badge"] else ""
        lines.append(
            f"{flag}<b>{s['name']}</b>{badge}\n"
            f"<s>${s['price']:.0f}</s> → <b>${s['sale_price']:.0f}</b> ({s['discount_pct']}% off)\n"
            f"{s['url']}\n"
        )

    return "\n".join(lines)


if __name__ == "__main__":
    sales = find_sales()
    message = format_message(sales, SIZE)
    send_telegram(message)
    print(message)
# ```

# One thing you need to do first — in DevTools, copy the **exact full URL** of the API call you saw. It will look something like:
# ```
# https://www.adidas.com/api/plp/content-engine/search?...
# ```

# or a Coveo endpoint like:
# ```
# https://platform.cloud.coveo.com/rest/search/v2?...
