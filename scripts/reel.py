"""Turn a rendered carousel into a vertical Reel: AI voiceover + captions + gentle zoom + crossfades.

Reads   drafts/<ID>/post.json  (uses post["reel"]["lines"], one spoken line per slide)
        media/<ID>/slide-NN.jpg
Writes  media/<ID>/reel.mp4  (1080x1920, 30 fps, H.264 + AAC)

Usage: python scripts/reel.py <ID>
Voice: edge-tts (free). Set FAKE_TTS=1 to test locally with silent audio.
Music: drop royalty-free .mp3 files into assets/music/ and one is mixed in quietly.
"""
import asyncio
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

from common import MEDIA, ROOT, SETTINGS, load_post, save_post
from render import render

FPS = 30
FADE = 0.45          # crossfade length (s)
PAD = 0.35           # silence after each spoken line (s)
TAIL = 1.2           # hold on the last slide (s)
VOICE = SETTINGS.get("reel_voice", "en-IN-PrabhatNeural")
RATE = SETTINGS.get("reel_voice_rate", "+6%")


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def fallback_lines(post):
    lines = []
    for s in post["slides"]:
        text = (s.get("title") or "") + (". " + s["subtitle"] if s.get("subtitle") else "")
        lines.append(text.replace("==", "").replace("__", "").replace("**", ""))
    return lines


BACKUP_VOICES = ["en-IN-NeerjaNeural", "en-GB-RyanNeural", "en-US-AndrewNeural"]


async def _tts(text, out, voice):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=RATE).save(str(out))


def speak(text, out):
    if os.environ.get("FAKE_TTS"):
        secs = max(1.5, len(text.split()) / 2.6)
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{secs:.2f}", str(out)])
        return
    import time
    last = None
    for attempt, voice in enumerate([VOICE, VOICE, VOICE] + BACKUP_VOICES):
        try:
            asyncio.run(_tts(text, out, voice))
            if out.exists() and out.stat().st_size > 1000:
                return
        except Exception as e:  # the free voice service drops connections now and then
            last = e
        time.sleep(min(30, 4 * (attempt + 1)))
    raise RuntimeError(f"Voice service failed after retries: {last}")


SCENES = {"city_map", "street", "phone", "network", "crowd", "chip", "bars", "clock", "icon_number"}


