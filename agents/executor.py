import json
import re
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

from config import (
    CDP_URL, REVIEWED_DIR, REPORT_DIR, SCREENSHOT_DIR, JSON_REPORT,
    ALLOWED_ACTIONS,
)


def resolve_locator(page, spec):
    if not isinstance(spec, dict):
        raise ValueError("Locator must be a JSON object.")
    by = spec.get("by")
    value = spec.get("value")
    if by == "placeholder":
        return page.get_by_placeholder(value, exact=True)
    if by == "text":
        return page.get_by_text(value, exact=True)
    if by == "role":
        role = spec.get("role")
        if not role:
            raise ValueError("Role locator requires 'role'.")
        return page.get_by_role(role, name=value, exact=True)
    if by == "css":
        return page.locator(value)
    raise ValueError(f"Unsupported locator strategy: {by}")


def run_action(page, action):
    name = action.get("action")
    if name not in ALLOWED_ACTIONS:
        raise ValueError(f"Action is not allowed: {name}")

    if name == "navigate":
        url = action.get("url")
        if not isinstance(url, str) or not url.startswith("https://xeye-prod.ecxrnd.com/"):
            raise ValueError("Navigation URL is outside the configured XEye360 application.")
        response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
        return f"Navigated to {page.url}; HTTP={response.status if response else 'n/a'}"

    if name == "assert_url_contains":
        expected = str(action.get("value", ""))
        if expected not in page.url:
            raise AssertionError(f"Expected URL to contain {expected!r}; actual={page.url!r}")
        return f"URL contains {expected!r}"

    if name == "assert_title":
        expected = str(action.get("value", ""))
        actual = page.title()
        if expected not in actual:
            raise AssertionError(f"Expected title {expected!r}; actual={actual!r}")
        return f"Title matched: {actual!r}"

    if name in {"assert_visible", "assert_text", "assert_count", "fill_search"}:
        locator = resolve_locator(page, action.get("locator", {}))
        if name == "assert_visible":
            locator.first.wait_for(state="visible", timeout=10000)
            return f"Visible: {action['locator']}"
        if name == "assert_text":
            expected = str(action.get("value", ""))
            locator.first.wait_for(state="visible", timeout=10000)
            actual = locator.first.inner_text(timeout=10000)
            if expected not in actual:
                raise AssertionError(f"Expected text {expected!r} in {actual!r}")
            return f"Text matched: {expected!r}"
        if name == "assert_count":
            actual = locator.count()
            expected = int(action.get("value", 0))
            operator = action.get("operator", "eq")
            ok = {
                "eq": actual == expected,
                "gte": actual >= expected,
                "lte": actual <= expected,
            }.get(operator)
            if ok is None:
                raise ValueError(f"Unsupported count operator: {operator}")
            if not ok:
                raise AssertionError(
                    f"Element count assertion failed: actual={actual}, "
                    f"operator={operator}, expected={expected}"
                )
            return f"Count matched: {actual} {operator} {expected}"
        if name == "fill_search":
            # Filling a discovered search box only filters the visible UI; no submit/click.
            if action.get("locator", {}).get("by") != "placeholder":
                raise ValueError("fill_search requires an exact placeholder locator.")
            locator.wait_for(state="visible", timeout=10000)
            locator.fill(str(action.get("value", "QA_AUTOMATION_NO_MATCH")), timeout=10000)
            return f"Filled search filter with {action.get('value')!r}; no form submitted"

    if name == "assert_table_headers":
        expected = action.get("headers", [])
        actual = page.locator("table thead th, table th").all_text_contents()
        actual = [re.sub(r"\\s+", " ", x).strip() for x in actual if x.strip()]
        missing = [header for header in expected if header not in actual]
        if missing:
            raise AssertionError(f"Missing table headers: {missing}; actual={actual}")
        return f"Table headers verified: {expected}"

    raise ValueError(f"Action implementation missing: {name}")


def screenshot_failure(page, test_id):
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", test_id)
    path = SCREENSHOT_DIR / f"{safe}.png"
    try:
        page.screenshot(path=str(path), full_page=True, timeout=15000)
        return str(path)
    except Exception:
        return None


