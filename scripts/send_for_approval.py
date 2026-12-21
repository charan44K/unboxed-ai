"""Open a GitHub issue with the draft's slides and caption for the owner to approve.

Usage: python scripts/send_for_approval.py <ID>
"""
import sys

from common import DATA, MEDIA, branch, comment, gh, load_json, load_post, open_issue, repo, save_post


def send(post_id):
    post = load_post(post_id)
    slides = sorted((MEDIA / post_id).glob("slide-*.jpg"))
    if not slides:
        raise SystemExit("No rendered slides — run render.py first")
    imgs = "\n".join(
        f"![slide {i}](https://github.com/{repo()}/blob/{branch()}/media/{post_id}/{p.name}?raw=true)"
        for i, p in enumerate(slides, 1))
    reel = post.get("reel") or {}
    reel_block = ""
    if reel.get("file"):
        script = "\n".join(f"{i}. {l}" for i, l in enumerate(reel.get("lines", []), 1))
        reel_block = (f"### 🎬 Reel ({reel.get('duration', '?')}s, AI voiceover)\n"
                      f"▶️ [Watch the reel](https://github.com/{repo()}/blob/{branch()}/{reel['file']})\n\n"
                      f"<details><summary>Voiceover script</summary>\n\n{script}\n</details>\n")
    learned = "\n".join(f"- {x}" for x in post.get("learning_applied", [])) or "- (no data yet)"
    perf = ""
    latest = load_json(DATA / "insights_latest.json", {})
    if latest.get("signals"):
        perf = "\n".join(f"- {s}" for s in latest["signals"][:5])
    notes = "\n".join(f"- {n}" for n in post.get("fact_check", {}).get("notes", [])[:6]) or "- none"
    sources = "\n".join(f"- {s.get('claim','')}: {s.get('source','')}" for s in post.get("sources", [])) or "- none"
    body = f"""**Topic:** {post['topic']}
**Pillar:** {post.get('pillar')} · **Hook:** {post.get('hook_style')} · **Experiment:** {post.get('experiment', 'none')}
**Posts at:** {post.get('post_time_ist', '19:30')} IST once approved

### Slides
{imgs}

{reel_block}
### Caption
```
{post['caption']}

{' '.join(post.get('hashtags', []))}
```

### 📈 How the page is doing
{perf or "- No performance data yet."}

### 🧠 What this draft changed because of the data
{learned}

### Fact-check notes
{notes}

### Sources
{sources}

---
**Reply with a comment:**
- `approve` — post the carousel (7:30 PM) and the reel (1 PM, or right away if past)
- `approve carousel` / `approve reel` — post only one of them
- `change: <what to change>` — e.g. `change: simpler slide 3, use a cricket example`
- `skip` — post nothing today
- `pause` / `resume` — stop or restart all publishing
"""
    if not post.get("issue"):
        for iss in gh("GET", f"repos/{repo()}/issues", params={"labels": "draft", "state": "open", "per_page": 30}):
            if iss.get("title", "").startswith(f"Draft {post_id}:"):
                post["issue"] = iss["number"]
    if post.get("issue"):
        comment(post["issue"], "🔁 **Revised draft:**\n\n" + body)
    else:
        issue = open_issue(f"Draft {post_id}: {post['topic']}", body, ["draft"])
        post["issue"] = issue["number"]
    if post.get("status") in (None, "draft", "revising", "awaiting_approval"):
        post["status"] = "awaiting_approval"
    save_post(post)
    print(f"Sent for approval in issue #{post['issue']}")


if __name__ == "__main__":
    send(sys.argv[1])
