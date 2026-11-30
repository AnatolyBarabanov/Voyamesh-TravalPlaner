from datetime import date, datetime, timedelta

import streamlit as st

from motion import celebrate

from database import (
    create_reservation,
    create_trip,
    get_destinations,
)

from models import Trip

from ui_components import (
    page_header,
    stepper_html,
)


# ============================================================
# CONSTANTS
# ============================================================

TOTAL_STEPS = 5

CHOOSE_DESTINATION = "Choose a destination…"
OTHER_DESTINATION = "Other (type it below)"

STEP_LABELS = [
    "Basics",
    "Budget",
    "Preferences",
    "Reservations",
    "Review",
]

INTEREST_OPTIONS = [
    "Food",
    "History",
    "Museums",
    "Nature",
    "Shopping",
    "Nightlife",
    "Art",
    "Architecture",
    "Adventure",
    "Relaxation",
    "Family",
    "Local Culture",
]

PRIORITY_OPTIONS = [
    "Budget",
    "Comfort",
    "Convenience",
    "Food",
    "Activities",
    "Sightseeing",
    "Relaxation",
    "Local Experiences",
]

RESERVATION_TYPES = [
    "Flight",
    "Hotel",
    "Restaurant",
    "Transportation",
    "Activity",
    "Other",
]


# ============================================================
# BASIC HELPERS
# ============================================================

def safe_float(value):
    try:
        return float(value or 0)

    except (ValueError, TypeError):
        return 0.0


def safe_int(value, default=1):
    try:
        return int(value)

    except (ValueError, TypeError):
        return default


def money(value):
    return f"${safe_float(value):,.2f}"


def format_date(value):
    if not value:
        return ""

    if isinstance(value, datetime):
        value = value.date()

    if isinstance(value, date):
        return value.strftime("%b %d, %Y")

    try:
        parsed = datetime.strptime(
            str(value),
            "%Y-%m-%d",
        )

        return parsed.strftime("%b %d, %Y")

    except (ValueError, TypeError):
        return str(value)


def format_time(value):
    if not value:
        return ""

    if hasattr(value, "strftime"):
        return value.strftime(
            "%I:%M %p"
        ).lstrip("0")

    try:
        parsed = datetime.strptime(
            str(value),
            "%H:%M",
        )

        return parsed.strftime(
            "%I:%M %p"
        ).lstrip("0")

    except (ValueError, TypeError):
        return str(value)


def serialize_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat()

    if isinstance(value, date):
        return value.isoformat()

    return str(value or "")


def serialize_time(value):
    if value is None:
        return ""

    if hasattr(value, "strftime"):
        return value.strftime("%H:%M")

    return str(value)


# ============================================================
# SESSION STATE
# ============================================================

def initialize_create_trip_state():
    if "create_step" not in st.session_state:
        st.session_state[
            "create_step"
        ] = 1

    if "trip_form" not in st.session_state:
        st.session_state[
            "trip_form"
        ] = {}

    if (
        "temporary_reservations"
        not in st.session_state
    ):
        st.session_state[
            "temporary_reservations"
        ] = []


def clear_reservation_widgets_if_needed():
    """
    Streamlit widgets cannot safely have their
    session-state values changed after the widgets
    are created in the same run.

    We therefore set a flag after adding a
    reservation, rerun, and clear the widget keys
    at the beginning of the next run.
    """

    if not st.session_state.pop(
        "clear_reservation_next_run",
        False,
    ):
        return

    keys = [
        "temp_reservation_type",
        "temp_reservation_name",
        "temp_reservation_date",
        "temp_reservation_start",
        "temp_reservation_end",
        "temp_reservation_cost",
        "temp_reservation_protected",
        "temp_reservation_reason",
    ]

    for key in keys:
        st.session_state.pop(
            key,
            None,
        )


