# BC Parks Camping Alerts

> Automated cancellation monitor for BC Parks campsites — polls the reservation API every 2 minutes and sends real-time alerts the moment a site opens up.

**This is a showcase repo.** It documents the architecture, design decisions, and notification samples from a bot that ran for 4+ months (Apr–Aug 2026). The source code lives in a private repo.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![GitHub Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF)
![Status](https://img.shields.io/badge/Status-Ran%20Apr--Aug%202026-brightgreen)

---

## The problem

BC Parks campsites are released ~91 days in advance and sell out within minutes. The only way to get a popular weekend spot is to catch a cancellation — which can happen at any time, day or night. Manually refreshing the booking page isn't realistic.

## The solution

A Python bot that polls the BC Parks reservation API every 2 minutes, detects newly available sites, and sends multi-channel alerts with the **exact site number** and a **direct booking link** — so you can grab it before anyone else.

Over 4 months, it monitored 8 parks across 500+ date/stay combinations and sent thousands of real-time alerts.

## Architecture

```
┌───────────────────────────────────────────┐
│              Trigger Layer                │
│                                           │
│   cron-job.org (every 2 min)              │
│       └──→ GitHub Actions dispatch        │
│   GitHub Actions cron (5 min fallback)    │
└─────────────────┬─────────────────────────┘
                  ▼
┌───────────────────────────────────────────┐
│            Availability Check             │
│                                           │
│   Python script queries BC Parks API      │
│   for each park × date × stay combo      │
│   Diffs results against previous state    │
└─────────────────┬─────────────────────────┘
                  ▼
┌───────────────────────────────────────────┐
│             Notifications                 │
│                                           │
│   Email (Gmail SMTP) — batched summary    │
│   WhatsApp (CallMeBot) — per recipient    │
│   Push (ntfy.sh) — with booking link      │
└─────────────────┬─────────────────────────┘
                  ▼
┌───────────────────────────────────────────┐
│            State Persistence              │
│                                           │
│   JSON state file committed back to repo  │
│   Alerts only on new openings (no dupes)  │
└───────────────────────────────────────────┘
```

## Key challenges solved

- **Reverse-engineering an undocumented API** — BC Parks runs on GoingToCamp, which has no public API docs. Understanding the session management, query structure, and response semantics required inspecting network traffic and extensive trial and error.

- **Eliminating false alarms** — The API returns multiple availability states that aren't documented. Early versions of the bot triggered on partial availability, leading to months of false positives. Debugging this required correlating raw API responses with actual booking attempts to understand what each flag actually meant.

- **Duplicate alert prevention** — Transient API errors (403s, timeouts) would cause the bot to "forget" known availability, then re-alert on the next successful run. Solved by carrying forward the previous state on errors instead of treating them as "no longer available."

- **Sub-5-minute polling on GitHub Actions** — GitHub's minimum cron interval is 5 minutes (and often delayed). Used an external cron service to trigger `workflow_dispatch` every 2 minutes, with the built-in schedule as a fallback.

## Tech stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| CI/CD | GitHub Actions |
| API | BC Parks GoingToCamp (reverse-engineered) |
| Email | Gmail SMTP |
| WhatsApp | CallMeBot API |
| Push notifications | ntfy.sh |
| Scheduling | cron-job.org |
| State | JSON file in git |

## Alert samples

Real alerts received during operation:

### Email alert
<img src="screenshots/email-alert.png" alt="Email alert" width="600">

### WhatsApp alert
<img src="screenshots/whatsapp-alert.png" alt="WhatsApp alert" width="400">

### Push notification
<img src="screenshots/push-notification.png" alt="Push notification" width="400">

## What I learned

- **Reverse-engineering APIs** requires patience — the GoingToCamp platform had no documentation, and understanding the data model took weeks of inspecting responses and testing edge cases.
- **Production debugging** is different from dev debugging — false alarms that only appeared in certain date/availability combinations required systematic investigation against live data.
- **Git as a state store** works surprisingly well for lightweight use cases — zero cost, built-in history, and no external dependencies.
- **Multi-channel alerting** matters — email for detailed reports, push for instant awareness on your phone, WhatsApp for sharing with friends who also want campsites.

---

*Built to actually get campsites — and it worked.*
