#!/usr/bin/env python3
"""Build a self-contained offline human-evaluation review page.

Input:
  - review payload: JSON object with {"records": [...]} or a JSONL file
  - annotation schema: JSON object describing record/evidence annotation fields

Output:
  - a single HTML file that can be opened locally and exports annotations
"""
from __future__ import annotations

import argparse
import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any


DEFAULT_SCHEMA: dict[str, Any] = {
    "title": "Human Evaluation Review",
    "storage_key": "humanEvalReviewAnnotations.v1",
    "record_fields": [
        {"name": "overall_decision", "label": "Overall decision", "type": "select", "options": ["", "yes", "partial", "no", "unclear"]},
        {"name": "main_error_type", "label": "Main error type", "type": "select", "options": ["", "missing_key_information", "irrelevant_information", "reasoning_error", "annotation_debatable", "other"]},
        {"name": "notes", "label": "Notes", "type": "textarea"},
    ],
    "evidence_labels": [
        {"value": "supports", "label": "supports"},
        {"value": "partially_supports", "label": "partial"},
        {"value": "does_not_support", "label": "not support"},
        {"value": "irrelevant", "label": "irrelevant"},
        {"value": "duplicate", "label": "duplicate"},
        {"value": "unclear", "label": "unclear"},
    ],
}