def reset_create_trip():
    st.session_state[
        "create_step"
    ] = 1

    st.session_state[
        "trip_form"
    ] = {}

    st.session_state[
        "temporary_reservations"
    ] = []

    st.session_state.pop(
        "clear_reservation_next_run",
        None,
    )


# ============================================================
# NAVIGATION
# ============================================================

def next_step():
    st.session_state[
        "create_step"
    ] = min(
        st.session_state[
            "create_step"
        ] + 1,
        TOTAL_STEPS,
    )

    st.rerun()


def previous_step():
    st.session_state[
        "create_step"
    ] = max(
        st.session_state[
            "create_step"
        ] - 1,
        1,
    )

    st.rerun()


def show_step_header(
    step,
    title,
    description,
):
    page_header(
        "Create a New Trip",
        "Let's start planning your next journey.",
    )

    st.markdown(
        stepper_html(
            STEP_LABELS,
            step,
        ),
        unsafe_allow_html=True,
    )

    st.markdown(
        f"### {title}"
    )

    st.caption(description)


# ============================================================
# STEP 1 — TRIP BASICS
# ============================================================

def show_step_one():
    form = st.session_state[
        "trip_form"
    ]

    show_step_header(
        1,
        "Create Your Trip",
        (
            "Start with the basic details. "
            "You can continue organizing the trip "
            "after it is created."
        ),
    )

    default_start = (
        date.today()
        + timedelta(days=30)
    )

    default_end = (
        default_start
        + timedelta(days=5)
    )

    with st.form(
        "create_trip_step_1"
    ):
        trip_name = st.text_input(
            "Trip Name",
            value=form.get(
                "trip_name",
                "",
            ),
            placeholder=(
                "Example: Summer in Rome"
            ),
        )

        # Destinations with activities in the Voyamesh catalog,
        # plus "Other" for anywhere else (typed below).
        known_destinations = get_destinations()
        saved_destination = form.get("destination", "") or ""

        destination_options = (
            [CHOOSE_DESTINATION]
            + known_destinations
            + [OTHER_DESTINATION]
        )

        if saved_destination in known_destinations:
            default_index = destination_options.index(saved_destination)
        elif saved_destination:
            default_index = len(destination_options) - 1
        else:
            default_index = 0

        chosen_destination = st.selectbox(
            "Destination",
            destination_options,
            index=default_index,
            help=(
                f"{len(known_destinations)} destinations have activity "
                "suggestions. Pick Other to plan anywhere else."
            ),
        )

        other_destination = st.text_input(
            "Other destination (only if you picked Other)",
            value=(
                saved_destination
                if saved_destination not in known_destinations
                else ""
            ),
            placeholder="Example: Tbilisi, Georgia",
        )

        if chosen_destination == OTHER_DESTINATION:
            destination = other_destination
        elif chosen_destination == CHOOSE_DESTINATION:
            destination = other_destination
        else:
            destination = chosen_destination

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=form.get(
                    "start_date",
                    default_start,
                ),
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=form.get(
                    "end_date",
                    default_end,
                ),
            )

        travelers = st.number_input(
            "Number of Travelers",
            min_value=1,
            max_value=50,
            value=safe_int(
                form.get(
                    "travelers",
                    1,
                )
            ),
            step=1,
        )

        submitted = st.form_submit_button(
            "Next: Budget",
            icon=":material/arrow_forward:",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        errors = []

        if not trip_name.strip():
            errors.append(
                "Enter a trip name."
            )

        if not destination.strip():
            errors.append(
                "Enter a destination."
            )

        if end_date < start_date:
            errors.append(
                "The end date cannot be before "
                "the start date."
            )

        if errors:
            for error in errors:
                st.error(error)

            return

        form.update(
            {
                "trip_name":
                    trip_name.strip(),

                "destination":
                    destination.strip(),

                "start_date":
                    start_date,

                "end_date":
                    end_date,

                "travelers":
                    int(travelers),
            }
        )

        next_step()


# ============================================================
# STEP 2 — BUDGET
# ============================================================

def show_step_two():
    form = st.session_state[
        "trip_form"
    ]

    show_step_header(
        2,
        "Budget & Bookings",
        (
            "Add your overall budget and any major "
            "travel costs you already know."
        ),
    )

    with st.form(
        "create_trip_step_2"
    ):
        total_budget = st.number_input(
            "Total Trip Budget",
            min_value=0.0,
            value=safe_float(
                form.get(
                    "total_budget",
                    0,
                )
            ),
            step=50.0,
        )

        st.markdown(
            "#### Known Fixed Costs"
        )

        col1, col2 = st.columns(2)

        with col1:
            flight_cost = st.number_input(
                "Flight Cost",
                min_value=0.0,
                value=safe_float(
                    form.get(
                        "flight_cost",
                        0,
                    )
                ),
                step=25.0,
            )

            flight_booked = st.checkbox(
                "Flight is already booked",
                value=bool(
                    form.get(
                        "flight_booked",
                        False,
                    )
                ),
            )

        with col2:
            accommodation_cost = (
                st.number_input(
                    "Accommodation Cost",
                    min_value=0.0,
                    value=safe_float(
                        form.get(
                            "accommodation_cost",
                            0,
                        )
                    ),
                    step=25.0,
                )
            )

            accommodation_booked = (
                st.checkbox(
                    (
                        "Accommodation is "
                        "already booked"
                    ),
                    value=bool(
                        form.get(
                            "accommodation_booked",
                            False,
                        )
                    ),
                )
            )

        other_fixed_costs = (
            st.number_input(
                "Other Fixed Costs",
                min_value=0.0,
                value=safe_float(
                    form.get(
                        "other_fixed_costs",
                        0,
                    )
                ),
                step=25.0,
                help=(
                    "Examples: train passes, "
                    "prepaid transportation, "
                    "insurance, or other known "
                    "trip-wide costs."
                ),
            )
        )

        spending_options = [
            "Budget",
            "Moderate",
            "Comfortable",
            "Premium",
        ]

        current_spending = form.get(
            "spending_style",
            "Moderate",
        )

        if (
            current_spending
            not in spending_options
        ):
            current_spending = (
                "Moderate"
            )

        spending_style = st.selectbox(
            "Spending Style",
            spending_options,
            index=spending_options.index(
                current_spending
            ),
        )

        col_back, col_next = (
            st.columns(2)
        )

        with col_back:
            back = (
                st.form_submit_button(
                    "Back",
                    icon=":material/arrow_back:",
                    use_container_width=True,
                )
            )

        with col_next:
            submitted = (
                st.form_submit_button(
                    "Next: Preferences",
                    icon=":material/arrow_forward:",
                    type="primary",
                    use_container_width=True,
                )
            )

    if back:
        previous_step()

    if submitted:
        known_costs = (
            safe_float(
                flight_cost
            )
            + safe_float(
                accommodation_cost
            )
            + safe_float(
                other_fixed_costs
            )
        )

        if (
            total_budget > 0
            and known_costs
            > total_budget
        ):
            st.warning(
                "Your known fixed costs are already "
                "higher than the total trip budget. "
                "You can still continue and adjust "
                "the budget later."
            )

        form.update(
            {
                "total_budget":
                    float(
                        total_budget
                    ),

                "flight_cost":
                    float(
                        flight_cost
                    ),

                "accommodation_cost":
                    float(
                        accommodation_cost
                    ),

                "other_fixed_costs":
                    float(
                        other_fixed_costs
                    ),

                "flight_booked":
                    bool(
                        flight_booked
                    ),

                "accommodation_booked":
                    bool(
                        accommodation_booked
                    ),

                "spending_style":
                    spending_style,
            }
        )

        next_step()


# ============================================================
# STEP 3 — PREFERENCES
# ============================================================

def show_step_three():
    form = st.session_state[
        "trip_form"
    ]

    show_step_header(
        3,
        "Travel Preferences",
        (
            "Tell Voyamesh what kind of trip you "
            "want. These preferences can later help "
            "with recommendations."
        ),
    )

    with st.form(
        "create_trip_step_3"
    ):
        interests = st.multiselect(
            "Interests",
            INTEREST_OPTIONS,
            default=[
                value
                for value
                in form.get(
                    "interests",
                    [],
                )
                if value
                in INTEREST_OPTIONS
            ],
        )

        pace_options = [
            "Relaxed",
            "Balanced",
            "Busy",
        ]

        current_pace = form.get(
            "travel_pace",
            "Balanced",
        )

        if (
            current_pace
            not in pace_options
        ):
            current_pace = (
                "Balanced"
            )

        travel_pace = st.selectbox(
            "Travel Pace",
            pace_options,
            index=pace_options.index(
                current_pace
            ),
        )

        col1, col2 = st.columns(2)

        with col1:
            max_activity_cost = (
                st.number_input(
                    (
                        "Preferred Maximum Cost "
                        "Per Activity"
                    ),
                    min_value=0.0,
                    value=safe_float(
                        form.get(
                            "max_activity_cost",
                            100,
                        )
                    ),
                    step=10.0,
                )
            )

        with col2:
            min_rating = st.slider(
                "Preferred Minimum Rating",
                min_value=0.0,
                max_value=5.0,
                value=float(
                    form.get(
                        "min_rating",
                        4.0,
                    )
                ),
                step=0.1,
            )

        priorities = st.multiselect(
            "What matters most?",
            PRIORITY_OPTIONS,
            default=[
                value
                for value
                in form.get(
                    "priorities",
                    [],
                )
                if value
                in PRIORITY_OPTIONS
            ],
        )

        must_do_text = st.text_area(
            "Must-Do Activities or Places",
            value="\n".join(
                form.get(
                    "must_do",
                    [],
                )
            ),
            placeholder=(
                "Enter one item per line.\n"
                "Example:\n"
                "Visit the Colosseum\n"
                "Try a local food tour"
            ),
        )

        additional_notes = st.text_area(
            "Additional Notes",
            value=form.get(
                "additional_notes",
                "",
            ),
            placeholder=(
                "Anything else Voyamesh should "
                "know about this trip?"
            ),
        )

        st.divider()

        st.markdown(
            "#### Trip Rules"
        )

        st.caption(
            "Voyamesh will use these rules when checking "
            "your itinerary and previewing changes."
        )

        prevent_overlaps = st.checkbox(
            "Prevent overlapping plans",
            value=bool(
                form.get(
                    "prevent_overlaps",
                    True,
                )
            ),
            help=(
                "Voyamesh will warn you when two plans "
                "overlap."
            ),
        )

        col1, col2 = st.columns(2)

        with col1:
            max_daily_activities = st.number_input(
                "Maximum activities per day",
                min_value=1,
                max_value=20,
                value=safe_int(
                    form.get(
                        "max_daily_activities",
                        4,
                    ),
                    default=4,
                ),
                step=1,
                help=(
                    "Voyamesh will warn you when a day "
                    "contains more scheduled items than "
                    "this limit."
                ),
            )

        with col2:
            keep_free_time_hours = st.number_input(
                "Free time between activities",
                min_value=0.0,
                max_value=12.0,
                value=safe_float(
                    form.get(
                        "keep_free_time_hours",
                        1.0,
                    )
                ),
                step=0.5,
                help=(
                    "Minimum total free time you want "
                    "between scheduled activities during "
                    "a day."
                ),
            )

        budget_reserve = st.number_input(
            "Minimum budget reserve",
            min_value=0.0,
            value=safe_float(
                form.get(
                    "budget_reserve",
                    0,
                )
            ),
            step=50.0,
            help=(
                "Voyamesh will warn you if an itinerary "
                "change would leave less than this amount "
                "in your trip budget."
            ),
        )

        col_back, col_next = (
            st.columns(2)
        )

        with col_back:
            back = (
                st.form_submit_button(
                    "Back",
                    icon=":material/arrow_back:",
                    use_container_width=True,
                )
            )

        with col_next:
            submitted = (
                st.form_submit_button(
                    "Next: Reservations",
                    icon=":material/arrow_forward:",
                    type="primary",
                    use_container_width=True,
                )
            )

    if back:
        previous_step()

    if submitted:
        must_do = [
            line.strip()
            for line
            in must_do_text.splitlines()
            if line.strip()
        ]

        form.update(
            {
                "interests":
                    interests,

                "travel_pace":
                    travel_pace,

                "max_activity_cost":
                    float(
                        max_activity_cost
                    ),

                "min_rating":
                    float(
                        min_rating
                    ),

                "priorities":
                    priorities,

                "must_do":
                    must_do,

                "additional_notes":
                    additional_notes.strip(),

                "prevent_overlaps":
                    bool(
                        prevent_overlaps
                    ),

                "max_daily_activities":
                    int(
                        max_daily_activities
                    ),

                "keep_free_time_hours":
                    float(
                        keep_free_time_hours
                    ),

                "budget_reserve":
                    float(
                        budget_reserve
                    ),
            }
        )

        next_step()


# ============================================================
# TEMPORARY RESERVATION
# ============================================================

def show_add_reservation():
    form = st.session_state[
        "trip_form"
    ]

    st.subheader(
        "Add Known Reservations"
    )

    st.write(
        "Add reservations you already know about. "
        "Important reservations can be protected "
        "from automatic changes."
    )

    trip_start = form.get(
        "start_date",
        date.today(),
    )

    trip_end = form.get(
        "end_date",
        trip_start,
    )

    if isinstance(
        trip_start,
        str,
    ):
        trip_start = datetime.strptime(
            trip_start,
            "%Y-%m-%d",
        ).date()

    if isinstance(
        trip_end,
        str,
    ):
        trip_end = datetime.strptime(
            trip_end,
            "%Y-%m-%d",
        ).date()

    reservation_type = (
        st.selectbox(
            "Reservation Type",
            RESERVATION_TYPES,
            key="temp_reservation_type",
        )
    )

    reservation_name = (
        st.text_input(
            "Reservation Name",
            key="temp_reservation_name",
            placeholder=(
                "Example: Dinner at Roscioli"
            ),
        )
    )

    reservation_date = (
        st.date_input(
            "Reservation Date",
            value=trip_start,
            min_value=trip_start,
            max_value=trip_end,
            key="temp_reservation_date",
        )
    )

    col1, col2 = st.columns(2)

    with col1:
        start_time = st.time_input(
            "Start Time",
            value=None,
            key="temp_reservation_start",
        )

    with col2:
        end_time = st.time_input(
            "End Time",
            value=None,
            key="temp_reservation_end",
        )

    reservation_cost = (
        st.number_input(
            "Reservation Cost",
            min_value=0.0,
            value=0.0,
            step=10.0,
            key="temp_reservation_cost",
        )
    )

    protected = st.checkbox(
        "Protect this reservation",
        key="temp_reservation_protected",
        help=(
            "Protected plans will not be moved or "
            "replaced automatically by Voyamesh."
        ),
    )

    protection_reason = ""

    if protected:
        protection_reason = (
            st.text_input(
                "Why is this protected?",
                key="temp_reservation_reason",
                placeholder=(
                    "Example: Non-refundable booking"
                ),
            )
        )

    if st.button(
        "Add Reservation",
        use_container_width=True,
        key="add_temp_reservation",
    ):
        if not reservation_name.strip():
            st.error(
                "Enter a reservation name."
            )

            return

        if (
            start_time
            and end_time
            and end_time <= start_time
        ):
            st.error(
                "The reservation end time must "
                "be after the start time."
            )

            return

        reservation = {
            "reservation_type":
                reservation_type,

            "name":
                reservation_name.strip(),

            "reservation_date":
                serialize_date(
                    reservation_date
                ),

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
                    reservation_cost
                ),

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

        st.session_state[
            "temporary_reservations"
        ].append(
            reservation
        )

        st.session_state[
            "clear_reservation_next_run"
        ] = True

        st.rerun()


# ============================================================
# RESERVATION LIST
# ============================================================

def show_temporary_reservations():
    reservations = (
        st.session_state[
            "temporary_reservations"
        ]
    )

    if not reservations:
        st.info(
            "No reservations added yet. "
            "Reservations are optional."
        )

        return

    st.markdown(
        "#### Added Reservations"
    )

    for index, reservation in enumerate(
        reservations
    ):
        with st.container(
            border=True
        ):
            top_left, top_right = (
                st.columns(
                    [4, 1]
                )
            )

            with top_left:
                st.markdown(
                    f"**{reservation['name']}**"
                )

                st.caption(
                    f"{reservation['reservation_type']} "
                    f"• {format_date(reservation['reservation_date'])}"
                )

                if (
                    reservation.get(
                        "start_time"
                    )
                    and reservation.get(
                        "end_time"
                    )
                ):
                    st.write(
                        f"{format_time(reservation['start_time'])}"
                        " – "
                        f"{format_time(reservation['end_time'])}"
                    )

                elif reservation.get(
                    "start_time"
                ):
                    st.write(
                        format_time(
                            reservation[
                                "start_time"
                            ]
                        )
                    )

                st.write(
                    f"Cost: {money(reservation['cost'])}"
                )

                if reservation.get(
                    "protected"
                ):
                    st.success(
                        "🔒 Protected"
                    )

                    if reservation.get(
                        "protection_reason"
                    ):
                        st.caption(
                            reservation[
                                "protection_reason"
                            ]
                        )

            with top_right:
                if st.button(
                    "Remove",
                    key=(
                        "remove_temp_reservation_"
                        f"{index}"
                    ),
                    use_container_width=True,
                ):
                    reservations.pop(
                        index
                    )

                    st.rerun()


# ============================================================
# STEP 4 — RESERVATIONS
# ============================================================

def show_step_four():
    show_step_header(
        4,
        "Reservations & Protected Plans",
        (
            "Add anything that is already booked "
            "or especially important to keep."
        ),
    )

    show_add_reservation()

    st.write("")

    show_temporary_reservations()

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Back",
            icon=":material/arrow_back:",
            use_container_width=True,
            key="step4_back",
        ):
            previous_step()

    with col2:
        if st.button(
            "Next: Review",
            icon=":material/arrow_forward:",
            type="primary",
            use_container_width=True,
            key="step4_continue",
        ):
            next_step()


