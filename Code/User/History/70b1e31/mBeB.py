import os
import asyncio
from bots.adidas_sales import run


if __name__ == "__main__":
    shoe = os.environ.get("SHOE", "dropset")
    size = os.environ.get("SIZE", "13")
    run(shoe=shoe, size=size)
