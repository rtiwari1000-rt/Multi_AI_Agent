
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


def inspect_website(url):

    with sync_playwright() as p:

        # Step 1: Connect to the already-running Chrome
        browser = p.chromium.connect_over_cdp(
            "http://127.0.0.1:9222"
        )

        # Step 2: Get the existing authenticated browser context
        contexts = browser.contexts

        if not contexts:
            raise Exception("No Chrome browser context found.")

        context = contexts[0]

        # Step 3: Reuse an existing tab
        pages = context.pages

        if pages:
            page = pages[0]
        else:
            page = context.new_page()

        try:
            # Step 4: Navigate only if not already on XEye360
            if "xeye-prod.ecxrnd.com" not in page.url:
                page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=60000
                )

            page.wait_for_timeout(3000)

            # Step 5: Capture page information
            page_title = page.title()
            page_url = page.url

            # Step 6: Extract headings
            try:
                headings = page.locator("h1").all_text_contents()
            except Exception:
                headings = []

            result = {
                "url": page_url,
                "title": page_title,
                "headings": headings
            }

            return result

        finally:
            # Do not close the user's Chrome browser.
            # The CDP connection will be released when
            # the Playwright session ends.
            pass
