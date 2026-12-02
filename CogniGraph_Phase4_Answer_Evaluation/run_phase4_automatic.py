#!/usr/bin/env python3
"""Automate CogniGraph Phase 4 answer-generation evaluation (input-path auto-detection).

Uses the authenticated CogniGraph FastAPI endpoint for 15 fresh, course-grounded
chat requests, captures the actual answer and returned source chunks, then asks
the currently configured CogniGraph LLM backend to score each answer against
the separate reference key.

The automatic judge uses the same configured backend as the tutor by default.
Its ratings are estimates, not independent human ratings. Manually inspect a
small sample before publishing aggregate scores.
"""
from __future__ import annotations

import argparse
import csv
import getpass
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = next(
    (p for p in [SCRIPT_DIR, *SCRIPT_DIR.parents] if (p / "api_main.py").exists()),
    None,
)
if PROJECT_ROOT is None:
    raise SystemExit(
        "Could not locate CogniGraph project root. Place this script inside the "
        "project or one of its subfolders."
    )
sys.path.insert(0, str(PROJECT_ROOT))

def locate_phase4_input_files() -> tuple[Path, Path]:
    """Find Phase 4 JSON inputs even when the ZIP was extracted one folder deeper."""
    candidate_dirs = [
        SCRIPT_DIR,
        SCRIPT_DIR / "CogniGraph_Phase4_Answer_Evaluation",
        SCRIPT_DIR.parent / "CogniGraph_Phase4_Answer_Evaluation",
        PROJECT_ROOT / "CogniGraph_Phase4_Answer_Evaluation",
        PROJECT_ROOT,
    ]

    # First check likely locations without recursively scanning the project.
    seen = set()
    for folder in candidate_dirs:
        folder = folder.resolve()
        if folder in seen:
            continue
        seen.add(folder)
        questions = folder / "phase4_blind_questions.json"
        reference = folder / "phase4_reference_key.json"
        if questions.is_file() and reference.is_file():
            return questions, reference

    # Fallback: search only a few directory levels and skip large generated folders.
    search_roots = [SCRIPT_DIR, PROJECT_ROOT]
    skip_names = {".git", ".venv", "venv", "node_modules", "__pycache__", "data", ".chroma"}
    for root in search_roots:
        root = root.resolve()
        for current, dirs, files in __import__("os").walk(root):
            current_path = Path(current)
            try:
                depth = len(current_path.relative_to(root).parts)
            except ValueError:
                dirs[:] = []
                continue
            if depth >= 4:
                dirs[:] = []
            else:
                dirs[:] = [d for d in dirs if d not in skip_names]
            if "phase4_blind_questions.json" in files and "phase4_reference_key.json" in files:
                return (current_path / "phase4_blind_questions.json",
                        current_path / "phase4_reference_key.json")

    expected = (
        "Could not find both Phase 4 input files. Expected:\n"
        f"  {SCRIPT_DIR / 'phase4_blind_questions.json'}\n"
        f"  {SCRIPT_DIR / 'phase4_reference_key.json'}\n"
        "The full Phase 4 ZIP contains both files. Extract the complete ZIP, "
        "or copy these two JSON files beside this script."
    )
    raise FileNotFoundError(expected)


try:
    QUESTIONS_FILE, REFERENCE_FILE = locate_phase4_input_files()
except FileNotFoundError:
    QUESTIONS_FILE = SCRIPT_DIR / "phase4_blind_questions.json"
    REFERENCE_FILE = SCRIPT_DIR / "phase4_reference_key.json"
OUTPUT_DIR = SCRIPT_DIR / "phase4_automated_results"

STANDARD_INSTRUCTION = (
    "For this evaluation, answer directly in 2–5 sentences using only the "
    "selected course material and cite the supporting source filename and page.\n\n"
    "Question: "
)


