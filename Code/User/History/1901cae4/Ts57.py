import argparse
import requests
import json
import os

import asyncio
from playwright.async_api import async_playwright

from common import send_telegram
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_USER_ID = os.environ["TELEGRAM_USER_ID"]

SIZE = "13"  # change this to your size
SEARCH_URL = "https://www.adidas.com/us/search?q=boston+13"

SHOE_CONFIGS = {
    "boston13": {
        "query": "adizero boston 13",
        "display": "Boston 13",
    },
    "adios4": {
        "query": "adizero adios pro 4",
        "display": "Adios Pro 4",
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
    price = float(item.get("ec_price") or 0)
    sale_price = item.get("ec_promo_price")
    if not sale_price:
        return False
    return float(sale_price) < price


def format_message(sales: list[dict]) -> str:
    if not sales:
        return "👟 No Boston 13 sales found right now."

    lines = [f"👟 <b>Adidas Boston 13 Sales — Size {SIZE}</b>\n"]
    for s in sales:
        badge = f" [{s['badge']}]" if s.get("badge") else ""
        lines.append(
            f"<b>{s['name']}</b>{badge}\n"
            f"<s>${s['price']:.0f}</s> → <b>${s['sale_price']:.0f}</b> "
            f"({s['discount_pct']}% off)\n"
            f"{s['url']}\n"
        )
    return "\n".join(lines)


async def scrape() -> list[dict]:
    products = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
            locale="en-US",
        )
        page = await context.new_page()

        # Intercept every response — when we see the Coveo search
        # endpoint fire, capture the products array from it.
        # This runs asynchronously as the page loads.
        async def handle_response(response):
            if (
                "coveo.com" in response.url
                and "commerce/v2/search" in response.url
                and response.status == 200
            ):
                try:
                    data = await response.json()
                    batch = data.get("products", [])
                    products.extend(batch)
                    print(f"Captured {len(batch)} products from Coveo")
                except Exception as e:
                    print(f"Failed to parse response: {e}")

        page.on("response", handle_response)

        print("Loading search page...")
        await page.goto(SEARCH_URL, wait_until="networkidle", timeout=30000)

        # networkidle fires when there are no network requests for 500ms.
        # By that point the Coveo response has already been intercepted.
        # The scroll below catches any lazy-loaded second page of results.
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(3000)

        await browser.close()

    return products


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
