import os

from playwright.async_api import async_playwright
import asyncio


async def main():
    with async_playwright() as p:
        browser = await p.chromium.launch()


if __name__ == "__main__":
    raise NotImplementedError
