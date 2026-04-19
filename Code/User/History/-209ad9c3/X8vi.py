import requests
import json
import os


# os.environ['TELEGRAM_BOT_TOKEN'] =

# TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
# TELEGRAM_USER_ID = os.environ["TELEGRAM_USER_ID"]

# Models to prioritize, in order
PRIORITY_MODELS = [
    # "boston 13",
    # "adios pro 4",
    # "evo sl",
    "Runfalcon 5"
]

# Your size — Adidas uses EU sizing in the API
SIZE = "13"  # change this

SEARCH_QUERIES = ["boston 13", "adizero adios pro 4", "adizero evo sl"]

ADIDAS_API = "https://www.adidas.com/api/plp/content-engine"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.adidas.com/us/search?q=boston+13",
    "Origin": "https://www.adidas.com",
    "sec-ch-ua": '"Google Chrome";v="123", "Not:A-Brand";v="8"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}


def search(query: str) -> list[dict]:
    session = requests.Session()
    # First hit the search page like a real browser would
    session.get(
        f"https://www.adidas.com/us/search?q={query.replace(' ', '+')}",
        headers=HEADERS,
        timeout=15,
    )
    # Then hit the API with the session cookies established
    resp = session.get(
        ADIDAS_API,
        params={"query": query, "start": 0, "sz": 48},
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return data.get("raw", {}).get("itemList", {}).get("items", [])


def is_priority(name: str) -> bool:
    name = name.lower()
    print(f"{name=}")
    for priority_model in PRIORITY_MODELS:
        if priority_model in name:
            return True
    return False


def has_size(product: dict, size: str) -> bool:
    # Adidas returns available sizes in a list under 'variantSizes' or similar
    # If the field is absent, assume size availability unknown — include it anyway
    sizes = product.get("variantSizes", [])
    if not sizes:
        return True
    return any(str(size) in str(s) for s in sizes)


def find_sales() -> list[dict]:
    seen = set()
    sales = []

    for query in SEARCH_QUERIES:
        try:
            items = search(query)
        except Exception as e:
            print(f"Search failed for '{query}': {e}")
            continue

        for item in items:
            pid = item.get("productId")
            if pid in seen:
                continue
            seen.add(pid)

            price = float(item.get("price", 0) or 0)
            sale_price = float(item.get("salePrice", 0) or 0)

            # Only include if actually on sale
            if sale_price <= 0 or sale_price >= price:
                continue

            if not is_priority(item.get("displayName", "")):
                continue

            # Only include if size is available
            if not has_size(item, SIZE):
                continue

            discount_pct = round((1 - sale_price / price) * 100)

            sales.append(
                {
                    "name": item.get("displayName", "Unknown"),
                    "price": price,
                    "sale_price": sale_price,
                    "discount_pct": discount_pct,
                    "url": f"https://www.adidas.com{item.get('link', '')}",
                    "priority": is_priority(item.get("displayName", "")),
                }
            )

    # Sort: priority items first, then by discount descending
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


def format_message(sales: list[dict]) -> str:
    if not sales:
        return "👟 No Adidas sales found in your size right now."

    lines = [f"👟 Adidas Sales — Size {SIZE}\n"]

    for s in sales:
        flag = "⭐ " if s["priority"] else ""
        lines.append(
            f"{flag}{s['name']}\n"
            f"~~${s['price']:.0f}~~ → ${s['sale_price']:.0f} ({s['discount_pct']}% off)\n"
            f"{s['url']}\n"
        )

    return "\n".join(lines)


if __name__ == "__main__":
    sales = find_sales()
    message = format_message(sales)
    # send_telegram(message)
    print(message)
