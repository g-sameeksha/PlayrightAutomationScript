import asyncio
import json
import os
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

# File storage
BASE_DIR = r"FolderPathtoStoreFiles"
os.makedirs(BASE_DIR, exist_ok=True)

SESSION_FILE = os.path.join(BASE_DIR, "authSession.json")
OUTPUT_FILE = os.path.join(BASE_DIR, "products.json")

# Credentials
EMAIL = "sameeksha.g@campusuvce.in"
PASSWORD = "3pL79Sni"
LOGIN_URL = "https://hiring.idenhq.com/"


async def login(page, context):
    try:
        await page.fill("input#email", EMAIL)
        await page.fill("input#password", PASSWORD)
        await page.click("button[type='submit']")
        await page.wait_for_load_state("networkidle", timeout=8000)
        await context.storage_state(path=SESSION_FILE)
        print("[ INFO ] Logged in and session saved.")
    except PlaywrightTimeoutError:
        raise RuntimeError("[ ERROR ] Login failed or took too long.")


async def navigate_to_table(page):
    try:
        await page.get_by_role("button", name="Launch Challenge").click()
        await page.get_by_role("button", name="Local Database").click()
        await page.get_by_role("button", name="All Products").click()
        await page.get_by_role("button", name="Table View").click()
        await page.get_by_role("button", name="View Products").click()
        await page.wait_for_selector("table thead th", timeout=8000)
        print("[ INFO ] Product table loaded.")
    except PlaywrightTimeoutError:
        raise RuntimeError("[ ERROR ] Product table did not load in time.")


async def smart_scroll(page):
    scroll_div = await page.query_selector("div.infinite-table")
    if scroll_div:
        await scroll_div.evaluate("(el) => el.scrollTop = el.scrollHeight")
        await asyncio.sleep(0.5)
        await scroll_div.evaluate("(el) => el.scrollTop -= 100")
        await asyncio.sleep(0.3)

    rows = await page.query_selector_all("table tbody tr")
    print(f"[ INFO ] Rows loaded: {len(rows)}")


async def extract_products(page, headers):
    rows = await page.query_selector_all("table tbody tr")

    products = []
    for row in rows:
        cols = await row.query_selector_all("td")
        values = []
        for idx, col in enumerate(cols):
            try:
                if "Rating" in headers[idx]:
                    rating_text = (await col.inner_text()).strip()
                    stars = await col.query_selector_all("svg.fill-yellow-400")
                    numeric = rating_text if rating_text else str(len(stars))
                    values.append(numeric)
                else:
                    values.append((await col.inner_text()).strip())
            except:
                values.append("NA")
        products.append(dict(zip(headers, values)))
    return products


async def run(playwright):
    browser = await playwright.chromium.launch(headless=False)

    try:
        if os.path.exists(SESSION_FILE):
            context = await browser.new_context(storage_state=SESSION_FILE)
            page = await context.new_page()
            await page.goto(LOGIN_URL)
            print("[ INFO ] Using saved session.")
        else:
            context = await browser.new_context()
            page = await context.new_page()
            await page.goto(LOGIN_URL)
            await login(page, context)

        await navigate_to_table(page)

        headers = await page.locator("table thead th").all_inner_texts()
        headers = [h.strip() for h in headers]

        await smart_scroll(page)
        products = await extract_products(page, headers)

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(products, f, indent=4, ensure_ascii=False)

        print(f"[ INFO ] Extracted {len(products)} products.")
    except Exception as e:
        print(f"[ ERROR ] {e}")
    finally:
        await browser.close()
        print("[ INFO ] Browser closed.")


async def main():
    async with async_playwright() as playwright:
        await run(playwright)


if __name__ == "__main__":
    asyncio.run(main())
