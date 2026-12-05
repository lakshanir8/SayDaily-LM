import csv
from validate import check_line
rows = list(csv.DictReader(open("../seed/raw_lines_seed.csv")))
bad = {r["id"]: check_line(r["line"], r["headline"], r["snippet"]) for r in rows}
print(sum(1 for v in bad.values() if not v), "of", len(rows), "seed lines pass; failures:", {k: v for k, v in bad.items() if v})
assert check_line("In today's world this is a game-changer!", "x", "y")
assert any(x.startswith("number_not_in_source") for x in check_line("Rates rose 7 percent today. It matters for savers and borrowers alike, and I will watch closely.", "Rates rise", "no figures"))
print("unit checks ok")
