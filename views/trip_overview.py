import json
from datetime import date, datetime

import streamlit as st

from database import (
    get_itinerary_plans,
    get_trip_reservations,
)

from services.budget_service import (
    calculate_budget,
    money,
)

from services.trip_service import (
    build_trip_health,
    calculate_planning_progress,
    get_protected_count,
    get_trip_dates,
)

from ui_components import (
    day_strip_html,
    donut_html,
    escape,
    legend_html,
    section_header,
)


# ============================================================
# BASIC HELPERS
# ============================================================

BUDGET_COLORS = {
    "flight": "#3E6A8A",
    "accommodation": "#6A5A8A",
    "other": "#B8925A",
    "reservations": "#C0703F",
    "plans": "#7A1F2E",
}


def safe_float(value):
    """
    Convert a value to float safely.
    """

    try:
        return float(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0.0


def safe_json_list(value):
    """
    Convert a stored JSON value into a Python list.

    database.py stores fields such as interests,
    priorities, and must_do as JSON strings.
    """

    if value is None:
        return []

    if isinstance(value, (list, tuple)):
        return list(value)

    try:
        parsed = json.loads(value)

        if isinstance(parsed, list):
            return parsed

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        pass

    return []


def format_date(value):
    """
    Display a stored YYYY-MM-DD date in a cleaner format.
    """

    if not value:
        return ""

    try:
        return datetime.strptime(str(value), "%Y-%m-%d").strftime("%b %d, %Y")

    except (
        ValueError,
        TypeError,
    ):
        return str(value)


def format_time(value):
    """
    Convert HH:MM or HH:MM:SS into a readable time.
    """

    if not value:
        return ""

    for time_format in ("%H:%M", "%H:%M:%S"):
        try:
            return datetime.strptime(str(value), time_format).strftime("%I:%M %p").lstrip("0")
        except ValueError:
            continue

    return str(value)


def display_health_item(
    status,
    message,
):
    """
    Render the tuple returned by build_trip_health().
    """

    if status == "success":
        st.success(message, icon=":material/check_circle:")

    elif status == "warning":
        st.warning(message, icon=":material/error:")

    elif status == "error":
        st.error(message, icon=":material/cancel:")

    else:
        st.info(message, icon=":material/event:")


def tags_html(values, empty_text):
    if not values:
        return f'<span class="vm-item-meta">{escape(empty_text)}</span>'
    return "".join(f'<span class="vm-tag">{escape(value)}</span>' for value in values)


# ============================================================
# SCHEDULE HELPERS
# ============================================================

def combined_schedule(reservations, plans):
    """
    Plans and reservations in one chronological list.
    """

    items = []

    for plan in plans:
        items.append({
            "name": plan["name"],
            "kind": plan["plan_type"] or "Plan",
            "date": plan["plan_date"],
            "start": plan["start_time"],
            "cost": plan["cost"],
            "protected": bool(plan["protected"]),
            "reason": plan["protection_reason"],
        })

    for reservation in reservations:
        items.append({
            "name": reservation["name"],
            "kind": reservation["reservation_type"] or "Reservation",
            "date": reservation["reservation_date"],
            "start": reservation["start_time"],
            "cost": reservation["cost"],
            "protected": bool(reservation["protected"]),
            "reason": reservation["protection_reason"],
        })

    items.sort(key=lambda item: (str(item["date"] or "9999"), str(item["start"] or "99:99")))

    return items


# ============================================================
# SECTIONS
# ============================================================

def show_quick_summary(
    trip,
    reservations,
    plans,
    budget,
):
    """
    Display the most important trip numbers.
    """

    progress = calculate_planning_progress(trip, reservations, plans)
    protected_count = get_protected_count(reservations, plans)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Planning Progress",
            f"{progress['percentage']}%",
            help=f"{progress['planned_days']} of {progress['total_days']} days have plans.",
        )

    with col2:
        st.metric("Planned Cost", money(budget["planned_total"]))

    with col3:
        st.metric("Budget Remaining", money(budget["remaining"]))

    with col4:
        st.metric("Protected Plans", protected_count)


