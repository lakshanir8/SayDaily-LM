"""Daily Thoughts writer (separate project). Prep build: nothing here is deployed.
Usage: python write_day.py --dry-run          (no model; shows picked items, no file written)
       python write_day.py --date YYYY-MM-DD  (needs model.gguf and llama-cpp-python)
Output schema matches the existing Thoughts page: {"date":..., "lines":[{topic,text,basis,sources[{label,url}]}]}
`basis` and `sources` are written by code, never by the model. Existing day files are never overwritten without --force."""
import argparse, json, os, re, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from common import CFG, candidates, clean
from validate import check_line, grounding_problems, jaccard, score

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
HERE = Path(__file__).resolve().parent
MODEL_PATH = os.environ.get("MODEL_PATH", "model.gguf")
LINES_PER_DAY = int(os.environ.get("LINES_PER_DAY", "12"))   # owner to confirm
CORE = ["Finance", "Skill", "Self-help", "Knowledge", "Education", "Hindu", "Tech", "Chennai", "Fun"]
SYSTEM = ("You write one short daily reflection in the first person, in the author's own voice. "
          "Write exactly 2 or 3 sentences, 25 to 60 words. Use ONLY facts given in the headline and snippet. "
          "Never add numbers, names, history or claims that are not given. No hashtags, emojis, URLs, quotes, "
          "dashes or exclamation marks. No cliches such as 'in today's world' or 'it's a reminder that'. "
          "React to the headline with an opinion in the first person (I, my, we). Do not state any fact, name, place, "
          "reason or timing that is not in the headline or snippet.")
N_CAND = int(os.environ.get("N_CAND", "5"))

def translate_ta(text):
    """Tamil -> English with IndicTrans2 (MIT code; model licence to confirm). Off unless TRANSLATE=1. Not yet tested by me."""
    if os.environ.get("TRANSLATE") != "1":
        return None
    from translate_ta import translate  # to be written once the model is approved and run on a runner
    return translate(text)

def build_messages(item, examples):
    m = [{"role": "system", "content": SYSTEM}]
    for ex in examples:
        m += [{"role": "user", "content": f"Topic: {ex['topic']}\nHeadline: {ex['headline']}\nSnippet: {ex['snippet']}"},
              {"role": "assistant", "content": ex["line"]}]
    m.append({"role": "user", "content": f"Topic: {item['topic']}\nHeadline: {item['headline']}\nSnippet: {item['snippet']}"})
    return m

def pick_items(seen_urls):
    order = CORE + [t for t in CFG["topics"] if t not in CORE]
    picks, skipped = [], []
    for t in order:
        if not CFG["topics"][t]["feeds"]:
            skipped.append((t, "no sources configured")); continue
        items = [i for i in candidates(t, 6) if i["url"] not in seen_urls]
        if not items:
            skipped.append((t, "no allowed items today")); continue
        it = items[0]; it["topic"] = t
        if it.get("translate") == "ta":
            en = translate_ta(it["headline"])
            if en is None:
                skipped.append((t, "Tamil item skipped: translation off")); 
                if len(items) > 1 and not items[1].get("translate"):
                    it = items[1]; it["topic"] = t
                else: continue
            else:
                it["orig"], it["headline"] = it["headline"], en
        picks.append(it)
    return picks[:LINES_PER_DAY], skipped

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=(datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d"))
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    day_file = DATA / f"{a.date}.json"
    if day_file.exists() and not a.force and not a.dry_run:
        print(f"{day_file.name} exists, skipping"); return
    picks, skipped = pick_items(set())
    print(f"picked {len(picks)} items; skipped {len(skipped)}: {skipped}")
    if a.dry_run:
        for p in picks: print(f"  [{p['topic']}] ({p['source']}) {p['headline'][:90]}")
        return
    from llama_cpp import Llama
    examples = json.loads((HERE / "examples.json").read_text())
    llm = Llama(model_path=MODEL_PATH, n_ctx=2048, n_threads=os.cpu_count() or 2, verbose=False)
    lines, log, meta, past = [], [], [], []
    for it in picks:
        cands = []
        for i in range(N_CAND):
            out = llm.create_chat_completion(messages=build_messages(it, examples), max_tokens=120,
                                             temperature=0.6 + 0.05 * i, top_p=0.9, repeat_penalty=1.1)
            cand = clean(out["choices"][0]["message"]["content"]).strip('"')
            probs = [x for x in check_line(cand, it["headline"], it["snippet"]) if not x.startswith("hold:")] \
                    + grounding_problems(cand, it["headline"], it["snippet"])
            if any(jaccard(cand, p) > 0.6 for p in past): probs.append("too_similar")
            if probs: log.append({"topic": it["topic"], "cand": i, "problems": probs, "text": cand})
            else: cands.append(cand)
        if not cands:
            log.append({"topic": it["topic"], "skipped": True}); continue
        text = max(cands, key=score)
        past.append(text)
        basis = f"Based on: {it['headline']} ({it['source']}, {a.date})"
        if it.get("orig"): basis += " [machine-translated from Tamil]"
        if it.get("label") == "commentary": basis += " [commentary/opinion source]"
        lines.append({"topic": it["topic"], "text": text, "basis": basis,
                      "sources": [{"label": it["source"], "url": it["url"]}]})
        meta.append({"topic": it["topic"], "headline": it["headline"], "snippet": it["snippet"],
                     "passing_candidates": len(cands), "alt": [c for c in cands if c != text][:1]})
    # diversity across the day: report only (no two lines opening with the same word)
    opens = [l["text"].split()[0].lower() for l in lines]
    log.append({"day_check": {"duplicate_openers": sorted({o for o in opens if opens.count(o) > 1}),
                              "topics_written": len(lines), "topics_picked": len(picks)}})
    DATA.mkdir(exist_ok=True)
    day_file.write_text(json.dumps({"date": a.date, "lines": lines}, ensure_ascii=False, indent=2))
    idx_p = DATA / "index.json"
    idx = json.loads(idx_p.read_text()) if idx_p.exists() else {"dates": []}
    idx["dates"] = sorted(set(idx["dates"]) | {a.date}, reverse=True)
    idx_p.write_text(json.dumps(idx, indent=2))
    (DATA / f"{a.date}.skips.log.json").write_text(json.dumps(log, indent=1))
    (DATA / f"{a.date}.meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))  # headline+snippet per line for Phase 4 retraining
    print(f"wrote {len(lines)} lines, {len(log)} filter events")

if __name__ == "__main__":
    main()
