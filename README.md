# SayDaily-LM (daily Thoughts writer). Public repo: contains no personal data or secrets.
- writer/feeds.json: topics and allowed sources. Blocklist applied in code (Hindu, BusinessLine, TOI/Times Group/ET, Scroll, News Minute, BBC). Mint, Cricinfo, Phys.org, ScienceDaily are held until the owner OKs them. Skill and Self-help have no sources yet.
- writer/write_day.py: picks one allowed item per topic, model writes only `text`, code writes `basis` and `sources`. Schema: {date, lines:[{topic,text,basis,sources}]}. Never overwrites a day without --force. --dry-run needs no model.
- writer/validate.py: banned phrases, length, 2-3 sentences, numbers must appear in the headline or snippet, no dashes/emojis/URLs.
- writer/examples.json: 8 AI-written seed examples (tagged synthetic). Replace with the owner's own lines.
- seed/: banned phrases, feedback template, the 30 synthetic raw lines (never counted as the owner's voice).
- Not in this repo by design: private reference material and the owner's own writing (kept off the public repo).
Open: model download is in the workflow (Hugging Face, cached); Tamil translation (IndicTrans2) not built or tested; GN feeds give headlines only (no snippet).

## Data attribution
v2b stage A uses sentences from [agentlans/high-quality-english-sentences](https://huggingface.co/datasets/agentlans/high-quality-english-sentences) (ODC-By 1.0, built from C4 and FineWeb). Loaded from Hugging Face at run time, not stored in this repo.
