import requests
import json
import os


# os.environ['TELEGRAM_BOT_TOKEN'] =

TELEGRAM_BOT_TOKEN = "8583229683:AAH4mOmwQSCFnWdPT2li_pkvVNq8byvKQnw"
TELEGRAM_USER_ID = 6737229765

# # Models to prioritize, in order
# PRIORITY_MODELS = ["boston 13", "adios pro 4", "evo", "runfalcon 5", "ultraboost 5x"]

# # Your size — Adidas uses EU sizing in the API
# SIZE = "13"  # change this

# SEARCH_QUERIES = ["boston 13", "adizero adios pro 4", "evo sl"]

# ADIDAS_API = "https://www.adidas.com/api/plp/content-engine"

# HEADERS = {
#     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
#     "Accept": "application/json, text/plain, */*",
#     "Accept-Language": "en-US,en;q=0.9",
#     "Accept-Encoding": "gzip, deflate, br",
#     "Referer": "https://www.adidas.com/us/search?q=boston+13",
#     "Origin": "https://www.adidas.com",
#     "sec-ch-ua": '"Google Chrome";v="123", "Not:A-Brand";v="8"',
#     "sec-ch-ua-mobile": "?0",
#     "sec-ch-ua-platform": '"Windows"',
#     "Sec-Fetch-Dest": "empty",
#     "Sec-Fetch-Mode": "cors",
#     "Sec-Fetch-Site": "same-origin",
# }


# def search(query: str) -> list[dict]:
#     session = requests.Session()
#     # First hit the search page like a real browser would
#     session.get(
#         f"https://www.adidas.com/us/search?q={query.replace(' ', '+')}",
#         headers=HEADERS,
#         timeout=15,
#     )
#     # Then hit the API with the session cookies established
#     resp = session.get(
#         ADIDAS_API,
#         params={"query": query, "start": 0, "sz": 48},
#         headers=HEADERS,
#         timeout=15,
#     )
#     resp.raise_for_status()
#     data = resp.json()
#     return data.get("raw", {}).get("itemList", {}).get("items", [])


# def is_priority(name: str) -> bool:
#     name = name.lower()
#     print(f"{name=}")
#     for priority_model in PRIORITY_MODELS:
#         if priority_model in name:
#             return True
#     return False


# def has_size(product: dict, size: str) -> bool:
#     # Adidas returns available sizes in a list under 'variantSizes' or similar
#     # If the field is absent, assume size availability unknown — include it anyway
#     sizes = product.get("variantSizes", [])
#     if not sizes:
#         return True
#     return any(str(size) in str(s) for s in sizes)


# def find_sales() -> list[dict]:
#     seen = set()
#     sales = []

#     for query in SEARCH_QUERIES:
#         try:
#             items = search(query)
#         except Exception as e:
#             print(f"Search failed for '{query}': {e}")
#             continue

#         for item in items:
#             pid = item.get("productId")
#             if pid in seen:
#                 continue
#             seen.add(pid)

#             price = float(item.get("price", 0) or 0)
#             sale_price = float(item.get("salePrice", 0) or 0)

#             # Only include if actually on sale
#             if sale_price <= 0 or sale_price >= price:
#                 continue

#             if not is_priority(item.get("displayName", "")):
#                 continue

#             # Only include if size is available
#             if not has_size(item, SIZE):
#                 continue

#             discount_pct = round((1 - sale_price / price) * 100)

#             sales.append(
#                 {
#                     "name": item.get("displayName", "Unknown"),
#                     "price": price,
#                     "sale_price": sale_price,
#                     "discount_pct": discount_pct,
#                     "url": f"https://www.adidas.com{item.get('link', '')}",
#                     "priority": is_priority(item.get("displayName", "")),
#                 }
#             )

#     # Sort: priority items first, then by discount descending
#     sales.sort(key=lambda x: (not x["priority"], -x["discount_pct"]))
#     return sales


# def send_telegram(message: str):
#     requests.post(
#         f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
#         json={
#             "chat_id": TELEGRAM_USER_ID,
#             "text": message,
#             "parse_mode": "HTML",
#         },
#         timeout=10,
#     )


# def format_message(sales: list[dict]) -> str:
#     if not sales:
#         return "👟 No Adidas sales found in your size right now."

#     lines = [f"👟 Adidas Sales — Size {SIZE}\n"]

#     for s in sales:
#         flag = "⭐ " if s["priority"] else ""
#         lines.append(
#             f"{flag}{s['name']}\n"
#             f"~~${s['price']:.0f}~~ → ${s['sale_price']:.0f} ({s['discount_pct']}% off)\n"
#             f"{s['url']}\n"
#         )

#     return "\n".join(lines)


# if __name__ == "__main__":
#     sales = find_sales()
#     message = format_message(sales)
#     send_telegram(message)
#     print(message)


SIZE = "10"  # change this to your size

PRIORITY_KEYWORDS = ["boston 13", "adios pro 4", "evo sl"]

SEARCHES = [
    "adizero boston 13",
    "adizero adios pro 4",
    "adizero evo sl",
]

COVEO_URL = "https://demoadidas51c4m0wi.org.coveo.com/rest/organizations/demoadidas51c4m0wi/commerce/v2/search"

HEADERS = {
    "Authorization": "Bearer xx87298d51-ab08-46f7-b3a0-f194925aeced",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
}


def search(query: str, page: int = 0) -> dict:
    payload = {
        "trackingId": "adidas",
        "clientId": "323fb8a8-7b4b-4ae7-8893-603a6ec98ce6",
        "context": {
            "user": {
                "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
            },
            "view": {
                "url": f"https://www.adidas.com/us/search?q={query.replace(' ', '+')}"
            },
            "capture": True,
            "cart": [],
            "source": ["@coveo/headless@3.47.2"],
            "non_coveo_number_of_results": 0,
            "non_coveo_results": [],
        },
        "language": "EN",
        "country": "US",
        "currency": "USD",
        "page": page,
        "perPage": 24,
        "facets": [],
        "sort": {"sortCriteria": "relevance"},
        "query": query.upper(),
        "enableResults": False,
    }
    resp = requests.post(COVEO_URL, json=payload, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.json()


def fetch_all(query: str) -> list[dict]:
    products = []
    page = 0
    while True:
        data = search(query, page)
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
    seen = set()
    sales = []

    for query in SEARCHES:
        try:
            items = fetch_all(query)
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
                continue

            sale_price = float(sale_price)
            if sale_price >= price:
                continue

            discount_pct = round((1 - sale_price / price) * 100)
            name = item.get("ec_name", "Unknown")
            badge = item.get("additionalFields", {}).get("badge", "")

            sales.append(
                {
                    "name": name,
                    "price": price,
                    "sale_price": sale_price,
                    "discount_pct": discount_pct,
                    "badge": badge,
                    "url": f"https://www.adidas.com/us/{pid}.html",
                    "priority": is_priority(name),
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


def format_message(sales: list[dict]) -> str:
    if not sales:
        return "👟 No Adidas sales found right now."

    lines = [f"👟 <b>Adidas Sales — Size {SIZE}</b>\n"]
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
    message = format_message(sales)
    send_telegram(message)
    print(message)
