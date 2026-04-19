import argparse
import requests
import json
import os

import asyncio
from playwright_stealth import Stealth
from playwright.async_api import async_playwright

from common import send_telegram
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_USER_ID = os.environ["TELEGRAM_USER_ID"]

SHOE_CONFIGS = {
    "boston13": {
        "query": "adizero boston 13",
        "display": "Boston 13",
    },
    "adios4": {
        "query": "adizero adios pro 4",
        "display": "Adios Pro 4",
    },
    "dropset": {
        "query": "dropset control",
        "display": "Dropset",
    },
    "evosl": {
        "query": "adizero evo sl",
        "display": "Evo SL",
    },
}


def parse_args():
    parser = argparse.ArgumentParser(description="Adidas sale finder")
    parser.add_argument(
        "--shoe",
        required=True,
        choices=SHOE_CONFIGS.keys(),
        help="Which shoe to search for",
    )
    parser.add_argument(
        "--size",
        required=True,
        help="Your size e.g. 10, 10.5",
    )
    return parser.parse_args()


def make_url(item: dict) -> str:
    name = item.get("ec_name", "")
    pid = item.get("ec_item_group_id") or item.get("ec_product_id", "")
    slug = name.lower().replace(" ", "-")
    slug = "".join(c for c in slug if c.isalnum() or c == "-").strip("-")

    return f"https://www.adidas.com/us/{slug}/{pid}.html"


def is_on_sale(item: dict) -> bool:
    print(f"{item=}")
    price = float(item.get("ec_price") or 0)
    sale_price = item.get("ec_promo_price")
    if not sale_price:
        return False
    return float(sale_price) < price


def format_message(sales: list[dict], display_name: str, size: str) -> str:
    if not sales:
        return f"👟 No {display_name} sales found right now."

    lines = [f"👟 <b>Adidas {display_name} Sales — Size {size}</b>\n"]
    for s in sales:
        badge = f" [{s['badge']}]" if s.get("badge") else ""
        lines.append(
            f"<b>{s['name']}</b>{badge}\n"
            f"<s>${s['price']:.0f}</s> → <b>${s['sale_price']:.0f}</b> "
            f"({s['discount_pct']}% off)\n"
            f"{s['url']}\n"
        )
    return "\n".join(lines)


async def scrape(query: str) -> list[dict]:
    products = []
    search_url = f"https://www.adidas.com/us/search?q={query.replace(' ', '+')}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-US",
        )
        page = await context.new_page()

        page.on("request", lambda req: print(f"REQ {req.method} {req.url[:80]}"))
        page.on("response", lambda res: print(f"RES {res.status} {res.url[:80]}"))
        # Apply stealth patches before any navigation
        await Stealth().apply_stealth_async(page)

        async def handle_response(response):
            if (
                "coveo.com" in response.url
                and "commerce/v2/search" in response.url
                and response.status == 200
            ):
                try:
                    data = await response.json()
                    batch = data.get("products", [])
                    print(f"Got {len(batch)} products")
                    products.extend(batch)
                except Exception as e:
                    print(f"Parse error: {e}")

        page.on("response", handle_response)

        # Hit the homepage first to establish a real session before
        # going straight to search — WAFs often flag cold direct-to-search hits
        await page.goto(
            "https://www.adidas.com/us", wait_until="networkidle", timeout=30000
        )
        await page.goto(search_url, wait_until="networkidle", timeout=30000)

        # Add screenshot here
        await page.screenshot(path="debug.png", full_page=True)

        print(f"Page title: {await page.title()}")
        await page.wait_for_timeout(2000)

        await page.goto(search_url, wait_until="networkidle", timeout=30000)
        print(f"Page title: {await page.title()}")
        print(f"Status: {page.url}")

        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(5000)

        await browser.close()

    return products


# async def scrape(query: str) -> list[dict]:
#     products = []
#     search_url = f"https://www.adidas.com/us/search?q={query.replace(' ', '+')}"

#     async with async_playwright() as p:
#         browser = await p.chromium.launch(headless=True)
#         context = await browser.new_context(
#             user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#             "AppleWebKit/537.36 (KHTML, like Gecko) "
#             "Chrome/123.0.0.0 Safari/537.36",
#             viewport={"width": 1280, "height": 800},
#             locale="en-US",
#         )
#         page = await context.new_page()

#         async def handle_response(response):
#             if (
#                 "coveo.com" in response.url
#                 and "commerce/v2/search" in response.url
#                 and response.status == 200
#             ):
#                 try:
#                     data = await response.json()
#                     batch = data.get("products", [])
#                     products.extend(batch)
#                     print(f"Captured {len(batch)} products")
#                 except Exception as e:
#                     print(f"Failed to parse response: {e}")

#         page.on("response", handle_response)

#         print(f"Loading: {search_url}")
#         await page.goto(search_url, wait_until="networkidle", timeout=30000)
#         await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
#         await page.wait_for_timeout(3000)

#         await browser.close()

#     return products


def find_sales(products: list[dict]) -> list[dict]:
    seen = set()
    sales = []
    for item in products:
        pid = item.get("ec_product_id")
        if not pid or pid in seen:
            continue
        seen.add(pid)

        if not is_on_sale(item):
            continue

        price = float(item.get("ec_price"))
        sale_price = float(item.get("ec_promo_price"))

        sales.append(
            {
                "name": item.get("ec_name", "Unknown"),
                "price": price,
                "sale_price": sale_price,
                "discount_pct": round((1 - sale_price / price) * 100),
                "badge": item.get("additionalFields", {}).get("badge", ""),
                "url": make_url(item),
            }
        )

    sales.sort(key=lambda x: -x["discount_pct"])
    return sales


async def main():
    products = await scrape()
    print(f"Total products captured: {len(products)}")

    sales = find_sales(products)
    print(f"On sale: {len(sales)}")

    message = format_message(sales)
    print(message)
    send_telegram(message)


def run(shoe: str, size: str):
    """Synchronous entry point for calling from other scripts."""
    asyncio.run(_main(shoe, size))


async def _main(shoe: str, size: str):
    config = SHOE_CONFIGS.get(shoe)
    if not config:
        raise ValueError(
            f"Unknown shoe '{shoe}'. Valid options: {list(SHOE_CONFIGS.keys())}"
        )

    products = await scrape(config["query"])
    sales = find_sales(products)
    message = format_message(sales, config["display"], size)
    print(message)
    send_telegram(message)


if __name__ == "__main__":
    args = parse_args()
    run(args.shoe, args.size)
