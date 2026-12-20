"""Reads the owner's comments on draft issues, then publishes approved posts when due.

Owner commands (comment on a draft issue):
  approve | skip | change: <notes> | pause | resume
"""
import json
import os

from common import (DATA, DRAFTS, comment, env, gh, http, load_json, load_post, now_ist,
                    owner_login, repo, save_json, save_post)
from instagram import publish

STATE = DATA / "state.json"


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
                post["status"] = "approved"
                save_post(post)
                comment(num, f"✅ Approved. Will post at {post.get('post_time_ist', '19:30')} IST"
                             + (" — but publishing is **paused** (comment `resume`)." if state.get("paused") else "."))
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


def publish_due(state):
    if state.get("paused"):
        return
    now = now_ist()
    for path in sorted(DRAFTS.glob("*/post.json")):
        post = load_json(path, {})
        if post.get("status") != "approved":
            continue
        hh, mm = map(int, post.get("post_time_ist", "19:30").split(":"))
        due = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if post["id"] < now.strftime("%Y-%m-%d") or now >= due:
            try:
                done = publish(post["id"])
                if post.get("issue"):
                    comment(post["issue"], f"🚀 Posted: {done.get('permalink', '')}", close=True)
            except Exception as e:  # stays approved, so it retries on the next run
                if post.get("issue"):
                    comment(post["issue"], f"⚠️ Posting failed — will retry automatically.\n```\n{str(e)[:1500]}\n```")


if __name__ == "__main__":
    state = load_json(STATE, {"paused": False})
    handle_comments(state)
    save_json(STATE, state)
    if os.environ.get("IG_ACCESS_TOKEN"):
        publish_due(state)