def render_scene_frames(post, workdir):
    """Words-free frames: an illustrated scene + at most one number per slide."""
    palette = SETTINGS["palette"]
    accents = [a for a in (post.get("accents") or SETTINGS["default_accents"]) if a in palette] or ["clay"]
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    tpl = env.get_template("reel_scene.html.j2")
    scenes = post["reel"]["scenes"]
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=2)
        for i, sc in enumerate(scenes, 1):
            accent = sc.get("accent") if sc.get("accent") in palette else accents[(i - 1) % len(accents)]
            dark = bool(sc.get("dark", i == 1))
            colors = dict(bg="#141413", fg="#FAF9F5", track="#3A3A37") if dark else \
                dict(bg="#FAF9F5", fg="#141413", track="#E3E0D6")
            page.set_content(tpl.render(sc=sc, number=sc.get("number"), accent=accent, palette=palette, dark=dark,
                                        idx=i, total=len(scenes), brand=SETTINGS["brand_name"], **colors),
                             wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            out = workdir / f"frame-{i:02d}.png"
            page.screenshot(path=str(out))
            frames.append(out)
        browser.close()
    return frames


def render_frames(post, lines, workdir):
    palette = SETTINGS["palette"]
    accents = [a for a in (post.get("accents") or SETTINGS["default_accents"]) if a in palette] or ["clay"]
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)
    tpl = env.get_template("reel_frame.html.j2")
    # Reel-only versions of the slides: big visual + a few words, no paragraphs.
    slides = render(post["id"], out_dir=workdir / "slides", reel=True)
    frames = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=os.environ.get("PW_CHANNEL") or None)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=2)
        for i, (s, img, line) in enumerate(zip(post["slides"], slides, lines), 1):
            accent = s.get("accent") if s.get("accent") in palette else accents[(i - 1) % len(accents)]
            dark = (s.get("style") or ("dark" if s.get("type") == "cover" else "light")) == "dark"
            colors = dict(bg="#141413", fg="#FAF9F5", track="#3A3A37") if dark else \
                dict(bg=palette[accent]["soft"] if s.get("style") == "color" else "#FAF9F5", fg="#141413", track="#E3E0D6")
            data = "data:image/jpeg;base64," + base64.b64encode(img.read_bytes()).decode()
            page.set_content(tpl.render(img=data, idx=i, total=len(slides), brand=SETTINGS["brand_name"],
                                        accent=palette[accent]["main"], **colors), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            out = workdir / f"frame-{i:02d}.png"
            page.screenshot(path=str(out))
            frames.append(out)
        browser.close()
    return frames


def build(post_id):
    post = load_post(post_id)
    lines = (post.get("reel") or {}).get("lines") or fallback_lines(post)
    if len(lines) != len(post["slides"]):
        raise SystemExit(f"reel.lines has {len(lines)} lines but there are {len(post['slides'])} slides")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        scenes = (post.get("reel") or {}).get("scenes")
        if scenes:
            if len(scenes) != len(lines):
                raise SystemExit(f"reel.scenes has {len(scenes)} entries but reel.lines has {len(lines)}")
            frames = render_scene_frames(post, work)
        else:
            frames = render_frames(post, lines, work)
        durs, voices = [], []
        for i, line in enumerate(lines, 1):
            v = work / f"voice-{i:02d}.mp3"
            speak(line, v)
            voices.append(v)
            durs.append(duration(v) + PAD)
        durs[-1] += TAIL
        n = len(frames)
        seg_len = [d + (FADE if i < n - 1 else 0) for i, d in enumerate(durs)]

        cmd = ["ffmpeg", "-y"]
        for f in frames:  # single still per input; zoompan below generates the frames
            cmd += ["-i", str(f)]
        for v in voices:
            cmd += ["-i", str(v)]
        music = sorted((ROOT / "assets" / "music").glob("*.mp3")) if (ROOT / "assets" / "music").exists() else []
        if music:
            pick = music[int(hashlib.md5(post_id.encode()).hexdigest(), 16) % len(music)]
            cmd += ["-stream_loop", "-1", "-i", str(pick)]

        fc = []
        for i, L in enumerate(seg_len):   # slow push-in on every slide
            frames_n = int(round(L * FPS))
            # frames are 2160x3840; zoompan crops from that and outputs 1080x1920 -> sharp and smooth
            fc.append(f"[{i}:v]scale=2160:3840:flags=lanczos,zoompan=z='min(zoom+0.0006,1.05)':x='iw/2-(iw/zoom/2)':"
                      f"y='ih/2-(ih/zoom/2)':d={frames_n}:s=1080x1920:fps={FPS},setsar=1,format=yuv420p[v{i}]")
        last, offset = "v0", 0.0
        for i in range(1, n):
            offset += seg_len[i - 1] - FADE
            trans = "fade" if i % 2 else "smoothleft"
            fc.append(f"[{last}][v{i}]xfade=transition={trans}:duration={FADE}:offset={offset:.3f}[x{i}]")
            last = f"x{i}"
        for i, d in enumerate(durs):      # each voice line padded to its slide's visible time
            fc.append(f"[{n + i}:a]aresample=44100,apad=whole_dur={d:.3f}[a{i}]")
        fc.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[voice]")
        if music:
            fc.append(f"[{2 * n}:a]volume=0.10,aresample=44100[bg]")
            fc.append("[voice][bg]amix=inputs=2:duration=first:normalize=0[aout]")
            aout = "aout"
        else:
            aout = "voice"
        out = MEDIA / post_id / "reel.mp4"
        cmd += ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", f"[{aout}]",
                "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-level", "4.2",
                "-tune", "animation", "-crf", "15", "-maxrate", "14M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)]
        subprocess.run(cmd, check=True)
    post.setdefault("reel", {})
    post["reel"].update(lines=lines, file=f"media/{post_id}/reel.mp4", duration=round(duration(out), 1),
                        status="draft" if post["reel"].get("status") in (None, "", "rebuild") else post["reel"]["status"])
    save_post(post)
    print(f"Reel: {out} ({post['reel']['duration']}s)")


if __name__ == "__main__":
    build(sys.argv[1])
