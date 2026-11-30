from datetime import datetime, time

import streamlit as st

from motion import celebrate

from ui_components import (
    category_chip_html,
    category_color,
    escape,
    pill_html,
    section_header,
    time_block_html,
)

from database import (
    apply_itinerary_change_set,
    create_itinerary_plan,
    delete_itinerary_plan,
    get_itinerary_plan,
    get_itinerary_plans,
    get_itinerary_plans_for_date,
    get_trip_reservations,
    set_itinerary_plan_protected,
)

from services.budget_service import (
    calculate_budget,
    money,
)

from services.change_service import (
    analyze_plan_change,
    build_alternative_proposal,
    format_time,
    validate_change_set,
)

from services.trip_service import (
    get_trip_dates,
)


# ============================================================
# BASIC HELPERS
# ============================================================

def safe_float(value):
    try:
        return float(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0.0


def parse_date(value):
    if not value:
        return None

    if hasattr(
        value,
        "year",
    ) and hasattr(
        value,
        "month",
    ) and hasattr(
        value,
        "day",
    ):

        try:
            return value.date()

        except AttributeError:
            return value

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


def parse_time_for_widget(
    value,
    default=None,
):
    """
    Convert a stored time into datetime.time for
    Streamlit time_input().
    """

    if value is None or value == "":
        return default

    if isinstance(
        value,
        time,
    ):
        return value

    value = str(value)

    for time_format in [
        "%H:%M",
        "%H:%M:%S",
    ]:

        try:
            return datetime.strptime(
                value,
                time_format,
            ).time()

        except ValueError:
            continue

    return default


def serialize_time(value):
    if value is None:
        return ""

    if hasattr(
        value,
        "strftime",
    ):
        return value.strftime(
            "%H:%M"
        )

    return str(value)


def format_date(value):
    parsed = parse_date(
        value
    )

    if parsed is None:
        return str(
            value or ""
        )

    return parsed.strftime(
        "%a, %b %d"
    )


def plan_name(item):
    return str(
        item.get(
            "name",
            "Plan",
        )
        or "Plan"
    )

def build_trip_rules(trip):
    """
    Convert the trip's saved itinerary settings into
    the rule dictionary expected by the Change Engine
    and the Racket Itinerary Rules DSL.
    """

    return {
        "no_overlap":
            bool(
                trip[
                    "prevent_overlaps"
                ]
            ),

        "max_daily_activities":
            int(
                trip[
                    "max_daily_activities"
                ]
                or 4
            ),

        "keep_free_time_hours":
            safe_float(
                trip[
                    "keep_free_time_hours"
                ]
            ),

        "budget_limit":
            safe_float(
                trip[
                    "budget_reserve"
                ]
            ),
    }


# ============================================================
# SESSION STATE
# ============================================================

def initialize_itinerary_state(
    trip,
):
    """
    Initialize itinerary-specific state.
    """

    trip_dates = get_trip_dates(
        trip
    )

    if (
        "selected_itinerary_date"
        not in st.session_state
        or st.session_state[
            "selected_itinerary_date"
        ] is None
    ):

        if trip_dates:
            st.session_state[
                "selected_itinerary_date"
            ] = trip_dates[0]

    if (
        "editing_plan_id"
        not in st.session_state
    ):
        st.session_state[
            "editing_plan_id"
        ] = None

    if (
        "pending_plan_change"
        not in st.session_state
    ):
        st.session_state[
            "pending_plan_change"
        ] = None


def clear_add_plan_widgets_if_needed():
    """
    Clear Add Plan widgets on the next Streamlit
    run rather than after their widgets have already
    been created.
    """

    if not st.session_state.pop(
        "clear_add_plan_next_run",
        False,
    ):
        return

    keys = [
        "new_plan_type",
        "new_plan_name",
        "new_plan_start",
        "new_plan_end",
        "new_plan_cost",
        "new_plan_location",
        "new_plan_notes",
        "new_plan_protected",
        "new_plan_reason",
    ]

    for key in keys:
        st.session_state.pop(
            key,
            None,
        )


def clear_edit_state():
    """
    Exit the focused Edit Plan / Change Preview
    workflow.
    """

    st.session_state[
        "editing_plan_id"
    ] = None

    st.session_state[
        "pending_plan_change"
    ] = None

    st.session_state.pop(
        "selected_change_alternative",
        None,
    )


# ============================================================
# NORMALIZE SCHEDULE ITEMS
# ============================================================

def itinerary_item_to_schedule(
    plan,
):
    """
    Normalize an itinerary row for the Change Engine.
    """

    item = dict(
        plan
    )

    item[
        "source"
    ] = "itinerary"

    return item


def reservation_to_schedule(
    reservation,
):
    """
    Normalize a reservation row so it can participate
    in schedule-conflict analysis.

    Reservations are visible to the Change Engine,
    but are never automatically moved.
    """

    reservation = dict(
        reservation
    )

    return {
        "id":
            reservation.get(
                "id"
            ),

        "source":
            "reservation",

        "name":
            reservation.get(
                "name",
                "Reservation",
            ),

        "plan_type":
            reservation.get(
                "reservation_type",
                "Reservation",
            ),

        "plan_date":
            reservation.get(
                "reservation_date",
                "",
            ),

        "start_time":
            reservation.get(
                "start_time",
                "",
            ),

        "end_time":
            reservation.get(
                "end_time",
                "",
            ),

        "cost":
            safe_float(
                reservation.get(
                    "cost"
                )
            ),

        "location":
            "",

        "notes":
            "",

        "protected":
            bool(
                reservation.get(
                    "protected",
                    False,
                )
            ),

        "protection_reason":
            reservation.get(
                "protection_reason",
                "",
            ),
    }


def build_other_schedule_items(
    trip_id,
    editing_plan_id,
):
    """
    Build all schedule items except the itinerary
    plan currently being edited.
    """

    plans = get_itinerary_plans(
        trip_id
    )

    reservations = (
        get_trip_reservations(
            trip_id
        )
    )

    items = []

    for plan in plans:

        if (
            plan["id"]
            == editing_plan_id
        ):
            continue

        items.append(
            itinerary_item_to_schedule(
                plan
            )
        )

    for reservation in reservations:

        items.append(
            reservation_to_schedule(
                reservation
            )
        )

    return items


# ============================================================
# DATE SELECTOR
# ============================================================

def show_date_selector(
    trip,
):
    """
    Day picker: one button per trip day with its item count.
    Long trips (more than 10 days) use a dropdown instead.
    """

    trip_dates = get_trip_dates(
        trip
    )

    if not trip_dates:

        st.error(
            "The trip dates are invalid."
        )

        return None

    selected = st.session_state.get(
        "selected_itinerary_date"
    )

    if isinstance(
        selected,
        str,
    ):
        selected = parse_date(
            selected
        )

    if selected not in trip_dates:
        selected = trip_dates[0]

    if len(trip_dates) > 10:

        selected_date = st.selectbox(
            "Trip Day",
            options=trip_dates,
            index=trip_dates.index(selected),
            format_func=format_date,
            key="itinerary_day_selector",
        )

        st.session_state[
            "selected_itinerary_date"
        ] = selected_date

        return selected_date

    counts = {}

    for plan in get_itinerary_plans(trip["id"]):
        counts[str(plan["plan_date"])] = counts.get(str(plan["plan_date"]), 0) + 1

    for reservation in get_trip_reservations(trip["id"]):
        key = str(reservation["reservation_date"])
        counts[key] = counts.get(key, 0) + 1

    columns = st.columns(
        len(trip_dates)
    )

    for index, (column, day) in enumerate(
        zip(columns, trip_dates)
    ):

        count = counts.get(day.isoformat(), 0)

        with column:

            if st.button(
                f"{day.strftime('%a')} {day.day}",
                help=(
                    f"Day {index + 1} · {format_date(day)} · "
                    f"{count} {'item' if count == 1 else 'items'}"
                ),
                type="primary" if day == selected else "secondary",
                use_container_width=True,
                key=f"itinerary_day_{day.isoformat()}",
            ):

                st.session_state[
                    "selected_itinerary_date"
                ] = day

                st.rerun()

    st.session_state[
        "selected_itinerary_date"
    ] = selected

    return selected


# ============================================================
# PLAN CARD
# ============================================================

def show_plan_card(
    plan,
):
    """
    Display one itinerary item as a timeline card.
    """

    plan_id = plan["id"]

    protected = bool(plan["protected"])

    with st.container(
        border=True
    ):

        time_col, body_col, cost_col = st.columns(
            [1.1, 4, 1]
        )

        with time_col:

            st.markdown(
                time_block_html(
                    format_time(plan["start_time"]) if plan["start_time"] else "Anytime",
                    (
                        f"until {format_time(plan['end_time'])}"
                        if plan["end_time"] else ""
                    ),
                    category_color(plan["plan_type"]),
                ),
                unsafe_allow_html=True,
            )

        with body_col:

            chips = category_chip_html(plan["plan_type"] or "Plan")

            if protected:
                chips += pill_html("Protected", "primary", "🔒")

            meta = []

            if plan["location"]:
                meta.append(f"📍 {escape(plan['location'])}")

            if plan["notes"]:
                meta.append(escape(plan["notes"]))

            if protected and plan["protection_reason"]:
                meta.append(f"Reason: {escape(plan['protection_reason'])}")

            st.markdown(
                f'<div class="vm-item-title">{escape(plan["name"])}</div>'
                + chips
                + (
                    f'<div class="vm-item-meta">{" · ".join(meta)}</div>'
                    if meta else ""
                ),
                unsafe_allow_html=True,
            )

        with cost_col:

            st.markdown(
                f'<div class="vm-item-cost">{escape(money(plan["cost"]))}</div>',
                unsafe_allow_html=True,
            )

        action1, action2, action3 = (
            st.columns(3)
        )

        with action1:

            if st.button(
                "Edit",
                icon=":material/edit:",
                key=(
                    f"edit_plan_{plan_id}"
                ),
                use_container_width=True,
            ):

                st.session_state[
                    "editing_plan_id"
                ] = plan_id

                st.session_state[
                    "pending_plan_change"
                ] = None

                st.rerun()

        with action2:

            if bool(
                plan["protected"]
            ):

                if st.button(
                    "Unprotect",
                    icon=":material/lock_open:",
                    key=(
                        f"unprotect_plan_"
                        f"{plan_id}"
                    ),
                    use_container_width=True,
                ):

                    set_itinerary_plan_protected(
                        plan_id,
                        plan["trip_id"],
                        False,
                        "",
                    )

                    st.rerun()

            else:

                if st.button(
                    "Protect",
                    icon=":material/lock:",
                    key=(
                        f"protect_plan_"
                        f"{plan_id}"
                    ),
                    use_container_width=True,
                ):

                    set_itinerary_plan_protected(
                        plan_id,
                        plan["trip_id"],
                        True,
                        (
                            "Protected manually "
                            "by the traveler."
                        ),
                    )

                    st.rerun()

        with action3:

            if bool(
                plan["protected"]
            ):

                st.button(
                    "Remove",
                    icon=":material/delete:",
                    key=(
                        f"remove_protected_"
                        f"{plan_id}"
                    ),
                    disabled=True,
                    help=(
                        "Unprotect this plan "
                        "before removing it."
                    ),
                    use_container_width=True,
                )

            else:

                if st.button(
                    "Remove",
                    icon=":material/delete:",
                    key=(
                        f"remove_plan_{plan_id}"
                    ),
                    use_container_width=True,
                ):

                    deleted = (
                        delete_itinerary_plan(
                            plan_id,
                            plan[
                                "trip_id"
                            ],
                        )
                    )

                    if deleted:
                        st.rerun()

                    else:
                        st.error(
                            "The plan could not "
                            "be removed."
                        )


# ============================================================
# RESERVATION CARD
# ============================================================

def show_reservation_card(
    reservation,
):
    """
    Reservations are displayed in the itinerary,
    but are not edited from this screen.
    """

    protected = bool(reservation["protected"])

    with st.container(
        border=True
    ):

        time_col, body_col, cost_col = st.columns(
            [1.1, 4, 1]
        )

        kind = reservation["reservation_type"] or "Reservation"

        with time_col:

            st.markdown(
                time_block_html(
                    format_time(reservation["start_time"]) if reservation["start_time"] else "Anytime",
                    (
                        f"until {format_time(reservation['end_time'])}"
                        if reservation["end_time"] else ""
                    ),
                    category_color(kind),
                ),
                unsafe_allow_html=True,
            )

        with body_col:

            chips = category_chip_html(kind) + pill_html("Reservation", "planning")

            if protected:
                chips += pill_html("Protected", "primary", "🔒")

            reason = (
                f'<div class="vm-item-meta">Reason: {escape(reservation["protection_reason"])}</div>'
                if protected and reservation["protection_reason"] else ""
            )

            st.markdown(
                f'<div class="vm-item-title">{escape(reservation["name"])}</div>'
                + chips
                + reason
                + '<div class="vm-item-meta">Booked reservations are managed outside the itinerary editor.</div>',
                unsafe_allow_html=True,
            )

        with cost_col:

            st.markdown(
                f'<div class="vm-item-cost">{escape(money(reservation["cost"]))}</div>',
                unsafe_allow_html=True,
            )


# ============================================================
# DAILY SCHEDULE
# ============================================================

def schedule_sort_key(
    item,
):
    """
    Put timed items first in chronological order.
    Untimed items appear afterward.
    """

    start = item.get(
        "start_time"
    )

    if not start:
        return (
            1,
            "99:99",
        )

    return (
        0,
        str(start),
    )


def show_day_schedule(
    trip_id,
    selected_date,
):
    """
    Display itinerary plans and reservations for
    one selected day.
    """

    date_string = (
        selected_date.isoformat()
    )

    plans = (
        get_itinerary_plans_for_date(
            trip_id,
            date_string,
        )
    )

    reservations = [
        reservation
        for reservation
        in get_trip_reservations(
            trip_id
        )
        if str(
            reservation[
                "reservation_date"
            ]
        ) == date_string
    ]

    combined = []

    for plan in plans:

        combined.append(
            {
                "source":
                    "itinerary",

                "data":
                    plan,

                "start_time":
                    plan[
                        "start_time"
                    ],
            }
        )

    for reservation in reservations:

        combined.append(
            {
                "source":
                    "reservation",

                "data":
                    reservation,

                "start_time":
                    reservation[
                        "start_time"
                    ],
            }
        )

    combined.sort(
        key=schedule_sort_key
    )

    day_cost = sum(
        safe_float(item["data"]["cost"])
        for item in combined
    )

    protected_count = sum(
        1 for item in combined
        if bool(item["data"]["protected"])
    )

    summary = (
        f"{len(combined)} {'item' if len(combined) == 1 else 'items'} · "
        f"{money(day_cost)}"
        + (f" · 🔒 {protected_count} protected" if protected_count else "")
    )

    section_header(
        selected_date.strftime("%A, %B ") + str(selected_date.day),
        summary if combined else None,
    )

    if not combined:

        st.info(
            "Nothing is scheduled for this day yet. Add a plan above, "
            "find something in Explore, or ask Voyamesh for ideas.",
            icon=":material/event_available:",
        )

        return

    for item in combined:

        if (
            item[
                "source"
            ]
            == "itinerary"
        ):

            show_plan_card(
                item[
                    "data"
                ]
            )

        else:

            show_reservation_card(
                item[
                    "data"
                ]
            )


# ============================================================
# ADD PLAN
# ============================================================

def show_add_plan(
    trip,
    selected_date,
):
    """
    Add a normal itinerary item.
    """

    trip_id = trip["id"]

    with st.expander(
        "Add a plan to this day",
        icon=":material/add_circle:",
        expanded=False,
    ):

        plan_type = st.selectbox(
            "Type",
            [
                "Activity",
                "Food",
                "Sightseeing",
                "Transportation",
                "Shopping",
                "Relaxation",
                "Other",
            ],
            key="new_plan_type",
        )

        name = st.text_input(
            "Plan Name",
            key="new_plan_name",
            placeholder=(
                "Example: Visit the Colosseum"
            ),
        )

        col1, col2 = (
            st.columns(2)
        )

        with col1:

            start_time = (
                st.time_input(
                    "Start Time",
                    value=time(
                        10,
                        0,
                    ),
                    key="new_plan_start",
                )
            )

        with col2:

            end_time = (
                st.time_input(
                    "End Time",
                    value=time(
                        11,
                        0,
                    ),
                    key="new_plan_end",
                )
            )

        cost = st.number_input(
            "Cost",
            min_value=0.0,
            value=0.0,
            step=5.0,
            key="new_plan_cost",
        )

        location = st.text_input(
            "Location",
            key="new_plan_location",
        )

        notes = st.text_area(
            "Notes",
            key="new_plan_notes",
        )

        protected = st.checkbox(
            "Protect this plan",
            key="new_plan_protected",
            help=(
                "Voyamesh will not automatically "
                "move or replace a protected plan."
            ),
        )

        protection_reason = ""

        if protected:

            protection_reason = (
                st.text_input(
                    "Protection Reason",
                    key="new_plan_reason",
                    placeholder=(
                        "Example: Timed ticket"
                    ),
                )
            )

        if st.button(
            "Add to Itinerary",
            type="primary",
            use_container_width=True,
            key="add_itinerary_plan",
        ):

            if not name.strip():

                st.error(
                    "Enter a plan name."
                )

                return

            if (
                start_time
                and end_time
                and end_time
                <= start_time
            ):

                st.error(
                    "End time must be after "
                    "start time."
                )

                return

            plan = {
                "plan_type":
                    plan_type,

                "name":
                    name.strip(),

                "plan_date":
                    selected_date.isoformat(),

                "start_time":
                    serialize_time(
                        start_time
                    ),

                "end_time":
                    serialize_time(
                        end_time
                    ),

                "cost":
                    float(
                        cost
                    ),

                "location":
                    location.strip(),

                "notes":
                    notes.strip(),

                "protected":
                    bool(
                        protected
                    ),

                "protection_reason":
                    (
                        protection_reason.strip()
                        if protected
                        else ""
                    ),
            }

            create_itinerary_plan(
                trip_id,
                plan,
            )

            st.session_state[
                "clear_add_plan_next_run"
            ] = True

            st.rerun()


# ============================================================
# EDIT PLAN FORM
# ============================================================

def show_edit_plan(
    trip,
    plan,
):
    """
    Focused plan-edit screen.

    Saving this form does NOT immediately update
    SQLite. It creates a Change Preview first.
    """

    section_header(
        "Edit Plan"
    )

    st.caption(
        "Voyamesh will preview the impact before "
        "anything is changed."
    )

    if bool(
        plan["protected"]
    ):

        st.info(
            "This plan is protected. You can still "
            "edit it manually because you are "
            "explicitly approving the change."
        )

    trip_dates = get_trip_dates(
        trip
    )

    original_date = parse_date(
        plan[
            "plan_date"
        ]
    )

    if original_date not in trip_dates:

        original_date = (
            trip_dates[0]
            if trip_dates
            else None
        )

    original_start = (
        parse_time_for_widget(
            plan[
                "start_time"
            ],
            time(
                10,
                0,
            ),
        )
    )

    original_end = (
        parse_time_for_widget(
            plan[
                "end_time"
            ],
            time(
                11,
                0,
            ),
        )
    )

    with st.form(
        f"edit_plan_form_{plan['id']}"
    ):

        plan_type = st.text_input(
            "Type",
            value=(
                plan[
                    "plan_type"
                ]
                or ""
            ),
        )

        name = st.text_input(
            "Plan Name",
            value=(
                plan[
                    "name"
                ]
                or ""
            ),
        )

        plan_date = st.selectbox(
            "Date",
            trip_dates,
            index=(
                trip_dates.index(
                    original_date
                )
                if original_date
                in trip_dates
                else 0
            ),
            format_func=format_date,
        )

        col1, col2 = (
            st.columns(2)
        )

        with col1:

            start_time = (
                st.time_input(
                    "Start Time",
                    value=original_start,
                )
            )

        with col2:

            end_time = (
                st.time_input(
                    "End Time",
                    value=original_end,
                )
            )

        cost = st.number_input(
            "Cost",
            min_value=0.0,
            value=safe_float(
                plan[
                    "cost"
                ]
            ),
            step=5.0,
        )

        location = st.text_input(
            "Location",
            value=(
                plan[
                    "location"
                ]
                or ""
            ),
        )

        notes = st.text_area(
            "Notes",
            value=(
                plan[
                    "notes"
                ]
                or ""
            ),
        )

        protected = st.checkbox(
            "Protected",
            value=bool(
                plan[
                    "protected"
                ]
            ),
        )

        protection_reason = (
            st.text_input(
                "Protection Reason",
                value=(
                    plan[
                        "protection_reason"
                    ]
                    or ""
                ),
                disabled=(
                    not protected
                ),
            )
        )

        col_back, col_preview = (
            st.columns(2)
        )

        with col_back:

            cancel = (
                st.form_submit_button(
                    "Cancel",
                    use_container_width=True,
                )
            )

        with col_preview:

            preview = (
                st.form_submit_button(
                    "Preview Changes",
                    type="primary",
                    use_container_width=True,
                )
            )

    if cancel:

        clear_edit_state()

        st.rerun()

    if not preview:
        return

    if not name.strip():

        st.error(
            "Enter a plan name."
        )

        return

    if (
        start_time
        and end_time
        and end_time
        <= start_time
    ):

        st.error(
            "End time must be after start time."
        )

        return

    proposed = {
        "id":
            plan[
                "id"
            ],

        "trip_id":
            plan[
                "trip_id"
            ],

        "plan_type":
            plan_type.strip(),

        "name":
            name.strip(),

        "plan_date":
            plan_date.isoformat(),

        "start_time":
            serialize_time(
                start_time
            ),

        "end_time":
            serialize_time(
                end_time
            ),

        "cost":
            float(
                cost
            ),

        "location":
            location.strip(),

        "notes":
            notes.strip(),

        "protected":
            bool(
                protected
            ),

        "protection_reason":
            (
                protection_reason.strip()
                if protected
                else ""
            ),
    }

    reservations = (
        get_trip_reservations(
            trip[
                "id"
            ]
        )
    )

    plans = get_itinerary_plans(
        trip[
            "id"
        ]
    )

    budget = calculate_budget(
        trip,
        reservations,
        plans,
    )

    other_items = (
        build_other_schedule_items(
            trip[
                "id"
            ],
            plan[
                "id"
            ],
        )
    )

    custom_rules = build_trip_rules(
        trip
    )

    analysis = analyze_plan_change(
        dict(
            plan
        ),
        proposed,
        other_items,
        budget[
            "remaining"
        ],
        custom_rules=custom_rules,

    )

    if not analysis[
        "has_changes"
    ]:

        st.info(
            "No changes were detected."
        )

        return

    st.session_state[
        "pending_plan_change"
    ] = {
        "original":
            dict(
                plan
            ),

        "proposed":
            proposed,

        "analysis":
            analysis,
    }

    st.rerun()


# ============================================================
# CHANGE PREVIEW HELPERS
# ============================================================

def show_field_changes(
    changes,
):
    st.subheader(
        "What Changed"
    )

    if not changes:

        st.write(
            "No field changes."
        )

        return

    labels = {
        "name":
            "Name",

        "plan_type":
            "Type",

        "plan_date":
            "Date",

        "start_time":
            "Start Time",

        "end_time":
            "End Time",

        "cost":
            "Cost",

        "location":
            "Location",

        "notes":
            "Notes",

        "protected":
            "Protected",
    }

    for change in changes:

        field = change[
            "field"
        ]

        old_value = change[
            "old"
        ]

        new_value = change[
            "new"
        ]

        if field in [
            "start_time",
            "end_time",
        ]:

            old_value = (
                format_time(
                    old_value
                )
            )

            new_value = (
                format_time(
                    new_value
                )
            )

        elif field == "cost":

            old_value = money(
                old_value
            )

            new_value = money(
                new_value
            )

        elif field == "protected":

            old_value = (
                "Protected"
                if old_value
                else "Flexible"
            )

            new_value = (
                "Protected"
                if new_value
                else "Flexible"
            )

        st.write(
            f"**{labels.get(field, field)}:** "
            f"{old_value} → {new_value}"
        )


def show_affected_plans(
    affected_plans,
):
    st.subheader(
        "Affected Plans"
    )

    if not affected_plans:

        st.success(
            "No other saved plans are affected "
            "by this schedule change."
        )

        return

    for item in affected_plans:

        with st.container(
            border=True
        ):

            source_label = (
                "Reservation"
                if item.get(
                    "source"
                )
                == "reservation"
                else "Itinerary Plan"
            )

            protected = bool(
                item.get(
                    "protected",
                    False,
                )
            )

            title = (
                f"🔒 {plan_name(item)}"
                if protected
                else plan_name(
                    item
                )
            )

            st.markdown(
                f"**{title}**"
            )

            st.caption(
                f"{source_label} • "
                f"{format_time(item.get('start_time'))}"
                " – "
                f"{format_time(item.get('end_time'))}"
            )

            if protected:

                st.warning(
                    "Protected — Voyamesh will not "
                    "automatically move this plan."
                )


def show_impact(
    analysis,
):
    st.subheader(
        "Impact"
    )

    for explanation in analysis[
        "impact_explanation"
    ]:

        st.write(
            f"• {explanation}"
        )

    for warning in analysis[
        "warnings"
    ]:

        st.warning(
            warning
        )


# ============================================================
# ALTERNATIVE SELECTOR
# ============================================================

def select_alternative(
    analysis,
):
    """
    Allow the user to choose how the connected
    change should be handled.

    Returns the selected alternative dictionary or
    None for the original proposal.
    """

    alternatives = analysis[
        "alternatives"
    ]

    st.subheader(
        "Choose How to Handle the Change"
    )

    options = [
        "Apply only my proposed change"
    ]

    alternative_lookup = {
        "Apply only my proposed change":
            None
    }

    for index, alternative in enumerate(
        alternatives
    ):

        label = (
            f"{index + 1}. "
            f"{alternative['title']}"
        )

        options.append(
            label
        )

        alternative_lookup[
            label
        ] = alternative

    selected_label = st.radio(
        "Change Option",
        options,
        key=(
            "selected_change_"
            "alternative"
        ),
    )

    selected = (
        alternative_lookup[
            selected_label
        ]
    )

    if selected:

        st.info(
            selected[
                "description"
            ]
        )

    else:

        st.caption(
            "Only the plan you edited will be "
            "changed. Connected plans will stay "
            "where they are."
        )

    return selected


# ============================================================
# FINAL PROPOSAL
# ============================================================

def show_final_proposal(
    primary_plan,
    connected_changes,
):
    st.subheader(
        "Final Preview"
    )

    with st.container(
        border=True
    ):

        st.markdown(
            f"**{primary_plan['name']}**"
        )

        st.write(
            f"{format_date(primary_plan['plan_date'])}"
        )

        st.write(
            f"{format_time(primary_plan['start_time'])}"
            " – "
            f"{format_time(primary_plan['end_time'])}"
        )

        st.write(
            f"Cost: "
            f"{money(primary_plan['cost'])}"
        )

        if bool(
            primary_plan.get(
                "protected",
                False,
            )
        ):

            st.write(
                "🔒 Protected"
            )

    if connected_changes:

        st.write(
            "**Connected adjustments:**"
        )

        for change in connected_changes:

            original = (
                change[
                    "original"
                ]
            )

            proposed = (
                change[
                    "proposed"
                ]
            )

            st.write(
                f"• {original['name']}: "
                f"{format_time(original['start_time'])}"
                "–"
                f"{format_time(original['end_time'])}"
                " → "
                f"{format_time(proposed['start_time'])}"
                "–"
                f"{format_time(proposed['end_time'])}"
            )


# ============================================================
# CHANGE SUMMARY
# ============================================================

def build_change_summary(
    original,
    primary,
    connected_changes,
):
    """
    Create a concise history description.
    """

    if connected_changes:

        return (
            f"Updated {original['name']} and "
            f"adjusted "
            f"{len(connected_changes)} connected "
            f"{'plan' if len(connected_changes) == 1 else 'plans'}."
        )

    return (
        f"Updated {original['name']}."
    )


# ============================================================
# CHANGE PREVIEW SCREEN
# ============================================================

def show_change_preview(
    trip,
    pending,
):
    """
    User-facing Preview → Approval → Apply flow.
    """

    original = pending[
        "original"
    ]

    proposed = pending[
        "proposed"
    ]

    analysis = pending[
        "analysis"
    ]

    section_header(
        "Change Preview"
    )

    st.write(
        "Review what changes, what is affected, "
        "and how Voyamesh should handle connected "
        "plans before applying anything."
    )

    itinerary_rules = analysis.get(
        "itinerary_rules",
        {},
    )

    with st.expander(
        "Trip Rules Used",
        expanded=False,
    ):
        overlap_text = (
            "On"
            if itinerary_rules.get(
                "no_overlap",
                False,
            )
            else "Off"
        )

        st.write(
            f"**Prevent overlaps:** {overlap_text}"
        )

        st.write(
            "**Maximum activities per day:** "
            f"{itinerary_rules.get('max_daily_activities', 'Not set')}"
        )

        st.write(
            "**Free time between activities:** "
            f"{safe_float(itinerary_rules.get('keep_free_time_hours')):.1f} hours"
        )

        st.write(
            "**Minimum budget reserve:** "
            f"{money(itinerary_rules.get('budget_limit', 0))}"
        )

    st.divider()

    show_field_changes(
        analysis[
            "changes"
        ]
    )

    st.divider()

    show_affected_plans(
        analysis[
            "affected_plans"
        ]
    )

    st.divider()

    show_impact(
        analysis
    )

    st.divider()

    selected_alternative = (
        select_alternative(
            analysis
        )
    )

    proposal = (
        build_alternative_proposal(
            original,
            proposed,
            selected_alternative,
            analysis[
                "affected_plans"
            ],
        )
    )

    if proposal.get(
        "error"
    ):

        st.error(
            proposal[
                "error"
            ]
        )

        return

    primary_plan = proposal[
        "primary_plan"
    ]

    connected_changes = proposal[
        "connected_changes"
    ]

    st.divider()

    show_final_proposal(
        primary_plan,
        connected_changes,
    )

    # --------------------------------------------------------
    # SECOND VALIDATION
    # --------------------------------------------------------

    other_items = (
        build_other_schedule_items(
            trip[
                "id"
            ],
            original[
                "id"
            ],
        )
    )

    validation = (
        validate_change_set(
            primary_plan,
            connected_changes,
            other_items,
        )
    )

    if validation[
        "is_clean"
    ]:

        st.success(
            "The final schedule has no detected "
            "time conflicts."
        )

    else:

        for warning in validation[
            "warnings"
        ]:

            st.warning(
                warning
            )

    if (
        validation[
            "primary_conflicts"
        ]
    ):

        with st.expander(
            "View remaining conflicts"
        ):

            for conflict in (
                validation[
                    "primary_conflicts"
                ]
            ):

                protection = (
                    " — Protected"
                    if conflict.get(
                        "protected",
                        False,
                    )
                    else ""
                )

                st.write(
                    f"• {plan_name(conflict)}"
                    f"{protection}"
                )

    # --------------------------------------------------------
    # APPROVAL
    # --------------------------------------------------------

    st.divider()

    st.info(
        "Nothing changes until you click "
        "Apply Changes."
    )

    col1, col2 = (
        st.columns(2)
    )

    with col1:

        if st.button(
            "Back to Edit",
            use_container_width=True,
            key="change_preview_back",
        ):

            st.session_state[
                "pending_plan_change"
            ] = None

            st.rerun()

    with col2:

        if st.button(
            "Apply Changes",
            type="primary",
            use_container_width=True,
            key="apply_plan_changes",
        ):

            summary = (
                build_change_summary(
                    original,
                    primary_plan,
                    connected_changes,
                )
            )

            try:

                apply_itinerary_change_set(
                    trip[
                        "id"
                    ],
                    original,
                    primary_plan,
                    connected_changes,
                    summary,
                )

            except Exception as error:

                st.error(
                    "The change could not be "
                    f"applied. {error}"
                )

                return

            selected_date = (
                parse_date(
                    primary_plan[
                        "plan_date"
                    ]
                )
            )

            clear_edit_state()

            if selected_date:

                st.session_state[
                    "selected_itinerary_date"
                ] = selected_date

            st.success(
                "Changes applied."
            )

            celebrate()

            st.rerun()


# ============================================================
# MAIN ITINERARY
# ============================================================

def show_itinerary(
    trip,
):
    """
    Main itinerary view.

    Supports:
        day-by-day schedule
        reservations
        add plan
        protect/unprotect
        remove
        focused editing
        change analysis
        alternatives
        preview
        atomic apply/history
    """

    initialize_itinerary_state(
        trip
    )

    # Must run before Add Plan widgets exist.
    clear_add_plan_widgets_if_needed()

    trip_id = trip[
        "id"
    ]

    # --------------------------------------------------------
    # PENDING CHANGE PREVIEW
    # --------------------------------------------------------

    pending = (
        st.session_state.get(
            "pending_plan_change"
        )
    )

    if pending:

        show_change_preview(
            trip,
            pending,
        )

        return

    # --------------------------------------------------------
    # FOCUSED EDIT SCREEN
    # --------------------------------------------------------

    editing_plan_id = (
        st.session_state.get(
            "editing_plan_id"
        )
    )

    if editing_plan_id:

        plan = get_itinerary_plan(
            editing_plan_id,
            trip_id,
        )

        if plan is None:

            st.error(
                "This itinerary plan could not "
                "be found."
            )

            clear_edit_state()

            return

        show_edit_plan(
            trip,
            plan,
        )

        return

    # --------------------------------------------------------
    # NORMAL ITINERARY SCREEN
    # --------------------------------------------------------

    section_header(
        "Itinerary",
        "Build your trip day by day. Protected plans stay fixed "
        "when Voyamesh suggests connected changes.",
    )

    selected_date = (
        show_date_selector(
            trip
        )
    )

    if selected_date is None:
        return

    st.write("")

    show_add_plan(
        trip,
        selected_date,
    )

    st.write("")

    show_day_schedule(
        trip_id,
        selected_date,
    )