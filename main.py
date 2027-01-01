import argparse
import sys
import time

from agents.discovery import discover_application
from agents.batch_planner import generate_all_module_test_cases
from agents.batch_reviewer import review_all
from agents.executor import execute_all
from agents.reporter import generate_report


def banner(text):
    print("\\n" + "=" * 76, flush=True)
    print(text, flush=True)
    print("=" * 76, flush=True)


def main():
    parser = argparse.ArgumentParser(
        description="XEye360 Agentic QA: Discover -> Generate -> Review -> Approve -> Execute -> Report"
    )
    parser.add_argument(
        "--skip-discovery",
        action="store_true",
        help="Reuse the existing discovery JSON instead of inspecting Chrome again.",
    )
    args = parser.parse_args()

    started = time.time()
    banner("XYE360 AGENTIC QA AUTOMATION — OLLAMA + QWEN + PLAYWRIGHT")
    print("Model: local Ollama Qwen; no OpenAI API is used.", flush=True)
    print("Chrome: reuses the already authenticated CDP session at 127.0.0.1:9222.", flush=True)

    try:
        if args.skip_discovery:
            from config import DISCOVERY_FILE
            if not DISCOVERY_FILE.exists():
                raise FileNotFoundError(
                    f"{DISCOVERY_FILE} not found. Run without --skip-discovery first."
                )
            print(f"\\n[MAIN] Reusing discovery file: {DISCOVERY_FILE}", flush=True)
        else:
            banner("STAGE 1/5 — APPLICATION DISCOVERY")
            discover_application()

        banner("STAGE 2/5 — QWEN TEST CASE BATCH GENERATION")
        generated, generation_failures = generate_all_module_test_cases()

        banner("STAGE 3/5 — TEST CASE REVIEW")
        reviewed = review_all()

        total_cases = 0
        review_pass = 0
        review_flagged = 0
        import json
        from pathlib import Path
        for path in reviewed:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            total_cases += data.get("total", 0)
            review_pass += data.get("passed_review", 0)
            review_flagged += data.get("needs_update", 0)

        banner("EXECUTION APPROVAL")
        print(f"Generated module batches: {len(generated)}", flush=True)
        print(f"Generated test cases: {total_cases}", flush=True)
        print(f"Passed review: {review_pass}", flush=True)
        print(f"Flagged by reviewer: {review_flagged}", flush=True)
        if generation_failures:
            print(f"Modules with generation errors: {len(generation_failures)}", flush=True)
        print("\\nOnly reviewed PASS cases with supported read-only actions will execute.", flush=True)
        print("Production data-changing actions are not supported by this executor.", flush=True)

        answer = input("\\nApprove execution of the complete read-only test suite? [Y/N]: ").strip().lower()
        if answer not in {"y", "yes"}:
            banner("EXECUTION CANCELLED BY USER")
            print("Discovery, generation and review files have been saved.", flush=True)
            return 0

        banner("STAGE 4/5 — LIVE PLAYWRIGHT TEST EXECUTION")
        summary = execute_all()

        banner("STAGE 5/5 — REPORT GENERATION")
        generate_report()

        banner("WORKFLOW FINISHED")
        print(
            f"Total={summary['total']} | Passed={summary['passed']} | "
            f"Failed={summary['failed']} | Blocked={summary['blocked']}",
            flush=True,
        )
        print(f"Total workflow duration: {(time.time()-started)/60:.1f} minutes", flush=True)
        return 0

    except KeyboardInterrupt:
        print("\\n[MAIN] Interrupted by user. Existing Chrome session was not closed.", flush=True)
        return 130
    except Exception as exc:
        print(f"\\n[MAIN] WORKFLOW ERROR: {type(exc).__name__}: {exc}", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
