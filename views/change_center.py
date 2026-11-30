import json
from datetime import datetime

import streamlit as st

from ui_components import section_header

from database import (
    get_itinerary_plans,
    get_trip_change_history,
    get_trip_reservations,
    undo_itinerary_change,
)

from services.change_service import (
    times_overlap,
)


# ============================================================
# BASIC HELPERS
# ============================================================

def safe_json(value, default=None):
    """
    Safely convert stored JSON into Python data.
    """

    if default is None:
        default = []

    if value is None:
        return default

    if isinstance(
        value,
        (dict, list),
    ):
        return value

    try:
        return json.loads(
            value
        )

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        return default


def safe_float(value):
    try:
        return float(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0.0


def format_money(value):
    return (
        f"${safe_float(value):,.2f}"
    )


def format_date(value):
    if not value:
        return ""

    value = str(value)

    try:
        parsed = datetime.strptime(
            value,
            "%Y-%m-%d",
        )

        return parsed.strftime(
            "%a, %b %d"
        )

    except ValueError:
        return value


def format_time(value):
    if not value:
        return ""

    value = str(value)

    for time_format in [
        "%H:%M",
        "%H:%M:%S",
    ]:

        try:
            parsed = datetime.strptime(
                value,
                time_format,
            )

            return parsed.strftime(
                "%I:%M %p"
            ).lstrip("0")

        except ValueError:
            continue

    return value


def format_timestamp(value):
    if not value:
        return ""

    value = str(value)

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
    ]

    for timestamp_format in formats:

        try:
            parsed = datetime.strptime(
                value,
                timestamp_format,
            )

            return parsed.strftime(
                "%b %d, %Y at %I:%M %p"
            ).replace(
                " 0",
                " ",
            )

        except ValueError:
            continue

    return value


def item_name(item):
    return str(
        item.get(
            "name",
            "Plan",
        )
        or "Plan"
    )


# ============================================================
# CURRENT SCHEDULE
# ============================================================

