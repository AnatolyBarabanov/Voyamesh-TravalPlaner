"""
Dashboard calculations: next-trip countdown, the "Coming up" timeline,
the planning checklist and the recent-activity feed.

Plain functions over rows from database.py, so they can be tested
without Streamlit. "today" and "now" are parameters for the same reason.
"""

from datetime import date, datetime

from services.budget_service import calculate_budget, safe_float
from services.change_service import times_overlap
from services.trip_service import (
    calculate_planning_progress,
    get_trip_dates,
    has_plan_name,
    has_reservation_type,
    parse_date,
)


FLIGHT_TERMS = ["flight", "airport"]
HOTEL_TERMS = ["hotel", "accommodation", "check-in", "check in"]


def _value(row, key, default=None):
    try:
        value = row[key]
    except (KeyError, IndexError, TypeError):
        return default
    return default if value is None else value


def _time_key(value):
    """Sort key for "HH:MM" text; events without a time sort last in their day."""
    text = str(value or "").strip()
    try:
        return datetime.strptime(text, "%H:%M").time()
    except ValueError:
        return datetime.strptime("23:59", "%H:%M").time()


def format_time(value):
    """'09:40' -> '9:40 AM'; returns '' for a missing or bad time."""
    text = str(value or "").strip()
    try:
        return datetime.strptime(text, "%H:%M").strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return ""


# ============================================================
# 1. NEXT-TRIP COUNTDOWN
# ============================================================

def trip_countdown(trip, today=None):
    """
    Where a trip stands relative to today.

    Returns {"phase": "upcoming" | "in_progress" | "past" | "unknown",
             "days": int, "day_number": int, "total_days": int, "label": str}
    """

    today = today or date.today()
    start = parse_date(_value(trip, "start_date"))
    end = parse_date(_value(trip, "end_date"))

    if not start or not end or end < start:
        return {"phase": "unknown", "days": 0, "day_number": 0, "total_days": 0,
                "label": "Dates need checking"}

    total_days = (end - start).days + 1

    if today < start:
        days = (start - today).days
        label = "Tomorrow" if days == 1 else f"In {days} days"
        return {"phase": "upcoming", "days": days, "day_number": 0,
                "total_days": total_days, "label": label}

    if today <= end:
        day_number = (today - start).days + 1
        return {"phase": "in_progress", "days": 0, "day_number": day_number,
                "total_days": total_days, "label": f"Day {day_number} of {total_days}"}

    days = (today - end).days
    return {"phase": "past", "days": days, "day_number": 0, "total_days": total_days,
            "label": "Ended yesterday" if days == 1 else f"Ended {days} days ago"}


# ============================================================
# 2. COMING UP TIMELINE
# ============================================================

def collect_events(trip, reservations, plans):
    """
    Every dated reservation and plan of one trip, as plain dicts.
    """

    events = []

    for reservation in reservations:
        events.append({
            "trip_id": _value(trip, "id"),
            "trip_name": _value(trip, "trip_name", ""),
            "kind": str(_value(reservation, "reservation_type", "") or "Reservation"),
            "name": _value(reservation, "name", ""),
            "date": parse_date(_value(reservation, "reservation_date")),
            "start_time": _value(reservation, "start_time", ""),
            "protected": bool(_value(reservation, "protected", 0)),
            "source": "reservation",
        })

    for plan in plans:
        events.append({
            "trip_id": _value(trip, "id"),
            "trip_name": _value(trip, "trip_name", ""),
            "kind": str(_value(plan, "plan_type", "") or "Plan"),
            "name": _value(plan, "name", ""),
            "date": parse_date(_value(plan, "plan_date")),
            "start_time": _value(plan, "start_time", ""),
            "protected": bool(_value(plan, "protected", 0)),
            "source": "plan",
        })

    return [event for event in events if event["date"] is not None]


def upcoming_events(events, now=None, limit=5):
    """
    The next `limit` events from now on, soonest first. Events earlier
    today are dropped once their start time has passed.
    """

    now = now or datetime.now()
    today = now.date()
    current = now.time()

    future = []
    for event in events:
        if event["date"] < today:
            continue
        if event["date"] == today and format_time(event["start_time"]) and \
                _time_key(event["start_time"]) < current:
            continue
        future.append(event)

    future.sort(key=lambda e: (e["date"], _time_key(e["start_time"]), str(e["name"])))
    return future[:limit]


def event_when(event, today=None):
    """'Today · 9:40 AM', 'Tomorrow', 'Thu, Jun 10 · 10:30 AM'."""

    today = today or date.today()
    day = event["date"]

    if day == today:
        label = "Today"
    elif (day - today).days == 1:
        label = "Tomorrow"
    else:
        label = day.strftime("%a, %b ") + str(day.day)
        if day.year != today.year:
            label += f", {day.year}"

    time_text = format_time(event["start_time"])
    return f"{label} · {time_text}" if time_text else label


# ============================================================
# 3. PLANNING CHECKLIST
# ============================================================

