# Human Eval Review Kit

A lightweight toolkit for building local, offline human-evaluation review pages.

It is designed for cases where raw JSON/CSV is too hard to inspect directly:
verdict comparison, evidence comparison, annotation audits, pairwise model
comparison, rubric-based review, and similar tasks.

The output is a single static HTML file:

- no backend
- no npm or frontend build step
- no LLM calls
- localStorage draft saving
- JSON and CSV annotation export
- record-level and evidence-level annotation controls

## Quick Start

```bash
python3 -m reviewkit.build_review \
  --payload examples/toy_verdict_comparison/records.json \
  --annotation-schema examples/toy_verdict_comparison/annotation_schema.json \
  --out examples/toy_verdict_comparison/review.html
```

Open `examples/toy_verdict_comparison/review.html` in a browser.

## Repository Layout

```text
human-eval-review-kit/
├── README.md
├── reviewkit/
│   └── build_review.py              # static HTML generator
├── schema/
│   └── review_payload.schema.json    # generic payload shape
├── examples/
│   ├── toy_verdict_comparison/       # runnable toy example
│   └── fact_checking_verdict_comparison/
│       └── adapter_skeleton.py       # project-specific mapping template
├── docs/
│   └── adapter_guide.md              # how to adapt this to a new project
└── requirements.txt                  # stdlib only
```

## Concepts

Each review page has:

- one `left` reference panel, such as human annotation or gold standard;
- one or more comparison `panels`, such as pre-merge and post-merge outputs;
- optional top-level `metrics`, `metadata`, `tags`, and `media`;
- configurable record-level annotation fields;
- configurable evidence-level labels.

The toolkit does not prescribe what the fields mean. You define the annotation
schema for each project.

## Data Policy

This repository intentionally includes only toy data. Do not commit private
datasets, full benchmark outputs, API keys, or exported annotations unless you
have checked the data policy for that project.

For real projects, keep the adapter script in the project repository and point
it at local result files. Commit only a small sample payload if public sharing is
safe.

