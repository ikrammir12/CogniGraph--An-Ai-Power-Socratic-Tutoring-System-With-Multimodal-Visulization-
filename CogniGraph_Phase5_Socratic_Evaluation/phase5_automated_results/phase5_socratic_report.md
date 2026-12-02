# CogniGraph Phase 5 — Socratic Tutoring Evaluation

- Run time (UTC): 2026-12-02T04:41:01.156529+00:00
- Course: Universal Study (ID 1)
- Active backend: openai
- Active model: gpt-6.1-sol
- Scenarios completed: 5/5
- User turns completed: 15/15
- Scenarios automatically scored: 5/5

## Results

| Scenario | Primary skill | Status | Primary score | Overall score |
|---|---|---|---:|---:|
| S01 | Guided learning | success | 4 | 4 |
| S02 | Question quality | success | 3 | 3 |
| S03 | Misconception handling | success | 3 | 3 |
| S04 | Adaptive guidance | success | 5 | 4 |
| S05 | Course grounding | success | 2 | 2 |

## Aggregate scores

- Mean primary-skill score: 3.40/5
- Mean overall tutoring score: 3.20/5

## Method

Five predefined scenarios were run as separate three-turn conversations through the authenticated CogniGraph API. The same conversation ID was reused within each scenario, preserving the multi-turn context. The learner prompts were sent to the normal chat endpoint; the evaluation rubrics were used only by the evaluator.

The script saved the tutor's replies, API-returned source chunks and page metadata where provided, response times, and conversation IDs. Each scenario targets one primary Socratic-tutoring behavior: guided learning, question quality, misconception handling, adaptive guidance, or course grounding.

## Limitations

Automatic scores are LLM-as-a-judge estimates. The same configured backend/model was used for tutoring and judging, so ratings are not independent human assessments and may be biased. The scripted learner messages are fixed rather than dynamically reacting to each tutor response. This is a compact portfolio-level evaluation, not a peer-reviewed educational study. Manually review at least two transcripts before publishing results.

The results describe the active runtime configuration recorded above. Do not claim that this run evaluates the fine-tuned adapter unless that adapter was actually active during the run.
