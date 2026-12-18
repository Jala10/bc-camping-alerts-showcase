#!/usr/bin/env python3
"""BC Parks campsite availability checker.

Polls the GoingToCamp API for campsite cancellations and sends
multi-channel alerts (email, WhatsApp, push) when new openings
are detected.

Usage:
  python check.py                           # normal run — check + notify
  python check.py --list-parks              # list all BC Parks IDs and exit
  python check.py --list-sites "Alice Lake" # list sites/maps for a park
  python check.py --dry-run                 # check without sending alerts
  python check.py --debug                   # verbose API output

NOTE: This is a showcase version. The core availability-checking logic
has been replaced with stubs. See README.md for architecture details.
"""

import argparse
import json
import os
import smtplib
import time
from datetime import date, datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import requests

from config import (
    EMAIL_FROM, EMAIL_TO, MONITOR_END, MONITOR_START,
    MONITOR_WINDOWS, NTFY_TOPIC, PARKS,
)

BASE_URL = "https://camping.bcparks.ca"
STATE_FILE = Path(__file__).parent / "seen.json"

SKIP_MAP_KEYWORDS = ("walk-in", "walk in", "walkin", "group", "backcountry",
                     "back country", "day use", "day-use")

# GoingToCamp availability flags:
#   0 = available for the ENTIRE requested stay
#   7 = PARTIAL — some but not all nights free, NOT bookable as a full stay
# Alerting on 7 caused months of false alarms — see README for the full story.
AVAILABLE_FLAG = 0

SESSION = requests.Session()


# ---------------------------------------------------------------------------
# State management
# ---------------------------------------------------------------------------
# seen.json tracks which park+date combos were available on the prior run.
# We alert only on transitions: key absent → key present (new opening).

def load_state() -> dict:
    """Load previously seen availability from seen.json."""
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"available": {}}


def save_state(state: dict) -> None:
    """Persist current availability state."""
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True)


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------

def upcoming_stays(combos=None):
    """Compute which check-in dates × night counts to scan.

    Uses the MONITOR_WINDOWS config to generate (checkin_date, nights, label)
    tuples, filtered to dates within BC Parks' ~91-day booking horizon.
    Supports per-window stay rules (e.g. Thu 3-night, Fri 2-night).
    """
    # ... core logic removed for showcase ...
    raise NotImplementedError("Showcase repo — see README for architecture details")


# ---------------------------------------------------------------------------
# BC Parks GoingToCamp API
# ---------------------------------------------------------------------------

def api_get(path: str, params: dict, attempts: int = 3):
    """GET with retry + backoff for transient 403s and timeouts."""
    # ... core logic removed for showcase ...
    raise NotImplementedError("Showcase repo — see README for architecture details")


def get_park_maps(resource_location_id: int) -> dict:
    """Discover a park's map hierarchy and site metadata.

    Returns:
        root_map_id:   overview map (queried for section-level availability)
        campsite_maps: {map_id: section_name} for bookable sections
        site_names:    {map_id: {resource_id: display_name}}
        resource_info: {resource_id: {name, description, is_double, partner_ids}}

    Automatically skips walk-in, group, backcountry, and day-use sections.
    """
    # ... core logic removed for showcase ...
    raise NotImplementedError("Showcase repo — see README for architecture details")


def get_available_sections(root_map_id, campsite_maps, site_names,
                           checkin, nights, debug=False) -> dict:
    """Two-step availability query.

    Step 1: Root map mapLinkAvailabilities — which sub-maps have flag 0?
    Step 2: Sub-map resourceAvailabilities — which specific sites are bookable?

    Returns {section_name: {map_id, sites: [(resource_id, display_name)]}}
    """
    # ... core logic removed for showcase ...
    raise NotImplementedError("Showcase repo — see README for architecture details")


# ---------------------------------------------------------------------------
# Booking URL builder
# ---------------------------------------------------------------------------

def booking_url(resource_location_id, map_id, checkin, nights, resource_id=None):
    """Build a direct link to BC Parks booking flow for a specific site."""
    checkout = checkin + timedelta(days=nights)
    url = (
        f"{BASE_URL}/create-booking/results"
        f"?resourceLocationId={resource_location_id}"
        f"&mapId={map_id}"
        f"&bookingCategoryId=0&nights={nights}"
        f"&startDate={checkin.isoformat()}"
        f"&endDate={checkout.isoformat()}"
    )
    if resource_id:
        url += f"&resourceId={resource_id}"
    return url


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def send_email(subject: str, body: str) -> None:
    """Send batched alert email via Gmail SMTP."""
    gmail_user = os.environ.get("GMAIL_USER", EMAIL_FROM)
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD", "")
    recipients = [a.strip() for a in os.environ.get("EMAIL_TO", "").split(",") if a.strip()] or EMAIL_TO
    if not gmail_pass or not recipients:
        return
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = gmail_user
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "plain"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(gmail_user, gmail_pass)
        smtp.sendmail(gmail_user, recipients, msg.as_string())


def send_whatsapp(message: str) -> None:
    """Send alert to WhatsApp recipients via CallMeBot API."""
    recipients_env = os.environ.get("WHATSAPP_RECIPIENTS", "")
    if not recipients_env:
        return
    for entry in recipients_env.split(","):
        if ":" not in entry:
            continue
        phone, apikey = entry.strip().split(":", 1)
        requests.get(
            "https://api.callmebot.com/whatsapp.php",
            params={"phone": phone.strip(), "text": message, "apikey": apikey.strip()},
            timeout=10,
        )
        time.sleep(1)


def send_ntfy(title: str, message: str, url: str) -> None:
    """Send push notification via ntfy.sh."""
    topic = os.environ.get("NTFY_TOPIC", NTFY_TOPIC)
    if not topic:
        return
    requests.post(
        f"https://ntfy.sh/{topic}",
        data=message.encode(),
        headers={"Title": title, "Priority": "high", "Tags": "tent,canada", "Click": url},
        timeout=10,
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run(debug=False, dry_run=False):
    """Main checker loop.

    For each park × stay combo:
      1. Discover map hierarchy (get_park_maps)
      2. Query availability (get_available_sections)
      3. Diff against previous state (seen.json)
      4. Send alerts for new openings
      5. Persist updated state

    On API errors, carries forward the previous answer to prevent
    duplicate alerts on recovery.
    """
    # ... core logic removed for showcase ...
    raise NotImplementedError("Showcase repo — see README for architecture details")


def main():
    parser = argparse.ArgumentParser(description="BC Parks campsite availability checker")
    parser.add_argument("--list-parks", action="store_true")
    parser.add_argument("--list-sites", metavar="PARK_NAME")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.list_parks:
        print("Showcase repo — see README for architecture details")
    elif args.list_sites:
        print("Showcase repo — see README for architecture details")
    else:
        run(debug=args.debug, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
