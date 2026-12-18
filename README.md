# BC Parks Camping Alerts

> Automated cancellation monitor for BC Parks campsites — polls the reservation API every 2 minutes and sends real-time alerts the moment a site opens up.

**This is a showcase repo.** It documents the architecture, design decisions, and notification samples from a real bot that ran for 4+ months (Apr–Aug 2026). The core availability-checking logic is stubbed out — see [Why a showcase?](#why-a-showcase) below.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF)
![Status](https://img.shields.io/badge/Status-Ran%20Apr--Aug%202026-brightgreen)

---

## The problem

BC Parks campsites are released ~91 days in advance and sell out within minutes. The only way to get a popular weekend spot is to catch a cancellation — which can happen at any time, day or night. Manually refreshing the booking page every few minutes isn't realistic.

## The solution

A Python bot that polls the BC Parks GoingToCamp API every 2 minutes, detects newly available sites, and sends multi-channel alerts with the **exact site number** and a **direct booking link** — so you can grab it before anyone else.

Over 4 months, it monitored 8 parks across 500+ date/stay combinations and sent thousands of real-time alerts.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Trigger Layer                       │
│                                                         │
│   cron-job.org (every 2 min)                            │
│       │                                                 │
│       └──→ POST /repos/.../dispatches (GitHub API)      │
│                                                         │
│   GitHub Actions cron (every 5 min) ← fallback          │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│                     Check Layer                          │
│                                                         │
│   check.py                                              │
│     ├─ init_session() → establish session cookie         │
│     ├─ upcoming_stays() → compute date/stay combos      │
│     │   from configurable windows & rules                │
│     ├─ For each park × stay combo:                       │
│     │   ├─ get_park_maps() → discover sections           │
│     │   │   (skip walk-in, group, backcountry, day-use)  │
│     │   └─ get_available_sections() → 2-step API query   │
│     │       ├─ Root map: which sections have flag 0?     │
│     │       └─ Sub-map: which specific sites?            │
│     └─ Diff against seen.json → new openings only        │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│                   Notification Layer                     │
│                                                         │
│   ├─ Email (Gmail SMTP) — batched, all openings         │
│   ├─ WhatsApp (CallMeBot API) — per-recipient           │
│   └─ Push (ntfy.sh) — instant, with booking link        │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│                     State Layer                          │
│                                                         │
│   seen.json (committed back to repo by GitHub Actions)   │
│     └─ {"available": {"park|date|nights": true, ...}}    │
│                                                         │
│   Only alert on transitions: absent → present            │
│   Carry forward on API error (prevents duplicate alerts) │
└─────────────────────────────────────────────────────────┘
```

## Key design decisions

### 1. Two-step availability detection
The GoingToCamp API exposes a root map → sub-map hierarchy. Querying the root map first (`mapLinkAvailabilities`) tells us *which sections* have availability, then querying only those sub-maps (`resourceAvailabilities`) gives us individual site IDs. This avoids hammering the API with per-site queries.

### 2. Flag 0 vs. Flag 7 — the false alarm fix
The API returns availability flags per site: `0` means available for the **entire** requested stay, `7` means **partial** (some nights free, but not all). For months, the bot alerted on flag 7, causing false alarms for stays that couldn't actually be booked. Investigating the API responses and cross-referencing with the booking UI revealed the distinction. Switching to flag 0 only eliminated all false positives.

### 3. State persistence via git
Instead of a database, `seen.json` is committed back to the repo after each run. This gives version-controlled state history, zero infrastructure cost, and automatic persistence across CI runs. The tradeoff is a noisy commit history — but the bot runs on its own branch of concern.

### 4. Carry-forward on API errors
If the API returns a transient 403 or timeout for a park/date combo, the bot carries forward the previous run's answer for that key instead of dropping it. Without this, one failed query would remove the key from `seen.json`, and the next successful run would re-alert as if it were a brand-new opening — causing duplicate notifications.

### 5. 2-minute polling via external cron
GitHub Actions' minimum schedule interval is ~5 minutes (and often delayed). To achieve 2-minute scans, an external service (cron-job.org) triggers `workflow_dispatch` via the GitHub API. The built-in 5-minute cron acts as a fallback.

### 6. Kill switch
`config.PAUSED = True` stops all scanning at the workflow level — no API calls, no notifications, no state changes. Useful for pausing during off-season without disabling the GitHub Actions workflow.

## Tech stack

| Component | Technology | Why |
|---|---|---|
| Language | Python 3.12 | Simple, fast to iterate, `requests` is all you need |
| CI/CD | GitHub Actions | Free for public repos, built-in secrets management |
| API | BC Parks GoingToCamp | Undocumented REST API, reverse-engineered from the booking site |
| Email | Gmail SMTP + App Password | Simple, reliable, supports multiple recipients |
| WhatsApp | CallMeBot API | Free WhatsApp messaging API, no business account needed |
| Push | ntfy.sh | Open-source push notifications, no app to build |
| Scheduling | cron-job.org | Free external cron for sub-5-minute intervals |
| State | JSON file in git | Zero-cost persistence with version history |

## Alert samples

Screenshots of actual alerts received during operation:

### Email alert
![Email alert](screenshots/email-alert.png)

### WhatsApp alert
![WhatsApp alert](screenshots/whatsapp-alert.png)

### Push notification
![Push notification](screenshots/push-notification.png)

## Project structure

```
├── check.py           # Main availability checker (stubbed in this repo)
├── scout.py           # Pre-booking scout for upcoming availability windows
├── config.py          # Parks, date windows, stay rules, notification settings
├── seen.json          # State file — tracks known availability
├── requirements.txt   # requests>=2.31
└── .github/
    └── workflows/
        └── check_camping.yml   # GitHub Actions workflow
```

## What I learned

- **Reverse-engineering APIs**: The GoingToCamp platform has no public documentation. Understanding the map hierarchy, availability flags, and session management required inspecting network traffic and testing edge cases.
- **False alarm debugging**: The flag 0 vs. 7 distinction wasn't documented anywhere. It took correlating API responses with actual booking attempts to understand the semantics.
- **Stateful CI/CD**: Using git as a state store is unconventional but works well for this use case — zero cost, built-in history, and no external dependencies.
- **Multi-channel notifications**: Different alert channels serve different purposes — email for detailed reports, push for instant awareness, WhatsApp for sharing with friends.

## Why a showcase?

This repo documents the architecture and learnings from the project without including the working availability-checking logic. The core code is replaced with stubs that show the structure and interfaces.

---

*Built to actually get campsites — and it worked.*
