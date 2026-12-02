# CogniGraph Phase 1 — Evaluation Dataset Preparation

**Version:** 1.0  
**Created:** 25 November 2026  
**Dataset size:** exactly 50 questions  
**Scope:** non-AI subject matter only

## Goal

Create a small, defensible benchmark that can be reused to test CogniGraph's RAG retrieval and answer generation. The questions are drawn from three authoritative reports outside AI: climate science, public health, and development economics.

This is intentionally a **50-question starter benchmark**, not a 100-question research project. It is designed to give you credible evidence for your project portfolio without spending weeks creating evaluation materials.

## Selected source PDFs

Download these exact documents and add them to CogniGraph's knowledge base. The PDFs are not embedded in this package; use the publisher links below.

### 1. IPCC — Climate Change 2023: Synthesis Report, Summary for Policymakers

- **Source ID:** `IPCC_AR6_SPM_2023`
- **Publisher:** Intergovernmental Panel on Climate Change
- **Subject:** climate science, impacts, mitigation and adaptation
- **File to save as:** `IPCC_AR6_SYR_SPM.pdf`
- **Official PDF:** https://www.ipcc.ch/site/assets/uploads/2023/03/Doc4_Approved_AR6_SYR_SPM.pdf
- **Landing page:** https://www.ipcc.ch/report/ar6/syr/
- **Used by questions:** Q001–Q016 (16 questions)
- **Page references:** printed report page numbers, not PDF viewer page indexes.

### 2. WHO — World Health Statistics 2024

- **Source ID:** `WHO_WHS_2024`
- **Publisher:** World Health Organization
- **Subject:** public health, life expectancy, mortality, health indicators and nutrition
- **File to save as:** `World_health_statistics_2024.pdf`
- **Official PDF:** https://iris.who.int/bitstream/handle/10665/376869/9789240094703-eng.pdf?sequence=1
- **Landing page:** https://www.who.int/publications/i/item/9789240094703
- **Used by questions:** Q017–Q033 (17 questions)
- **Page references:** printed Arabic page numbers. The report’s data are based on global monitoring available as of May 2024; do not treat these historical statistics as current clinical guidance.

### 3. World Bank — World Development Report 2024: The Middle-Income Trap

- **Source ID:** `WORLD_BANK_WDR_2024`
- **Publisher:** World Bank Group
- **Subject:** development economics, growth, institutions and economic policy
- **File to save as:** `World_Development_Report_2024.pdf`
- **Official PDF:** https://documents1.worldbank.org/curated/en/099080824150522081/pdf/P18074517e3a6a04b183b616a4c92958417.pdf
- **Landing page:** https://www.worldbank.org/en/publication/wdr2024
- **Used by questions:** Q034–Q050 (17 questions)
- **Important:** download the **full report**, not just the overview PDF, because the later questions reference Chapters 4, 8 and 9.
- **Page references:** printed report page numbers.

## Dataset distribution

| Source | Subject area | Questions | IDs |
|---|---|---:|---|
| IPCC AR6 Synthesis Report | Climate science | 16 | Q001–Q016 |
| WHO World Health Statistics 2024 | Public health | 17 | Q017–Q033 |
| World Development Report 2024 | Development economics | 17 | Q034–Q050 |
| **Total** | **3 non-AI domains** | **50** | **Q001–Q050** |

Question types include factual lookup, definitions, numeric retrieval, comparison, list retrieval and multi-hop reasoning. Difficulty labels are practical test-design labels, not scientifically validated difficulty scores.

## Files in this package

- `evaluation_dataset.json` — blind question set only. It contains exactly 50 questions and no answer key, so it can be sent to CogniGraph without leaking expected answers.
- `reference_answers.json` — separate answer key with ground-truth answers, relevant source pages and paraphrased evidence contexts. Keep this file away from the chatbot; use it only in the evaluator.
- `evaluation_dataset.csv` — spreadsheet-friendly blind question set for manual review.
- `source_catalog.csv` — source filenames, publishers, subject areas and download links.
- `dataset_documentation.md` — this guide.

## How to load the PDFs into CogniGraph

1. Download the three PDFs from their publisher links above.
2. Upload each PDF separately into CogniGraph and wait for ingestion to finish.
3. Confirm the ingestion metadata records the source filename and page number for each chunk. If your current ingestion pipeline does not retain page metadata, fix that before using page-level Hit Rate@K or MRR.
4. Use the exact filenames shown above, or update `source_id` mapping consistently if you rename them.
5. Run each `question` in `evaluation_dataset.json` through the existing RAG pipeline without manually telling the model which PDF or page contains the answer.
6. Save the top-k retrieved chunks, each chunk's source filename/page metadata, and the final generated response.
7. Only after saving the model outputs, compare them with `reference_answers.json`.

## Recommended measurement mapping

For each test row, save at least:

```json
{
  "id": "Q001",
  "user_input": "question from evaluation_dataset.json",
  "retrieved_contexts": ["actual chunk 1", "actual chunk 2"],
  "retrieved_sources": [
    {"filename": "IPCC_AR6_SYR_SPM.pdf", "page": 4}
  ],
  "response": "actual CogniGraph answer",
  "reference": "reference answer from reference_answers.json",
  "reference_contexts": ["reference evidence context from evaluation_dataset.json"]
}
```

This is an evaluation-output schema example. The `retrieved_contexts` and `response` must come from actual CogniGraph runs; do not fill them with expected values.

- **Hit Rate@5:** mark a question as a hit when at least one of the top five retrieved chunks comes from a relevant source page listed for that question. For a more exact measure, manually verify chunk relevance; page overlap alone is a proxy, not a perfect semantic relevance judgment.
- **MRR:** rank the first retrieved chunk judged relevant to the reference pages/context, then average reciprocal rank across questions.
- **Ragas:** pass the actual user input, generated response, actual retrieved contexts, reference answer and reference contexts. Metric names and API requirements can change between Ragas versions, so pin the package version and record it in the report.
- **Faithfulness:** check whether claims in the answer are supported by the actually retrieved context, not merely whether they happen to be true in general.

## Important methodology notes

1. **Do not expose the answer key to the chatbot.** The application should receive only the test question and its normal retrieved context. The evaluator uses the reference answer after generation.
2. **Keep prompts and retrieval settings fixed** during a baseline run. If you change chunk size, embeddings, top-k or prompts, save a separate experiment label and compare results.
3. **Preserve page metadata.** The page references are useful for auditing retrieval, but they depend on the ingestion system retaining accurate page numbers.
4. **Do not report illustrative values as measured scores.** No RAG metric scores are included here because the benchmark has not yet been run through your local CogniGraph pipeline.
5. **This is a compact starter benchmark.** A stronger study would add independently reviewed reference contexts, unanswerable questions, cross-document questions and a second reviewer for a subset of labels. Do that only after this starter set is running end-to-end.
6. **Licensing:** the WHO report states a CC BY-NC-SA 3.0 IGO licence for non-commercial reuse with attribution. Check each publisher’s reuse terms before redistributing the source PDFs or adapted material. This package includes concise paraphrases and bibliographic references, not copies of the PDFs.

## Pass condition for Phase 1

Phase 1 is complete when:

- all three exact PDFs have been downloaded and ingested;
- CogniGraph can retrieve content for all 50 questions;
- source filename and page number are retained with retrieved chunks;
- every question has a human-checked reference answer and page reference;
- the answer key remains separate from the live chatbot input.

**Next phase:** run a baseline retrieval pass for the 50 questions and export top-5 chunks plus metadata. Do not tune chunk sizes or prompts until you have that baseline.