def read_payload(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return {"records": []}
    if path.suffix.lower() == ".jsonl":
        return {"records": [json.loads(line) for line in text.splitlines() if line.strip()]}
    data = json.loads(text)
    if isinstance(data, list):
        return {"records": data}
    if isinstance(data, dict):
        if "records" not in data:
            raise ValueError("Payload JSON object must include a 'records' key.")
        return data
    raise ValueError("Payload must be a JSON object, JSON array, or JSONL file.")


def read_schema(path: Path | None) -> dict[str, Any]:
    if path is None:
        return DEFAULT_SCHEMA
    schema = json.loads(path.read_text(encoding="utf-8"))
    merged = dict(DEFAULT_SCHEMA)
    merged.update(schema)
    return merged


def esc_json_for_script(data: Any) -> str:
    # Avoid accidentally ending the script tag.
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def build_html(payload: dict[str, Any], schema: dict[str, Any]) -> str:
    title = html.escape(str(schema.get("title") or "Human Evaluation Review"))
    payload = dict(payload)
    payload.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
    payload.setdefault("records", [])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{
  --paper:#f7f0e3; --card:#fffaf0; --ink:#25201a; --muted:#71695f;
  --line:#dccfbd; --accent:#8b5e34; --accent2:#486f6a; --bad:#9a3f35; --good:#3f6d4a;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background:var(--paper); color:var(--ink); }}
a {{ color:var(--accent2); }}
.shell {{ display:grid; grid-template-columns: 310px 1fr; min-height:100vh; }}
.sidebar {{ border-right:1px solid var(--line); padding:16px; position:sticky; top:0; height:100vh; overflow:auto; background:#f3eadb; }}
.main {{ padding:18px; max-width:1500px; width:100%; }}
h1 {{ font-size:22px; margin:0 0 12px; }}
h2 {{ font-size:17px; margin:0 0 10px; }}
h3 {{ font-size:14px; margin:14px 0 7px; color:var(--muted); }}
.small {{ font-size:12px; color:var(--muted); }}
.controls {{ display:grid; gap:8px; margin:12px 0; }}
input, select, textarea {{ font:inherit; }}
.controls input, .controls select {{ width:100%; border:1px solid var(--line); border-radius:6px; padding:8px; background:var(--card); }}
.progress {{ height:8px; background:#e6d8c6; border-radius:999px; overflow:hidden; }}
.bar {{ height:100%; width:0%; background:var(--accent2); }}
.record-list {{ display:grid; gap:7px; margin-top:10px; }}
.record-button {{ text-align:left; border:1px solid var(--line); border-radius:7px; background:var(--card); padding:8px; cursor:pointer; }}
.record-button.active {{ outline:2px solid var(--accent); }}
.record-button.done {{ opacity:.72; }}
.tag {{ display:inline-block; border:1px solid var(--line); border-radius:999px; padding:2px 7px; margin:2px 4px 2px 0; font-size:12px; background:#fdf6ea; }}
.tag.high {{ border-color:#c47e3a; color:#8b4f17; }}
.tag.changed {{ border-color:#b9695d; color:#8a3428; }}
.hero-card, .panel {{ border:1px solid var(--line); border-radius:8px; background:var(--card); padding:14px; box-shadow:0 1px 0 rgba(0,0,0,.03); }}
.hero-card {{ margin-bottom:14px; }}
.title {{ font-size:21px; font-weight:700; margin:6px 0; }}
.metric-grid {{ display:grid; grid-template-columns: repeat(4, minmax(145px, 1fr)); gap:8px; margin-top:10px; }}
.metric {{ border:1px solid var(--line); border-radius:7px; padding:8px; background:#fffdf7; }}
.metric b {{ display:block; font-size:12px; color:var(--muted); }}
.columns {{ display:grid; grid-template-columns: minmax(300px, .9fr) minmax(420px, 1.4fr); gap:14px; align-items:start; }}
.comparison-grid {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:12px; }}
.label-row {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
.label {{ font-weight:700; border-radius:999px; padding:4px 9px; background:#eee1cd; }}
.good {{ color:var(--good); }} .bad {{ color:var(--bad); }}
.section {{ margin-top:10px; }}
.section-item, .evidence, .media figure {{ border:1px solid var(--line); border-radius:7px; padding:8px; background:#fffdf7; margin:7px 0; }}
.evidence-buttons {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:7px; }}
.evbtn {{ border:1px solid var(--line); border-radius:999px; padding:4px 8px; background:#f4eadb; cursor:pointer; font-size:12px; }}
.evbtn.selected {{ background:var(--accent2); color:white; border-color:var(--accent2); }}
.media {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap:8px; }}
.media img {{ max-width:100%; border-radius:6px; display:block; }}
.annotation {{ display:grid; grid-template-columns: repeat(2, minmax(220px, 1fr)); gap:10px; margin-top:14px; }}
.field {{ display:grid; gap:4px; }}
.field.wide {{ grid-column:1 / -1; }}
.field label {{ font-size:12px; color:var(--muted); }}
.field select, .field textarea {{ width:100%; border:1px solid var(--line); border-radius:6px; background:#fffdf7; padding:8px; }}
.field textarea {{ min-height:90px; }}
.toolbar {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:12px; }}
.btn {{ border:1px solid var(--line); border-radius:7px; background:#fffdf7; padding:8px 10px; cursor:pointer; }}
.btn.primary {{ background:var(--accent); color:white; border-color:var(--accent); }}
@media (max-width: 900px) {{
  .shell, .columns, .metric-grid, .annotation {{ grid-template-columns:1fr; }}
  .sidebar {{ position:relative; height:auto; }}
}}
</style>
</head>
<body>
<script id="payload" type="application/json">{esc_json_for_script(payload)}</script>
<script id="annotationSchema" type="application/json">{esc_json_for_script(schema)}</script>
<div class="shell">
  <aside class="sidebar">
    <h1>{title}</h1>
    <div class="small" id="progressText"></div>
    <div class="progress"><div class="bar" id="progressBar"></div></div>
    <div class="controls">
      <input id="search" placeholder="Search id / title / text">
      <select id="filterTag"><option value="">All tags</option></select>
      <label class="small"><input type="checkbox" id="filterUnannotated"> Unannotated only</label>
    </div>
    <div class="toolbar">
      <button class="btn" id="prev">Previous</button>
      <button class="btn" id="next">Next</button>
      <button class="btn primary" id="exportJson">Export JSON</button>
      <button class="btn primary" id="exportCsv">Export CSV</button>
    </div>
    <div class="record-list" id="recordList"></div>
  </aside>
  <main class="main"><div id="review"></div></main>
</div>
<script>
const DATA = JSON.parse(document.getElementById('payload').textContent);
const SCHEMA = JSON.parse(document.getElementById('annotationSchema').textContent);
const STORAGE_KEY = SCHEMA.storage_key || 'humanEvalReviewAnnotations.v1';
const records = DATA.records || [];
let annotations = loadAnnotations();
let filtered = [];
let currentIndex = 0;

function loadAnnotations() {{
  try {{ return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{{}}'); }}
  catch {{ return {{}}; }}
}}
function saveAnnotations() {{
  localStorage.setItem(STORAGE_KEY, JSON.stringify(annotations));
  updateProgress();
  renderList();
}}
function ann(id) {{
  if (!annotations[id]) annotations[id] = {{reviewed:false, record:{{}}, evidence:{{}}}};
  return annotations[id];
}}
function esc(s) {{
  return String(s ?? '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function fieldValue(v) {{
  if (v === null || v === undefined || v === '') return 'n/a';
  if (typeof v === 'number') return Number.isInteger(v) ? String(v) : v.toFixed(3);
  return String(v);
}}
function tagsOf(r) {{ return r.tags || r.queue_tags || []; }}
function recordText(r) {{
  return [r.case_id, r.title, r.subtitle, ...(tagsOf(r)), JSON.stringify(r.metadata || []), JSON.stringify(r.left || {{}}), JSON.stringify(r.panels || [])].join(' ').toLowerCase();
}}
function setupFilters() {{
  const tagSet = new Set();
  for (const r of records) for (const t of tagsOf(r)) tagSet.add(t);
  const select = document.getElementById('filterTag');
  for (const tag of [...tagSet].sort()) {{
    const opt = document.createElement('option');
    opt.value = tag;
    opt.textContent = tag;
    select.appendChild(opt);
  }}
}}
function applyFilters() {{
  const q = document.getElementById('search').value.trim().toLowerCase();
  const tag = document.getElementById('filterTag').value;
  const unannotated = document.getElementById('filterUnannotated').checked;
  filtered = records.filter(r => {{
    if (q && !recordText(r).includes(q)) return false;
    if (tag && !tagsOf(r).includes(tag)) return false;
    if (unannotated && annotations[r.case_id]?.reviewed) return false;
    return true;
  }});
  if (currentIndex >= filtered.length) currentIndex = Math.max(0, filtered.length - 1);
  render();
}}
function renderList() {{
  const list = document.getElementById('recordList');
  list.innerHTML = filtered.map((r, i) => {{
    const done = annotations[r.case_id]?.reviewed ? ' done' : '';
    const active = i === currentIndex ? ' active' : '';
    const tags = tagsOf(r).slice(0, 3).map(t => `<span class="tag">${{esc(t)}}</span>`).join('');
    return `<button class="record-button${{done}}${{active}}" data-index="${{i}}">
      <div><b>${{esc(r.case_id)}}</b></div>
      <div class="small">${{esc(r.title || '')}}</div>${{tags}}
    </button>`;
  }}).join('');
  list.querySelectorAll('[data-index]').forEach(btn => {{
    btn.onclick = () => {{ currentIndex = Number(btn.dataset.index); render(); }};
  }});
}}
function metricCards(r) {{
  const metrics = r.metrics || [];
  if (!metrics.length) return '';
  return `<div class="metric-grid">${{metrics.map(m => `<div class="metric"><b>${{esc(m.label || m.name || '')}}</b>${{esc(fieldValue(m.value))}}</div>`).join('')}}</div>`;
}}
function sectionHtml(section) {{
  const title = section.title ? `<h3>${{esc(section.title)}}</h3>` : '';
  if (Array.isArray(section.items)) {{
    return `<div class="section">${{title}}${{section.items.map((x, i) => `<div class="section-item"><b>${{i + 1}}.</b> ${{esc(typeof x === 'string' ? x : JSON.stringify(x))}}</div>`).join('')}}</div>`;
  }}
  return `<div class="section">${{title}}<div class="section-item">${{esc(section.text || '')}}</div></div>`;
}}
function mediaHtml(items) {{
  if (!items || !items.length) return '';
  return `<h3>Media</h3><div class="media">${{items.map(m => `<figure>${{m.src ? `<img src="${{esc(m.src)}}" alt="${{esc(m.caption || '')}}">` : ''}}<figcaption class="small">${{esc(m.caption || m.src || '')}}</figcaption></figure>`).join('')}}</div>`;
}}
function leftPanel(r) {{
  const left = r.left || {{}};
  return `<div class="panel">
    <h2>${{esc(left.title || 'Reference')}}</h2>
    <div class="label-row">${{left.label ? `<span class="label">${{esc(left.label)}}</span>` : ''}}${{left.url ? `<a href="${{esc(left.url)}}" target="_blank">source</a>` : ''}}</div>
    ${{mediaHtml(r.media || left.media)}}
    ${{(left.sections || []).map(sectionHtml).join('')}}
  </div>`;
}}
function evidenceHtml(panel) {{
  const labels = SCHEMA.evidence_labels || [];
  const evidence = panel.evidence || [];
  if (!evidence.length) return '<p class="small">No evidence items.</p>';
  return evidence.map((e, i) => {{
    const key = `${{panel.id}}:${{e.id ?? i}}`;
    const selected = ann(currentRecord().case_id).evidence[key] || '';
    const buttons = labels.map(l => `<button class="evbtn ${{selected === l.value ? 'selected' : ''}}" data-ev="${{esc(key)}}" data-value="${{esc(l.value)}}">${{esc(l.label || l.value)}}</button>`).join('');
    return `<div class="evidence">
      <div><b>#${{esc(e.id ?? i)}}</b> ${{esc(e.text || e.statement || '')}}</div>
      ${{e.support ? `<div class="small"><b>support:</b> ${{esc(e.support)}}</div>` : ''}}
      ${{e.url ? `<div class="small"><a href="${{esc(e.url)}}" target="_blank">source</a></div>` : ''}}
      <div class="evidence-buttons">${{buttons}}</div>
    </div>`;
  }}).join('');
}}
function comparisonPanel(panel) {{
  const metrics = panel.metrics || [];
  return `<div class="panel">
    <h2>${{esc(panel.title || panel.id || 'Panel')}}</h2>
    <div class="label-row">${{panel.label ? `<span class="label">${{esc(panel.label)}}</span>` : ''}}</div>
    ${{metrics.length ? `<div class="metric-grid">${{metrics.map(m => `<div class="metric"><b>${{esc(m.label || m.name || '')}}</b>${{esc(fieldValue(m.value))}}</div>`).join('')}}</div>` : ''}}
    ${{panel.reasoning ? `<h3>Reasoning</h3><div class="section-item">${{esc(panel.reasoning)}}</div>` : ''}}
    ${{(panel.sections || []).map(sectionHtml).join('')}}
    <h3>Evidence</h3>${{evidenceHtml(panel)}}
  </div>`;
}}
function annotationPanel(r) {{
  const a = ann(r.case_id).record;
  const fields = SCHEMA.record_fields || [];
  return `<div class="panel">
    <h2>Human Evaluation</h2>
    <label class="small"><input type="checkbox" id="reviewedBox" ${{annotations[r.case_id]?.reviewed ? 'checked' : ''}}> Mark as reviewed</label>
    <div class="annotation">${{fields.map(f => renderField(f, a)).join('')}}</div>
  </div>`;
}}
function renderField(f, values) {{
  const value = values[f.name] || '';
  if (f.type === 'textarea') {{
    return `<div class="field wide"><label>${{esc(f.label || f.name)}}</label><textarea data-field="${{esc(f.name)}}">${{esc(value)}}</textarea></div>`;
  }}
  const opts = (f.options || ['']).map(o => `<option value="${{esc(o)}}" ${{o === value ? 'selected' : ''}}>${{esc(o)}}</option>`).join('');
  return `<div class="field ${{f.wide ? 'wide' : ''}}"><label>${{esc(f.label || f.name)}}</label><select data-field="${{esc(f.name)}}">${{opts}}</select></div>`;
}}
function currentRecord() {{ return filtered[currentIndex]; }}
function render() {{
  renderList();
  if (!filtered.length) {{
    document.getElementById('review').innerHTML = '<div class="hero-card">No records match filters.</div>';
    return;
  }}
  const r = currentRecord();
  document.getElementById('review').innerHTML = `<div class="hero-card">
    <div class="small">${{esc(r.case_id)}} ${{tagsOf(r).map(t => `<span class="tag">${{esc(t)}}</span>`).join('')}}</div>
    <div class="title">${{esc(r.title || r.case_id)}}</div>
    ${{r.subtitle ? `<div>${{esc(r.subtitle)}}</div>` : ''}}
    ${{(r.metadata || []).length ? `<div class="small">${{r.metadata.map(m => `${{esc(m.label || m.name)}}: ${{esc(fieldValue(m.value))}}`).join(' · ')}}</div>` : ''}}
    ${{metricCards(r)}}
  </div>
  <div class="columns">${{leftPanel(r)}}<div class="comparison-grid">${{(r.panels || []).map(comparisonPanel).join('')}}</div></div>
  ${{annotationPanel(r)}}`;
  bindEvents(r);
}}
function bindEvents(r) {{
  document.querySelectorAll('[data-field]').forEach(el => {{
    el.onchange = el.oninput = () => {{ ann(r.case_id).record[el.dataset.field] = el.value; saveAnnotations(); }};
  }});
  document.querySelectorAll('[data-ev]').forEach(btn => {{
    btn.onclick = () => {{ ann(r.case_id).evidence[btn.dataset.ev] = btn.dataset.value; saveAnnotations(); render(); }};
  }});
  document.getElementById('reviewedBox').onchange = e => {{ ann(r.case_id).reviewed = e.target.checked; saveAnnotations(); }};
}}
function evidenceCounts(evidence, panelId) {{
  const labels = SCHEMA.evidence_labels || [];
  const vals = Object.entries(evidence || {{}}).filter(([k]) => k.startsWith(panelId + ':')).map(([,v]) => v);
  const out = {{}};
  for (const l of labels) out[l.value] = vals.filter(v => v === l.value).length;
  return out;
}}
function exportRows() {{
  return records.map(r => {{
    const a = annotations[r.case_id] || {{record:{{}}, evidence:{{}}}};
    const row = {{case_id:r.case_id, title:r.title || '', reviewed:!!a.reviewed, tags:tagsOf(r).join('|')}};
    for (const m of r.metadata || []) row[m.name || m.label] = m.value ?? '';
    for (const f of SCHEMA.record_fields || []) row[f.name] = a.record?.[f.name] || '';
    for (const panel of r.panels || []) {{
      const counts = evidenceCounts(a.evidence, panel.id);
      for (const [k, v] of Object.entries(counts)) row[`${{panel.id}}_${{k}}_count`] = v;
    }}
    return row;
  }});
}}
function toCsv(rows) {{
  const fields = [...new Set(rows.flatMap(r => Object.keys(r)))];
  const q = v => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  return [fields.join(','), ...rows.map(r => fields.map(f => q(r[f])).join(','))].join('\\n');
}}
function download(name, content, type) {{
  const blob = new Blob([content], {{type}});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = name; a.click();
  URL.revokeObjectURL(url);
}}
function updateProgress() {{
  const done = records.filter(r => annotations[r.case_id]?.reviewed).length;
  document.getElementById('progressText').textContent = `${{done}} / ${{records.length}} annotated`;
  document.getElementById('progressBar').style.width = `${{records.length ? 100 * done / records.length : 0}}%`;
}}
function init() {{
  setupFilters();
  document.getElementById('search').oninput = applyFilters;
  document.getElementById('filterTag').onchange = applyFilters;
  document.getElementById('filterUnannotated').onchange = applyFilters;
  document.getElementById('prev').onclick = () => {{ currentIndex = Math.max(0, currentIndex - 1); render(); }};
  document.getElementById('next').onclick = () => {{ currentIndex = Math.min(filtered.length - 1, currentIndex + 1); render(); }};
  document.getElementById('exportJson').onclick = () => download('annotations.json', JSON.stringify({{created_at:new Date().toISOString(), annotations}}, null, 2), 'application/json');
  document.getElementById('exportCsv').onclick = () => download('annotations.csv', toCsv(exportRows()), 'text/csv;charset=utf-8');
  applyFilters();
  updateProgress();
}}
init();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an offline review HTML page.")
    parser.add_argument("--payload", required=True, type=Path, help="JSON, JSON array, or JSONL review payload.")
    parser.add_argument("--annotation-schema", type=Path, help="Annotation schema JSON. Uses a default schema if omitted.")
    parser.add_argument("--out", required=True, type=Path, help="Output HTML path.")
    args = parser.parse_args()

    payload = read_payload(args.payload)
    schema = read_schema(args.annotation_schema)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_html(payload, schema), encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()

