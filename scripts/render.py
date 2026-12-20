"""Render drafts/<ID>/post.json into media/<ID>/slide-NN.jpg (1080x1350 JPEG, as Instagram requires).

Usage: python scripts/render.py <ID>
"""
import html
import os
import re
import sys

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

from common import MEDIA, ROOT, SETTINGS, load_post


def md(text):
    """Escape text, then allow **bold** only."""
    safe = html.escape(text or "")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", safe)


def render(post_id):
    post = load_post(post_id)
    if not post:
        raise SystemExit(f"No post found for {post_id}")
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    env.filters["md"] = lambda t: __import__("markupsafe").Markup(md(t))
    tpl = env.get_template("carousel.html.j2")
    out_dir = MEDIA / post_id
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("slide-*.jpg"):
        old.unlink()
    slides = post["slides"]
    paths = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for i, s in enumerate(slides, 1):
            page.set_content(tpl.render(s=s, idx=i, total=len(slides),
                                        brand=SETTINGS["brand_name"], handle=SETTINGS["handle"]),
                             wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            path = out_dir / f"slide-{i:02d}.jpg"
            page.screenshot(path=str(path), type="jpeg", quality=92,
                            clip={"x": 0, "y": 0, "width": 1080, "height": 1350})
            # Overflow check: content taller than the slide means text got cut.
            overflow = page.evaluate("document.querySelector('.slide').scrollHeight > 1350")
            if overflow:
                print(f"WARNING: slide {i} content overflows the frame")
            paths.append(path)
        browser.close()
    print(f"Rendered {len(paths)} slides to {out_dir}")
    return paths


if __name__ == "__main__":
    render(sys.argv[1])
