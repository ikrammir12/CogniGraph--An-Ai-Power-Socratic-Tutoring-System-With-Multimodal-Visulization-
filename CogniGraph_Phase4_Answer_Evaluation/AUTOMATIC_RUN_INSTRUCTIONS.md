# CogniGraph Phase 4 Automatic Runner v2

This package contains the runner, blind questions, reviewer-only reference key, and scorecard.

## Quick start
1. Extract the whole ZIP.
2. Keep `run_phase4_automatic.py`, `phase4_blind_questions.json`, and `phase4_reference_key.json` together. The runner also searches one or more nested package folders automatically.
3. Run the CogniGraph FastAPI backend on `http://127.0.0.1:8000`.
4. From the extracted folder, run:

```powershell
& ..\.venv\Scripts\python.exe .\run_phase4_automatic.py --course-id 1
```

If this package is nested two levels below the CogniGraph root, adjust the virtual-environment path accordingly, e.g. `& ..\..\.venv\Scripts\python.exe ...`.

Use `--skip-judge` to collect the 15 generated answers and retrieved contexts without the additional 15 automated judge calls.

The evaluator sends only the blind question and standard instruction to `/api/chat`. The reference answer key is only read locally by the evaluator and is never sent to the tutor endpoint. Keep it private.
