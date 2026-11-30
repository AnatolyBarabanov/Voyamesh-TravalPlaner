from datetime import date, datetime

import streamlit as st

from services.explore_regions import (
    EXPLORE_DESTINATIONS,
    EXPLORE_REGIONS,
)

from database import (
    get_destinations,
    get_recent_changes,
    get_user_trips,
    get_trip_reservations,
    get_itinerary_plans,
    undo_itinerary_change,
)

from services.dashboard_service import (
    checklist_summary,
    collect_events,
    describe_change,
    event_when,
    newest_active_ids,
    planning_checklist,
    time_ago,
    trip_countdown,
    upcoming_events,
)

from services.budget_service import (
    calculate_budget,
    money,
)

from services.trip_service import (
    calculate_planning_progress,
    build_trip_health,
    get_protected_count,
)

from ui_components import (
    cover_html,
    empty_state_html,
    escape,
    page_header,
    section_header,
    status_pill_html,
)


# ============================================================
# CONSTANTS
# ============================================================

# Explore Destinations regions live in services/explore_regions.py.

TRIP_CARDS_ON_DASHBOARD = 6


# ============================================================
# HELPERS
# ============================================================

def parse_date(value):
    try:
        return datetime.strptime(
            str(value),
            "%Y-%m-%d",
        ).date()

    except (
        ValueError,
        TypeError,
    ):
        return None


def format_date(value):
    """
    Convert YYYY-MM-DD into a cleaner display.

    If parsing fails, return the original value.
    """

    if not value:
        return ""

    parsed = parse_date(value)

    if parsed is None:
        return str(value)

    return parsed.strftime(
        "%b %d, %Y"
    )


def format_date_range(start_value, end_value):
    start = parse_date(start_value)
    end = parse_date(end_value)

    if not start or not end:
        return f"{start_value} – {end_value}"

    if start.year == end.year:
        return (
            f"{start.strftime('%b')} {start.day} – "
            f"{end.strftime('%b')} {end.day}, {end.year}"
        )

    return f"{format_date(start_value)} – {format_date(end_value)}"


def first_name(name):
    text = str(name or "").strip()
    return text.split()[0] if text else "Traveler"


def display_health_item(
    status,
    message,
):
    """
    Display a Trip Health item using the correct
    Streamlit status component.
    """

    if status == "success":
        st.success(message, icon=":material/check_circle:")

    elif status == "warning":
        st.warning(message, icon=":material/error:")

    elif status == "error":
        st.error(message, icon=":material/cancel:")

    else:
        st.info(message, icon=":material/event:")


def next_upcoming_trip(trips):
    """
    The trip that starts soonest from today (or the first trip).
    """

    today = date.today()

    upcoming = [
        trip for trip in trips
        if (parse_date(trip["end_date"]) or today) >= today
    ]

    candidates = upcoming or list(trips)

    return sorted(
        candidates,
        key=lambda trip: parse_date(trip["start_date"]) or today,
    )[0]


def start_trip_to(destination, open_create_trip):
    """
    Open Create Trip with a destination already filled in.
    """

    st.session_state["create_step"] = 1

    form = st.session_state.setdefault(
        "trip_form",
        {},
    )

    form["destination"] = destination

    if not form.get("trip_name"):
        city = destination.split(",")[0].strip()
        form["trip_name"] = f"{city} Trip"

    open_create_trip()


# ============================================================
# EXPLORE DESTINATIONS
# ============================================================

def show_explore_destinations(open_create_trip):

    destinations = get_destinations()
    countries = {
        destination.rsplit(",", 1)[-1].strip()
        for destination in destinations
    }

    section_header(
        "Explore Destinations",
        f"Start a new trip from a popular destination. Activity suggestions "
        f"are available for {len(destinations)} cities in {len(countries)} countries.",
    )

    region = st.radio(
        "Region",
        list(EXPLORE_REGIONS),
        horizontal=True,
        label_visibility="collapsed",
        key="explore_region",
    )

    region_destinations = EXPLORE_REGIONS.get(region, EXPLORE_DESTINATIONS)

    columns = st.columns(
        len(region_destinations)
    )

    for column, destination in zip(
        columns,
        region_destinations,
    ):

        city, _, country = destination.partition(",")

        with column:

            st.markdown(
                cover_html(destination, height=110)
                + f'<div class="vm-card-title">{escape(city)}</div>'
                + f'<div class="vm-card-meta">{escape(country.strip())}</div>',
                unsafe_allow_html=True,
            )

            if st.button(
                "Plan",
                icon=":material/add:",
                use_container_width=True,
                key=f"explore_destination_{city.lower().replace(' ', '_')}",
            ):

                start_trip_to(
                    destination,
                    open_create_trip,
                )