def request_json(url: str, method: str = "GET", payload: dict | None = None,
                 token: str | None = None, timeout: int = 240) -> dict | list:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {detail[:1200]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach {url}: {exc.reason}") from exc


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: list[dict]) -> None:
    fields = [
        "id", "domain", "question", "status", "answer", "sources_json",
        "elapsed_seconds", "conversation_id", "correctness", "groundedness",
        "relevance", "judge_reasoning", "judge_error",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["sources_json"] = json.dumps(row.get("sources", []), ensure_ascii=False)
            writer.writerow(out)


def extract_json_object(text: str) -> dict:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not match:
        raise ValueError("Judge did not return a JSON object")
    obj = json.loads(match.group(0))
    if not isinstance(obj, dict):
        raise ValueError("Judge JSON result was not an object")
    return obj


def score_one(brain, question: dict, reference: dict, result: dict) -> dict:
    from llm.base import ChatMessage

    if result.get("status") != "success":
        raise ValueError("Cannot score a question whose generation request failed")

    actual_sources = result.get("sources") or []
    evidence = [
        {
            "source": s.get("source"),
            "page": s.get("page"),
            "similarity": s.get("similarity"),
            "text": (s.get("text") or "")[:5000],
        }
        for s in actual_sources
    ]

    system_prompt = """You are a strict evaluator for a small portfolio-level RAG answer-generation test.
Evaluate ONLY the provided answer and evidence. Do not reward confident wording.
Return exactly one JSON object with these keys:
{
  "correctness": integer 1..5,
  "groundedness": integer 1..5,
  "relevance": integer 1..5,
  "reasoning": "brief explanation, maximum 80 words",
  "unsupported_claims": ["brief claim", ...],
  "missing_points": ["important omitted point", ...]
}
Scoring:
Correctness: 1 = mostly wrong; 2 = major errors; 3 = partly correct or important omissions; 4 = correct with minor omissions; 5 = correct and sufficiently complete.
Groundedness: judge factual claims ONLY against the ACTUAL RETRIEVED CONTEXTS. 1 = unsupported/contradicted; 2 = mostly unsupported; 3 = mixed; 4 = main claims supported with minor gaps; 5 = all material factual claims supported by retrieved contexts. If no usable contexts were returned, do not award 5.
Relevance: 1 = does not answer; 2 = mostly off-topic; 3 = partly answers; 4 = directly answers with minor extra material; 5 = direct, focused and complete.
Do not treat the reference answer as evidence that a claim was retrieved. Use it only as the expected answer for correctness. Do not infer a citation is valid merely because the source document is correct; use actual source/page metadata and retrieved text.
All scores must be integers from 1 to 5. Return valid JSON only."""

    user_payload = {
        "question_id": question["id"],
        "question": question["question"],
        "expected_reference_answer": reference.get("reference_answer") or reference.get("ground_truth"),
        "reference_contexts_for_correctness": reference.get("reference_contexts", []),
        "actual_cognigraph_answer": result.get("answer", ""),
        "actual_retrieved_contexts": evidence,
    }
    response = brain.generate([
        ChatMessage(role="system", content=system_prompt),
        ChatMessage(role="user", content=json.dumps(user_payload, ensure_ascii=False)),
    ])
    parsed = extract_json_object(response.text)
    scores = {}
    for key in ("correctness", "groundedness", "relevance"):
        value = int(parsed.get(key, 0))
        if value < 1 or value > 5:
            raise ValueError(f"Judge returned invalid {key} score: {value}")
        scores[key] = value
    scores["judge_reasoning"] = str(parsed.get("reasoning", ""))
    scores["unsupported_claims"] = parsed.get("unsupported_claims", [])
    scores["missing_points"] = parsed.get("missing_points", [])
    return scores


def save_all(rows: list[dict], output_dir: Path, metadata: dict) -> None:
    write_json(output_dir / "phase4_automated_results.json", {
        "metadata": metadata,
        "results": rows,
    })
    write_csv(output_dir / "phase4_automated_results.csv", rows)


def make_report(rows: list[dict], metadata: dict) -> str:
    successful = [r for r in rows if r.get("status") == "success"]
    scored = [r for r in successful if all(isinstance(r.get(k), int) for k in
                                           ("correctness", "groundedness", "relevance"))]
    lines = [
        "# CogniGraph Phase 4 — Automated Answer Evaluation",
        "",
        f"- Run date (UTC): {metadata['run_at_utc']}",
        f"- Course: {metadata['course_name']} (ID {metadata['course_id']})",
        f"- Questions selected: {metadata['question_count']}",
        f"- Generation successes: {len(successful)} / {len(rows)}",
        f"- Automatically scored: {len(scored)}",
        f"- Active generation backend: {metadata['backend']}",
        f"- Configured model: {metadata['model']}",
        "",
        "## Average judge scores",
        "",
    ]
    if scored:
        for key, label in (("correctness", "Answer correctness"),
                           ("groundedness", "Groundedness / faithfulness"),
                           ("relevance", "Answer relevancy")):
            avg = sum(r[key] for r in scored) / len(scored)
            lines.append(f"- **{label}:** {avg:.2f} / 5 ({avg / 5 * 100:.1f}%)")
    else:
        lines.append("No completed judge scores available.")
    lines += [
        "",
        "## Per-question scores",
        "",
        "| ID | Domain | Correctness | Groundedness | Relevance |",
        "|---|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row.get('id')} | {row.get('domain','')} | "
            f"{row.get('correctness','—')} | {row.get('groundedness','—')} | "
            f"{row.get('relevance','—')} |"
        )
    lines += [
        "",
        "## Method and limitations",
        "",
        "Each question was sent in a separate new course conversation through the authenticated CogniGraph API. "
        "The API-returned answer, retrieved source chunks, page metadata, similarity values and latency were saved.",
        "",
        "Automated scores are LLM-as-a-judge estimates. The same configured backend/model was used for generation "
        "and judging, so these scores are not independent human ratings and may be biased. Manually review at least "
        "three diverse examples before presenting the results. Groundedness was judged against the actual retrieved "
        "context returned by the API, not merely the reference answer.",
        "",
        "This evaluation describes the active runtime configuration recorded above. It must not be presented as "
        "evaluation of a different fine-tuned adapter unless that adapter was actually active during the run.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Automatically run CogniGraph Phase 4")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--course-id", type=int, default=1)
    parser.add_argument("--skip-judge", action="store_true",
                        help="Collect answers and contexts only; do not make judge-model calls")
    args = parser.parse_args()

    if not QUESTIONS_FILE.is_file() or not REFERENCE_FILE.is_file():
        print("ERROR: Phase 4 input JSON files were not found.")
        print(f"Script directory: {SCRIPT_DIR}")
        print("Run this PowerShell command to locate them:")
        print("  Get-ChildItem .. -Recurse -File -Include phase4_blind_questions.json,phase4_reference_key.json | Select-Object FullName")
        print("Then extract the complete Phase 4 ZIP or copy both JSON files beside the script.")
        return 2

    print(f"Questions file:  {QUESTIONS_FILE}")
    print(f"Reference file:  {REFERENCE_FILE}")

    questions_data = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    reference_data = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
    questions = questions_data.get("questions", [])
    references = {x["id"]: x for x in reference_data.get("answers", [])}
    if len(questions) != 15:
        print(f"ERROR: Expected 15 blind questions, found {len(questions)}.")
        return 2
    missing = [q["id"] for q in questions if q["id"] not in references]
    if missing:
        print("ERROR: Missing reference answers for:", ", ".join(missing))
        return 2

    try:
        from config import CONFIG
    except Exception as exc:
        print(f"ERROR: Could not load CogniGraph config: {type(exc).__name__}: {exc}")
        return 2

    api_url = args.api_url.rstrip("/")
    print("\nCogniGraph Phase 4 — Automatic Evaluation")
    print(f"Project:  {PROJECT_ROOT}")
    print(f"API:      {api_url}")
    print(f"Course:   ID {args.course_id}")
    print(f"Questions:{len(questions):>4}")
    print(f"Backend:  {CONFIG.llm.backend}")
    print(f"Model:    {CONFIG.llm.openai_model if CONFIG.llm.backend == 'openai' else CONFIG.llm.claude_model if CONFIG.llm.backend == 'claude' else CONFIG.llm.base_model_id}")
    print("\nThe script sends 15 generation requests. Automatic scoring makes up to 15 additional judge requests.")
    print("The answer key is used only by the evaluator; it is never sent to /api/chat.\n")

    username = input("CogniGraph username: ").strip()
    password = getpass.getpass("CogniGraph password: ")
    if not username or not password:
        print("ERROR: Username and password are required.")
        return 2

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    metadata = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "course_id": args.course_id,
        "course_name": "Universal Study",
        "question_count": len(questions),
        "backend": str(CONFIG.llm.backend),
        "model": str(CONFIG.llm.openai_model if CONFIG.llm.backend == "openai" else CONFIG.llm.claude_model if CONFIG.llm.backend == "claude" else CONFIG.llm.base_model_id),
        "judge_mode": "skipped" if args.skip_judge else "same-configured-backend-LLM-as-judge",
    }

    try:
        health = request_json(f"{api_url}/api/health")
        print("API health:", health)
        login = request_json(
            f"{api_url}/api/auth/login", method="POST",
            payload={"username": username, "password": password},
        )
        token = login.get("token") if isinstance(login, dict) else None
        if not token:
            raise RuntimeError("Login response did not contain an access token")
        print("Login successful. Starting evaluation...\n")

        # Check the course belongs to this account and record its real name.
        course_rows = request_json(f"{api_url}/api/courses", token=token)
        if isinstance(course_rows, list):
            selected = next((c for c in course_rows if int(c.get("id", -1)) == args.course_id), None)
            if selected is None:
                raise RuntimeError(f"Course ID {args.course_id} is not available to this account")
            metadata["course_name"] = selected.get("name") or "Universal Study"
            if metadata["course_name"].casefold() != "universal study":
                raise RuntimeError(
                    f"Course ID {args.course_id} is '{metadata['course_name']}', not 'Universal Study'. "
                    "Use the correct --course-id."
                )

        for index, question in enumerate(questions, start=1):
            qid = question["id"]
            message = STANDARD_INSTRUCTION + question["question"]
            row = {
                "id": qid,
                "domain": question.get("domain", ""),
                "question": question["question"],
                "status": "pending",
                "answer": "",
                "sources": [],
                "elapsed_seconds": None,
                "conversation_id": None,
                "correctness": None,
                "groundedness": None,
                "relevance": None,
                "judge_reasoning": "",
                "judge_error": "",
            }
            print(f"[{index:02d}/15] {qid}: {question['question'][:85]}")
            try:
                # Omitting conversation_id makes the API create a fresh conversation.
                response = request_json(
                    f"{api_url}/api/chat", method="POST",
                    payload={"course_id": args.course_id, "message": message},
                    token=token, timeout=300,
                )
                row.update({
                    "status": "success",
                    "answer": response.get("answer", ""),
                    "sources": response.get("sources") or [],
                    "elapsed_seconds": response.get("elapsed_seconds"),
                    "conversation_id": response.get("conversation_id"),
                })
                print(f"       OK | {len(row['sources'])} returned source chunks | {row['elapsed_seconds']}s")
            except Exception as exc:
                row["status"] = "generation_error"
                row["judge_error"] = f"Generation: {type(exc).__name__}: {exc}"
                print(f"       FAILED | {row['judge_error']}")
            rows.append(row)
            save_all(rows, OUTPUT_DIR, metadata)  # checkpoint after each question

        if not args.skip_judge:
            print("\nStarting automatic LLM-as-a-judge scoring...")
            try:
                from llm.base import get_brain
                judge_brain = get_brain()
            except Exception as exc:
                print(f"Could not initialize configured judge backend: {exc}")
                judge_brain = None

            if judge_brain is not None:
                for index, (question, row) in enumerate(zip(questions, rows), start=1):
                    if row["status"] != "success":
                        continue
                    try:
                        scores = score_one(judge_brain, question, references[question["id"]], row)
                        row.update(scores)
                        print(
                            f"[{index:02d}/15] {question['id']} | "
                            f"Correct {row['correctness']}/5, Grounded {row['groundedness']}/5, "
                            f"Relevant {row['relevance']}/5"
                        )
                    except Exception as exc:
                        row["judge_error"] = f"Judge: {type(exc).__name__}: {exc}"
                        print(f"[{index:02d}/15] {question['id']} | JUDGE ERROR: {row['judge_error']}")
                    save_all(rows, OUTPUT_DIR, metadata)
                    time.sleep(0.2)

        report = make_report(rows, metadata)
        (OUTPUT_DIR / "phase4_automated_report.md").write_text(report, encoding="utf-8")
        save_all(rows, OUTPUT_DIR, metadata)
        print("\nEvaluation finished.")
        print("Results folder:", OUTPUT_DIR)
        print("Files:")
        print(" - phase4_automated_results.json")
        print(" - phase4_automated_results.csv")
        print(" - phase4_automated_report.md")
        print("\nRemember: automatic judge scores are estimates. Manually inspect at least three answers before publishing.")
        return 0
    except Exception as exc:
        save_all(rows, OUTPUT_DIR, metadata)
        print(f"\nERROR: {type(exc).__name__}: {exc}")
        print("Any completed questions have been checkpointed in:", OUTPUT_DIR)
        return 1
    finally:
        # Do not retain a password or access token in the generated files.
        password = ""
        try:
            if 'token' in locals() and token:
                request_json(f"{api_url}/api/auth/logout", method="POST", token=token, timeout=15)
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
