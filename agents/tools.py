
from playwright.sync_api import sync_playwright


def inspect_website(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)

        page = browser.new_page()

        page.goto(url)

        page_title = page.title()

        page_url = page.url

        headings = page.locator("h1").all_text_contents()

        result = {
            "url": page_url,
            "title": page_title,
            "headings": headings
        }

        browser.close()

        return result
