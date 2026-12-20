# Unboxed AI — daily AI explainer pipeline

Runs the Instagram page **@unboxedai_**: every day it learns from past posts, writes a
new AI/tech explainer carousel, checks it against fixed guardrails, renders the slides,
and opens a GitHub issue for you to review. **Nothing is posted until you comment `approve`.**

```
08:00 IST  Create post   insights → Claude writes post → guardrail check → render → approval issue
on comment Approvals     your approve / change / skip → publish approved post at its time (19:30 IST default)
Sun 10:00  Weekly review Claude scores the week, updates strategy + topics, opens a report issue
```

## One-time setup (≈30 minutes)

### 0. Make the repo public
Settings → General → Danger zone → **Change visibility → Public**.
Instagram's API fetches each slide from a public web address, and a public repo gives
that for free (it also makes GitHub Actions minutes unlimited). No secrets live in the
repo — tokens are stored in GitHub Secrets, which stay private on public repos.

### 1. Claude subscription token → secret `CLAUDE_CODE_OAUTH_TOKEN`
On your laptop (with Claude Code installed): `claude setup-token`, approve in the browser,
copy the token.

### 2. Instagram token → secrets `IG_ACCESS_TOKEN` and `IG_USER_ID`
Uses "API setup with Facebook login" (Meta no longer offers Instagram-only login for new apps):
1. Create a Facebook Page "Unboxed AI" and link @unboxedai_ to it (Page settings → Linked accounts → Instagram).
2. Graph API Explorer → pick this app → "Get User Access Token" with: `pages_show_list`,
   `pages_read_engagement`, `business_management`, `instagram_basic`, `instagram_content_publish`,
   `instagram_manage_insights`, `instagram_manage_comments` → Generate.
3. Access Token Debugger → paste the token → **Extend Access Token** → copy the long-lived token.
4. Explorer, with the long-lived token: `GET me/accounts?fields=name,access_token,instagram_business_account`
   → the Page's `access_token` is `IG_ACCESS_TOKEN` (does not expire), and
   `instagram_business_account.id` is `IG_USER_ID`.

### 3. GitHub notifications
Install the GitHub mobile app and make sure you **watch** this repo (Watch → All activity),
so each day's draft issue reaches your phone.

### Where to paste
Repo → **Settings → Secrets and variables → Actions** → *New repository secret*


### 4. Test it
Actions tab → **Create post** → *Run workflow*. Within ~10 minutes a new issue
"Draft YYYY-MM-DD: …" appears with the slides and caption.

## Daily use — comment on the draft issue
| Comment | What happens |
|---|---|
| `approve` | Reel at 13:00 and carousel at 19:30 IST (or right away if that time has passed) |
| `approve carousel` / `approve reel` | Post only one of them |
| `change: <notes>` | Claude revises and posts the new version in the same issue |
| `skip` | Nothing posted; issue closed |
| `pause` / `resume` | Stop / restart all publishing |

## What's where
| Path | Purpose |
|---|---|
| `config/guardrails.md` | Fixed rules — scope, accuracy, simplicity. The AI can't change it; CI checks. |
| `config/strategy.md` | Pillar weights, hooks, experiments; `LEARNED` updated weekly |
| `config/topics.md` | Topic backlog + used list |
| `config/post_schema.md` | Slide/visual format the AI must output |
| `templates/carousel.html.j2` | The fixed slide design (1080×1350) |
| `scripts/validate.py` | Hard checks: slide count, word limits, banned topics, fact-check flag |
| `data/` | Insights, comments, posts log, bot state (auto-updated) |
| `drafts/<date>/post.json`, `media/<date>/` | Each day's post and its slide images |
| `reports/` | Weekly reports |

## Costs
₹0 extra: Claude runs on your subscription (counts toward its usage limits),
GitHub Actions is free on public repos, and the Instagram API is free.

## Reels
Every draft also becomes a 1080×1920 Reel: the slides with a slow zoom and crossfades,
an AI voiceover (Microsoft Edge neural voice, Indian English) and captions at the top.
Add royalty-free `.mp3` tracks to `assets/music/` and one is mixed in quietly.
`approve` posts the reel at 1 PM and the carousel at 7:30 PM; `approve carousel` or
`approve reel` posts only one.
