import requests
import json
import os


# os.environ['TELEGRAM_BOT_TOKEN'] =

TELEGRAM_BOT_TOKEN = "8583229683:AAH4mOmwQSCFnWdPT2li_pkvVNq8byvKQnw"
TELEGRAM_USER_ID = 6737229765


SIZE = "13"  # change this to your size

PRIORITY_KEYWORDS = ["boston 13", "adios pro 4", "evo sl", "runfalcon 5"]

SEARCHES = ["adizero boston 13", "adizero adios pro 4", "adizero evo sl", "runfalcon 5"]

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


search("boston 13")

# def fetch_all(query: str) -> list[dict]:
#     products = []
#     page = 0
#     while True:
#         data = search(query, page)
#         batch = data.get("products", [])
#         products.extend(batch)
#         pagination = data.get("pagination", {})
#         if page >= pagination.get("totalPages", 1) - 1:
#             break
#         page += 1
#     return products


# def is_priority(name: str) -> bool:
#     name = name.lower()
#     for priority in PRIORITY_KEYWORDS:
#         if priority in name:
#             return True

#     return False
#     return any(k in name for k in PRIORITY_KEYWORDS)


# def find_sales() -> list[dict]:
#     seen = set()
#     sales = []

#     for query in SEARCHES:
#         try:
#             items = fetch_all(query)
#         except Exception as e:
#             print(f"Failed for '{query}': {e}")
#             continue

#         for item in items:

#             pid = item.get("ec_product_id")
#             if not pid or pid in seen:
#                 continue
#             seen.add(pid)

#             price = float(item.get("ec_price") or 0)
#             sale_price = item.get("ec_promo_price")

#             if not sale_price:
#                 continue

#             sale_price = float(sale_price)
#             if sale_price >= price:
#                 continue

#             discount_pct = round((1 - sale_price / price) * 100)
#             name = item.get("ec_name", "Unknown")
#             badge = item.get("additionalFields", {}).get("badge", "")
#             if not is_priority(name):
#                 continue
#             if (
#                 "kids" in name.lower()
#                 or "children" in name.lower()
#                 or "infants" in name.lower()
#             ):
#                 continue

#             if discount_pct < 25:
#                 continue
#             sales.append(
#                 {
#                     "name": name,
#                     "price": price,
#                     "sale_price": sale_price,
#                     "discount_pct": discount_pct,
#                     "badge": badge,
#                     "url": f"https://www.adidas.com/us/{pid}.html",
#                     "priority": is_priority(name),
#                 }
#             )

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
#         return "👟 No Adidas sales found right now."

#     lines = [f"👟 <b>Adidas Sales — Size {SIZE}</b>\n"]
#     for s in sales:
#         flag = "⭐ " if s["priority"] else ""
#         badge = f" [{s['badge']}]" if s["badge"] else ""
#         lines.append(
#             f"{flag}<b>{s['name']}</b>{badge}\n"
#             f"<s>${s['price']:.0f}</s> → <b>${s['sale_price']:.0f}</b> ({s['discount_pct']}% off)\n"
#             f"{s['url']}\n"
#         )

#     return "\n".join(lines)


# if __name__ == "__main__":
#     sales = find_sales()
#     message = ""
#     for s in sales:
#         message += (
#             f"<b>{s['name']}</b>\n"
#             f"<s>${s['price']:.0f}</s> → <b>${s['sale_price']:.0f}</b> ({s['discount_pct']}% off)\n"
#             f"{s['url']}\n"
#         )

#     send_telegram(message)
