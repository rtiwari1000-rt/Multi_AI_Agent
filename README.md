# MultiAgent_QA — XEye360 Agentic QA

See [README_RUN_GUIDE.md](README_RUN_GUIDE.md) for the complete Windows setup and run instructions.

**Main command:** `python main.py`

The workflow uses local Ollama/Qwen for test generation, Playwright CDP to reuse the authenticated Chrome session, a single execution approval prompt, and JSON/HTML reporting. The production executor is restricted to read-only UI checks.
