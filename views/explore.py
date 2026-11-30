import json
from datetime import datetime, time, timedelta

import streamlit as st

from motion import celebrate

from ui_components import (
    empty_state_html,
    category_chip_html,
    category_art_html,
    category_color,
    escape,
    pill_html,
    section_header,
)

from database import (
    ACTIVITY_TAGS,
    TIMES_OF_DAY,
    create_itinerary_plan,
    get_activity_by_id,
    get_activity_categories,
    get_itinerary_plans_for_date,
    get_destinations,
    get_trip_reservations,
    search_trip_activities,
    update_trip_destination,
)

from services.budget_service import (
    calculate_budget,
    money,
)

from services.change_service import (
    analyze_new_plan,
    format_time,
)

from services.recommendation_service import (
    get_why_this_fits,
    rank_recommendations,
)

from services.preference_dsl_service import (
    interpret_trip_preferences,
)

from services.trip_service import (
    get_trip_dates,
)


# ============================================================
# BASIC HELPERS
# ============================================================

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
    Convert a stored JSON list into a normal
    Python list.
    """

    if value is None:
        return []

    if isinstance(value, list):
        return value

    if isinstance(value, tuple):
        return list(value)

    try:
        parsed = json.loads(
            value
        )

        if isinstance(
            parsed,
            list,
        ):
            return parsed

    except (
        json.JSONDecodeError,
        TypeError,
    ):
        pass

    return []


def parse_date(value):
    """
    Convert YYYY-MM-DD into a date object.
    """

    if value is None:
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


def format_date(value):
    """
    Display a trip date.
    """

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


def serialize_time(value):
    """
    Convert datetime.time into HH:MM.
    """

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


def calculate_end_time(
    start_time,
    duration_hours,
):
    """
    Calculate an activity end time from its saved
    duration.
    """

    if start_time is None:
        return None

    base = datetime.combine(
        datetime.today(),
        start_time,
    )

    end = base + timedelta(
        minutes=round(
            safe_float(
                duration_hours
            )
            * 60
        )
    )

    return end.time()


# ============================================================
# RECOMMENDATION PREFERENCES
# ============================================================

def build_preferences(
    trip,
    remaining_budget,
):
    """
    Build the traveler preferences used by the
    Trip Preference DSL and recommendation engine.
    """

    return {
        "interests":
            safe_json_list(
                trip[
                    "interests"
                ]
            ),

        "max_activity_cost":
            trip[
                "max_activity_cost"
            ],

        "min_rating":
            trip[
                "min_rating"
            ],

        "travel_pace":
            trip[
                "travel_pace"
            ],

        "priorities":
            safe_json_list(
                trip[
                    "priorities"
                ]
            ),

        "remaining_budget":
            remaining_budget,
    }


# ============================================================
# FILTERS
# ============================================================

SORT_CHOICES = {
    "best": "Best match",
    "rating": "Highest rated",
    "price_low": "Price: low to high",
    "price_high": "Price: high to low",
    "duration": "Shortest first",
}

DURATION_CHOICES = {
    "All": "Any length",
    1: "Up to 1 hour",
    2: "Up to 2 hours",
    3: "Up to 3 hours",
    4: "Up to half a day",
}

FILTER_KEYS = (
    "explore_category",
    "explore_price",
    "explore_min_rating",
    "explore_sort",
    "explore_setting",
    "explore_time",
    "explore_duration",
    "explore_tags",
)


def reset_filters():
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def show_filters(
    trip,
):
    """
    Display SQL-backed Explore filters.

    Returns keyword arguments for database.search_trip_activities()
    plus the chosen "sort" (best match is the Racket ranking).
    """

    # Categories and prices across every catalog city this trip covers
    # (one city, or several for a country-wide trip).
    trip_activities, _ = search_trip_activities(trip["destination"])
    categories = sorted({row["category"] for row in trip_activities})

    highest_cost = max((row["cost"] or 0 for row in trip_activities), default=0)
    price_top = max(50, int(-(-highest_cost // 25) * 25))

    with st.container(
        border=True
    ):

        col1, col2, col3, col4 = st.columns(
            [1.1, 1.4, 1, 1.1],
            vertical_alignment="bottom",
        )

        with col1:
            category = st.selectbox(
                "Category",
                ["All"] + categories,
                key="explore_category",
            )

        with col2:
            low, high = st.slider(
                "Price range ($)",
                min_value=0,
                max_value=price_top,
                value=(0, price_top),
                step=5,
                key="explore_price",
            )

        with col3:
            minimum_rating = st.selectbox(
                "Minimum rating",
                ["All", 3.5, 4.0, 4.5, 4.7],
                format_func=lambda value: (
                    "Any rating" if value == "All" else f"{value:.1f}+"
                ),
                key="explore_min_rating",
            )

        with col4:
            sort = st.selectbox(
                "Sort by",
                list(SORT_CHOICES),
                format_func=SORT_CHOICES.get,
                key="explore_sort",
            )

        col5, col6, col7, col8 = st.columns(
            [1.1, 1.4, 1, 1.1],
            vertical_alignment="bottom",
        )

        with col5:
            setting = st.selectbox(
                "Setting",
                ["Any", "Indoor", "Outdoor"],
                format_func=lambda value: (
                    "Indoor or outdoor" if value == "Any" else value
                ),
                key="explore_setting",
            )

        with col6:
            tags = st.multiselect(
                "Good for",
                ACTIVITY_TAGS,
                key="explore_tags",
                placeholder="Free, Family friendly, Hidden gem…",
            )

        with col7:
            time_of_day = st.selectbox(
                "Time of day",
                ["Any"] + TIMES_OF_DAY,
                format_func=lambda value: "Any time" if value == "Any" else value,
                key="explore_time",
            )

        with col8:
            max_duration = st.selectbox(
                "Length",
                list(DURATION_CHOICES),
                format_func=DURATION_CHOICES.get,
                key="explore_duration",
            )

        st.button(
            "Reset filters",
            icon=":material/restart_alt:",
            key="explore_reset_filters",
            on_click=reset_filters,
        )

    return {
        "category": category,
        "min_cost": low if low > 0 else None,
        "max_cost": high if high < price_top else "All",
        "min_rating": minimum_rating,
        "setting": setting if setting != "Any" else None,
        "time_of_day": time_of_day if time_of_day != "Any" else None,
        "max_duration": max_duration,
        "tags": list(tags or []),
        "sort": sort,
    }


# ============================================================
# ACTIVITY CARD
# ============================================================

def why_this_fits_reasons(activity):
    """
    The recommendation engine's reasons as a list.
    """

    reasons = activity.get("why_this_fits")

    if isinstance(reasons, list):
        clean = [str(reason).strip().rstrip(".") for reason in reasons if str(reason).strip()]
        if clean:
            return clean

    text = get_why_this_fits(activity)

    return [part.strip() for part in str(text).split(".") if part.strip()]


def show_activity_card(
    activity,
    rank=None,
):
    """
    Display one recommended/search activity.
    """

    activity_id = activity.get(
        "id"
    )

    category = activity.get("category", "Activity")

    rating = safe_float(
        activity.get(
            "rating"
        )
    )

    duration = safe_float(
        activity.get(
            "duration_hours"
        )
    )

    with st.container(
        border=True
    ):

        rank_label = ""

        if rank is not None and rank < 3:
            rank_label = f'<div class="vm-rank">Top pick #{rank + 1}</div>'
        elif bool(activity.get("featured", False)):
            rank_label = '<div class="vm-rank">Featured</div>'

        chips = category_chip_html(category) + pill_html(f"★ {rating:.1f}", "warning")

        price_level = activity.get("price_level")
        if price_level:
            chips += pill_html(price_level, "neutral")

        chips += pill_html("Indoor" if bool(activity.get("indoor", False)) else "Outdoor", "planning")

        best_time = activity.get("best_time")
        if best_time and best_time != "Any time":
            chips += pill_html(f"Best in the {best_time.lower()}", "neutral")

        shown_tags = [
            tag for tag in str(activity.get("tags") or "").split(";")
            if tag and tag not in ("Free", "Rainy day")
        ]
        for tag in shown_tags[:3]:
            chips += pill_html(tag, "success")

        description = activity.get("description") or ""

        reasons = "".join(
            f"<li>{escape(reason)}</li>"
            for reason in why_this_fits_reasons(activity)
        )

        st.markdown(
            category_art_html(category)
            + rank_label
            + f'<div class="vm-item-title" style="font-size:1.12rem;">{escape(activity.get("name", "Activity"))}</div>'
            + chips
            + (f'<div class="vm-item-meta">{escape(description)}</div>' if description else "")
            + '<div class="vm-item-meta">'
            + f'<b>{escape(money(activity.get("cost")))}</b> · '
            + f'{duration:g} {"hour" if duration == 1 else "hours"} · '
            + f'📍 {escape(activity.get("location") or "Not specified")}'
            + "</div>"
            + '<div class="vm-item-title" style="font-size:0.85rem;margin-top:0.6rem;">Why this fits</div>'
            + f'<ul class="vm-reasons">{reasons}</ul>',
            unsafe_allow_html=True,
        )

        if st.button(
            "Add to Trip",
            icon=":material/add:",
            type="primary",
            use_container_width=True,
            key=(
                f"explore_add_"
                f"{activity_id}"
            ),
        ):

            st.session_state[
                "explore_activity_id"
            ] = activity_id

            st.rerun()


# ============================================================
# EXISTING SCHEDULE FOR DATE
# ============================================================

def build_existing_items(
    trip_id,
    selected_date,
):
    """
    Build itinerary + reservation schedule items for
    the selected day so the new activity can be
    checked for time conflicts.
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

    items = []

    for plan in plans:

        data = dict(
            plan
        )

        data[
            "source"
        ] = "itinerary"

        items.append(
            data
        )

    for reservation in reservations:

        reservation = dict(
            reservation
        )

        items.append(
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

    return items


# ============================================================
# ADD-TO-TRIP CONFIRMATION
# ============================================================

def show_add_confirmation(
    trip,
    activity,
):
    """
    Focused confirmation screen before an Explore
    activity becomes an itinerary plan.
    """

    section_header(
        "Add to Trip"
    )

    st.write(
        "Choose when to add this activity and "
        "review its schedule and budget impact "
        "before saving it."
    )

    st.divider()

    with st.container(
        border=True
    ):

        st.subheader(
            activity[
                "name"
            ]
        )

        st.write(
            activity[
                "description"
            ]
            or ""
        )

        col1, col2, col3 = (
            st.columns(3)
        )

        with col1:
            st.metric(
                "Cost",
                money(
                    activity[
                        "cost"
                    ]
                ),
            )

        with col2:
            st.metric(
                "Rating",
                f"{safe_float(activity['rating']):.1f}",
            )

        with col3:

            duration = safe_float(
                activity[
                    "duration_hours"
                ]
            )

            st.metric(
                "Duration",
                f"{duration:g} hr",
            )

        st.markdown(
            "**Why This Fits**"
        )

        raw_preferences = (
            build_preferences(
                trip,
                0,
            )
        )

        preferences = (
            interpret_trip_preferences(
                raw_preferences
            )
        )

        preferences[
            "remaining_budget"
        ] = raw_preferences.get(
            "remaining_budget"
        )

        ranked_single = (
            rank_recommendations(
                [
                    dict(
                        activity
                    )
                ],
                preferences,
            )
        )

        if ranked_single:

            st.write(
                get_why_this_fits(
                    ranked_single[0]
                )
            )

    trip_dates = get_trip_dates(
        trip
    )

    if not trip_dates:

        st.error(
            "The trip dates are invalid."
        )

        return

    current_selected = (
        st.session_state.get(
            "selected_itinerary_date"
        )
    )

    current_selected = (
        parse_date(
            current_selected
        )
    )

    if (
        current_selected
        not in trip_dates
    ):
        current_selected = (
            trip_dates[0]
        )

    selected_date = st.selectbox(
        "Date",
        trip_dates,
        index=trip_dates.index(
            current_selected
        ),
        format_func=format_date,
        key="explore_add_date",
    )

    start_time = st.time_input(
        "Start Time",
        value=time(
            10,
            0,
        ),
        key="explore_add_start",
    )

    end_time = (
        calculate_end_time(
            start_time,
            activity[
                "duration_hours"
            ],
        )
    )

    if end_time is None:

        st.error(
            "The activity duration could not be "
            "calculated."
        )

        return

    st.write(
        "**Planned time:** "
        f"{format_time(serialize_time(start_time))}"
        " – "
        f"{format_time(serialize_time(end_time))}"
    )

    # --------------------------------------------------------
    # BUDGET
    # --------------------------------------------------------

    all_reservations = (
        get_trip_reservations(
            trip[
                "id"
            ]
        )
    )

    from database import (
        get_itinerary_plans,
    )

    all_plans = (
        get_itinerary_plans(
            trip[
                "id"
            ]
        )
    )

    budget = calculate_budget(
        trip,
        all_reservations,
        all_plans,
    )

    # --------------------------------------------------------
    # SCHEDULE
    # --------------------------------------------------------

    existing_items = (
        build_existing_items(
            trip[
                "id"
            ],
            selected_date,
        )
    )

    analysis = analyze_new_plan(
        activity[
            "cost"
        ],
        budget[
            "remaining"
        ],
        serialize_time(
            start_time
        ),
        serialize_time(
            end_time
        ),
        existing_items,
    )

    st.divider()

    st.subheader(
        "Trip Impact"
    )

    col1, col2 = (
        st.columns(2)
    )

    with col1:

        st.metric(
            "Current Budget Remaining",
            money(
                budget[
                    "remaining"
                ]
            ),
        )

    with col2:

        st.metric(
            "After Adding",
            money(
                analysis[
                    "projected_remaining"
                ]
            ),
        )

    # --------------------------------------------------------
    # CONFLICTS
    # --------------------------------------------------------

    if analysis[
        "conflicts"
    ]:

        st.warning(
            "This time overlaps with an existing "
            "plan."
        )

        for conflict in analysis[
            "conflicts"
        ]:

            protected_label = (
                " • Protected"
                if bool(
                    conflict.get(
                        "protected",
                        False,
                    )
                )
                else ""
            )

            st.write(
                f"• **{conflict.get('name', 'Plan')}** "
                f"({format_time(conflict.get('start_time'))}"
                " – "
                f"{format_time(conflict.get('end_time'))})"
                f"{protected_label}"
            )

    else:

        st.success(
            "No schedule conflicts detected "
            "for this time."
        )

    for warning in analysis[
        "warnings"
    ]:

        st.warning(
            warning
        )

    if not analysis[
        "warnings"
    ]:

        st.success(
            "This activity fits the current "
            "schedule and budget checks."
        )

    # --------------------------------------------------------
    # CONFIRMATION
    # --------------------------------------------------------

    st.divider()

    st.info(
        "Nothing will be added until you confirm."
    )

    col_back, col_add = (
        st.columns(2)
    )

    with col_back:

        if st.button(
            "Back to Explore",
            use_container_width=True,
            key="explore_confirmation_back",
        ):

            st.session_state[
                "explore_activity_id"
            ] = None

            st.rerun()

    with col_add:

        if st.button(
            "Confirm Add to Trip",
            type="primary",
            use_container_width=True,
            key="explore_confirmation_add",
        ):

            plan = {
                "plan_type":
                    activity[
                        "category"
                    ]
                    or "Activity",

                "name":
                    activity[
                        "name"
                    ],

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
                    safe_float(
                        activity[
                            "cost"
                        ]
                    ),

                "location":
                    activity[
                        "location"
                    ]
                    or "",

                "notes":
                    (
                        "Added from Explore. "
                        + (
                            activity[
                                "description"
                            ]
                            or ""
                        )
                    ).strip(),

                "protected":
                    False,

                "protection_reason":
                    "",
            }

            try:

                create_itinerary_plan(
                    trip[
                        "id"
                    ],
                    plan,
                )

            except Exception as error:

                st.error(
                    "The activity could not be "
                    f"added. {error}"
                )

                return

            st.session_state[
                "selected_itinerary_date"
            ] = selected_date

            st.session_state[
                "explore_activity_id"
            ] = None

            st.session_state[
                "trip_tab"
            ] = "Itinerary"

            st.success(
                "Activity added to your itinerary."
            )

            celebrate()

            st.rerun()


# ============================================================
# MAIN EXPLORE
# ============================================================

def show_explore(
    trip,
):
    """
    Main Explore screen.

    Flow:
        SQL search
        → Racket/Python recommendation ranking
        → Why This Fits
        → Add to Trip
        → impact preview
        → itinerary
    """

    # --------------------------------------------------------
    # ADD-TO-TRIP CONFIRMATION
    # --------------------------------------------------------

    selected_activity_id = (
        st.session_state.get(
            "explore_activity_id"
        )
    )

    if selected_activity_id:

        activity = (
            get_activity_by_id(
                selected_activity_id
            )
        )

        if activity is None:

            st.error(
                "This activity could not be found."
            )

            st.session_state[
                "explore_activity_id"
            ] = None

            return

        show_add_confirmation(
            trip,
            activity,
        )

        return

    # --------------------------------------------------------
    # NORMAL EXPLORE
    # --------------------------------------------------------

    section_header(
        f"Explore {trip['destination']}",
        "Activities ranked for this trip by the Racket recommendation "
        "engine, using your preferences, budget, and interests.",
    )

    # --------------------------------------------------------
    # IS THIS DESTINATION IN THE ACTIVITY CATALOG?
    # --------------------------------------------------------

    _, coverage = search_trip_activities(trip["destination"])

    if coverage["kind"] == "none":
        show_not_in_catalog(trip, coverage)
        return

    filters = show_filters(
        trip
    )

    # --------------------------------------------------------
    # SQL SEARCH
    # --------------------------------------------------------

    sort = filters.pop("sort")

    activities, coverage = search_trip_activities(
        trip["destination"],
        sort=sort if sort != "best" else "featured",
        **filters,
    )

    # A country-wide trip ("Japan") covers several cities: let the
    # traveler narrow it to one city.
    if len(coverage["matches"]) > 1:
        city_choice = st.selectbox(
            "City",
            ["All cities"] + coverage["matches"],
            key=f"explore_city_{trip['id']}",
            help=(
                f"{trip['destination']} has activity suggestions in "
                f"{len(coverage['matches'])} cities."
            ),
        )
        if city_choice != "All cities":
            activities = [
                activity for activity in activities
                if activity["destination"] == city_choice
            ]

    # --------------------------------------------------------
    # CURRENT BUDGET
    # --------------------------------------------------------

    from database import (
        get_itinerary_plans,
    )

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

    raw_preferences = (
        build_preferences(
            trip,
            budget[
                "remaining"
            ],
        )
    )

    preferences = interpret_trip_preferences(
        raw_preferences
    )

    preferences["remaining_budget"] = (
        raw_preferences.get(
            "remaining_budget"
        )
    )

    # --------------------------------------------------------
    # RECOMMENDATION RANKING
    # --------------------------------------------------------

    ranked = (
        rank_recommendations(
            activities,
            preferences,
        )
    )

    st.write("")

    if not ranked:

        st.info(
            "No activities match the current "
            "filters. Try widening your search."
        )

        return

    section_header(
        "Recommended for Your Trip",
        f"{len(ranked)} {'activity' if len(ranked) == 1 else 'activities'} "
        f"found, {SORT_CHOICES[sort].lower() if sort != 'best' else 'best match'} first.",
    )

    # The ranking engines return the fields they rank on; put the rest
    # back from the SQL rows (city, best time, tags, price level), by id.
    rows_by_id = {
        row["id"]: dict(row)
        for row in activities
    }
    for activity in ranked:
        for field, value in rows_by_id.get(activity.get("id"), {}).items():
            activity.setdefault(field, value)
        activity.setdefault("destination", trip["destination"])

    # Another sort than "best match": keep the SQL order, still with
    # each activity's "Why this fits" from the ranking.
    if sort != "best":
        position = {row["id"]: index for index, row in enumerate(activities)}
        ranked.sort(key=lambda activity: position.get(activity.get("id"), 0))

    # Several cities: one group per city, best city match first.
    cities = []
    for activity in ranked:
        if activity.get("destination") not in cities:
            cities.append(activity.get("destination"))

    for city in cities:

        city_activities = [
            activity for activity in ranked
            if activity.get("destination") == city
        ]

        if len(cities) > 1:
            section_header(
                city,
                f"{len(city_activities)} "
                f"{'activity' if len(city_activities) == 1 else 'activities'}",
            )

        show_activity_grid(city_activities, show_ranks=sort == "best")


def show_activity_grid(activities, show_ranks=True):
    """
    Two-column grid of activity cards, best match first.
    """

    for row_start in range(0, len(activities), 2):

        columns = st.columns(2)

        for offset, (column, activity) in enumerate(
            zip(columns, activities[row_start:row_start + 2])
        ):

            with column:

                show_activity_card(
                    activity,
                    rank=row_start + offset if show_ranks else None,
                )


def show_not_in_catalog(trip, coverage):
    """
    Explore for a destination the activity catalog does not cover yet.
    The rest of the trip (budget, itinerary, changes) still works.
    """

    destinations = get_destinations()
    countries = sorted({d.rsplit(",", 1)[-1].strip() for d in destinations})

    st.markdown(
        empty_state_html(
            "compass",
            f"No suggestions for {trip['destination']} yet",
            "Your budget, itinerary, reservations and change tools all "
            "still work: add your own plans in the Itinerary tab.",
        ),
        unsafe_allow_html=True,
    )

    suggestions = coverage.get("did_you_mean") or []

    for suggestion in suggestions[:2]:
        if st.button(
            f"Did you mean {suggestion}? Use it for this trip",
            icon=":material/edit_location_alt:",
            key=f"explore_use_{trip['id']}_{suggestion}",
        ):
            if update_trip_destination(trip["id"], trip["user_id"], suggestion):
                st.success(f"Destination changed to {suggestion}.")
                st.rerun()
            else:
                st.error("The destination could not be changed.")

    if coverage.get("same_country"):
        st.caption(
            "Cities in the same country with suggestions: "
            + ", ".join(coverage["same_country"])
        )

    with st.expander(
        f"Where Voyamesh has suggestions ({len(destinations)} cities, "
        f"{len(countries)} countries)"
    ):
        st.write(", ".join(destinations))