def show_trip_calendar(
    trip,
    schedule,
):
    """
    One tile per trip day, showing how full it is.
    """

    days = []

    for day in get_trip_dates(trip):
        key = day.isoformat()
        day_items = [item for item in schedule if str(item["date"]) == key]
        days.append((
            day.strftime("%a"),
            str(day.day),
            len(day_items),
            any(item["protected"] for item in day_items),
        ))

    if days:
        st.markdown(day_strip_html(days), unsafe_allow_html=True)


def show_up_next(
    schedule,
):
    """
    The next few scheduled items from today (or the trip start).
    """

    today = date.today().isoformat()

    upcoming = [item for item in schedule if str(item["date"] or "") >= today] or schedule

    if not upcoming:
        st.caption("Nothing is scheduled yet. Add plans in the Itinerary or Explore tabs.")
        return

    for item in upcoming[:5]:

        lock = "🔒 " if item["protected"] else ""
        when = format_date(item["date"])

        if item["start"]:
            when += f" · {format_time(item['start'])}"

        left, right = st.columns([4, 1], vertical_alignment="center")

        with left:
            st.markdown(
                f'<div class="vm-item-title">{lock}{escape(item["name"])}</div>'
                f'<div class="vm-item-meta">{escape(item["kind"])} · {escape(when)}</div>',
                unsafe_allow_html=True,
            )

        with right:
            st.markdown(
                f'<div class="vm-item-cost">{escape(money(item["cost"]))}</div>',
                unsafe_allow_html=True,
            )


def show_budget_overview(
    budget,
):
    """
    Budget donut using the shared budget service.
    """

    segments = [
        ("Flight", budget["flight_cost"], BUDGET_COLORS["flight"]),
        ("Accommodation", budget["accommodation_cost"], BUDGET_COLORS["accommodation"]),
        ("Other fixed", budget["other_fixed_costs"], BUDGET_COLORS["other"]),
        ("Reservations", budget["reservation_costs"], BUDGET_COLORS["reservations"]),
        ("Itinerary plans", budget["plan_costs"], BUDGET_COLORS["plans"]),
    ]

    total = safe_float(budget["total_budget"])

    if total <= 0:
        st.info("A total trip budget has not been set yet.")
        return

    remaining = safe_float(budget["remaining"])

    st.markdown(
        donut_html(
            segments,
            total,
            money(remaining),
            "remaining" if remaining >= 0 else "over budget",
            size=170,
        ),
        unsafe_allow_html=True,
    )

    rows = [
        (label, money(value), color)
        for label, value, color in segments
        if safe_float(value) > 0
    ]

    rows.append(("Total budget", money(total), "var(--vm-accent-light)"))

    st.markdown(legend_html(rows), unsafe_allow_html=True)

    if budget["over_budget"]:
        st.warning(
            f"The current plan is {money(budget['over_budget_amount'])} over budget.",
            icon=":material/error:",
        )


def show_bookings_and_protection(
    trip,
    schedule,
):
    """
    Major bookings plus everything that is protected.
    """

    flight = "Booked" if bool(trip["flight_booked"]) else "Not booked"
    hotel = "Booked" if bool(trip["accommodation_booked"]) else "Not booked"

    def tone(status):
        return "vm-pill-success" if status == "Booked" else "vm-pill-warning"

    st.markdown(
        '<div class="vm-item-title">Major bookings</div>'
        f'<div class="vm-item-meta">Flight · {escape(money(trip["flight_cost"]))} '
        f'<span class="vm-pill {tone(flight)}">{flight}</span></div>'
        f'<div class="vm-item-meta">Accommodation · {escape(money(trip["accommodation_cost"]))} '
        f'<span class="vm-pill {tone(hotel)}">{hotel}</span></div>',
        unsafe_allow_html=True,
    )

    st.write("")

    protected = [item for item in schedule if item["protected"]]

    st.markdown('<div class="vm-item-title">🔒 Protected plans</div>', unsafe_allow_html=True)

    if not protected:
        st.caption("No plans are protected yet. Protect a plan on the Itinerary tab.")
        return

    for item in protected:
        reason = f" — {item['reason']}" if item["reason"] else ""
        st.markdown(
            f'<div class="vm-item-meta"><b>{escape(item["name"])}</b> · '
            f'{escape(format_date(item["date"]))}{escape(reason)}</div>',
            unsafe_allow_html=True,
        )

    st.caption("Voyamesh will not automatically move or replace protected plans.")


