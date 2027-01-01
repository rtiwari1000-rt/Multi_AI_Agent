from pathlib import Path

BASE_URL = "https://xeye-prod.ecxrnd.com/gold-loan"
CDP_URL = "http://127.0.0.1:9222"
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen3:4b-instruct"

OLLAMA_TIMEOUT_SECONDS = 900
OLLAMA_RETRIES = 2
OLLAMA_KEEP_ALIVE = "30m"
OLLAMA_NUM_PREDICT = 2500

DISCOVERY_FILE = Path("testcases/discovered/xeye360_application.json")
GENERATED_DIR = Path("testcases/generated")
REVIEWED_DIR = Path("testcases/reviewed")
REPORT_DIR = Path("reports")
JSON_REPORT = REPORT_DIR / "xeye360_execution_report.json"
HTML_REPORT = REPORT_DIR / "xeye360_execution_report.html"
SCREENSHOT_DIR = REPORT_DIR / "screenshots"

MODULES = {
    "Dashboard": "/dashboard",
    "Projects": "/project",
    "SOC": "/soc/video-wall",
    "Role Management": "/role-management",
    "Temporary Staff Request": "/temporary-staff-request",
}

# Only these actions are permitted by the production-safe executor.
ALLOWED_ACTIONS = {
    "navigate",
    "assert_url_contains",
    "assert_title",
    "assert_visible",
    "assert_text",
    "assert_count",
    "fill_search",
    "assert_table_headers",
}
