"""Shared helpers: settings, paths, HTTP, Instagram, GitHub. Standard library only."""
import datetime as dt
import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DRAFTS = ROOT / "drafts"
MEDIA = ROOT / "media"
SETTINGS = json.loads((ROOT / "config" / "settings.json").read_text())
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def now_ist():
    return dt.datetime.now(IST)


def today_id():
    return now_ist().strftime("%Y-%m-%d")


def env(name, required=True):
    val = os.environ.get(name, "").strip()
    if required and not val:
        raise SystemExit(f"Missing environment variable / secret: {name}")
    return val


# ---------- JSON files ----------
def load_json(path, default):
    path = Path(path)
    return json.loads(path.read_text()) if path.exists() else default


def save_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def append_jsonl(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def post_path(post_id):
    return DRAFTS / post_id / "post.json"


def load_post(post_id):
    return load_json(post_path(post_id), None)


def save_post(post):
    save_json(post_path(post["id"]), post)


# ---------- HTTP ----------
def http(method, url, params=None, data=None, headers=None, timeout=60):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    body = None
    headers = dict(headers or {})
    if isinstance(data, dict):
        body = urllib.parse.urlencode(data).encode()
        headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    elif isinstance(data, (bytes, bytearray)):
        body = bytes(data)
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode()
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        raise RuntimeError(f"{method} {url.split('?')[0]} -> HTTP {e.code}: {raw[:500]}") from None
    return json.loads(raw) if raw else {}


def multipart(fields, files):
    """fields: {name: str}; files: [(field_name, path)] -> (body, content_type)."""
    boundary = uuid.uuid4().hex
    out = bytearray()
    for k, v in fields.items():
        out += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    for field, path in files:
        path = Path(path)
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        out += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; "
                f"filename=\"{path.name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode()
        out += path.read_bytes() + b"\r\n"
    out += f"--{boundary}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={boundary}"


# ---------- Instagram Graph API ----------
def ig_url(path):
    return f"{SETTINGS['graph_api_host']}/{SETTINGS['graph_api_version']}/{path.lstrip('/')}"


def ig(method, path, params=None, data=None):
    params = dict(params or {})
    params["access_token"] = env("IG_ACCESS_TOKEN")
    return http(method, ig_url(path), params=params, data=data)


def ig_user_id():
    """Instagram professional account ID (secret IG_USER_ID, from the Facebook Page link)."""
    uid = os.environ.get("IG_USER_ID", "").strip()
    if uid:
        return uid
    return ig("GET", "me", {"fields": "user_id,username"})["user_id"]  # Instagram-login tokens only


def media_base_url():
    repo = env("GITHUB_REPOSITORY")
    branch = os.environ.get("MEDIA_BRANCH") or os.environ.get("GITHUB_REF_NAME") or "master"
    return f"https://raw.githubusercontent.com/{repo}/{branch}/media"


# ---------- GitHub (approvals happen in Issues) ----------
def gh(method, path, body=None, params=None):
    data = json.dumps(body).encode() if body is not None else None
    return http(method, f"https://api.github.com/{path.lstrip('/')}", params=params, data=data, headers={
        "Authorization": f"Bearer {env('GITHUB_TOKEN')}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    })


def repo():
    return env("GITHUB_REPOSITORY")


def owner_login():
    return env("GITHUB_REPOSITORY_OWNER").lower()


def branch():
    return os.environ.get("GITHUB_REF_NAME") or "master"


def open_issue(title, body, labels):
    return gh("POST", f"repos/{repo()}/issues", {"title": title, "body": body, "labels": labels})


def comment(issue_number, text, close=False):
    gh("POST", f"repos/{repo()}/issues/{issue_number}/comments", {"body": text})
    if close:
        gh("PATCH", f"repos/{repo()}/issues/{issue_number}", {"state": "closed"})


def notify(text, title=None):
    """Owner-facing message: opens an issue (GitHub notifies the owner)."""
    return open_issue(title or text.split("\n")[0][:80], text, ["bot"])
