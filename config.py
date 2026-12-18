# ============================================================
# CONFIGURATION — Edit this file to customize your alerts.
# check.py reads this; do not rename variables.
# ============================================================
from datetime import date

# Kill switch — set True to pause the bot without touching anything else.
PAUSED = False

# ---------------------------------------------------------------------------
# Parks to monitor
# ---------------------------------------------------------------------------
# "sites": []  →  alert on ANY available campsite
# "sites": [123, 456]  →  alert only on those specific site numbers
# Walk-In, Group, Backcountry, and Day-Use areas are skipped automatically.
PARKS = {
    "Alice Lake": {
        "resource_location_id": -2147483647,
        "sites": [],
    },
    "Rolley Lake": {
        "resource_location_id": -2147483543,
        "sites": [],
    },
    "Cultus Lake": {
        "resource_location_id": -2147483623,
        "sites": [],
    },
    "Golden Ears": {
        "resource_location_id": -2147483606,
        "sites": [],
        "excluded_map_ids": [-2147483573, -2147483572],
    },
    "Porteau Cove": {
        "resource_location_id": -2147483550,
        "sites": [],
    },
    "Porpoise Bay": {
        "resource_location_id": -2147483551,
        "sites": [],
    },
    "Nairn Falls": {
        "resource_location_id": -2147483564,
        "sites": [],
    },
    "Silver Lake": {
        "resource_location_id": -2147483535,
        "sites": [],
    },
}

# ---------------------------------------------------------------------------
# Date windows to monitor
# ---------------------------------------------------------------------------
# Each window has its own date range and stay combos.
# A combo is (check-in weekday, number of nights, label).
# weekday(): Mon=0  Tue=1  Wed=2  Thu=3  Fri=4  Sat=5  Sun=6
# Use checkin weekday = None to match ANY day of the week.
MONITOR_WINDOWS = [
    {
        "start": date(2026, 7, 1),
        "end":   date(2026, 9, 30),
        "combos": [
            (4, 2, "2-night"),   # Fri check-in, 2 nights
            (3, 3, "3-night"),   # Thu check-in, 3 nights
        ],
    },
]

MONITOR_START = MONITOR_WINDOWS[0]["start"]
MONITOR_END   = MONITOR_WINDOWS[-1]["end"]

# ---------------------------------------------------------------------------
# Notifications — all credentials via environment variables / GitHub Secrets
# ---------------------------------------------------------------------------
EMAIL_FROM = ""
EMAIL_TO   = []
NTFY_TOPIC = ""
