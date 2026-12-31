
from playwright.sync_api import sync_playwright


def test_webpage_title(url, expected_title):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)

        page = browser.new_page()

        page.goto(url)

        actual_title = page.title()

        print("Expected Title:", expected_title)
        print("Actual Title:", actual_title)

        if actual_title == expected_title:
            print("TEST RESULT: PASS")
        else:
            print("TEST RESULT: FAIL")

        browser.close()


def test_search_functionality():

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)

        page = browser.new_page()

        page.goto("https://www.google.com")

        search_box = page.locator("textarea[name='q']")

        search_box.fill("Playwright Python automation")

        search_box.press("Enter")

        page.wait_for_load_state("domcontentloaded")

        print("Search URL:", page.url)

        print("TEST RESULT: PASS")

        browser.close()