def build_current_schedule(
    trip_id,
):
    """
    Combine itinerary plans and reservations into
    one normalized schedule.

    Reservations participate in conflict detection
    but are not automatically modified.
    """

    plans = get_itinerary_plans(
        trip_id
    )

    reservations = (
        get_trip_reservations(
            trip_id
        )
    )

    schedule = []

    for plan in plans:

        plan = dict(
            plan
        )

        schedule.append(
            {
                "id":
                    plan.get(
                        "id"
                    ),

                "source":
                    "itinerary",

                "name":
                    plan.get(
                        "name",
                        "Plan",
                    ),

                "plan_type":
                    plan.get(
                        "plan_type",
                        "Plan",
                    ),

                "plan_date":
                    plan.get(
                        "plan_date",
                        "",
                    ),

                "start_time":
                    plan.get(
                        "start_time",
                        "",
                    ),

                "end_time":
                    plan.get(
                        "end_time",
                        "",
                    ),

                "cost":
                    safe_float(
                        plan.get(
                            "cost"
                        )
                    ),

                "protected":
                    bool(
                        plan.get(
                            "protected",
                            False,
                        )
                    ),

                "protection_reason":
                    plan.get(
                        "protection_reason",
                        "",
                    ),
            }
        )

    for reservation in reservations:

        reservation = dict(
            reservation
        )

        schedule.append(
            {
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
        )

    return schedule


# ============================================================
# CURRENT CONFLICT DETECTION
# ============================================================

def find_current_conflicts(
    schedule,
):
    """
    Find current same-day time overlaps.

    Each pair is checked only once.
    """

    conflicts = []

    for first_index in range(
        len(schedule)
    ):

        first = schedule[
            first_index
        ]

        if (
            not first.get(
                "plan_date"
            )
            or not first.get(
                "start_time"
            )
            or not first.get(
                "end_time"
            )
        ):
            continue

        for second_index in range(
            first_index + 1,
            len(schedule),
        ):

            second = schedule[
                second_index
            ]

            if (
                str(
                    first.get(
                        "plan_date"
                    )
                )
                != str(
                    second.get(
                        "plan_date"
                    )
                )
            ):
                continue

            if (
                not second.get(
                    "start_time"
                )
                or not second.get(
                    "end_time"
                )
            ):
                continue

            if times_overlap(
                first.get(
                    "start_time"
                ),
                first.get(
                    "end_time"
                ),
                second.get(
                    "start_time"
                ),
                second.get(
                    "end_time"
                ),
            ):

                conflicts.append(
                    {
                        "first":
                            first,

                        "second":
                            second,

                        "has_protected":
                            (
                                bool(
                                    first.get(
                                        "protected"
                                    )
                                )
                                or bool(
                                    second.get(
                                        "protected"
                                    )
                                )
                            ),
                    }
                )

    return conflicts


# ============================================================
# NEEDS ATTENTION
# ============================================================

def show_needs_attention(
    trip_id,
):
    """
    Show unresolved problems in the current saved
    schedule.
    """

    st.subheader(
        "Needs Attention"
    )

    st.caption(
        "Current schedule issues that may need "
        "your review."
    )

    schedule = build_current_schedule(
        trip_id
    )

    conflicts = (
        find_current_conflicts(
            schedule
        )
    )

    if not conflicts:

        st.success(
            "No current schedule conflicts "
            "were detected."
        )

        return

    st.warning(
        f"{len(conflicts)} current "
        f"{'schedule conflict needs' if len(conflicts) == 1 else 'schedule conflicts need'} "
        "attention."
    )

    for index, conflict in enumerate(
        conflicts,
        start=1,
    ):

        first = conflict[
            "first"
        ]

        second = conflict[
            "second"
        ]

        with st.container(
            border=True
        ):

            st.markdown(
                f"### Conflict {index}"
            )

            st.write(
                f"**{format_date(first['plan_date'])}**"
            )

            # --------------------------------------------
            # FIRST PLAN
            # --------------------------------------------

            first_lock = (
                "🔒 "
                if first[
                    "protected"
                ]
                else ""
            )

            st.markdown(
                f"**{first_lock}"
                f"{item_name(first)}**"
            )

            st.caption(
                f"{first['plan_type']} • "
                f"{format_time(first['start_time'])}"
                " – "
                f"{format_time(first['end_time'])}"
            )

            # --------------------------------------------
            # SECOND PLAN
            # --------------------------------------------

            second_lock = (
                "🔒 "
                if second[
                    "protected"
                ]
                else ""
            )

            st.markdown(
                f"**{second_lock}"
                f"{item_name(second)}**"
            )

            st.caption(
                f"{second['plan_type']} • "
                f"{format_time(second['start_time'])}"
                " – "
                f"{format_time(second['end_time'])}"
            )

            # --------------------------------------------
            # PROTECTION INFORMATION
            # --------------------------------------------

            if conflict[
                "has_protected"
            ]:

                st.warning(
                    "At least one of these plans "
                    "is protected. Voyamesh should "
                    "not automatically move the "
                    "protected plan."
                )

                if (
                    first[
                        "protected"
                    ]
                    and first.get(
                        "protection_reason"
                    )
                ):

                    st.caption(
                        f"{item_name(first)}: "
                        f"{first['protection_reason']}"
                    )

                if (
                    second[
                        "protected"
                    ]
                    and second.get(
                        "protection_reason"
                    )
                ):

                    st.caption(
                        f"{item_name(second)}: "
                        f"{second['protection_reason']}"
                    )

            else:

                st.info(
                    "Both plans are currently "
                    "flexible. You can edit one "
                    "from the Itinerary."
                )


# ============================================================
# HISTORY SNAPSHOT HELPERS
# ============================================================

def normalize_snapshots(
    value,
):
    """
    History normally stores lists of itinerary
    snapshots. This helper also accepts a single
    dictionary so the UI remains defensive.
    """

    parsed = safe_json(
        value,
        [],
    )

    if isinstance(
        parsed,
        dict,
    ):
        return [
            parsed
        ]

    if isinstance(
        parsed,
        list,
    ):
        return parsed

    return []


def snapshot_lookup(
    snapshots,
):
    """
    Build a lookup by itinerary plan ID.
    """

    lookup = {}

    for snapshot in snapshots:

        if not isinstance(
            snapshot,
            dict,
        ):
            continue

        plan_id = snapshot.get(
            "id"
        )

        if plan_id is not None:

            lookup[
                str(plan_id)
            ] = snapshot

    return lookup


def display_snapshot(
    snapshot,
    heading=None,
):
    """
    Display one saved itinerary snapshot.
    """

    if heading:

        st.markdown(
            f"**{heading}**"
        )

    st.write(
        snapshot.get(
            "name",
            "Plan",
        )
    )

    details = []

    if snapshot.get(
        "plan_date"
    ):

        details.append(
            format_date(
                snapshot[
                    "plan_date"
                ]
            )
        )

    if (
        snapshot.get(
            "start_time"
        )
        and snapshot.get(
            "end_time"
        )
    ):

        details.append(
            f"{format_time(snapshot['start_time'])}"
            " – "
            f"{format_time(snapshot['end_time'])}"
        )

    elif snapshot.get(
        "start_time"
    ):

        details.append(
            format_time(
                snapshot[
                    "start_time"
                ]
            )
        )

    if details:

        st.caption(
            " • ".join(
                details
            )
        )

    st.write(
        "Cost: "
        f"{format_money(snapshot.get('cost'))}"
    )

    if snapshot.get(
        "location"
    ):

        st.write(
            "Location: "
            f"{snapshot['location']}"
        )

    if bool(
        snapshot.get(
            "protected",
            False,
        )
    ):

        st.write(
            "🔒 Protected"
        )


# ============================================================
# HISTORY DETAILS
# ============================================================

def show_history_details(
    history_item,
):
    """
    Show before/after information for a saved
    change transaction.
    """

    before = normalize_snapshots(
        history_item[
            "before_data"
        ]
    )

    after = normalize_snapshots(
        history_item[
            "after_data"
        ]
    )

    if (
        not before
        and not after
    ):

        st.info(
            "Detailed snapshots are not available "
            "for this change."
        )

        return

    before_lookup = (
        snapshot_lookup(
            before
        )
    )

    after_lookup = (
        snapshot_lookup(
            after
        )
    )

    ordered_ids = []

    for snapshot in before:

        plan_id = snapshot.get(
            "id"
        )

        if (
            plan_id is not None
            and str(plan_id)
            not in ordered_ids
        ):

            ordered_ids.append(
                str(plan_id)
            )

    for snapshot in after:

        plan_id = snapshot.get(
            "id"
        )

        if (
            plan_id is not None
            and str(plan_id)
            not in ordered_ids
        ):

            ordered_ids.append(
                str(plan_id)
            )

    for index, plan_id in enumerate(
        ordered_ids
    ):

        old = before_lookup.get(
            plan_id
        )

        new = after_lookup.get(
            plan_id
        )

        if index > 0:

            st.divider()

        if old and new:

            st.markdown(
                f"#### {new.get('name') or old.get('name') or 'Plan'}"
            )

            col1, col2 = (
                st.columns(2)
            )

            with col1:

                display_snapshot(
                    old,
                    "Before",
                )

            with col2:

                display_snapshot(
                    new,
                    "After",
                )

        elif old:

            display_snapshot(
                old,
                "Before",
            )

        elif new:

            display_snapshot(
                new,
                "After",
            )


# ============================================================
# RECENT CHANGES
# ============================================================

def show_recent_changes(
    trip_id,
    history,
):
    """
    Show active history and expose Undo only on the
    newest active change.

    database.py independently enforces this rule,
    so the UI and persistence layer agree.
    """

    st.subheader(
        "Recent Changes"
    )

    st.caption(
        "Changes applied through Voyamesh's "
        "Change Preview."
    )

    active_history = [
        item
        for item in history
        if not bool(
            item[
                "undone"
            ]
        )
    ]

    if not active_history:

        st.info(
            "No active itinerary changes are "
            "recorded yet."
        )

        return

    # database.py returns newest first.
    newest_active_id = (
        active_history[0][
            "id"
        ]
    )

    for item in active_history:

        with st.container(
            border=True
        ):

            st.markdown(
                f"### {item['summary']}"
            )

            st.caption(
                format_timestamp(
                    item[
                        "created_at"
                    ]
                )
            )

            action_type = (
                item[
                    "action_type"
                ]
                or "itinerary_change"
            )

            st.write(
                "**Action:** "
                f"{action_type.replace('_', ' ').title()}"
            )

            with st.expander(
                "View Details"
            ):

                show_history_details(
                    item
                )

            if (
                item[
                    "id"
                ]
                == newest_active_id
            ):

                st.caption(
                    "The newest active change can "
                    "be undone."
                )

                if st.button(
                    "Undo Change",
                    key=(
                        "undo_change_"
                        f"{item['id']}"
                    ),
                    use_container_width=True,
                ):

                    try:

                        result = (
                            undo_itinerary_change(
                                item[
                                    "id"
                                ],
                                trip_id,
                            )
                        )

                    except Exception as error:

                        st.error(
                            "The change could not "
                            f"be undone. {error}"
                        )

                        return

                    if result:

                        st.success(
                            "The change was undone."
                        )

                        st.rerun()

                    else:

                        st.error(
                            "The change could not "
                            "be undone. Only the "
                            "newest active change "
                            "can be reversed."
                        )

            else:

                st.caption(
                    "Undo the newer changes first "
                    "to return to this point."
                )


# ============================================================
# RESOLVED CHANGES
# ============================================================

def show_resolved_changes(
    history,
):
    """
    In the current implementation, resolved history
    consists of changes that have been undone.
    """

    st.subheader(
        "Resolved Changes"
    )

    resolved = [
        item
        for item in history
        if bool(
            item[
                "undone"
            ]
        )
    ]

    if not resolved:

        st.info(
            "No changes have been undone yet."
        )

        return

    for item in resolved:

        with st.container(
            border=True
        ):

            st.markdown(
                f"### {item['summary']}"
            )

            st.success(
                "Undone"
            )

            st.caption(
                "Originally applied: "
                f"{format_timestamp(item['created_at'])}"
            )

            if item[
                "undone_at"
            ]:

                st.caption(
                    "Undone: "
                    f"{format_timestamp(item['undone_at'])}"
                )

            with st.expander(
                "View Original Change"
            ):

                show_history_details(
                    item
                )


# ============================================================
# PROTECTED PLAN SUMMARY
# ============================================================

def show_protected_summary(
    trip_id,
):
    """
    Give the Change Center quick context about plans
    that cannot be automatically moved.
    """

    plans = get_itinerary_plans(
        trip_id
    )

    reservations = (
        get_trip_reservations(
            trip_id
        )
    )

    protected = []

    for plan in plans:

        if bool(
            plan[
                "protected"
            ]
        ):

            protected.append(
                {
                    "name":
                        plan[
                            "name"
                        ],

                    "type":
                        plan[
                            "plan_type"
                        ]
                        or "Plan",

                    "date":
                        plan[
                            "plan_date"
                        ],

                    "reason":
                        plan[
                            "protection_reason"
                        ],
                }
            )

    for reservation in reservations:

        if bool(
            reservation[
                "protected"
            ]
        ):

            protected.append(
                {
                    "name":
                        reservation[
                            "name"
                        ],

                    "type":
                        reservation[
                            "reservation_type"
                        ]
                        or "Reservation",

                    "date":
                        reservation[
                            "reservation_date"
                        ],

                    "reason":
                        reservation[
                            "protection_reason"
                        ],
                }
            )

    st.subheader(
        "Protected Plans"
    )

    st.caption(
        "Protected plans can still show conflicts, "
        "but Voyamesh will not automatically move "
        "them."
    )

    if not protected:

        st.info(
            "No plans are currently protected."
        )

        return

    for item in protected:

        with st.container(
            border=True
        ):

            st.markdown(
                f"**🔒 {item['name']}**"
            )

            st.caption(
                f"{item['type']} • "
                f"{format_date(item['date'])}"
            )

            if item[
                "reason"
            ]:

                st.write(
                    "Reason: "
                    f"{item['reason']}"
                )


# ============================================================
# MAIN CHANGE CENTER
# ============================================================

def show_change_center(
    trip,
):
    """
    Main Change Center.

    Current responsibilities:
        1. Find unresolved time conflicts.
        2. Surface protected-plan constraints.
        3. Show atomic itinerary change history.
        4. Undo the newest active change.
        5. Show undone changes as resolved.
    """

    trip_id = trip[
        "id"
    ]

    history = (
        get_trip_change_history(
            trip_id,
            include_undone=True,
        )
    )

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    section_header(
        "Change Center",
        "Schedule issues, protected plans, and your change history. "
        "Voyamesh previews every change before applying it, and the "
        "newest change can always be undone.",
    )

    schedule = build_current_schedule(
        trip_id
    )

    conflicts = find_current_conflicts(
        schedule
    )

    protected_count = sum(
        1 for item in schedule
        if bool(item.get("protected"))
    )

    active_count = sum(
        1 for item in history
        if not bool(item["undone"])
    )

    undone_count = len(history) - active_count

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Needs Attention", len(conflicts))

    with col2:
        st.metric("Protected", protected_count)

    with col3:
        st.metric("Applied Changes", active_count)

    with col4:
        st.metric("Undone", undone_count)

    st.write("")

    attention_tab, recent_tab, protected_tab, resolved_tab = st.tabs(
        [
            f"Needs Attention ({len(conflicts)})",
            f"Recent Changes ({active_count})",
            f"Protected ({protected_count})",
            f"Resolved ({undone_count})",
        ]
    )

    with attention_tab:
        show_needs_attention(
            trip_id
        )

    with recent_tab:
        show_recent_changes(
            trip_id,
            history,
        )

    with protected_tab:
        show_protected_summary(
            trip_id
        )

    with resolved_tab:
        show_resolved_changes(
            history
        )
