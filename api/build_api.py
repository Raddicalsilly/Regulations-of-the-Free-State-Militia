#!/usr/bin/env python3
"""Build static read-only API from final Regulations TXT + dataset. No network."""
import hashlib, json, re, shutil
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / "upload_next/final_both_repos"
REG = SRC / "The Regulations of the Free State Militia.txt"
DS = SRC / "plain_reading_dataset_v1.txt"
OUT = ROOT / "api/v1"
VERSION_DATE = "2027-01-01"

def sha(b): return hashlib.sha256(b).hexdigest()
reg_bytes, ds_bytes = REG.read_bytes(), DS.read_bytes()
reg_sha, ds_sha = sha(reg_bytes), sha(ds_bytes)
text = reg_bytes.decode("utf-8-sig")
lines = text.splitlines()
SOURCE = {
 "title": "The Regulations of the Free State Militia",
 "version_date": VERSION_DATE,
 "regulations_sha256": reg_sha,
 "dataset_sha256": ds_sha,
 "dataset_version": "v1",
 "license": "CC0",
 "canonical": [
  "https://huggingface.co/datasets/RaddicalSilly/Regulations-of-the-Free-State-Militia",
  "https://github.com/Raddicalsilly/Regulations-of-the-Free-State-Militia"],
 "safeguards": [
  "Read-only: this API publishes the Regulations; it cannot amend, suspend, or replace them.",
  "No enforcement authority: it cannot determine usurpers or authorize detention or enforcement.",
  "Every response identifies the source version date and SHA-256 hashes for independent verification.",
  "The complete Regulations remain freely available without using this API.",
  "Accessing or querying this API does not by itself establish actual notice under section 4.8.1.",
  "No account and no personal information are required; static files collect nothing."],
}
def envelope(data): return {"source": SOURCE, "data": data}
def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# --- heading detection (line numbers 1-based) ---
# Section 5 (Bill of Rights) restarts 1.x-10.x; Section 7 embeds Article I sections 1-10.
# Both are namespaced so every id is unique and stable.
def namespace(lineno, sid):
    if 2343 <= lineno <= 2834: return f"5.amendment-{sid}"
    if 2941 <= lineno <= 3297: return f"7.article-{sid}"
    return sid

headings = []  # (lineno, id, title)
for i, raw in enumerate(lines, 1):
    s = raw.strip()
    if i < 113 or not s:
        continue
    if s.startswith("THE DEFAULTS "):
        headings.append((i, "directions.defaults", "THE DEFAULTS")); continue
    if len(s) > 240:
        continue
    m = re.match(r"Appendix ([A-H](?:\.\d+)?)\s*[:\-–]\s*(.+)", s)
    if m and i < 5991:
        headings.append((i, f"appendix-{m.group(1).lower()}", s)); continue
    m = re.match(r"([A-H])\.(\d+)\s+(.+)", s)
    if m and 4424 <= i < 5991:
        headings.append((i, f"appendix-{m.group(1).lower()}.{m.group(2)}", s)); continue
    if s.startswith("DIRECTIONS FOR LLM ANALYSIS"):
        headings.append((i, "directions", s.title())); continue
    m = re.match(r"Section ([A-H](?:\.\d+)?)\s*[—\-:]\s*(.+)", s)
    if m and i >= 5991:
        headings.append((i, f"directions.{m.group(1).lower()}", s)); continue
    if s.startswith("THE DEFAULTS "):
        headings.append((i, "directions.defaults", "THE DEFAULTS")); continue
    if s == "Appendix D Commitment":
        headings.append((i, "directions.appendix-d-commitment", s)); continue
    if s == "No Competing Frameworks":
        headings.append((i, "no-competing-frameworks", s)); continue
    if s.startswith("The Sixty-Three Questions"):
        headings.append((i, "sixty-three-questions", s)); continue
    m = re.match(r"Section (\d+(?:\.\d+)*[A-Z]?)\s*:\s*(.+)", s)
    if m:
        headings.append((i, namespace(i, m.group(1)), s)); continue
    m = re.match(r"(\d+(?:\.\d+)+[A-Z]?(?:\.\d+)*[A-Z]?)\s*[:.]?\s+(\S.*)", s)
    if m and not s.endswith("?"):
        headings.append((i, namespace(i, m.group(1)), s)); continue