# ============================================================
# FIRST TRIP DASHBOARD
# ============================================================

def show_first_trip_dashboard(
    open_create_trip,
):
    """
    Dashboard shown when the user has not created
    any trips yet.
    """

    left, right = st.columns(
        [1.2, 1],
        gap="large",
        vertical_alignment="center",
    )

    with left:

        page_header(
            "Welcome to Voyamesh",
            "Build your trip one connected part at a time. Voyamesh "
            "organizes your plans, budget, preferences, and changes "
            "while keeping you in control.",
            eyebrow="Your first trip",
        )

        st.write("")

        if st.button(
            "Create My First Trip",
            icon=":material/add:",
            type="primary",
            key="dashboard_first_trip",
        ):
            open_create_trip()

    with right:

        st.markdown(
            cover_html("Rome, Italy", height=230, show_label=False),
            unsafe_allow_html=True,
        )

    st.write("")

    col1, col2, col3 = st.columns(3)

    for column, (title, text) in zip(
        (col1, col2, col3),
        (
            ("Plan", "Organize activities, reservations, transportation, "
                     "and other parts of your trip."),
            ("Protect", "Protect important plans so Voyamesh does not "
                        "automatically move them when changes happen."),
            ("Adapt", "Preview how one change affects connected plans "
                      "before deciding whether to apply it."),
        ),
    ):

        with column:

            with st.container(
                border=True
            ):
                st.markdown(f"### {title}")
                st.write(text)

    st.write("")

    show_explore_destinations(
        open_create_trip
    )


# ============================================================
# TRIP CARD
# ============================================================

def show_trip_card(
    trip,
    open_trip,
):
    """
    Display one trip on the Dashboard.
    """

    trip_id = trip["id"]

    reservations = get_trip_reservations(trip_id)

    plans = get_itinerary_plans(trip_id)

    budget = calculate_budget(
        trip,
        reservations,
        plans,
    )

    progress = calculate_planning_progress(
        trip,
        reservations,
        plans,
    )

    protected_count = get_protected_count(
        reservations,
        plans,
    )

    progress_percentage = progress["percentage"]

    status = trip["status"] or "Planning"

    with st.container(
        border=True
    ):

        st.markdown(
            cover_html(trip["destination"], height=130)
            + '<div class="vm-card-title">'
            + escape(trip["trip_name"])
            + "</div>"
            + '<div class="vm-card-meta">'
            + escape(format_date_range(trip["start_date"], trip["end_date"]))
            + "</div>"
            + status_pill_html(status),
            unsafe_allow_html=True,
        )

        st.write("")

        progress_value = min(
            max(progress_percentage / 100, 0.0),
            1.0,
        )

        st.progress(
            progress_value,
            text=f"{progress_percentage}% planned",
        )

        details = [
            f"{money(budget['remaining'])} left",
        ]

        if protected_count:
            details.append(f"🔒 {protected_count} protected")

        if progress["open_days"] > 0:
            open_days = progress["open_days"]
            details.append(
                f"{open_days} open {'day' if open_days == 1 else 'days'}"
            )

        st.caption(" · ".join(details))

        button_label = (
            "Continue Setup"
            if str(status).lower() == "draft"
            else "Open Trip"
        )

        if st.button(
            button_label,
            use_container_width=True,
            key=f"dashboard_open_trip_{trip_id}",
        ):

            open_trip(trip_id)


# ============================================================
# DASHBOARD SUMMARY
# ============================================================

