"""Publish a carousel to Instagram and record it.

Usage (manual test): python scripts/instagram.py publish <ID>
"""
import sys
import time

from common import (DATA, MEDIA, SETTINGS, append_jsonl, ig, ig_user_id, load_post,
                    media_base_url, now_ist, save_post)


def wait_ready(container_id, tries=20):
    for _ in range(tries):
        status = ig("GET", container_id, {"fields": "status_code"}).get("status_code")
        if status == "FINISHED":
            return
        if status == "ERROR":
            raise RuntimeError(f"Instagram could not process container {container_id}")
        time.sleep(5)
    raise RuntimeError(f"Container {container_id} not ready in time")


def publish(post_id):
    post = load_post(post_id)
    if post.get("status") == "published":
        print("Already published")
        return post
    slides = sorted((MEDIA / post_id).glob("slide-*.jpg"))
    uid = ig_user_id()
    base = media_base_url()
    children = []
    for p in slides:
        res = ig("POST", f"{uid}/media", data={
            "image_url": f"{base}/{post_id}/{p.name}",
            "is_carousel_item": "true",
        })
        children.append(res["id"])
    for c in children:
        wait_ready(c)
    caption = post["caption"].rstrip() + "\n\n" + " ".join(post.get("hashtags", []))
    data = {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption}
    if SETTINGS.get("ai_label"):
        data["is_ai_generated"] = "true"
    carousel = ig("POST", f"{uid}/media", data=data)["id"]
    wait_ready(carousel)
    media_id = ig("POST", f"{uid}/media_publish", data={"creation_id": carousel})["id"]
    link = ig("GET", media_id, {"fields": "permalink"}).get("permalink", "")
    post.update(status="published", media_id=media_id, permalink=link,
                published_at=now_ist().isoformat())
    save_post(post)
    append_jsonl(DATA / "posts.jsonl", {
        "id": post_id, "format": "carousel", "media_id": media_id, "permalink": link, "published_at": post["published_at"],
        "topic": post["topic"], "pillar": post.get("pillar"), "hook_style": post.get("hook_style"),
        "experiment": post.get("experiment"), "slides": len(slides),
        "post_time_ist": post.get("post_time_ist"),
    })
    print(f"Published {post_id}: {link}")
    return post


def publish_reel(post_id):
    post = load_post(post_id)
    reel = post.get("reel") or {}
    if reel.get("status") == "published":
        return post
    uid = ig_user_id()
    caption = post["caption"].rstrip() + "\n\n" + " ".join(post.get("hashtags", []))
    data = {"media_type": "REELS", "video_url": f"{media_base_url()}/{post_id}/reel.mp4",
            "caption": caption, "share_to_feed": "true"}
    if SETTINGS.get("reel_ai_label"):
        data["is_ai_generated"] = "true"   # AI voiceover
    container = ig("POST", f"{uid}/media", data=data)["id"]
    wait_ready(container, tries=60)       # video processing can take a few minutes
    media_id = ig("POST", f"{uid}/media_publish", data={"creation_id": container})["id"]
    link = ig("GET", media_id, {"fields": "permalink"}).get("permalink", "")
    reel.update(status="published", media_id=media_id, permalink=link, published_at=now_ist().isoformat())
    post["reel"] = reel
    save_post(post)
    append_jsonl(DATA / "posts.jsonl", {
        "id": post_id + "-reel", "format": "reel", "media_id": media_id, "permalink": link,
        "published_at": reel["published_at"], "topic": post["topic"], "pillar": post.get("pillar"),
        "hook_style": post.get("hook_style"), "experiment": post.get("experiment"),
        "post_time_ist": SETTINGS.get("reel_time_ist")})
    print(f"Published reel {post_id}: {link}")
    return post


if __name__ == "__main__":
    if sys.argv[1:2] == ["publish"]:
        publish(sys.argv[2])
