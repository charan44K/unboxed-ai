# post.json format

Write exactly one file: `drafts/<ID>/post.json`, where ID is the date `YYYY-MM-DD`.
Valid JSON, UTF-8, no comments.

```json
{
  "id": "2026-12-21",
  "status": "draft",
  "topic": "How Spotify knows your taste",
  "pillar": "how-it-works",
  "hook_style": "everyday-mystery",
  "experiment": "none | <the ONE variable changed, e.g. 'cover_style=color'>",
  "post_time_ist": "19:30",
  "accents": ["purple", "green", "amber"],
  "slides": [ ...6 to 8 slide objects, see below... ],
  "reel": {"lines": ["One spoken line per slide", "..."],
           "scenes": [{"scene": "city_map", "number": "52 min"}, {"scene": "street", "jam": true}, "..."]},
  "caption": "Full caption text WITHOUT hashtags, lines separated by \n",
  "hashtags": ["#ai", "#machinelearning", "#learnai"],
  "alt_text": "One sentence describing the carousel for screen readers.",
  "sources": [{"claim": "...", "source": "Name, URL"}],
  "fact_check": {"passed": true, "notes": ["what was checked / softened"]},
  "learning_applied": ["1–3 short bullets: what you did differently because of the performance data"]
}
```

## Colour
- `accents`: 2–3 colours from: `clay`, `blue`, `green`, `purple`, `amber`, `pink`.
  Slides cycle through them, so the carousel changes colour as people swipe.
- Any slide may set `"accent"` to override (e.g. make the key-insight slide pop).
- Any slide may set `"style"`: `"dark"` (black background — default for the cover),
  `"light"` (default for other slides) or `"color"` (soft tint of the accent).
- In `title` and `body` you can mark text:
  `==words==` → accent colour (use for the 1–3 most important words),
  `__words__` → highlighter underline, `**words**` → bold.

## Slide types
Every slide may have `"footnote"` (short, e.g. "Numbers illustrative"), `"accent"`, `"style"`.

### cover (always slide 1 — must stop the scroll)
```json
{"type": "cover", "style": "dark", "kicker": "HOW IT ACTUALLY WORKS",
 "title": "Spotify knows your taste ==better than your friends.==",
 "subtitle": "It never listens to the music.",
 "visual": {REQUIRED — usually chips or flow that teases the answer},
 "swipe": "Swipe to see how"}
```

### step (numbered automatically 1, 2, 3…)
```json
{"type": "step", "kicker": "FIND YOUR TWINS", "title": "It finds people who listen ==like you==.",
 "visual": {almost always include one}, "body": "Max 30 words. Plain language."}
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
{"type": "recap", "title": "Now you know.", "flow": ["Your plays", "Taste twins", "Match scores", "Your playlist"],
 "body": "One-line takeaway.", "cta": "One black box, opened every day."}
```

## Visuals — pick the one that makes the idea obvious at a glance
Use at least 3 different kinds per carousel, and never the same kind on two slides in a row.

| kind | Best for | Shape |
|---|---|---|
| `chips` | words/pieces/items in a row | `{"kind":"chips","items":["The","cat","?"],"highlight_last":true}` (or `"highlight":[0,2]`) |
| `chips_numbered` | items with a number under each | `{"kind":"chips_numbered","items":[{"text":"cat","num":"9059","highlight":true}]}` |
| `bars` | comparing amounts, probabilities, scores | `{"kind":"bars","caption":"optional","unit":"%","items":[{"label":"mat","value":41,"highlight":true}]}` |
| `lines` | something growing step by step | `{"kind":"lines","items":[{"before":"The cat sat on the","new":"mat"}]}` |
| `flow` | a left-to-right process (3–5 boxes) | `{"kind":"flow","items":["Camera","Depth map","Numbers","Match?"]}` |
| `timeline` | an ordered sequence with a short explanation each (3–5) | `{"kind":"timeline","items":[{"title":"Collect","text":"Your plays and skips"}]}` |
| `points` | groups/clusters of related things (2–3 groups, colour-coded) | `{"kind":"points","groups":[{"label":"You","items":["Lo-fi","Arijit"]}]}` |
| `analogy` | "X is like Y" — the best tool for beginners | `{"kind":"analogy","left":"Your play history","right":"A shopping list that reveals taste","left_label":"In Spotify","right_label":"In real life"}` |
| `big_number` | one striking number (sourced or labelled illustrative) | `{"kind":"big_number","value":"30,000","label":"invisible dots on your face"}` |
| `callout` | the one sentence to remember | `{"kind":"callout","text":"It doesn't understand music. It understands people like you."}` |

## Reel (`reel.lines` + `reel.scenes`)
Every post also becomes a vertical Reel. **No words on screen** — only illustrated scenes
and, at most, one number per frame. The voiceover does all the explaining.

`reel.scenes` — one per slide (same order). Pick the scene that shows the everyday
situation or the mechanism. Optional on every scene: `"number"` (digits + at most one
short unit, e.g. "52 min", "6 PM", "50%", "1 of 20", "30,000"), `"accent"`, `"dark": true`
(the first scene is dark by default).

| scene | Shows | Extra options |
|---|---|---|
| `city_map` | top-down city map, route from start to pin, traffic colours | `"traffic": false` for a plain route |
| `street` | buildings, road, cars, people with phones | `"jam": true` for bumper-to-bumper traffic |
| `phone` | a smartphone screen | `"variant"`: `chat` (messages + keyboard), `map`, `music` (album grid + play), `face` (face scan + tick), `feed` (cards) |
| `network` | a neural network / connected nodes with one highlighted path | `"path": [1,2,1,0]` (node index per column, columns of 4/6/4/1) |
| `crowd` | you in the middle, similar people highlighted and linked | `"highlight": [3,9,14]` (indices 0–19) |
| `chip` | a processor chip with many cores lit | — |
| `bars` | bar chart with numbers on top | `"values": [70,30,95]`, `"labels": ["8","1","6"]` (numbers only), `"highlight": 2` |
| `clock` | clock face | `"hour": 6, "minute": 20` |
| `icon_number` | a big tick/ring — for a final takeaway number | — |

Example: `{"scene": "city_map", "number": "52 min"}`, `{"scene": "phone", "variant": "chat"}`.
Vary scenes; don't repeat the same scene twice in a row.

`reel.lines` — the voiceover:
- Exactly one line per slide, in the same order. It explains what the scene shows
  ("See those red roads? That's where phones are crawling") — the screen has no words.
- Spoken English, warm and conversational — how a friend would explain it, not how it's written.
  Contractions are good. No markdown, no emoji, no hashtags.
- 6–18 words per line, and under 110 words in total (≈ 35–40 seconds). Shorter beats longer.
- Line 1 is the hook: it must make someone stop scrolling within 2 seconds,
  using the everyday scene ("Google Maps says 52 minutes. But how does it know?").
- Write numbers the way they're said ("fifty-two minutes", "six PM").
- Last line: the takeaway in one sentence, then "Follow unboxed AI for one black box a day."