def show_dashboard_summary(
    trips,
):
    """
    Show high-level information across all trips.
    """

    total_trips = len(trips)

    planning_count = sum(
        1
        for trip in trips
        if str(trip["status"] or "").lower() == "planning"
    )

    total_budget = sum(
        float(trip["total_budget"] or 0)
        for trip in trips
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Trips", total_trips)

    with col2:
        st.metric("In Planning", planning_count)

    with col3:
        st.metric("Combined Trip Budgets", money(total_budget))


# ============================================================
# TRIP HEALTH PREVIEW
# ============================================================

def show_trip_health_preview(
    trip,
):
    """
    Display Trip Health for one dashboard trip using the
    tuple interface returned by trip_service.py.
    """

    trip_id = trip["id"]

    health_items = build_trip_health(
        trip,
        get_trip_reservations(trip_id),
        get_itinerary_plans(trip_id),
    )

    for status, message in health_items:

        display_health_item(
            status,
            message,
        )


# ============================================================
# 1. NEXT-TRIP COUNTDOWN
# ============================================================

def countdown_html(trip, trip_events):
    """
    The card under the next trip's cover: how far away it is and
    what happens first.
    """

    countdown = trip_countdown(trip)
    phase = countdown["phase"]

    if phase == "upcoming":
        big = countdown["label"]
        sub = f"until {trip['trip_name']}"
    elif phase == "in_progress":
        big = countdown["label"]
        sub = f"of {trip['trip_name']} · enjoy it"
    elif phase == "past":
        big = "Trip ended"
        sub = f"{trip['trip_name']} · {countdown['label'].lower()}"
    else:
        big = trip["trip_name"]
        sub = countdown["label"]

    first = upcoming_events(trip_events, limit=1)

    if first:
        event = first[0]
        next_line = (
            f'<span class="vm-countdown-next-label">Next</span> '
            f"{escape(event['name'])} · {escape(event_when(event))}"
        )
    elif phase in ("upcoming", "in_progress"):
        next_line = "Nothing scheduled yet. Add a plan or reservation."
    else:
        next_line = escape(format_date_range(trip["start_date"], trip["end_date"]))

    return (
        f'<div class="vm-countdown vm-countdown-{phase}">'
        f'<div class="vm-countdown-big">{escape(big)}</div>'
        f'<div class="vm-countdown-sub">{escape(sub)}</div>'
        f'<div class="vm-countdown-next">{next_line}</div>'
        "</div>"
    )


# ============================================================
# 2. COMING UP
# ============================================================

EVENT_ICONS = {
    "flight": "✈",
    "hotel": "🛏",
    "accommodation": "🛏",
    "restaurant": "🍽",
    "food": "🍽",
    "history": "🏛",
    "museum": "🏛",
    "architecture": "🏛",
    "art": "🎨",
    "sightseeing": "📷",
    "culture": "🎭",
    "nightlife": "🌙",
    "shopping": "🛍",
    "nature": "🌿",
    "adventure": "⛰",
    "relax": "☕",
    "tour": "🧭",
    "transport": "🚆",
    "train": "🚆",
    "activity": "🎟",
}


def event_icon(kind):
    kind = str(kind or "").lower()
    for key, icon in EVENT_ICONS.items():
        if key in kind:
            return icon
    return "•"


def show_coming_up(events_by_trip, open_trip, limit=5):
    """
    The next events across every trip, soonest first.
    """

    section_header("Coming Up", "The next things on your trips.")

    events = [event for events in events_by_trip.values() for event in events]
    upcoming = upcoming_events(events, limit=limit)

    if not upcoming:
        st.caption(
            "Nothing scheduled yet. Plans and reservations you add to a trip show up here."
        )
        return

    for index, event in enumerate(upcoming):

        text_col, button_col = st.columns([6, 1], vertical_alignment="center")

        lock = ' <span class="vm-timeline-lock" title="Protected">🔒</span>' if event["protected"] else ""

        with text_col:
            st.markdown(
                '<div class="vm-timeline-item">'
                f'<div class="vm-timeline-icon">{event_icon(event["kind"])}</div>'
                '<div class="vm-timeline-body">'
                f'<div class="vm-timeline-when">{escape(event_when(event))}</div>'
                f'<div class="vm-timeline-name">{escape(event["name"])}{lock}</div>'
                f'<div class="vm-timeline-trip">{escape(event["trip_name"])}</div>'
                "</div></div>",
                unsafe_allow_html=True,
            )

        with button_col:
            if st.button(
                "Open",
                key=f"dashboard_event_open_{index}_{event['trip_id']}",
                icon=":material/arrow_forward:",
                help=f"Open {event['trip_name']}",
            ):
                open_trip(event["trip_id"])


# ============================================================
# 3. PLANNING CHECKLIST
# ============================================================

def show_planning_checklist(trip, reservations, plans):
    """
    Checks the app ticks off by itself, with the next step for
    anything still open.
    """

    items = planning_checklist(trip, reservations, plans)
    done = sum(1 for item in items if item["done"])

    section_header(
        "Planning Checklist",
        f"{done} of {len(items)} done · {checklist_summary(items)}",
    )

    st.progress(done / len(items) if items else 0.0)

    rows = []
    for item in items:
        state = "done" if item["done"] else "open"
        mark = "✓" if item["done"] else ""
        hint = (
            f'<div class="vm-check-hint">{escape(item["hint"])}</div>'
            if item["hint"] else ""
        )
        rows.append(
            f'<div class="vm-check vm-check-{state}">'
            f'<div class="vm-check-box">{mark}</div>'
            f'<div><div class="vm-check-label">{escape(item["label"])}</div>{hint}</div>'
            "</div>"
        )

    st.markdown(
        '<div class="vm-checklist">' + "".join(rows) + "</div>",
        unsafe_allow_html=True,
    )


# ============================================================
# 5. RECENT ACTIVITY
# ============================================================

def show_recent_activity(user_id, limit=5):
    """
    The newest itinerary changes across all trips, with Undo on the
    change that can still be undone (the newest active one per trip).
    """

    section_header("Recent Activity", "Your latest itinerary changes.")

    rows = get_recent_changes(user_id, limit=limit)

    if not rows:
        st.caption(
            "No changes yet. Edits you apply in a trip's Itinerary show up here."
        )
        return

    undoable = newest_active_ids(rows)

    for row in rows:

        text_col, button_col = st.columns([5, 1.3], vertical_alignment="center")

        undone = bool(row["undone"])
        state = " vm-feed-undone" if undone else ""
        tag = ' <span class="vm-feed-tag">Undone</span>' if undone else ""

        with text_col:
            st.markdown(
                f'<div class="vm-feed-item{state}">'
                f'<div class="vm-feed-text">{escape(describe_change(row))}{tag}</div>'
                f'<div class="vm-feed-meta">{escape(row["trip_name"])} · '
                f'{escape(time_ago(row["created_at"]))}</div>'
                "</div>",
                unsafe_allow_html=True,
            )

        with button_col:
            if row["id"] in undoable and st.button(
                "Undo",
                key=f"dashboard_undo_{row['id']}",
                icon=":material/undo:",
                use_container_width=True,
            ):
                try:
                    ok = undo_itinerary_change(row["id"], row["trip_id"])
                except Exception as error:
                    st.error(f"The change could not be undone. {error}")
                    return

                if ok:
                    st.toast("Change undone.", icon=":material/undo:")
                    st.rerun()
                else:
                    st.error("Only the newest change on a trip can be undone.")


# ============================================================
# MAIN DASHBOARD
# ============================================================

def show_dashboard(
    user_id,
    open_trip,
    open_create_trip,
    open_my_trips=None,
):
    """
    Main Voyamesh Dashboard.

    Interface expected by app.py:

        show_dashboard(
            user_id,
            open_trip,
            open_create_trip,
            open_my_trips,
        )
    """

    trips = get_user_trips(user_id)

    # --------------------------------------------------------
    # NO TRIPS
    # --------------------------------------------------------

    if not trips:

        show_first_trip_dashboard(
            open_create_trip
        )

        return

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    next_trip = next_upcoming_trip(trips)

    trip_data = {
        trip["id"]: (
            get_trip_reservations(trip["id"]),
            get_itinerary_plans(trip["id"]),
        )
        for trip in trips
    }

    events_by_trip = {
        trip["id"]: collect_events(trip, *trip_data[trip["id"]])
        for trip in trips
    }

    header_left, header_right = st.columns(
        [1.25, 1],
        gap="large",
        vertical_alignment="center",
    )

    with header_left:

        page_header(
            f"Welcome back, {first_name(st.session_state.get('user_name'))}",
            "Where would you like to go next?",
        )

        search = st.text_input(
            "Search trips",
            placeholder="Search your trips by name or destination…",
            label_visibility="collapsed",
            key="dashboard_search",
        )

    with header_right:

        st.markdown(
            cover_html(
                next_trip["destination"],
                height=190,
                show_label=True,
            ),
            unsafe_allow_html=True,
        )

        st.markdown(
            countdown_html(next_trip, events_by_trip[next_trip["id"]]),
            unsafe_allow_html=True,
        )

    st.write("")

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    show_dashboard_summary(trips)

    st.write("")

    # --------------------------------------------------------
    # COMING UP + RECENT ACTIVITY
    # --------------------------------------------------------

    upcoming_col, activity_col = st.columns([1.15, 1], gap="large")

    with upcoming_col:
        with st.container(border=True):
            show_coming_up(events_by_trip, open_trip)

    with activity_col:
        with st.container(border=True):
            show_recent_activity(user_id)

    st.write("")

    # --------------------------------------------------------
    # TRIPS
    # --------------------------------------------------------

    query = str(search or "").strip().lower()

    visible_trips = [
        trip for trip in trips
        if not query
        or query in str(trip["trip_name"]).lower()
        or query in str(trip["destination"]).lower()
    ]

    title_col, link_col = st.columns(
        [5, 1],
        vertical_alignment="bottom",
    )

    with title_col:
        section_header(
            "My Trips",
            "Continue planning or open a trip's connected workspace.",
        )

    with link_col:
        if open_my_trips and st.button(
            "View All",
            icon=":material/arrow_forward:",
            use_container_width=True,
            key="dashboard_view_all",
        ):
            open_my_trips()

    if not visible_trips:

        st.markdown(
            empty_state_html(
                "map",
                f"No trips match “{search}”",
                "Try another trip name or destination.",
            ),
            unsafe_allow_html=True,
        )

    else:

        shown = visible_trips[:TRIP_CARDS_ON_DASHBOARD]

        for row_start in range(0, len(shown), 3):

            columns = st.columns(3)

            for column, trip in zip(columns, shown[row_start:row_start + 3]):
                with column:
                    show_trip_card(trip, open_trip)

        if len(visible_trips) > TRIP_CARDS_ON_DASHBOARD:
            st.caption(
                f"Showing {TRIP_CARDS_ON_DASHBOARD} of "
                f"{len(visible_trips)} trips. Use View All to see every trip."
            )

    st.write("")

    # --------------------------------------------------------
    # TRIP HEALTH + EXPLORE
    # --------------------------------------------------------

    health_col, checklist_col = st.columns([1.15, 1], gap="large")

    with health_col:

        section_header(
            "Trip Health",
            "Checks for the selected trip; the checklist shows what to do next.",
        )

        if len(trips) > 1:

            trip_names = {
                trip["id"]: trip["trip_name"] for trip in trips
            }

            selected_id = st.selectbox(
                "Trip",
                list(trip_names),
                index=list(trip_names).index(next_trip["id"]),
                format_func=lambda trip_id: trip_names[trip_id],
                label_visibility="collapsed",
                key="dashboard_health_trip",
            )

            health_trip = next(
                trip for trip in trips if trip["id"] == selected_id
            )

        else:
            health_trip = next_trip

        show_trip_health_preview(health_trip)

    with checklist_col:

        with st.container(border=True):
            show_planning_checklist(
                health_trip,
                *trip_data[health_trip["id"]],
            )

    st.write("")

    show_explore_destinations(
        open_create_trip
    )