def count_overlaps(plans):
    """Pairs of plans on the same day whose times overlap."""

    by_day = {}
    for plan in plans:
        day = parse_date(_value(plan, "plan_date"))
        if day:
            by_day.setdefault(day, []).append(plan)

    pairs = 0
    for day_plans in by_day.values():
        for i, first in enumerate(day_plans):
            for second in day_plans[i + 1:]:
                if times_overlap(_value(first, "start_time"), _value(first, "end_time"),
                                 _value(second, "start_time"), _value(second, "end_time")):
                    pairs += 1
    return pairs


def first_open_day(trip, reservations, plans):
    """Day number (1-based) of the first trip day with nothing planned, or None."""

    used = {parse_date(_value(p, "plan_date")) for p in plans}
    used |= {parse_date(_value(r, "reservation_date")) for r in reservations}

    for number, day in enumerate(get_trip_dates(trip), start=1):
        if day not in used:
            return number
    return None


def planning_checklist(trip, reservations, plans):
    """
    Checks the app can tick off by itself. Each item:
        {"key", "label", "done": bool, "hint": str}
    """

    items = []

    flight = bool(_value(trip, "flight_booked", 0)) or \
        has_reservation_type(reservations, FLIGHT_TERMS) or has_plan_name(plans, FLIGHT_TERMS)
    items.append({"key": "flight", "label": "Flight added", "done": flight,
                  "hint": "" if flight else "Add your flight in Itinerary → Reservations."})

    hotel = bool(_value(trip, "accommodation_booked", 0)) or \
        has_reservation_type(reservations, HOTEL_TERMS) or has_plan_name(plans, HOTEL_TERMS)
    items.append({"key": "hotel", "label": "Hotel added", "done": hotel,
                  "hint": "" if hotel else "Add where you're staying."})

    budget_set = safe_float(_value(trip, "total_budget", 0)) > 0
    items.append({"key": "budget", "label": "Budget set", "done": budget_set,
                  "hint": "" if budget_set else "Set a total budget for the trip."})

    progress = calculate_planning_progress(trip, reservations, plans)
    every_day = progress["total_days"] > 0 and progress["open_days"] == 0
    if every_day:
        hint = ""
    else:
        open_day = first_open_day(trip, reservations, plans)
        hint = (f"Plan Day {open_day}" if open_day else "Check the trip dates") + (
            f" ({progress['open_days']} open days)" if progress["open_days"] > 1 else "")
    items.append({"key": "days", "label": "Every day has a plan", "done": every_day,
                  "hint": hint})

    overlaps = count_overlaps(plans)
    items.append({"key": "overlaps", "label": "No overlapping plans", "done": overlaps == 0,
                  "hint": "" if overlaps == 0 else
                  f"{overlaps} overlap{'s' if overlaps != 1 else ''} to fix in the Itinerary."})

    budget = calculate_budget(trip, reservations, plans)
    reserve = safe_float(_value(trip, "budget_reserve", 0))
    remaining = safe_float(budget.get("remaining", 0))
    reserve_ok = budget_set and remaining >= reserve
    if reserve_ok:
        hint = ""
    elif not budget_set:
        hint = "Needs a budget first."
    else:
        hint = f"${reserve - remaining:,.2f} into the reserve."
    items.append({"key": "reserve", "label": "Budget reserve intact", "done": reserve_ok,
                  "hint": hint})

    return items


def checklist_summary(items):
    """'All set' or '2 things left: add a hotel, plan Day 4'."""

    left = [item for item in items if not item["done"]]
    if not left:
        return "All set"
    names = ", ".join(item["label"].lower() for item in left[:2])
    more = f" and {len(left) - 2} more" if len(left) > 2 else ""
    return f"{len(left)} thing{'s' if len(left) != 1 else ''} left: {names}{more}"


# ============================================================
# 5. RECENT ACTIVITY
# ============================================================

ACTION_LABELS = {
    "move": "Moved",
    "update": "Edited",
    "add": "Added",
    "delete": "Removed",
    "protect": "Protected",
}


def describe_change(row):
    """A short line for the feed, from change_history's summary."""

    summary = str(_value(row, "summary", "") or "").strip()
    if summary:
        return summary
    action = str(_value(row, "action_type", "") or "").lower()
    return ACTION_LABELS.get(action, "Changed") + " a plan"


def time_ago(created_at, now=None):
    """'just now', '5 min ago', '3 h ago', 'yesterday', 'Nov 20'."""

    now = now or datetime.utcnow()  # SQLite CURRENT_TIMESTAMP is UTC
    try:
        when = datetime.strptime(str(created_at)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ""

    seconds = (now - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    if seconds < 172800:
        return "yesterday"
    return when.strftime("%b ") + str(when.day)


def newest_active_ids(rows):
    """For each trip, the id of its newest change that is not undone (the only undoable one)."""

    newest = {}
    for row in rows:  # rows arrive newest first
        if not _value(row, "undone", 0) and _value(row, "trip_id") not in newest:
            newest[_value(row, "trip_id")] = _value(row, "id")
    return set(newest.values())