def execute_all():
    files = sorted(REVIEWED_DIR.glob("*_tests.json"))
    if not files:
        raise FileNotFoundError("No reviewed test case files found. Run generation and review first.")

    from config import DISCOVERY_FILE
    discovery_data = json.loads(DISCOVERY_FILE.read_text(encoding="utf-8"))
    module_urls = {
        item.get("module"): item.get("url")
        for item in (discovery_data if isinstance(discovery_data, list) else discovery_data.get("modules", []))
        if item.get("module") and item.get("url")
    }

    all_cases = []
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        for case in data.get("test_cases", []):
            all_cases.append((data.get("module", path.stem), case))

    results = []
    print("\\n" + "=" * 70, flush=True)
    print(f"[EXECUTOR] Starting Playwright execution: {len(all_cases)} reviewed test cases", flush=True)
    print("[EXECUTOR] Mode: production-safe, read-only actions only", flush=True)
    print("=" * 70, flush=True)

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(CDP_URL)
        if not browser.contexts:
            raise RuntimeError("No Chrome context found on CDP. Start dedicated Chrome and log in.")
        context = browser.contexts[0]
        page = next(
            (pg for pg in context.pages if "xeye-prod.ecxrnd.com" in pg.url),
            None,
        )
        if page is None:
            page = context.new_page()
        page.set_default_timeout(15000)

        try:
            for module_name, case in all_cases:
                case_id = case.get("test_case_id", "UNKNOWN_ID")
                scenario = case.get("scenario", "")
                result = {
                    "module": module_name,
                    "test_case_id": case_id,
                    "scenario": scenario,
                    "status": "BLOCKED",
                    "started_at": datetime.now().isoformat(),
                    "steps": [],
                    "error": None,
                    "screenshot": None,
                }

                if case.get("review_status") != "PASS":
                    result["error"] = "Reviewer flagged this case; not executed."
                    print(f"\\n[SKIP] {case_id} | {scenario} | REVIEW FLAGGED", flush=True)
                    results.append(result)
                    continue

                actions = case.get("actions", [])
                if not actions:
                    result["error"] = "No structured executable actions were generated."
                    print(f"\\n[BLOCKED] {case_id} | No executable actions", flush=True)
                    results.append(result)
                    continue

                print(f"\\n[TEST START] {case_id} | {module_name} | {scenario}", flush=True)
                try:
                    module_url = module_urls.get(module_name)
                    if not module_url:
                        raise RuntimeError(f"No discovered URL found for module {module_name}")
                    page.goto(module_url, wait_until="domcontentloaded", timeout=60000)
                    print(f"  [SETUP] Opened module URL: {module_url}", flush=True)
                    for index, action in enumerate(actions, 1):
                        action_name = action.get("action", "unknown")
                        print(f"  [STEP {index}/{len(actions)}] {action_name}", flush=True)
                        try:
                            actual = run_action(page, action)
                            result["steps"].append({
                                "step": index, "action": action_name,
                                "status": "PASS", "actual": actual,
                            })
                            print(f"    [PASS] {actual}", flush=True)
                        except Exception as exc:
                            result["steps"].append({
                                "step": index, "action": action_name,
                                "status": "FAIL", "error": str(exc),
                            })
                            raise
                    result["status"] = "PASS"
                    print(f"[TEST PASS] {case_id}", flush=True)
                except Exception as exc:
                    result["status"] = "FAIL"
                    result["error"] = str(exc)
                    result["screenshot"] = screenshot_failure(page, case_id)
                    print(f"[TEST FAIL] {case_id}: {exc}", flush=True)
                    if result["screenshot"]:
                        print(f"  Screenshot: {result['screenshot']}", flush=True)
                finally:
                    result["finished_at"] = datetime.now().isoformat()
                    results.append(result)
        finally:
            # Do not call browser.close(), context.close(), or page.close().
            pass

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {
        "application": "XEye360 Gold Vault",
        "execution_date": datetime.now().isoformat(),
        "execution_mode": "READ-ONLY",
        "total": len(results),
        "passed": sum(x["status"] == "PASS" for x in results),
        "failed": sum(x["status"] == "FAIL" for x in results),
        "blocked": sum(x["status"] == "BLOCKED" for x in results),
        "results": results,
    }
    JSON_REPORT.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\\n" + "=" * 70, flush=True)
    print(
        f"[EXECUTOR] COMPLETE | total={summary['total']} "
        f"passed={summary['passed']} failed={summary['failed']} "
        f"blocked={summary['blocked']}",
        flush=True,
    )
    print(f"[EXECUTOR] JSON report: {JSON_REPORT}", flush=True)
    print("=" * 70, flush=True)
    return summary


if __name__ == "__main__":
    execute_all()
