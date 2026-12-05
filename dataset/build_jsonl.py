"""Phase 1: raw_lines.csv -> train.jsonl / val.jsonl. Uses the SAME system prompt as the daily writer.
Only rows with source=human are accepted (owner's own unedited lines). Run from repo root: python dataset/build_jsonl.py"""
import csv, json, random, sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "writer"))
from prompt import SYSTEM
# drafts (AI-written, tagged draft_from_chat_style) are only used with --include-drafts and never counted as the owner's voice
ALLOW = {"human"} | ({"draft_from_chat_style"} if "--include-drafts" in sys.argv else set())
SRC = os.environ.get("RAW_CSV", "dataset/raw_lines.csv"); OUT = os.environ.get("OUT_DIR", "dataset")
rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8")) if (r.get("source") or "").strip() in ALLOW]
random.seed(7); random.shuffle(rows)
def ex(r):
    u = f"Topic: {r['topic']}\nHeadline: {r['headline']}\nSnippet: {r['snippet']}"
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": u}, {"role": "assistant", "content": r["line"].strip()}]}
cut = max(1, int(len(rows) * 0.1)); val, train = rows[:cut], rows[cut:]
for n, part in (("train", train), ("val", val)):
    with open(f"{OUT}/{n}.jsonl", "w", encoding="utf-8") as f:
        for r in part: f.write(json.dumps(ex(r), ensure_ascii=False) + "\n")
print(len(train), "train /", len(val), "val")
