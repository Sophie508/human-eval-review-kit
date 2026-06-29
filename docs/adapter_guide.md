# Adapter Guide

Use an adapter when your project data is not already in the Review Kit payload
format. The adapter should be a small read-only script that joins your project
artifacts and emits `records.json` or `records.jsonl`.

## 1. Decide the Review Unit

A record should be one item that a human can inspect in one screen:

- one claim
- one document pair
- one model disagreement
- one benchmark task
- one issue or pull request

Use a stable `case_id`. It must be unique and should survive reruns.

## 2. Map Project Data to Panels

The common pattern is:

- `left`: reference or human annotation
- `panels`: system outputs to compare

For verdict comparison, for example:

- `left`: human verdict, gold evidence, gold justification
- `panels[0]`: pre-merge prediction, reasoning, evidence, scores
- `panels[1]`: post-merge prediction, reasoning, evidence, scores

For model comparison:

- `left`: task prompt and expected answer
- `panels[0]`: model A answer
- `panels[1]`: model B answer

## 3. Keep the Payload Compact

Only include content needed for human review:

- IDs and source paths for traceability
- enough text to make a judgment
- metrics that help prioritize review
- image paths or URLs only when they are part of the decision

Avoid dumping whole raw logs into a section. Link to raw files instead if needed.

## 4. Configure Annotation Fields

Put project-specific human judgments in `annotation_schema.json`.

Use record-level fields for whole-case decisions:

- was the reference annotation reasonable?
- was the system answer supported?
- did the comparison output improve or hurt?
- what was the main error type?

Use evidence-level labels for repeated item judgments:

- supports
- partially supports
- does not support
- irrelevant
- duplicate
- unclear

## 5. Export and Summarize

The HTML exports:

- `annotations.json`: lossless draft/export format
- `annotations.csv`: spreadsheet-friendly table

For serious experiments, write a separate summarizer script in your project repo
that reads the exported annotations and produces final analysis tables.

## 6. Safety Defaults

- Adapters should be read-only with respect to source artifacts.
- Do not call LLM APIs inside the review builder.
- Do not commit private result payloads unless explicitly approved.
- Use toy samples in this toolkit repo and keep full project outputs elsewhere.