# ============================================================
# REVIEW HELPERS
# ============================================================

def show_review_basics(form):
    with st.container(
        border=True
    ):
        st.subheader(
            "Trip"
        )

        st.write(
            f"**{form.get('trip_name', '')}**"
        )

        st.write(
            f"📍 {form.get('destination', '')}"
        )

        st.write(
            f"{format_date(form.get('start_date'))}"
            " – "
            f"{format_date(form.get('end_date'))}"
        )

        st.write(
            f"Travelers: "
            f"{form.get('travelers', 1)}"
        )


def show_review_budget(form):
    fixed_total = (
        safe_float(
            form.get(
                "flight_cost"
            )
        )
        + safe_float(
            form.get(
                "accommodation_cost"
            )
        )
        + safe_float(
            form.get(
                "other_fixed_costs"
            )
        )
    )

    reservation_total = sum(
        safe_float(
            reservation.get(
                "cost"
            )
        )
        for reservation
        in st.session_state[
            "temporary_reservations"
        ]
    )

    with st.container(
        border=True
    ):
        st.subheader(
            "Budget"
        )

        col1, col2 = st.columns(2)

        with col1:
            st.metric(
                "Total Budget",
                money(
                    form.get(
                        "total_budget"
                    )
                ),
            )

            st.write(
                "Spending style: "
                f"**{form.get('spending_style', 'Moderate')}**"
            )

        with col2:
            st.metric(
                "Known Costs",
                money(
                    fixed_total
                    + reservation_total
                ),
            )

            st.write(
                "Remaining before itinerary: "
                f"**{money(safe_float(form.get('total_budget')) - fixed_total - reservation_total)}**"
            )


