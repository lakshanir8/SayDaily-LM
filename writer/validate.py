import json, re
from pathlib import Path
BAN = json.loads((Path(__file__).resolve().parents[1] / "seed" / "banned_phrases.json").read_text())

def check_line(line, headline="", snippet=""):
    """Return list of problems. Empty list = pass. 'hold:' prefix = send to owner review."""
    p = []
    low = line.lower()
    for k, v in BAN["reject"].items():
        if k == "format":
            if "#" in line or "http" in low or "www." in low: p.append("format:#/url")
            continue
        for ph in v:
            if ph in low: p.append(f"banned:{ph}")
    for pat in BAN["review_patterns"]:
        if re.search(pat, low): p.append(f"hold:{pat}")
    if "\u2014" in line or "\u2013" in line: p.append("dash")
    if "!" in line: p.append("exclaim")
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", line): p.append("emoji")
    if any(w.isupper() and len(w) > 3 and w.isalpha() for w in line.split()): p.append("allcaps")
    w = len(line.split())
    if not 20 <= w <= 70: p.append(f"words:{w}")
    s = len([x for x in re.split(r"(?<=[.!?])\s+", line.strip()) if x])
    if not 2 <= s <= 3: p.append(f"sentences:{s}")
    src = (headline + " " + snippet)
    for n in re.findall(r"\d[\d,.]*\d|\d", line):
        if n.rstrip(".,") not in src: p.append(f"number_not_in_source:{n}")
    return p

# ---- Phase 3 grounding filters (added): the model may only react to what the headline and snippet say ----
UNSUPPORTED = ["annually", "every year", "always", "never", "exclusive", "for the first time", "first ever",
               "record", "history", "decades", "historic", "unprecedented", "everyone", "nobody", "millions", "billions",
               "tigers", "sad day", "psyche"]
_STOP = set("the a an and or but of to in on for with is are was were be been it its this that these those as at by from not just than then so if you your we our they their his her he she i my me more most very much into about over only also can will would could should has have had do does did there here what which who how why when where all any each every one two new now still yet".split())

def _words(t): return re.findall(r"[a-z][a-z'-]{2,}", t.lower())

def grounding_problems(line, headline="", snippet=""):
    """Reject invented specifics: capitalised names, loaded absolutes, and verbs of fact absent from the source."""
    src = (headline + " " + snippet)
    sl = src.lower()
    p = []
    # proper nouns inside sentences (not the first word) must appear in the source
    for sent in re.split(r"(?<=[.!?])\s+", line.strip()):
        toks = sent.split()
        for tok in toks[1:]:
            w = re.sub(r"['\u2019]s$", "", tok.strip(".,;:()'\"\u2018\u2019\u201c\u201d"))
            if len(w) > 2 and w[0].isupper() and w != "I" and w.lower() not in sl and not w.startswith("I'"):
                p.append(f"name_not_in_source:{w}")
    for u in UNSUPPORTED:
        if re.search(r"\b" + re.escape(u) + r"\b", line.lower()) and u not in sl:
            p.append(f"claim_not_in_source:{u}")
    # first person is the voice; at least one first-person marker keeps it a reaction rather than a restated fact
    if not re.search(r"\b(i|i'm|i've|i'd|my|me|we|our|us)\b", line.lower()):
        p.append("no_first_person")
    return p

def jaccard(a, b):
    A, B = set(a.lower().split()), set(b.lower().split())
    return len(A & B) / max(1, len(A | B))

def score(line):
    s = 0.0
    sents = [x for x in re.split(r"(?<=[.!?])\s+", line.strip()) if x]
    n = len(line.split())
    s += 1.0 if 28 <= n <= 55 else 0.0
    s += 1.0 if sents and len(sents[-1].split()) <= 14 else 0.0
    s += 0.5 * sum(1 for w in ("but", "yet", "still", "though") if re.search(r"\b" + w + r"\b", line.lower()))
    s += 1.0 if re.search(r"\d", line) else 0.0
    s -= 1.0 if line.lower().startswith(("this is", "there is", "it is")) else 0.0
    s -= 0.5 * len(re.findall(r"\b(very|really|just|actually)\b", line.lower()))
    return s
