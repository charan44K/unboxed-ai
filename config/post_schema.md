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
           "on_screen": ["52 minutes. ==How?==", "A ==forecast== for roads", "..."]},
  "caption": "Full caption text WITHOUT hashtags, lines separated by \n",
  "hashtags": ["#ai", "#machinelearning", "#learnai"],
  "alt_text": "One sentence describing the carousel for screen readers.",
  "sources": [{"claim": "...", "source": "Name, URL"}],
  "fact_check": {"passed": true, "notes": ["what was checked / softened"]}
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

## Reel (`reel.lines` + `reel.on_screen`)
Every post also becomes a vertical Reel. **Less text, more visuals: the voice explains,
the screen shows.** Each Reel frame is a reel-only version of the slide — just the
on-screen phrase and the slide's visual, made bigger. No paragraphs, no captions.

`reel.on_screen` — one phrase per slide (same order):
- 2–5 words. A label for what the eye sees, never a sentence.
- Mark the one key word with ==...== for colour.
- Every slide in a reel should have a strong visual; if a step has none, the
  on-screen phrase must be striking on its own (e.g. a number).

`reel.lines` — the voiceover:
- Exactly one line per slide, in the same order. It explains what the visual shows
  ("See the bars? Six PM is the worst") rather than repeating on-screen words.
- Spoken English, warm and conversational — how a friend would explain it, not how it's written.
  Contractions are good. No markdown, no ==marks==, no emoji, no hashtags.
- 8–22 words per line (about 3–7 seconds). Whole reel ≈ 30–50 seconds.
- Line 1 is the hook: it must make someone stop scrolling within 2 seconds,
  using the everyday scene ("Google Maps says 52 minutes. But how does it know?").
- Write numbers the way they're said ("fifty-two minutes", "six PM").
- Last line: the takeaway in one sentence, then "Follow unboxed AI for one black box a day."
