# CogniGraph Phase 4 — Automated Answer Evaluation

- Run date (UTC): 2026-12-02T03:55:30.563756+00:00
- Course: Universal Study (ID 1)
- Questions selected: 15
- Generation successes: 15 / 15
- Automatically scored: 15
- Active generation backend: openai
- Configured model: gpt-6.1-sol

## Average judge scores

- **Answer correctness:** 4.20 / 5 (84.0%)
- **Groundedness / faithfulness:** 4.67 / 5 (93.3%)
- **Answer relevancy:** 4.53 / 5 (90.7%)

## Per-question scores

| ID | Domain | Correctness | Groundedness | Relevance |
|---|---|---:|---:|---:|
| Q001 | Climate science | 5 | 5 | 5 |
| Q004 | Climate science | 3 | 5 | 4 |
| Q009 | Climate impacts | 3 | 5 | 4 |
| Q014 | Climate policy | 5 | 4 | 4 |
| Q016 | Climate adaptation | 3 | 3 | 4 |
| Q017 | Public health | 4 | 5 | 5 |
| Q020 | Life expectancy | 3 | 5 | 3 |
| Q021 | Life expectancy | 4 | 5 | 4 |
| Q026 | SDG progress | 4 | 5 | 5 |
| Q030 | Nutrition | 5 | 5 | 5 |
| Q034 | Development economics | 5 | 5 | 5 |
| Q037 | Development economics | 5 | 5 | 5 |
| Q040 | Development economics | 5 | 4 | 5 |
| Q041 | Development economics | 5 | 4 | 5 |
| Q050 | Economic policy | 4 | 5 | 5 |

## Method and limitations

Each question was sent in a separate new course conversation through the authenticated CogniGraph API. The API-returned answer, retrieved source chunks, page metadata, similarity values and latency were saved.

Automated scores are LLM-as-a-judge estimates. The same configured backend/model was used for generation and judging, so these scores are not independent human ratings and may be biased. Manually review at least three diverse examples before presenting the results. Groundedness was judged against the actual retrieved context returned by the API, not merely the reference answer.

This evaluation describes the active runtime configuration recorded above. It must not be presented as evaluation of a different fine-tuned adapter unless that adapter was actually active during the run.
