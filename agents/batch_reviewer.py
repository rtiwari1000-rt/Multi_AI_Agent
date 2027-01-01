import json
from pathlib import Path

from config import GENERATED_DIR, REVIEWED_DIR


def review_one(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    cases = data.get("test_cases", [])
    seen = set()
    reviewed = []
    for case in cases:
        issues = []
        cid = case.get("test_case_id", "MISSING_ID")
        if cid in seen:
            issues.append("Duplicate test case ID")
        seen.add(cid)
        if not case.get("scenario"):
            issues.append("Missing scenario")
        if not case.get("steps"):
            issues.append("Missing human-readable steps")
        if not case.get("expected_result"):
            issues.append("Missing expected result")
        actions = case.get("actions", [])
        if not isinstance(actions, list) or not actions:
            issues.append("No valid executable action plan")
            actions = []
        for action in actions:
            if not isinstance(action, dict):
                issues.append("Action must be a JSON object")
                continue
            action_name = action.get("action")
            if action_name not in {
                "navigate", "assert_url_contains", "assert_title",
                "assert_visible", "assert_text", "assert_count",
                "fill_search", "assert_table_headers"
            }:
                issues.append(f"Unsafe/unsupported action: {action_name}")
                continue
            if action_name in {"assert_visible", "assert_text", "assert_count", "fill_search"}:
                locator = action.get("locator")
                if not isinstance(locator, dict) or locator.get("by") not in {"placeholder", "text", "role", "css"} or not locator.get("value"):
                    issues.append(f"{action_name}: invalid or missing locator")
            if action_name == "fill_search" and action.get("locator", {}).get("by") != "placeholder":
                issues.append("fill_search must target a discovered placeholder")
            if action_name == "assert_table_headers" and not isinstance(action.get("headers"), list):
                issues.append("assert_table_headers requires a headers list")
            if action_name == "assert_count" and action.get("operator", "eq") not in {"eq", "gte", "lte"}:
                issues.append("assert_count has unsupported operator")
        case["review_status"] = "PASS" if not issues else "NEEDS_UPDATE"
        case["review_comments"] = issues
        # Only allow read-only generated cases into the executor.
        case["execution_safety"] = "Read-only"
        reviewed.append(case)
    result = {
        "module": data.get("module", path.stem),
        "reviewed_at": __import__("datetime").datetime.now().isoformat(),
        "total": len(reviewed),
        "passed_review": sum(c["review_status"] == "PASS" for c in reviewed),
        "needs_update": sum(c["review_status"] != "PASS" for c in reviewed),
        "test_cases": reviewed,
    }
    REVIEWED_DIR.mkdir(parents=True, exist_ok=True)
    out = REVIEWED_DIR / path.name
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"[REVIEWER] {result['module']}: {result['passed_review']} passed review, "
        f"{result['needs_update']} flagged. Saved {out}",
        flush=True,
    )
    return out


def review_all():
    files = sorted(GENERATED_DIR.glob("*_tests.json"))
    if not files:
        raise FileNotFoundError("No generated test batches found.")
    print("\\n[REVIEWER] Reviewing generated batches...", flush=True)
    results = []
    for path in files:
        try:
            results.append(review_one(path))
        except Exception as exc:
            print(f"[REVIEWER] ERROR {path.name}: {exc}", flush=True)
    if not results:
        raise RuntimeError("No batches could be reviewed.")
    return results


if __name__ == "__main__":
    review_all()
