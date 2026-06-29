#!/usr/bin/env python3
"""Skeleton adapter for fact-checking verdict comparison.

Copy this file into your project repo and replace the TODO sections with
project-specific readers. The adapter should remain read-only: it joins existing
gold, extraction, prediction, merge, and metric files, then emits a Review Kit
payload.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def evidence_items(raw_items: list[dict]) -> list[dict]:
    """Map project evidence objects to Review Kit evidence objects."""
    out = []
    for idx, item in enumerate(raw_items or []):
        out.append({
            "id": item.get("id", idx),
            "text": item.get("statement") or item.get("text") or "",
            "support": item.get("support_span") or item.get("support") or "",
            "url": item.get("source_url") or item.get("url") or "",
        })
    return out


def metric(name: str, value: Any) -> dict:
    return {"name": name, "label": name.replace("_", " ").title(), "value": value}


def build_record(row: dict) -> dict:
    """Convert one joined project row to the generic review payload shape.

    Expected row keys are illustrative. Adapt this function to your project.
    """
    case_id = f"{row['track']}_{row['split']}_{row['record_id']}"
    return {
        "case_id": case_id,
        "title": row["claim"],
        "subtitle": f"{row['track']} / {row['split']} / id {row['record_id']}",
        "tags": [row.get("flip_type", ""), row.get("track", "")],
        "metadata": [
            {"name": "gold_label", "label": "Gold", "value": row.get("gold_label", "")},
            {"name": "pre_label", "label": "Pre", "value": row.get("pre_pred", "")},
            {"name": "post_label", "label": "Post", "value": row.get("post_pred", "")},
            {"name": "flip_type", "label": "Flip Type", "value": row.get("flip_type", "")},
        ],
        "metrics": [
            metric("pre_ev_f1", row.get("pre_ev_f1")),
            metric("post_ev_f1", row.get("post_ev_f1")),
        ],
        "media": row.get("media", []),
        "left": {
            "title": "Human Reference",
            "label": row.get("gold_label", ""),
            "url": row.get("fact_check_url", ""),
            "sections": [
                {"title": "Gold QA-to-evidence statements", "items": row.get("gold_reference_statements", [])},
                {"title": "Gold justification", "text": row.get("gold_justification", "")},
            ],
        },
        "panels": [
            {
                "id": "pre_merge",
                "title": "Ours: Pre-merge",
                "label": row.get("pre_pred", ""),
                "reasoning": row.get("pre_reasoning", ""),
                "metrics": [
                    metric("Evidence Precision", row.get("pre_ev_precision")),
                    metric("Evidence Recall", row.get("pre_ev_recall")),
                    metric("Evidence F1", row.get("pre_ev_f1")),
                ],
                "sections": [{"title": "Justification", "text": row.get("pre_justification", "")}],
                "evidence": evidence_items(row.get("pre_evidence", [])),
            },
            {
                "id": "post_merge",
                "title": "Ours: Post-merge",
                "label": row.get("post_pred", ""),
                "reasoning": row.get("post_reasoning", ""),
                "metrics": [
                    metric("Evidence Precision", row.get("post_ev_precision")),
                    metric("Evidence Recall", row.get("post_ev_recall")),
                    metric("Evidence F1", row.get("post_ev_f1")),
                ],
                "sections": [{"title": "Justification", "text": row.get("post_justification", "")}],
                "evidence": evidence_items(row.get("post_evidence", [])),
            },
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a fact-checking verdict-comparison review payload.")
    parser.add_argument("--joined-json", type=Path, required=True, help="Project-specific joined records JSON.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    # TODO: Replace this with project-specific joins if your data is still split
    # across gold, extraction, prediction, and metric files.
    joined = read_json(args.joined_json)
    rows = joined["records"] if isinstance(joined, dict) else joined
    payload = {"records": [build_record(row) for row in rows]}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()