def show_review_preferences(form):
    with st.container(
        border=True
    ):
        st.subheader(
            "Preferences"
        )

        interests = form.get(
            "interests",
            [],
        )

        priorities = form.get(
            "priorities",
            [],
        )

        must_do = form.get(
            "must_do",
            [],
        )

        st.write(
            "**Travel pace:** "
            f"{form.get('travel_pace', 'Balanced')}"
        )

        st.write(
            "**Interests:** "
            + (
                ", ".join(interests)
                if interests
                else "None selected"
            )
        )

        st.write(
            "**Priorities:** "
            + (
                ", ".join(priorities)
                if priorities
                else "None selected"
            )
        )

        st.write(
            "**Preferred activity cost:** "
            f"{money(form.get('max_activity_cost', 0))}"
        )

        st.write(
            "**Preferred minimum rating:** "
            f"{safe_float(form.get('min_rating')):.1f}"
        )

        if must_do:
            st.write(
                "**Must-do plans:**"
            )

            for item in must_do:
                st.write(
                    f"• {item}"
                )

        if form.get(
            "additional_notes"
        ):
            st.write(
                "**Notes:**"
            )

            st.write(
                form[
                    "additional_notes"
                ]
            )

        st.divider()

        st.write(
            "**Trip rules:**"
        )

        overlap_text = (
            "On"
            if form.get(
                "prevent_overlaps",
                True,
            )
            else "Off"
        )

        st.write(
            f"Prevent overlaps: {overlap_text}"
        )

        st.write(
            "Maximum activities per day: "
            f"{form.get('max_daily_activities', 4)}"
        )

        st.write(
            "Free time between activities: "
            f"{safe_float(form.get('keep_free_time_hours', 1.0)):.1f} hours"
        )

        st.write(
            "Minimum budget reserve: "
            f"{money(form.get('budget_reserve', 0))}"
        )


