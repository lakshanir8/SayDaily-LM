"""Phase 1 checklist. Prints counts and flags; exit 1 if any hard problem. Run: python dataset/check_dataset.py"""
import csv, re, sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "writer"))
from validate import jaccard, check_line
rows = list(csv.DictReader(open("dataset/raw_lines.csv", encoding="utf-8")))
bad = 0
print("rows:", len(rows), "| human:", sum(r["source"] == "human" for r in rows))
print("topics:", dict(collections.Counter(r["topic"] for r in rows)))
for i, r in enumerate(rows):
    p = [x for x in check_line(r["line"], r["headline"], r["snippet"]) if not x.startswith("banned")]
    if r["source"] != "human": p.append("source_not_human")
    for j in range(i):
        if jaccard(r["line"], rows[j]["line"]) > 0.6: p.append(f"near_duplicate_of:{rows[j]['id']}")
    if p: bad += 1; print("FLAG", r["id"], p)
op = collections.Counter(r["line"].split()[0].lower() for r in rows if r["line"].split())
print("top openers:", op.most_common(5))
print("lines:", len(rows), "| flagged:", bad, "| need 300 (min 150) human lines; 270+/30+ after split")
sys.exit(1 if bad else 0)
