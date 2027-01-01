import json
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from config import BASE_URL, CDP_URL, DISCOVERY_FILE, MODULES


def connect_to_chrome(playwright):
    browser = playwright.chromium.connect_over_cdp(CDP_URL)
    if not browser.contexts:
        raise RuntimeError(
            "Chrome connected, but no browser context exists. "
            "Start Chrome with --remote-debugging-port=9222 and log in first."
        )
    context = browser.contexts[0]
    page = next(
        (p for p in context.pages if "xeye-prod.ecxrnd.com" in p.url),
        None,
    )
    if page is None:
        page = context.new_page()
    return browser, context, page


def inspect_current_page(page, module_name):
    page.wait_for_load_state("domcontentloaded", timeout=60000)
    page.wait_for_timeout(1200)
    elements = page.evaluate("""
    () => {
      const visible = e => {
        const s=getComputedStyle(e), r=e.getBoundingClientRect();
        return s.display!=='none' && s.visibility!=='hidden' && r.width>0 && r.height>0;
      };
      const txt = e => (e.innerText || e.textContent || '').trim().replace(/\\\\s+/g,' ').slice(0,180);
      return {
        headings:[...document.querySelectorAll('h1,h2,h3')].filter(visible).map(txt),
        buttons:[...document.querySelectorAll('button,[role=button]')].filter(visible).map(txt),
        links:[...document.querySelectorAll('a[href]')].filter(visible).map(a=>({text:txt(a),href:a.href})),
        inputs:[...document.querySelectorAll('input,textarea')].filter(visible).map(e=>({
          type:e.type || e.tagName.toLowerCase(), placeholder:e.placeholder || '',
          label:e.getAttribute('aria-label') || '', name:e.name || ''
        })),
        dropdowns:[...document.querySelectorAll('select')].filter(visible).map(e=>({
          name:e.name || '', options:[...e.options].map(txt)
        })),
        tables:[...document.querySelectorAll('table')].filter(visible).map(t=>({
          headers:[...t.querySelectorAll('th')].map(txt),
          row_count:t.querySelectorAll('tbody tr').length
        }))
      };
    }""")
    return {
        "module": module_name,
        "url": page.url,
        "title": page.title(),
        "discovered_at": datetime.now().isoformat(),
        "elements": elements,
    }


def discover_application():
    DISCOVERY_FILE.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        browser, context, page = connect_to_chrome(p)
        original_url = page.url
        try:
            for name, route in MODULES.items():
                url = BASE_URL + route
                print(f"\\n[DISCOVERY] {name}: opening {url}", flush=True)
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    item = inspect_current_page(page, name)
                    results.append(item)
                    el = item["elements"]
                    print(
                        f"[DISCOVERY] {name}: title={item['title']!r}, "
                        f"buttons={len(el['buttons'])}, inputs={len(el['inputs'])}, "
                        f"tables={len(el['tables'])}",
                        flush=True,
                    )
                except Exception as exc:
                    print(f"[DISCOVERY] ERROR {name}: {exc}", flush=True)
                    results.append({"module": name, "url": url, "error": str(exc)})
        finally:
            if original_url:
                try:
                    page.goto(original_url, wait_until="domcontentloaded", timeout=30000)
                except Exception:
                    pass
            # Intentionally do not close the user's Chrome.
    with DISCOVERY_FILE.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\\n[DISCOVERY] Saved {len(results)} module records to {DISCOVERY_FILE}", flush=True)
    return results


if __name__ == "__main__":
    discover_application()