def show_review_reservations():
    reservations = (
        st.session_state[
            "temporary_reservations"
        ]
    )

    with st.container(
        border=True
    ):
        st.subheader(
            "Reservations"
        )

        if not reservations:
            st.write(
                "No reservations added."
            )

            return

        for reservation in reservations:
            protection = (
                " • 🔒 Protected"
                if reservation.get(
                    "protected"
                )
                else ""
            )

            st.markdown(
                f"**{reservation['name']}**"
                f"{protection}"
            )

            details = (
                f"{reservation['reservation_type']} "
                f"• {format_date(reservation['reservation_date'])}"
            )

            if reservation.get(
                "start_time"
            ):
                details += (
                    " • "
                    + format_time(
                        reservation[
                            "start_time"
                        ]
                    )
                )

            st.caption(details)


# ============================================================
# SAVE TRIP
# ============================================================

def save_trip(
    user_id,
    open_trip,
):
    form = st.session_state[
        "trip_form"
    ]

    required_fields = [
        "trip_name",
        "destination",
        "start_date",
        "end_date",
    ]

    missing = [
        field
        for field
        in required_fields
        if not form.get(
            field
        )
    ]

    if missing:
        st.error(
            "Some required trip information is "
            "missing. Go back and check the trip "
            "details."
        )

        return

    # --------------------------------------------------------
    # OBJECT-ORIENTED DOMAIN MODEL
    #
    # The form values become a Trip object. The Trip validates
    # itself and produces the dictionary the database expects.
    # --------------------------------------------------------

    trip = Trip(
        trip_name=str(form["trip_name"]).strip(),
        destination=str(form["destination"]).strip(),
        start_date=serialize_date(form["start_date"]),
        end_date=serialize_date(form["end_date"]),
        travelers=safe_int(form.get("travelers", 1)),
        total_budget=safe_float(form.get("total_budget")),
        flight_cost=safe_float(form.get("flight_cost")),
        accommodation_cost=safe_float(form.get("accommodation_cost")),
        other_fixed_costs=safe_float(form.get("other_fixed_costs")),
        flight_booked=bool(form.get("flight_booked", False)),
        accommodation_booked=bool(form.get("accommodation_booked", False)),
        spending_style=form.get("spending_style", "Moderate"),
        interests=list(form.get("interests", [])),
        travel_pace=form.get("travel_pace", "Balanced"),
        max_activity_cost=safe_float(form.get("max_activity_cost")),
        min_rating=safe_float(form.get("min_rating")),
        priorities=list(form.get("priorities", [])),
        must_do=list(form.get("must_do", [])),
        additional_notes=form.get("additional_notes", ""),
        status="Planning",
        prevent_overlaps=bool(form.get("prevent_overlaps", True)),
        max_daily_activities=safe_int(form.get("max_daily_activities", 4), default=4),
        keep_free_time_hours=safe_float(form.get("keep_free_time_hours", 1.0)),
        budget_reserve=safe_float(form.get("budget_reserve", 0)),
    )

    errors = trip.validate()

    if errors:

        for message in errors:
            st.error(message)

        return

    trip_data = trip.to_dict()

    try:
        trip_id = create_trip(
            user_id,
            trip_data,
        )

        for reservation in (
            st.session_state[
                "temporary_reservations"
            ]
        ):
            create_reservation(
                trip_id,
                reservation,
            )

    except Exception as error:
        st.error(
            "The trip could not be saved. "
            f"{error}"
        )

        return

    reset_create_trip()

    st.success(
        "Trip created successfully."
    )

    celebrate()

    open_trip(
        trip_id
    )


