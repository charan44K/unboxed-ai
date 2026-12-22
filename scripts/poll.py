"""Reads the owner's comments on draft issues, then publishes approved posts when due.

Owner commands (comment on a draft issue):
  approve (carousel + reel) | approve carousel | approve reel | skip | change: <notes> | pause | resume
"""
import json
import os

from common import (DATA, DRAFTS, comment, env, gh, http, load_json, load_post, now_ist,
                    owner_login, repo, save_json, save_post)
from instagram import publish, publish_reel
from common import SETTINGS

STATE = DATA / "state.json"


def dispatch_create(inputs=None):
    http("POST", f"https://api.github.com/repos/{repo()}/actions/workflows/create.yml/dispatches",
         data=json.dumps({"ref": os.environ.get("GITHUB_REF_NAME", "master"), "inputs": inputs or {}}).encode(),
         headers={"Authorization": f"Bearer {env('GITHUB_TOKEN')}",
                  "Accept": "application/vnd.github+json", "Content-Type": "application/json"})


def ensure_today_draft(state):
    """GitHub sometimes skips scheduled runs. If today's draft doesn't exist by 07:45 IST, start it."""
    now = now_ist()
    today = now.strftime("%Y-%m-%d")
    if now.hour * 60 + now.minute < 7 * 60 + 45 or (DRAFTS / today / "post.json").exists():
        return
    if state.get("create_dispatched") == today:
        return
    dispatch_create()
    state["create_dispatched"] = today
    print("Started today's draft (scheduled run was missed)")


def dispatch_revision(post_id):
    http("POST", f"https://api.github.com/repos/{repo()}/actions/workflows/create.yml/dispatches",
         data=json.dumps({"ref": os.environ.get("GITHUB_REF_NAME", "master"),
                          "inputs": {"post_id": post_id}}).encode(),
         headers={"Authorization": f"Bearer {env('GITHUB_TOKEN')}",
                  "Accept": "application/vnd.github+json", "Content-Type": "application/json"})


def handle_comments(state):
    seen = set(state.get("seen_comments", []))
    issues = gh("GET", f"repos/{repo()}/issues", params={"labels": "draft", "state": "open", "per_page": 20})
    for issue in issues:
        title = issue.get("title", "")
        if not title.startswith("Draft "):
            continue
        post_id = title.split()[1].rstrip(":")
        num = issue["number"]
        for c in gh("GET", f"repos/{repo()}/issues/{num}/comments", params={"per_page": 100}):
            if c["id"] in seen or c["user"]["login"].lower() != owner_login():
                continue  # only the repo owner can approve
            seen.add(c["id"])
            text = (c.get("body") or "").strip()
            cmd = text.lower()
            post = load_post(post_id)
            if not post:
                continue
            if cmd.startswith("approve") or cmd.startswith("✅"):
                want_reel = "carousel" not in cmd and bool((post.get("reel") or {}).get("file"))
                want_carousel = "reel" not in cmd or "carousel" in cmd
                msg = []
                if want_carousel and post.get("status") != "published":
                    post["status"] = "approved"
                    msg.append(f"carousel at {post.get('post_time_ist', '19:30')} IST")
                if want_reel and post["reel"].get("status") != "published":
                    post["reel"]["status"] = "approved"
                    msg.append(f"reel at {SETTINGS.get('reel_time_ist', '13:00')} IST (or right away if that time has passed)")
                save_post(post)
                comment(num, "✅ Approved: " + (" and ".join(msg) or "nothing left to post") + "."
                             + (" Publishing is **paused** (comment `resume`)." if state.get("paused") else ""))
            elif cmd.startswith("skip"):
                post["status"] = "skipped"
                save_post(post)
                comment(num, "⏭ Skipped. Nothing will be posted for this draft.", close=True)
            elif cmd.startswith("change"):
                notes = text.split(":", 1)[1].strip() if ":" in text else text[6:].strip()
                (DRAFTS / post_id / "feedback.md").write_text(notes + "\n")
                post["status"] = "revising"
                save_post(post)
                dispatch_revision(post_id)
                comment(num, "✏️ Got it — revising now. The new version will appear here in ~10 minutes.")
            elif cmd.startswith("pause"):
                state["paused"] = True
                comment(num, "⏸ Paused. Nothing will be published until you comment `resume`.")
            elif cmd.startswith("resume"):
                state["paused"] = False
                comment(num, "▶️ Resumed.")
    state["seen_comments"] = sorted(seen)[-500:]


def due(post_id, hhmm, now):
    hh, mm = map(int, hhmm.split(":"))
    return post_id[:10] < now.strftime("%Y-%m-%d") or now >= now.replace(hour=hh, minute=mm, second=0, microsecond=0)


def publish_due(state):
    if state.get("paused"):
        return
    now = now_ist()
    for path in sorted(DRAFTS.glob("*/post.json")):
        post = load_json(path, {})
        reel = post.get("reel") or {}
        if reel.get("status") == "approved" and due(post["id"], SETTINGS.get("reel_time_ist", "13:00"), now):
            try:
                done = publish_reel(post["id"])
                if post.get("issue"):
                    comment(post["issue"], f"🎬 Reel posted: {done['reel'].get('permalink', '')}",
                            close=done.get("status") in ("published", "skipped"))
            except Exception as e:
                if post.get("issue"):
                    comment(post["issue"], f"⚠️ Reel posting failed — will retry.\n```\n{str(e)[:1500]}\n```")
            post = load_json(path, {})
        if post.get("status") != "approved":
            continue
        if due(post["id"], post.get("post_time_ist", "19:30"), now):
            try:
                done = publish(post["id"])
                reel_pending = (done.get("reel") or {}).get("status") == "approved"
                if post.get("issue"):
                    comment(post["issue"], f"🚀 Carousel posted: {done.get('permalink', '')}", close=not reel_pending)
            except Exception as e:  # stays approved, so it retries on the next run
                if post.get("issue"):
                    comment(post["issue"], f"⚠️ Posting failed — will retry automatically.\n```\n{str(e)[:1500]}\n```")


if __name__ == "__main__":
    state = load_json(STATE, {"paused": False})
    handle_comments(state)
    try:
        ensure_today_draft(state)
    except Exception as e:
        print("could not start today's draft:", e)
    save_json(STATE, state)
    if os.environ.get("IG_ACCESS_TOKEN"):
        publish_due(state)