# de-duplicate: keep first occurrence, record collisions
seen, uniq, collisions = {}, [], []
for ln, sid, title in headings:
    if sid in seen:
        collisions.append({"id": sid, "kept_line": seen[sid], "duplicate_line": ln, "duplicate_title": title})
    else:
        seen[sid] = ln; uniq.append((ln, sid, title))
headings = uniq

sections = []
bounds = [(1, "front-matter", "Front matter")] + headings
for idx, (ln, sid, title) in enumerate(bounds):
    end = (bounds[idx + 1][0] - 1) if idx + 1 < len(bounds) else len(lines)
    body = "\n".join(lines[ln - 1:end]).strip("\n")
    refs = sorted(set(re.findall(r"§\s*(\d+(?:\.\d+)+[A-Z]?(?:\.\d+)*)", body)))
    sections.append({
        "id": sid, "title": title, "line_start": ln, "line_end": end,
        "sha256": sha(body.encode()), "cross_references": refs, "text": body})

# --- dataset records: JSON objects after the header ---
ds_text = ds_bytes.decode("utf-8-sig")
dec, records, pos = json.JSONDecoder(), [], ds_text.find("\n{\n")
while pos != -1:
    try:
        obj, end = dec.raw_decode(ds_text[pos + 1:])
    except json.JSONDecodeError:
        break
    records.append(obj)
    nxt = ds_text.find("\n{\n", pos + 1 + end)
    pos = nxt

# --- write output ---
if OUT.exists(): shutil.rmtree(OUT)
index = [{k: s[k] for k in ("id", "title", "line_start", "line_end", "sha256", "cross_references")} for s in sections]
write(OUT / "sections/index.json", envelope({"count": len(sections), "collisions_skipped": collisions, "sections": index}))
for s in sections:
    write(OUT / f"sections/{s['id']}.json", envelope(s))
write(OUT / "sections/all.json", envelope({"count": len(sections), "sections": sections}))
write(OUT / "dataset.json", envelope({"count": len(records),
    "by_type": dict(Counter(r.get("type", "?") for r in records)), "records": records}))
for r in records:
    write(OUT / f"dataset/{r['id']}.json", envelope(r))
write(OUT / "versions/current.json", envelope({
    "version_date": VERSION_DATE, "regulations_sha256": reg_sha,
    "regulations_bytes": len(reg_bytes), "regulations_lines": len(lines),
    "dataset_version": "v1", "dataset_sha256": ds_sha, "dataset_bytes": len(ds_bytes),
    "dataset_records": len(records), "sections": len(sections)}))

# search: inverted index token -> [section ids], plus docs for client-side phrase search
inv = defaultdict(list)
for s in sections:
    for tok in set(re.findall(r"[a-z0-9][a-z0-9\-']{2,}", s["text"].lower())):
        inv[tok].append(s["id"])
write(OUT / "search/index.json", envelope({"tokens": len(inv), "index": dict(sorted(inv.items()))}))
write(OUT / "search/docs.json", envelope({"count": len(sections),
    "docs": [{"id": s["id"], "title": s["title"], "text": s["text"]} for s in sections]}))

write(OUT / "index.json", envelope({
    "api": "Regulations of the Free State Militia — static read-only API v1",
    "endpoints": {
        "GET /api/v1/versions/current.json": "current version, hashes, counts",
        "GET /api/v1/sections/index.json": "all section ids, titles, line ranges, hashes, cross-references",
        "GET /api/v1/sections/{id}.json": "one section, exact text (e.g. 2.11, 13.5.5, appendix-h)",
        "GET /api/v1/sections/all.json": "every section with text",
        "GET /api/v1/dataset.json": "plain-reading dataset v1, all records",
        "GET /api/v1/dataset/{id}.json": "one dataset record (e.g. TEXT-69)",
        "GET /api/v1/search/index.json": "inverted index: token -> section ids",
        "GET /api/v1/search/docs.json": "section texts for client-side search"},
    "notes": ["Static files: host on GitHub Pages or Hugging Face; no server, no account.",
              "Section 5 Bill-of-Rights subsections are namespaced 5.amendment-{n}.{m}; "
              "Section 7 embedded Article I sections are 7.article-{n}."]}))
print(f"sections={len(sections)} records={len(records)} tokens={len(inv)} collisions={len(collisions)}")
for c in collisions: print("collision", c)
