import os

from playwright.async_api import async_playwright
import asyncio


async def main():
    with async_playwright() as p:
        browser = await p.chromium.launch(
            proxy={
                "server": "http://pr.oxylabs.io:7777",
                "username": "USERNAME",
                "password": "PASSWORD",
            },
            headless=False,
        )


if __name__ == "__main__":
    main()
