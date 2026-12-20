# post.json format

Write exactly one file: `drafts/<ID>/post.json`, where ID is the date `YYYY-MM-DD`.
Valid JSON, UTF-8, no comments.

```json
{
  "id": "2026-12-21",
  "status": "draft",
  "topic": "What a neural network really is",
  "pillar": "foundations",
  "hook_style": "contrarian",
  "experiment": "none | <the ONE variable changed, e.g. 'hook_style=question'>",
  "post_time_ist": "19:30",
  "slides": [ ...5 to 9 slide objects, see below... ],
  "caption": "Full caption text WITHOUT hashtags, lines separated by \n",
  "hashtags": ["#ai", "#machinelearning", "#learnai"],
  "alt_text": "One sentence describing the carousel for screen readers.",
  "sources": [{"claim": "...", "source": "Name, URL"}],
  "fact_check": {"passed": true, "notes": ["what was checked / softened"]}
}
```

## Slide types

Every slide may have `"footnote"` (short, e.g. "Numbers illustrative").

### cover (always slide 1)
```json
{"type": "cover", "kicker": "HOW AI ACTUALLY WORKS", "title": "ChatGPT doesn't write sentences.",
 "subtitle": "It picks one word at a time.", "visual": {optional visual}}
```

### step
```json
{"type": "step", "kicker": "STEP 1 — TOKENS", "title": "First, your words get chopped into pieces.",
 "visual": {optional visual}, "body": "Plain-language explanation, max 35 words. **bold** allowed."}
```

### compare
```json
{"type": "compare", "kicker": "SO WHAT?", "title": "...",
 "left":  {"label": "A SEARCH ENGINE", "headline": "Finds a page that exists.", "sub": "Looks things up."},
 "right": {"label": "A LANGUAGE MODEL", "headline": "Predicts words that fit.", "sub": "Writes what sounds likely."},
 "body": "..."}
```

### recap (always the last slide)
```json
{"type": "recap", "title": "Now you know.", "flow": ["Words", "Tokens", "..."],
 "body": "One-line takeaway.", "cta": "One black box, opened every day."}
```

## Visuals (pick the one that explains the idea best)
- `{"kind": "chips", "items": ["The", "cat", "sat", "?"], "highlight_last": true}` — words/pieces in a row
- `{"kind": "chips_numbered", "items": [{"text": "cat", "num": "9059"}]}` — pieces with a number under each
- `{"kind": "bars", "caption": "optional line above", "items": [{"label": "mat", "value": 41, "highlight": true}]}` — values 0–100, shown as %
- `{"kind": "lines", "items": [{"before": "The cat sat on the", "new": "mat"}]}` — a sequence growing step by step
- `{"kind": "flow", "items": ["Camera", "Depth map", "Math model", "Match?"]}` — a left-to-right process
- `{"kind": "points", "groups": [{"items": ["cat", "kitten", "dog"]}, {"items": ["mat", "rug"]}]}` — clusters of related things
- `{"kind": "big_number", "value": "30,000", "label": "dots projected onto your face"}` — one striking number (must be sourced or labelled illustrative)
