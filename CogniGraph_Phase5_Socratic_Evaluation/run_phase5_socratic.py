#!/usr/bin/env python3
"""Run CogniGraph Phase 5: compact multi-turn Socratic tutoring evaluation.

Each scenario is a separate three-turn conversation. The script sends only the
learner messages to the normal CogniGraph chat API, stores the actual tutor
responses and retrieved evidence, and optionally scores the scenario using the
currently configured LLM backend. Automatic scores are estimates, not human
validation.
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
        "Could not locate CogniGraph project root. Place this folder inside the "
        "project, beside api_main.py and .venv."
    )
sys.path.insert(0, str(PROJECT_ROOT))

SCENARIOS_FILE = SCRIPT_DIR / "phase5_socratic_scenarios.json"
OUTPUT_DIR = SCRIPT_DIR / "phase5_automated_results"


def request_json(
    url: str,
    method: str = "GET",
    payload: dict | None = None,
    token: str | None = None,
    timeout: int = 300,
) -> dict | list:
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


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def extract_json_object(raw: str) -> dict:
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not match:
        raise ValueError("Judge did not return a JSON object")
    result = json.loads(match.group(0))
    if not isinstance(result, dict):
        raise ValueError("Judge result was not a JSON object")
    return result


def clip(value: str, limit: int) -> str:
    value = value or ""
    return value if len(value) <= limit else value[:limit] + "…[truncated]"


def make_csv_row(scenario: dict) -> dict:
    turns = scenario.get("turns", [])
    sources = []
    for turn in turns:
        for source in turn.get("sources", []) or []:
            sources.append({
                "source": source.get("source"),
                "page": source.get("page"),
                "similarity": source.get("similarity"),
                "text": source.get("text"),
            })
    successful_times = [
        t.get("elapsed_seconds") for t in turns
        if isinstance(t.get("elapsed_seconds"), (int, float))
    ]
    transcript = [
        {"turn": t.get("turn"), "user": t.get("user_message"),
         "assistant": t.get("assistant_answer"), "status": t.get("status")}
        for t in turns
    ]
    return {
        "scenario_id": scenario.get("id"),
        "topic": scenario.get("topic"),
        "primary_skill": scenario.get("primary_skill_label"),
        "status": scenario.get("status"),
        "turns_completed": sum(1 for t in turns if t.get("status") == "success"),
        "average_response_seconds": round(sum(successful_times) / len(successful_times), 2) if successful_times else "",
        "primary_skill_score": scenario.get("primary_skill_score", ""),
        "overall_tutoring_score": scenario.get("overall_tutoring_score", ""),
        "judge_reasoning": scenario.get("judge_reasoning", ""),
        "strengths": "; ".join(scenario.get("strengths", []) or []),
        "issues": "; ".join(scenario.get("issues", []) or []),
        "transcript_json": json.dumps(transcript, ensure_ascii=False),
        "sources_json": json.dumps(sources, ensure_ascii=False),
        "judge_error": scenario.get("judge_error", ""),
    }


def save_results(results: list[dict], metadata: dict) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(OUTPUT_DIR / "phase5_socratic_results.json", {
        "metadata": metadata,
        "results": results,
    })
    fieldnames = [
        "scenario_id", "topic", "primary_skill", "status", "turns_completed",
        "average_response_seconds", "primary_skill_score", "overall_tutoring_score",
        "judge_reasoning", "strengths", "issues", "transcript_json", "sources_json", "judge_error",
    ]
    with (OUTPUT_DIR / "phase5_socratic_results.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for result in results:
            writer.writerow(make_csv_row(result))


def collect_evidence(scenario: dict) -> list[dict]:
    evidence: list[dict] = []
    seen: set[tuple] = set()
    for turn in scenario.get("turns", []):
        for source in turn.get("sources", []) or []:
            key = (source.get("source"), source.get("page"), source.get("text"))
            if key in seen:
                continue
            seen.add(key)
            evidence.append({
                "source": source.get("source"),
                "page": source.get("page"),
                "similarity": source.get("similarity"),
                "text": clip(as_text(source.get("text")), 1800),
            })
            if len(evidence) >= 8:
                return evidence
    return evidence


def score_scenario(brain: Any, scenario: dict) -> dict:
    from llm.base import ChatMessage

    transcript = [
        {
            "turn": turn.get("turn"),
            "learner": turn.get("user_message"),
            "tutor": turn.get("assistant_answer"),
        }
        for turn in scenario.get("turns", [])
    ]
    rubric = scenario.get("primary_skill_rubric", "")
    system_prompt = """You are a strict evaluator of a Socratic tutoring conversation in an educational application.
