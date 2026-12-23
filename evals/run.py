"""Run eval cases against the AI service and write a report under evals/reports/.

The service must already be listening. Default URL is http://127.0.0.1:8000.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "cases.json"
REPORTS = ROOT / "evals" / "reports"
BASE = os.environ.get("AI_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
MISSING = "do not have that material"


def ask(question: str) -> dict:
    request = urllib.request.Request(
        f"{BASE}/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def judge(case: dict, payload: dict) -> str | None:
    answer = str(payload.get("answer", ""))
    refused = MISSING in answer.lower()
    sections = [item.get("section") for item in payload.get("citations") or []]
    if case["expect"] == "missing":
        if refused:
            return None
        return "expected a refusal and the model answered anyway"
    if refused:
        return "expected an answer from the notes and the service refused"
    section = case.get("section")
    if section and section not in sections:
        return f"expected a citation for {section}, got {sections}"
    forbidden = [name for name in case.get("forbid_sections") or [] if name in sections]
    if forbidden:
        return f"cited sections that do not answer the question: {forbidden}"
    return None


def main() -> None:
    cases = json.loads(CASES.read_text())
    results = []
    for case in cases:
        try:
            payload = ask(case["question"])
            reason = judge(case, payload)
            results.append(
                {
                    "id": case["id"],
                    "passed": reason is None,
                    "reason": reason,
                    "answer": payload.get("answer"),
                    "citations": payload.get("citations"),
                }
            )
        except urllib.error.HTTPError as exc:
            body = exc.read().decode() if exc.fp else ""
            results.append({"id": case["id"], "passed": False, "reason": f"{exc} {body}".strip()})
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            results.append({"id": case["id"], "passed": False, "reason": str(exc)})

    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = REPORTS / f"{stamp}.json"
    path.write_text(json.dumps({"base": BASE, "results": results}, indent=2) + "\n")
    failed = [item for item in results if not item["passed"]]
    for item in results:
        mark = "pass" if item["passed"] else "fail"
        detail = "" if item["passed"] else f" — {item['reason']}"
        print(f"{mark} {item['id']}{detail}")
    print(f"report {path}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
