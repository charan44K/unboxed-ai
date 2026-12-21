"""Hard guardrail checks on a draft, independent of the AI. Exit 1 if any rule is broken.

Usage: python scripts/validate.py <ID>
"""
import os
import re
import sys

from common import load_post

BANNED = [
    # scope guardrails: politics, religion, money advice, medical, employer
    r"\belection", r"\bmodi\b", r"\bbjp\b", r"\bcongress party\b", r"\bpolitic", r"\breligio",
    r"\bhindu\b", r"\bmuslim\b", r"\bchristian\b", r"\bcaste\b",
    r"\bstock tip", r"\bcrypto price", r"\bbitcoin price", r"\bmake money\b", r"\bget rich\b",
    r"\binvest in\b", r"\bdiagnos", r"\bcure\b",
    r"\blink in bio\b", r"\bdiscount code\b", r"\bsponsored\b", r"\baffiliate\b",
]
# Private extra terms (e.g. employer name) come from the BLOCKED_TERMS secret, comma-separated,
# so they never appear in this public repo or its logs.
PRIVATE = [r"\b" + re.escape(w.strip().lower()) + r"\b"
           for w in os.environ.get("BLOCKED_TERMS", "").split(",") if w.strip()]
VISUALS = {"chips", "chips_numbered", "bars", "lines", "flow", "points", "big_number", "timeline", "analogy", "callout"}
ACCENTS = {"clay", "blue", "green", "purple", "amber", "pink"}


def words(t):
    return len(re.findall(r"\S+", t or ""))


def check(post):
    errs = []
    slides = post.get("slides") or []
    if not 5 <= len(slides) <= 9:
        errs.append(f"Need 5-9 slides, got {len(slides)}")
    if slides and slides[0].get("type") != "cover":
        errs.append("Slide 1 must be type 'cover'")
    if slides and slides[-1].get("type") != "recap":
        errs.append("Last slide must be type 'recap'")
    for i, s in enumerate(slides, 1):
        if s.get("type") not in {"cover", "step", "compare", "recap"}:
            errs.append(f"Slide {i}: unknown type {s.get('type')}")
        if words(s.get("title")) > 12:
            errs.append(f"Slide {i}: title over 12 words")
        if words(s.get("body")) > 35:
            errs.append(f"Slide {i}: body over 35 words")
        v = s.get("visual")
        if v and v.get("kind") not in VISUALS:
            errs.append(f"Slide {i}: unknown visual kind {v.get('kind')}")
        if s.get("accent") and s["accent"] not in ACCENTS:
            errs.append(f"Slide {i}: accent must be one of {sorted(ACCENTS)}")
        if s.get("style") and s["style"] not in {"dark", "light", "color"}:
            errs.append(f"Slide {i}: style must be dark, light or color")
    if slides and not slides[0].get("visual"):
        errs.append("Cover slide needs a visual to stop the scroll")
    steps = [s for s in slides if s.get("type") == "step"]
    if steps and sum(1 for s in steps if s.get("visual")) < len(steps) - 1:
        errs.append("Almost every step slide needs a visual (at most one text-only step)")
    kinds = [s.get("visual", {}).get("kind") for s in slides if s.get("visual")]
    if len(kinds) >= 4 and len(set(kinds)) < 3:
        errs.append("Use at least 3 different visual kinds across the carousel")
    if any(a not in ACCENTS for a in post.get("accents", [])):
        errs.append(f"accents must come from {sorted(ACCENTS)}")
    reel = post.get("reel") or {}
    scenes, lines = reel.get("scenes") or [], reel.get("lines") or []
    if lines and len(lines) != len(slides):
        errs.append("reel.lines must have one line per slide")
    total_words = sum(words(l) for l in lines)
    if total_words > 110:
        errs.append(f"Reel voiceover is {total_words} words — keep it under 110 (about 40 seconds)")
    for i, l in enumerate(lines, 1):
        if words(l) > 18:
            errs.append(f"Reel line {i} is over 18 words")
    if scenes:
        allowed = {"city_map", "street", "phone", "network", "crowd", "chip", "bars", "clock", "icon_number"}
        if len(scenes) != len(slides):
            errs.append("reel.scenes must have one scene per slide")
        for i, sc in enumerate(scenes, 1):
            if sc.get("scene") not in allowed:
                errs.append(f"Reel scene {i}: unknown scene {sc.get('scene')}")
            num = str(sc.get("number") or "")
            if num and (not re.search(r"\d", num) or len(num.split()) > 3 or len(num) > 12):
                errs.append(f"Reel scene {i}: 'number' must be a short number (e.g. 52 min, 1 of 20) (got {num!r})")
            if i > 1 and sc.get("scene") == scenes[i - 2].get("scene") and sc.get("scene") != "phone":
                errs.append(f"Reel scene {i}: same scene twice in a row")
    tags = post.get("hashtags") or []
    if not 3 <= len(tags) <= 5:
        errs.append(f"Need 3-5 hashtags, got {len(tags)}")
    cap = post.get("caption") or ""
    if len(cap) + len(" ".join(tags)) > 1500:
        errs.append("Caption + hashtags over 1,500 characters")
    if sum(cap.count(e) for e in "😀🙂😊🤖🧠🔥✨💡🎯🧩💾🔁👇🔍") > 3:
        errs.append("More than 3 emoji in caption")
    if not post.get("fact_check", {}).get("passed"):
        errs.append("Fact-check did not pass: " + "; ".join(post.get("fact_check", {}).get("notes", [])))
    text = " ".join([cap, " ".join(tags)] + [str(s) for s in slides]).lower()
    for pat in BANNED:
        if re.search(pat, text):
            errs.append(f"Out-of-scope term matched guardrail pattern: {pat}")
    if any(re.search(pat, text) for pat in PRIVATE):
        errs.append("Mentions a privately blocked term (BLOCKED_TERMS)")
    return errs


if __name__ == "__main__":
    post = load_post(sys.argv[1])
    if not post:
        raise SystemExit(f"No draft for {sys.argv[1]}")
    problems = check(post)
    if problems:
        print("GUARDRAIL CHECK FAILED:\n- " + "\n- ".join(problems))
        sys.exit(1)
    print("Guardrail check passed")
