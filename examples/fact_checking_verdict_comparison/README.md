# Fact-Checking Verdict Comparison Adapter

This folder contains a skeleton for the task that motivated the toolkit:
comparing human fact-checking verdicts with an automatic extraction pipeline
before and after evidence merge.

It is intentionally not wired to any private project files. Copy
`adapter_skeleton.py` into your project repository, fill in the file paths and
normalization helpers, and emit a payload compatible with `reviewkit`.

Recommended review layout:

- `left`: human claim, human verdict, gold QA-to-evidence statements, gold
  justification, fact-check URL, and images when available.
- `panels[0]`: pre-merge prediction, reasoning, extracted evidence,
  justification, evidence/justification EV2R scores.
- `panels[1]`: post-merge prediction, reasoning, merged evidence,
  justification, evidence/justification EV2R scores.

Recommended record-level annotation fields:

- `gold_verdict_reasonable`
- `pre_verdict_supported_by_pre_evidence`
- `post_verdict_supported_by_post_evidence`
- `pre_evidence_matches_gold_evidence`
- `post_evidence_matches_gold_evidence`
- `verdict_difference_due_to_evidence_difference`
- `both_verdicts_defensible`
- `merge_effect`
- `pre_main_error_type`
- `post_main_error_type`
- `notes`

