# CogniGraph Phase 4 — Answer Generation Evaluation

## Goal
Evaluate whether CogniGraph generates answers that are correct, grounded in the retrieved course material, and relevant to the question. This is a small, manual evaluation for a project portfolio, not a research benchmark.

## Scope
- 15 questions selected from the Phase 1 benchmark: 5 IPCC, 5 WHO, 5 World Bank.
- Use the existing `Universal Study` course (course ID 1).
- Keep the current model/backend, prompts, retrieval settings, and source documents unchanged for the baseline.
- Run the questions in fresh conversations so previous chat context does not influence later answers.

## Files
- `phase4_blind_questions.json` / `.csv`: safe question set. Use these to ask CogniGraph.
- `phase4_reference_key.json`: reviewer-only answers and evidence. Do not upload it to CogniGraph or paste it into a chat.
- `CogniGraph_Phase4_Answer_Evaluation.xlsx`: scorecard. Paste each actual response into the scorecard after collecting it.

## Steps
1. Start FastAPI and the React frontend as you normally do.
2. Sign in and select `Universal Study`.
3. Keep `Universal Study` selected and use the course-grounded `Socratic Tutor` mode for all 15 tests. Do not use `No course needed`, because this evaluation must use course retrieval.
4. Start a new conversation for each question. Use the same wrapper for every item: `For this evaluation, answer directly in 2–5 sentences using only the selected course material and cite the supporting source filename and page. Question: [paste the question]`. This keeps answer-generation testing consistent; Socratic teaching behaviour is evaluated separately in Phase 5.
5. Copy the complete CogniGraph answer into the `Actual CogniGraph Answer` column. Record the source citations/pages shown by the UI.
6. After recording the answer, compare it with the reference answer and evidence in the reviewer key. Enter 1–5 scores for correctness, groundedness, and relevance.
7. Save the workbook. The dashboard calculates the average scores as you fill the rows.

## Scoring rubric (1–5)
### Correctness
- 1: Mostly wrong or materially contradicts the reference.
- 2: Several important errors or omissions.
- 3: Partly correct; some important details missing.
- 4: Correct with only minor omissions.
- 5: Correct and sufficiently complete for the question.

### Groundedness / faithfulness
- 1: Key claims are unsupported by the retrieved/cited course material or contradict it.
- 2: Much of the answer is unsupported.
- 3: Mixed; some claims supported, others weakly supported.
- 4: Main claims supported, with minor unsupported detail.
- 5: All material factual claims are supported by the retrieved/cited course material.

### Relevance
- 1: Does not answer the question.
- 2: Mostly off-topic.
- 3: Partly answers, but includes substantial irrelevant material.
- 4: Directly answers with minor extra material.
- 5: Direct, focused, and complete.

## Important methodology notes
- This evaluation measures the current active LLM runtime. Your current setup uses hosted API generation, so do not describe these results as evaluation of the fine-tuned Llama adapter.
- Score groundedness against the actual retrieved context or source pages, not just whether a statement is generally true. If the UI does not expose enough evidence to check grounding, mark the citation status as `Not shown` and do not award a 5 based on guesswork.
- Keep the selected course, chat mode, prompts, model and retrieval configuration fixed for all questions. Record any error rather than silently rerunning until a better answer appears.
- Do not invent evaluation scores. The workbook remains blank until actual responses are collected and reviewed.

## Final deliverables
A completed scorecard with 15 actual model responses, per-criterion ratings, reviewer notes, and summary averages. Report this as a 15-question manual evaluation, not as an automated Ragas benchmark.
