"""Render drafts/<ID>/post.json into media/<ID>/slide-NN.jpg (1080x1350 JPEG, as Instagram requires).

Usage: python scripts/render.py <ID>
"""
import html
import os
import re
import sys

from jinja2 import Environment, FileSystemLoader
from PIL import Image
from playwright.sync_api import sync_playwright

from common import MEDIA, ROOT, SETTINGS, load_post


def md(text):
    """Escape text, then allow **bold**, ==accent colour== and __highlighter__."""
    safe = html.escape(text or "")
    safe = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)
    safe = re.sub(r"==(.+?)==", r'<span class="hl">\1</span>', safe)
    return re.sub(r"__(.+?)__", r'<span class="mark">\1</span>', safe)


def render(post_id, out_dir=None, reel=False):
    post = load_post(post_id)
    if not post:
        raise SystemExit(f"No post found for {post_id}")
    on_screen = ((post.get("reel") or {}).get("on_screen") or []) if reel else []
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    env.filters["md"] = lambda t: __import__("markupsafe").Markup(md(t))
    tpl = env.get_template("carousel.html.j2")
    out_dir = out_dir or (MEDIA / post_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slide-*.jpg"):
        old.unlink()
    slides = post["slides"]
    palette = SETTINGS["palette"]
    accents = [a for a in (post.get("accents") or SETTINGS["default_accents"]) if a in palette] or ["clay"]
    paths = []
    step_no = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=2)
        for i, s in enumerate(slides, 1):
            step_no = step_no + 1 if s.get("type") == "step" else step_no
            accent = s.get("accent") if s.get("accent") in palette else accents[(i - 1) % len(accents)]
            others = [a for a in accents if a != accent] + [a for a in palette if a not in accents and a != accent]
            page.set_content(tpl.render(s=s, idx=i, total=len(slides), accent=accent, palette=palette,
                                        group_colors=[accent] + others,
                                        step_no=step_no if s.get("type") == "step" else None,
                                        reel=reel, rtext=on_screen[i - 1] if i <= len(on_screen) else None,
                                        brand=SETTINGS["brand_name"], handle=SETTINGS["handle"]),
                             wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            path = out_dir / f"slide-{i:02d}.jpg"
            # Drawn at 2x (2160x2700) and downsampled: crisper text and edges than a 1x screenshot.
            png = out_dir / f".tmp-{i:02d}.png"
            page.screenshot(path=str(png), clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            img = Image.open(png).convert("RGB")
            if not reel:
                img = img.resize((1080, 1350), Image.LANCZOS)
            img.save(path, "JPEG", quality=95, subsampling=0, optimize=True)
            png.unlink()
            # Overflow check: content taller than the slide means text got cut.
            overflow = page.evaluate("document.querySelector('.slide').scrollHeight > 1350")
            if overflow and not reel:
                print(f"WARNING: slide {i} content overflows the frame")
            paths.append(path)
        browser.close()
    print(f"Rendered {len(paths)} slides to {out_dir}")
    return paths


if __name__ == "__main__":
    render(sys.argv[1])
