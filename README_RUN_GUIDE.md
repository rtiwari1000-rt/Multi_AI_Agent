# XEye360 Agentic QA — Simple Run Guide

This project uses local Ollama/Qwen for test-case generation, Playwright for browser execution,
and ChromaDB remains available for the existing RAG work. It does not call OpenAI APIs or Copilot.

## One-time setup

1. Open PowerShell in the `MultiAgent_QA` project folder.
2. Activate the existing virtual environment:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

3. Ensure Ollama is running and the model exists:

   ```powershell
   ollama list
   ```

   The configured model is `qwen3:4b-instruct`. If it is missing:

   ```powershell
   ollama pull qwen3:4b-instruct
   ```

4. Install project dependencies if required:

   ```powershell
   pip install -r requirements.txt
   ```

## Every test run

### Step 1 — Open a dedicated Chrome QA session

Use a separate profile so your normal Chrome profile is not disturbed. Run this in PowerShell:

```powershell
$chrome = "${env:ProgramFiles}\Google\Chrome\Application\chrome.exe"
if (-not (Test-Path $chrome)) {
    $chrome = "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe"
}
Start-Process $chrome -ArgumentList '--remote-debugging-port=9222 --user-data-dir="C:\Chrome_QA_Profile"'
```

Keep this Chrome window open. Do not close it while the tests run.

### Step 2 — Log in manually

1. Open `https://xeye-prod.ecxrnd.com/gold-loan` in the new Chrome window.
2. Complete login and CAPTCHA yourself.
3. Confirm the authenticated Gold Vault dashboard is visible.
4. Leave the Chrome window open.

The agent does not bypass CAPTCHA or handle passwords.

### Step 3 — Run the complete workflow with one command

In the activated project terminal:

```powershell
python main.py
```

The agent will:
- inspect the configured XEye360 modules in the authenticated Chrome session;
- ask local Qwen to generate test cases module by module;
- save each generated module batch and print each created test case;
- review the test cases;
- show a summary and ask for one Y/N execution approval;
- after Y, execute each supported test case and print each step's PASS/FAIL;
- create JSON and HTML reports.

Wait times depend on the local model and CPU. The configured Ollama request timeout is 900 seconds per request, with retries.

### Step 4 — View the reports

After execution:

```powershell
Start-Process .\reports\xeye360_execution_report.html
```

JSON results:

```powershell
Get-Content .\reports\xeye360_execution_report.json
```

Screenshots from failed tests are saved under:

```text
reports\screenshots\
```

## Optional: reuse existing discovery

If the application structure has not changed and the discovery JSON is already current:

```powershell
python main.py --skip-discovery
```

## Important production safety

The current target is a production application. The executor only supports read-only actions:
- navigation within the configured XEye360 site;
- URL/title assertions;
- visibility/text/count/table-header assertions;
- filling a discovered search filter without submitting it.

It does not create, edit, delete, submit, approve, reject, or change statuses. Those require an authorized test environment and a separately configured safe dataset.

## Troubleshooting

- If CDP connection fails, make sure the dedicated Chrome was started with port 9222 and is still open.
- If Ollama connection fails, check `ollama list` and that the Ollama service is running.
- If Qwen times out, the planner retries; the timeout can be changed in `config.py`.
- If the user interrupts the run, discovery/generated/reviewed files already written remain on disk. Run `python main.py` again to start a fresh discovery and regenerate batches, or use `python main.py --skip-discovery` to reuse discovery.