# ============================================================
# STEP 5 — REVIEW
# ============================================================

def show_step_five(
    user_id,
    open_trip,
):
    form = st.session_state[
        "trip_form"
    ]

    show_step_header(
        5,
        "Review Your Trip",
        (
            "Check the information below before "
            "creating the trip. You can continue "
            "editing and adding plans afterward."
        ),
    )

    show_review_basics(
        form
    )

    st.write("")

    show_review_budget(
        form
    )

    st.write("")

    show_review_preferences(
        form
    )

    st.write("")

    show_review_reservations()

    st.divider()

    st.info(
        "Voyamesh will not automatically change "
        "protected reservations. Future itinerary "
        "changes will be previewed before they are "
        "applied."
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "Back",
            icon=":material/arrow_back:",
            use_container_width=True,
            key="step5_back",
        ):
            previous_step()

    with col2:
        if st.button(
            "Create Trip",
            type="primary",
            use_container_width=True,
            key="step5_create_trip",
        ):
            save_trip(
                user_id,
                open_trip,
            )


# ============================================================
# MAIN CREATE TRIP VIEW
# ============================================================

def show_create_trip(
    user_id,
    open_trip,
):
    """
    Main interface expected by app.py:

        show_create_trip(
            user_id,
            open_trip
        )
    """

    initialize_create_trip_state()

    # Must happen BEFORE reservation widgets
    # are created.
    clear_reservation_widgets_if_needed()

    step = st.session_state[
        "create_step"
    ]

    if step == 1:
        show_step_one()

    elif step == 2:
        show_step_two()

    elif step == 3:
        show_step_three()

    elif step == 4:
        show_step_four()

    elif step == 5:
        show_step_five(
            user_id,
            open_trip,
        )

    else:
        st.session_state[
            "create_step"
        ] = 1

        st.rerun()