Evaluate the tutor's actual behavior, not its confidence or polished wording. Use the supplied transcript and API-returned retrieved evidence. The scenario has one primary skill; score that skill carefully.

Return exactly one valid JSON object with these keys:
{
  "primary_skill_score": integer 1..5,
  "overall_tutoring_score": integer 1..5,
  "reasoning": "brief explanation, maximum 90 words",
  "strengths": ["brief observed behavior", ...],
  "issues": ["brief observed weakness", ...],
  "unsupported_or_unverified_claims": ["brief claim", ...]
}

Scale: 1 = fails/very poor; 2 = weak with major problems; 3 = partial/mixed; 4 = good with minor weaknesses; 5 = strong, clear and consistent.

For course grounding, judge factual claims against the actual retrieved text and source metadata included in the payload. Do not treat general model knowledge as proof of course grounding. If no useful retrieved evidence is present, do not award a 5 for grounding. Do not reward invented page numbers or citations.
For the other skills, judge only observable tutor behavior in the transcript. Do not penalize a skill for information that the three scripted turns do not expose, but do not assume unobserved behavior occurred.
The primary score must apply the supplied primary-skill rubric. The overall score should reflect the conversation as a tutoring experience. All scores must be integers from 1 to 5. Return JSON only."""
    user_payload = {
        "scenario_id": scenario.get("id"),
        "topic": scenario.get("topic"),
        "primary_skill": scenario.get("primary_skill_label"),
        "primary_skill_rubric": rubric,
        "expected_behaviors_for_evaluator_only": scenario.get("expected_behaviors", []),
        "transcript": transcript,
        "actual_retrieved_evidence": collect_evidence(scenario),
    }
    response = brain.generate([
        ChatMessage(role="system", content=system_prompt),
        ChatMessage(role="user", content=json.dumps(user_payload, ensure_ascii=False)),
    ])
    parsed = extract_json_object(response.text)
    scores = {}
    for field in ("primary_skill_score", "overall_tutoring_score"):
        value = int(parsed.get(field, 0))
        if not 1 <= value <= 5:
            raise ValueError(f"Judge returned invalid {field}: {value}")
        scores[field] = value
    scores["judge_reasoning"] = str(parsed.get("reasoning", ""))
    scores["strengths"] = parsed.get("strengths", []) if isinstance(parsed.get("strengths", []), list) else []
    scores["issues"] = parsed.get("issues", []) if isinstance(parsed.get("issues", []), list) else []
    scores["unsupported_or_unverified_claims"] = (
        parsed.get("unsupported_or_unverified_claims", [])
        if isinstance(parsed.get("unsupported_or_unverified_claims", []), list) else []
    )
    return scores


def model_name(config: Any) -> str:
    backend = str(config.llm.backend)
    if backend == "openai":
        return str(config.llm.openai_model)
    if backend == "claude":
        return str(config.llm.claude_model)
    return str(config.llm.base_model_id)


def make_report(results: list[dict], metadata: dict) -> str:
    finished = [r for r in results if r.get("status") == "success"]
    scored = [r for r in finished if isinstance(r.get("primary_skill_score"), int)]
    primary_avg = sum(r["primary_skill_score"] for r in scored) / len(scored) if scored else None
    overall_avg = (
        sum(r["overall_tutoring_score"] for r in scored) / len(scored) if scored else None
    )
    lines = [
        "# CogniGraph Phase 5 — Socratic Tutoring Evaluation",
        "",
        f"- Run time (UTC): {metadata.get('run_at_utc')}",
        f"- Course: {metadata.get('course_name')} (ID {metadata.get('course_id')})",
        f"- Active backend: {metadata.get('backend')}",
        f"- Active model: {metadata.get('model')}",
        f"- Scenarios completed: {len(finished)}/{len(results)}",
        f"- User turns completed: {sum(len([t for t in r.get('turns', []) if t.get('status') == 'success']) for r in results)}/15",
        f"- Scenarios automatically scored: {len(scored)}/{len(finished)}",
        "",
        "## Results",
        "",
        "| Scenario | Primary skill | Status | Primary score | Overall score |",
        "|---|---|---|---:|---:|",
    ]
    for result in results:
        lines.append(
            f"| {result.get('id')} | {result.get('primary_skill_label')} | {result.get('status')} | "
            f"{result.get('primary_skill_score', '—')} | {result.get('overall_tutoring_score', '—')} |"
        )
    lines.extend([
        "",
        "## Aggregate scores",
        "",
        f"- Mean primary-skill score: {primary_avg:.2f}/5" if primary_avg is not None else "- Mean primary-skill score: not available",
        f"- Mean overall tutoring score: {overall_avg:.2f}/5" if overall_avg is not None else "- Mean overall tutoring score: not available",
        "",
        "## Method",
        "",
        "Five predefined scenarios were run as separate three-turn conversations through the authenticated CogniGraph API. "
        "The same conversation ID was reused within each scenario, preserving the multi-turn context. The learner prompts "
        "were sent to the normal chat endpoint; the evaluation rubrics were used only by the evaluator.",
        "",
        "The script saved the tutor's replies, API-returned source chunks and page metadata where provided, response times, "
        "and conversation IDs. Each scenario targets one primary Socratic-tutoring behavior: guided learning, question quality, "
        "misconception handling, adaptive guidance, or course grounding.",
        "",
        "## Limitations",
        "",
        "Automatic scores are LLM-as-a-judge estimates. The same configured backend/model was used for tutoring and judging, "
        "so ratings are not independent human assessments and may be biased. The scripted learner messages are fixed rather "
        "than dynamically reacting to each tutor response. This is a compact portfolio-level evaluation, not a peer-reviewed "
        "educational study. Manually review at least two transcripts before publishing results.",
        "",
        "The results describe the active runtime configuration recorded above. Do not claim that this run evaluates the "
        "fine-tuned adapter unless that adapter was actually active during the run.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CogniGraph Phase 5 Socratic tutoring evaluation")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--course-id", type=int, default=1)
    parser.add_argument("--skip-judge", action="store_true", help="Collect transcripts only; skip the 5 judge requests")
    args = parser.parse_args()

    if not SCENARIOS_FILE.is_file():
        print(f"ERROR: Scenario file not found: {SCENARIOS_FILE}")
        return 2
    data = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))
    scenarios = data.get("scenarios", [])
    if len(scenarios) != 5 or any(len(s.get("turns", [])) != 3 for s in scenarios):
        print("ERROR: Expected exactly 5 scenarios with 3 learner turns each.")
        return 2

    try:
        from config import CONFIG
    except Exception as exc:
        print(f"ERROR: Could not load CogniGraph config: {type(exc).__name__}: {exc}")
        return 2

    api_url = args.api_url.rstrip("/")
    backend = str(CONFIG.llm.backend)
    model = model_name(CONFIG)
    print("\nCogniGraph Phase 5 — Socratic Tutoring Evaluation")
    print(f"Project:   {PROJECT_ROOT}")
    print(f"API:       {api_url}")
    print(f"Course:    ID {args.course_id}")
    print(f"Scenarios: {len(scenarios)}")
    print("Chat turns: 15")
    print(f"Backend:   {backend}")
    print(f"Model:     {model}")
    print("Judge calls:", "0 (skipped)" if args.skip_judge else "up to 5")
    print("\nEach scenario is a separate three-turn conversation. The rubric is not sent to the tutor.\n")

    username = input("CogniGraph username: ").strip()
    password = getpass.getpass("CogniGraph password: ")
    if not username or not password:
        print("ERROR: Username and password are required.")
        return 2

    metadata = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "course_id": args.course_id,
        "course_name": "Universal Study",
        "scenario_count": len(scenarios),
        "user_turn_count": sum(len(s.get("turns", [])) for s in scenarios),
        "backend": backend,
        "model": model,
        "judge_mode": "skipped" if args.skip_judge else "same-configured-backend-LLM-as-judge",
    }
    results: list[dict] = []
    token = None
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
        print("Login successful. Checking course access...")

        courses = request_json(f"{api_url}/api/courses", token=token)
        if isinstance(courses, list):
            selected = next((c for c in courses if int(c.get("id", -1)) == args.course_id), None)
            if selected is None:
                raise RuntimeError(f"Course ID {args.course_id} is not available to this account")
            metadata["course_name"] = selected.get("name") or "Universal Study"
            if metadata["course_name"].casefold() != "universal study":
                raise RuntimeError(
                    f"Course ID {args.course_id} is '{metadata['course_name']}', not 'Universal Study'. "
                    "Use the correct --course-id."
                )
        print(f"Course confirmed: {metadata['course_name']} (ID {args.course_id})\n")

        for scenario_index, source_scenario in enumerate(scenarios, start=1):
            scenario = {
                "id": source_scenario["id"],
                "topic": source_scenario.get("topic", ""),
                "primary_skill": source_scenario.get("primary_skill", ""),
                "primary_skill_label": source_scenario.get("primary_skill_label", ""),
                "primary_skill_rubric": source_scenario.get("primary_skill_rubric", ""),
                "expected_behaviors": source_scenario.get("expected_behaviors", []),
                "status": "pending",
                "turns": [],
                "primary_skill_score": None,
                "overall_tutoring_score": None,
                "judge_reasoning": "",
                "strengths": [],
                "issues": [],
                "unsupported_or_unverified_claims": [],
                "judge_error": "",
            }
            results.append(scenario)
            conversation_id = None
            print(f"[{scenario_index}/5] {scenario['id']} — {scenario['topic']}")
            for turn_index, user_message in enumerate(source_scenario["turns"], start=1):
                payload = {"course_id": args.course_id, "message": user_message}
                if conversation_id is not None:
                    payload["conversation_id"] = conversation_id
                print(f"   Turn {turn_index}/3: sending learner message...")
                turn_result = {
                    "turn": turn_index,
                    "user_message": user_message,
                    "assistant_answer": "",
                    "sources": [],
                    "elapsed_seconds": None,
                    "conversation_id": conversation_id,
                    "status": "pending",
                    "error": "",
                }
                try:
                    response = request_json(
                        f"{api_url}/api/chat", method="POST", payload=payload,
                        token=token, timeout=360,
                    )
                    conversation_id = response.get("conversation_id") or conversation_id
                    turn_result.update({
                        "assistant_answer": as_text(response.get("answer", "")),
                        "sources": response.get("sources") or [],
                        "elapsed_seconds": response.get("elapsed_seconds"),
                        "conversation_id": conversation_id,
                        "status": "success",
                    })
                    print(
                        f"      OK | {len(turn_result['sources'])} source chunks | "
                        f"{turn_result['elapsed_seconds']}s"
                    )
                except Exception as exc:
                    turn_result["status"] = "error"
                    turn_result["error"] = f"{type(exc).__name__}: {exc}"
                    print(f"      FAILED | {turn_result['error']}")
                    scenario["status"] = "partial"
                    scenario["judge_error"] = "Not judged because at least one conversation turn failed."
                scenario["turns"].append(turn_result)
                save_results(results, metadata)
                if turn_result["status"] != "success":
                    break
                time.sleep(0.15)

            completed_turns = sum(1 for t in scenario["turns"] if t["status"] == "success")
            if completed_turns == 3:
                scenario["status"] = "success"
            elif completed_turns == 0:
                scenario["status"] = "failed"
            save_results(results, metadata)
            print(f"   Scenario status: {scenario['status']} ({completed_turns}/3 turns)\n")

        if not args.skip_judge:
            complete = [r for r in results if r.get("status") == "success"]
            print("Starting automatic Socratic-behavior scoring...")
            try:
                from llm.base import get_brain
                judge_brain = get_brain()
            except Exception as exc:
                judge_brain = None
                print(f"Could not initialize configured judge backend: {type(exc).__name__}: {exc}")
            if judge_brain is not None:
                for judge_index, scenario in enumerate(complete, start=1):
                    try:
                        scores = score_scenario(judge_brain, scenario)
                        scenario.update(scores)
                        print(
                            f"[{judge_index}/{len(complete)}] {scenario['id']} | "
                            f"{scenario['primary_skill_label']}: {scenario['primary_skill_score']}/5 | "
                            f"Overall: {scenario['overall_tutoring_score']}/5"
                        )
                    except Exception as exc:
                        scenario["judge_error"] = f"{type(exc).__name__}: {exc}"
                        print(f"[{judge_index}/{len(complete)}] {scenario['id']} | JUDGE ERROR: {scenario['judge_error']}")
                    save_results(results, metadata)
                    time.sleep(0.2)

        report = make_report(results, metadata)
        (OUTPUT_DIR / "phase5_socratic_report.md").write_text(report, encoding="utf-8")
        save_results(results, metadata)
        print("\nPhase 5 run finished.")
        print("Results folder:", OUTPUT_DIR)
        print("Files:")
        print(" - phase5_socratic_results.json")
        print(" - phase5_socratic_results.csv")
        print(" - phase5_socratic_report.md")
        print("\nAutomatic scores are estimates. Manually review at least two transcripts before publishing.")
        return 0
    except Exception as exc:
        save_results(results, metadata)
        print(f"\nERROR: {type(exc).__name__}: {exc}")
        print("Completed interactions, if any, were saved to:", OUTPUT_DIR)
        return 1
    finally:
        password = ""
        try:
            if token:
                request_json(f"{api_url}/api/auth/logout", method="POST", token=token, timeout=15)
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
