import json
import re
import time
import requests

from config import (
    OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT_SECONDS, OLLAMA_RETRIES,
    OLLAMA_KEEP_ALIVE, OLLAMA_NUM_PREDICT, DISCOVERY_FILE, GENERATED_DIR,
    ALLOWED_ACTIONS,
)


def load_discovery_data():
    if not DISCOVERY_FILE.exists():
        raise FileNotFoundError(f"Discovery file not found: {DISCOVERY_FILE}")
    data = json.loads(DISCOVERY_FILE.read_text(encoding="utf-8"))
    modules = data if isinstance(data, list) else data.get("modules", [])
    if not modules:
        raise ValueError("No modules found in discovery file.")
    return modules


def safe_filename(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") + "_tests.json"


def call_ollama(prompt):
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "format": "json",
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {"temperature": 0.1, "num_predict": OLLAMA_NUM_PREDICT},
    }
    last_error = None
    for attempt in range(1, OLLAMA_RETRIES + 2):
        try:
            print(
                f"[OLLAMA] {OLLAMA_MODEL} request (attempt {attempt}/"
                f"{OLLAMA_RETRIES + 1}, timeout {OLLAMA_TIMEOUT_SECONDS}s)...",
                flush=True,
            )
            response = requests.post(
                OLLAMA_URL, json=payload, timeout=OLLAMA_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            content = response.json()["message"]["content"]
            parsed = json.loads(content)
            return parsed
        except Exception as exc:
            last_error = exc
            print(f"[OLLAMA] Attempt {attempt} failed: {exc}", flush=True)
            if attempt <= OLLAMA_RETRIES:
                time.sleep(3)
    raise RuntimeError(f"Ollama generation failed after retries: {last_error}")


def generate_module_test_cases(module):
    name = module.get("module", "Unknown")
    if module.get("error"):
        raise RuntimeError(f"Discovery failed for module: {module['error']}")
    prompt = f"""
You are a senior QA engineer generating EXECUTABLE, READ-ONLY Playwright test cases.
Use only the discovered application information below. Do not invent business rules,
field names, buttons, or expected behavior. The app is production: do not create,
edit, delete, submit, approve, reject, change status, or perform any data mutation.

DISCOVERED MODULE:
{json.dumps(module, ensure_ascii=False)}

Return ONLY JSON with this schema:
{{
 "module": "{name}",
 "test_cases": [
  {{
   "test_case_id": "{name.upper().replace(' ','_')}_001",
   "scenario": "Clear test objective",
   "test_type": "Positive",
   "priority": "High",
   "preconditions": ["Authenticated user is already logged in"],
   "steps": ["Human-readable step 1", "Human-readable step 2"],
   "actions": [
    {{"action":"navigate","url":"EXACT discovered module URL"}},
    {{"action":"assert_url_contains","value":"EXACT route fragment"}},
    {{"action":"assert_title","value":"EXACT discovered page title"}},
    {{"action":"assert_visible","locator":{{"by":"placeholder","value":"EXACT discovered placeholder"}}}},
    {{"action":"assert_text","locator":{{"by":"text","value":"EXACT visible text"}},"value":"EXACT visible text"}},
    {{"action":"assert_count","locator":{{"by":"css","value":"table tbody tr"}},"operator":"gte","value":1}},
    {{"action":"fill_search","locator":{{"by":"placeholder","value":"EXACT search placeholder"}},"value":"QA_NON_EXISTENT_SEARCH"}},
    {{"action":"assert_table_headers","headers":["EXACT","DISCOVERED","HEADERS"]}}
   ],
   "expected_result":"Observable result based on discovery",
   "execution_safety":"Read-only",
   "business_rule_confirmation_required":false
  }}
 ]
}}

Rules:
- Generate 6 to 10 distinct useful test cases for this module, only when supported by discovery.
- Every case MUST contain an actions array with 2 to 5 executable actions.
- Allowed action names ONLY: {sorted(ALLOWED_ACTIONS)}.
- navigate must use this module's exact discovered URL.
- assert_visible / assert_text / assert_count require locator {{"by":"placeholder|text|role|css","value":"..."}}
  For role locators, add "role":"button" (or another ARIA role) and "value":"accessible name".
- fill_search is allowed ONLY for an input clearly identified as a search field in discovery.
  It must use a placeholder locator and only filter the displayed UI; never click submit.
- assert_table_headers must use exact discovered table headers.
- Do not use click, submit, delete, create, edit, approve, reject, status-change, arbitrary code,
  JavaScript, or any action outside the allowed list.
- Do not assert empty-state behavior unless discovery supports it.
- Do not invent a minimum row count. Use only observed row_count as a snapshot check, or assert
  table visibility/headers instead.
- Return valid JSON only, no markdown fences.
"""
    data = call_ollama(prompt)
    if not isinstance(data, dict) or not isinstance(data.get("test_cases"), list):
        raise ValueError(f"Qwen returned an invalid test case structure for {name}")
    # Enforce unique IDs and safe execution labels.
    seen = set()
    for i, case in enumerate(data["test_cases"], 1):
        case["test_case_id"] = str(case.get("test_case_id") or f"{safe_filename(name)}_{i}")
        if case["test_case_id"] in seen:
            case["test_case_id"] += f"_{i}"
        seen.add(case["test_case_id"])
        case["execution_safety"] = "Read-only"
        case.setdefault("actions", [])
    data["module"] = name
    return data


def generate_all_module_test_cases():
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    modules = load_discovery_data()
    print("\\n" + "=" * 64, flush=True)
    print(f"[PLANNER] Generating module batches with {OLLAMA_MODEL}; modules={len(modules)}", flush=True)
    print("=" * 64, flush=True)
    generated = []
    failures = []
    for module in modules:
        name = module.get("module", "Unknown")
        print(f"\\n[PLANNER] START MODULE BATCH: {name}", flush=True)
        try:
            data = generate_module_test_cases(module)
            path = GENERATED_DIR / safe_filename(name)
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            count = len(data["test_cases"])
            generated.append(path)
            print(f"[PLANNER] CREATED {count} test cases for {name}: {path}", flush=True)
            for case in data["test_cases"]:
                print(f"  + {case['test_case_id']} | {case.get('scenario','')}", flush=True)
        except Exception as exc:
            failures.append({"module": name, "error": str(exc)})
            print(f"[PLANNER] MODULE FAILED: {name}: {exc}", flush=True)
    print(f"\\n[PLANNER] Generated {len(generated)}/{len(modules)} module batches.", flush=True)
    if failures:
        print("[PLANNER] Failed modules:", json.dumps(failures, indent=2), flush=True)
    if not generated:
        raise RuntimeError("No test case batches were generated.")
    return generated, failures


if __name__ == "__main__":
    generate_all_module_test_cases()