def show_preferences(
    trip,
):
    """
    Saved travel preferences and itinerary rules.
    """

    interests = safe_json_list(trip["interests"])
    priorities = safe_json_list(trip["priorities"])
    must_do = safe_json_list(trip["must_do"])

    st.markdown('<div class="vm-item-title">Interests</div>', unsafe_allow_html=True)
    st.markdown(tags_html(interests, "No interests selected."), unsafe_allow_html=True)

    st.markdown('<div class="vm-item-title">Priorities</div>', unsafe_allow_html=True)
    st.markdown(tags_html(priorities, "No priorities selected."), unsafe_allow_html=True)

    details = [
        f"Pace: **{trip['travel_pace'] or 'Not set'}**",
        f"Spending: **{trip['spending_style'] or 'Not set'}**",
        f"Activities up to **{money(trip['max_activity_cost'])}**",
        f"Rating **{safe_float(trip['min_rating']):.1f}+**",
    ]

    st.markdown(" · ".join(details))

    rules = []
    if bool(trip["prevent_overlaps"]):
        rules.append("no overlapping plans")
    if trip["max_daily_activities"]:
        rules.append(f"max {trip['max_daily_activities']} per day")
    if safe_float(trip["keep_free_time_hours"]):
        rules.append(f"{safe_float(trip['keep_free_time_hours']):g} h free time")
    if safe_float(trip["budget_reserve"]):
        rules.append(f"{money(trip['budget_reserve'])} reserve")

    if rules:
        st.caption("Itinerary rules: " + ", ".join(rules) + ".")

    if must_do:
        st.markdown('<div class="vm-item-title">Must-do</div>', unsafe_allow_html=True)
        st.markdown(tags_html(must_do, ""), unsafe_allow_html=True)

    if trip["additional_notes"]:
        st.caption(trip["additional_notes"])


def show_trip_health(
    trip,
    reservations,
    plans,
):
    """
    Display the concrete Trip Health checks returned by trip_service.py.
    """

    for status, message in build_trip_health(trip, reservations, plans):
        display_health_item(status, message)


# ============================================================
# MAIN TRIP OVERVIEW
# ============================================================

def show_trip_overview(
    trip,
):
    """
    Main Trip Overview interface.

    app.py already shows the trip name, destination, and dates
    in the workspace header, so this page starts with the numbers.
    """

    trip_id = trip["id"]

    reservations = get_trip_reservations(trip_id)
    plans = get_itinerary_plans(trip_id)

    budget = calculate_budget(trip, reservations, plans)
    schedule = combined_schedule(reservations, plans)

    traveler_word = "traveler" if trip["travelers"] == 1 else "travelers"

    st.caption(
        f"{trip['travelers']} {traveler_word} · Status: {trip['status'] or 'Planning'} · "
        f"{len(plans)} itinerary plans · {len(reservations)} reservations"
    )

    show_quick_summary(trip, reservations, plans, budget)

    st.write("")

    left, right = st.columns([1.55, 1], gap="large")

    with left:

        with st.container(border=True):
            section_header("Your Trip at a Glance", "Each tile is one day; dots are scheduled items.")
            show_trip_calendar(trip, schedule)
            st.write("")
            st.markdown('<div class="vm-item-title">Up next</div>', unsafe_allow_html=True)
            show_up_next(schedule)

        with st.container(border=True):
            section_header("Trip Health")
            show_trip_health(trip, reservations, plans)

    with right:

        with st.container(border=True):
            section_header("Budget")
            show_budget_overview(budget)

        with st.container(border=True):
            show_bookings_and_protection(trip, schedule)

        with st.container(border=True):
            section_header("Preferences")
            show_preferences(trip)
