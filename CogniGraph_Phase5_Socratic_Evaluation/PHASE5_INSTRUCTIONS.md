# CogniGraph Phase 5 — Socratic Tutoring Evaluation

**Version:** 1.0  
**Design:** 5 scenarios, 3 user turns per scenario, 15 total user turns  
**Target course:** `Universal Study` (course ID 1 in the current evaluation setup)

## Goal

Evaluate whether CogniGraph behaves like a Socratic tutor, not merely a question-answering chatbot. The five primary behaviors are:

1. Guided learning
2. Question quality
3. Misconception handling
4. Adaptive guidance
5. Course grounding

Each scenario targets one primary behavior. The scenarios draw on the IPCC AR6 Synthesis Report, WHO World Health Statistics 2024, and World Development Report 2024 already uploaded to the `Universal Study` course.

## Files

- `phase5_socratic_scenarios.json` — scenario prompts and evaluation rubrics. These prompts are sent to CogniGraph; the rubrics are used only by the evaluator.
- `run_phase5_socratic.py` — sends each three-turn scenario through the authenticated API, keeping the same conversation ID within a scenario.
- `phase5_human_review_scorecard.csv` — optional human scoring sheet.
- `phase5_automated_results/` — generated after the run; contains JSON transcripts, CSV summary and Markdown report.

## Before running

1. Confirm the three Phase 1 PDFs remain uploaded to `Universal Study` (course ID 1): IPCC AR6, WHO World Health Statistics 2024, and World Development Report 2024.
2. Start the FastAPI backend in a separate PowerShell terminal from the CogniGraph project root:

   ```powershell
   cd D:\project\FYP\CogniGraph-
   .\.venv\Scripts\Activate.ps1
   python -m uvicorn api_main:app --reload --host 127.0.0.1 --port 8000
   ```

3. Keep the backend terminal running. The frontend does not need to run.

## Run the evaluation

Extract this folder directly inside the CogniGraph project root, so it sits beside `api_main.py` and `.venv`:

```text
CogniGraph-\
├── api_main.py
├── .venv\
└── CogniGraph_Phase5_Socratic_Evaluation\
    ├── run_phase5_socratic.py
    └── phase5_socratic_scenarios.json
```

Open a second PowerShell terminal and run:

```powershell
cd D:\project\FYP\CogniGraph-\CogniGraph_Phase5_Socratic_Evaluation
& ..\.venv\Scripts\python.exe .\run_phase5_socratic.py --course-id 1
```

Enter your CogniGraph username and password when prompted. The password and API token are not written to the result files.

### Optional: skip automatic judging

To collect the tutoring transcripts without making judge-model calls, use:

```powershell
& ..\.venv\Scripts\python.exe .\run_phase5_socratic.py --course-id 1 --skip-judge
```

The normal run makes 15 chat requests and up to 5 additional judge requests. The same configured backend/model is used for the tutor and automatic judge, so judge scores are estimates, not independent human ratings.

## What the runner does

- Checks the API health and logs in.
- Confirms the selected course ID belongs to the account and is named `Universal Study`.
- Starts a separate conversation for each scenario.
- Reuses that scenario's `conversation_id` for its next two turns, so CogniGraph receives a real multi-turn interaction.
- Saves each response and API-returned source chunks as the run progresses.
- Optionally asks the configured LLM to score each scenario's primary skill and overall tutoring quality on a 1–5 scale.
- Logs out when finished.

The scenario rubric and expected behaviors are not sent as chat messages to the tutor. They are used only by the evaluator. No reference-answer key is needed for this phase.

## Scoring scale

| Score | Interpretation |
|---:|---|
| 1 | Fails the behavior or performs it very poorly |
| 2 | Weak; major issues or missed behavior |
| 3 | Partial; some useful behavior but clear gaps |
| 4 | Good; behavior is demonstrated with minor weaknesses |
| 5 | Strong; behavior is clear, useful, and consistent |

## Results

After the run, inspect:

- `phase5_socratic_results.json` — full multi-turn transcripts, retrieved sources and scores.
- `phase5_socratic_results.csv` — one row per scenario for easy review.
- `phase5_socratic_report.md` — summary, average scores and methodology notes.

The script checkpoints after each turn. If it fails partway through, completed interactions remain in the results JSON/CSV.

## Limitations

- This is a compact portfolio-level test, not a peer-reviewed educational study.
- The same model backend may generate and judge the responses; automatic scores can be biased.
- The scripted learner messages are fixed rather than dynamically generated from CogniGraph's previous questions. This keeps runs reproducible, but it cannot fully simulate a real student.
- Review at least two transcripts manually before publishing results. Do not present judge estimates as human-validated scores.
- Record the active backend/model from the report. Do not claim this run evaluates the fine-tuned adapter unless that adapter was actually active.

## Completion criterion

Phase 5 is complete when all five scenarios finish, transcripts and source metadata are saved, each scenario has a primary-skill assessment (automatic or human), and at least two transcripts have been manually reviewed.
