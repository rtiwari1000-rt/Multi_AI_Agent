import html
import json
from datetime import datetime
from pathlib import Path

from config import JSON_REPORT, HTML_REPORT


def generate_report():
    if not JSON_REPORT.exists():
        raise FileNotFoundError(f"Execution JSON report not found: {JSON_REPORT}")
    report = json.loads(JSON_REPORT.read_text(encoding="utf-8"))
    results = report.get("results", [])
    rows = []
    for item in results:
        status = item.get("status", "UNKNOWN")
        steps = "".join(
            "<li><b>{}</b> — {} {}</li>".format(
                html.escape(str(step.get("action", ""))),
                html.escape(str(step.get("status", ""))),
                html.escape(str(step.get("actual") or step.get("error") or "")),
            )
            for step in item.get("steps", [])
        )
        rows.append(f"""
        <section class="case">
          <h3>{html.escape(str(item.get('test_case_id','')))} —
              <span class="{status.lower()}">{html.escape(status)}</span></h3>
          <p><b>Module:</b> {html.escape(str(item.get('module','')))}</p>
          <p>{html.escape(str(item.get('scenario','')))}</p>
          <p><b>Error:</b> {html.escape(str(item.get('error') or 'None'))}</p>
          <p><b>Screenshot:</b> {html.escape(str(item.get('screenshot') or 'None'))}</p>
          <ol>{steps}</ol>
        </section>""")

    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    HTML_REPORT.parent.mkdir(parents=True, exist_ok=True)
    content = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>XEye360 QA Execution Report</title>
<style>
body{{font-family:Arial,sans-serif;background:#f5f7fa;color:#202938;margin:28px}}
header,.case{{background:white;padding:18px;margin:14px 0;border-radius:8px}}
.metrics{{display:flex;gap:22px;flex-wrap:wrap}} .metric{{padding:12px 18px;background:#eef2f7;border-radius:6px}}
.pass{{color:#16803c}} .fail{{color:#c62828}} .blocked{{color:#a66b00}}
li{{margin:6px 0}} pre{{white-space:pre-wrap}}
</style></head><body>
<header><h1>XEye360 Gold Vault — QA Execution Report</h1>
<p>Generated: {html.escape(generated)} | Mode: READ-ONLY</p>
<div class="metrics">
<div class="metric">Total: <b>{report.get('total',0)}</b></div>
<div class="metric pass">Passed: <b>{report.get('passed',0)}</b></div>
<div class="metric fail">Failed: <b>{report.get('failed',0)}</b></div>
<div class="metric blocked">Blocked: <b>{report.get('blocked',0)}</b></div>
</div></header>
{''.join(rows)}
</body></html>"""
    HTML_REPORT.write_text(content, encoding="utf-8")
    print(f"\\n[REPORTER] HTML report created: {HTML_REPORT}", flush=True)
    print(f"[REPORTER] JSON report: {JSON_REPORT}", flush=True)
    return HTML_REPORT


if __name__ == "__main__":
    generate_report()
