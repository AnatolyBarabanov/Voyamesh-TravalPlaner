import streamlit as st

from database import (
    get_itinerary_plans,
    get_trip_reservations,
)

from services.budget_service import (
    calculate_budget,
    get_budget_status,
    money,
)

from ui_components import (
    donut_html,
    legend_html,
    section_header,
)

BUDGET_COLORS = {
    "flight": "#3E6A8A",
    "accommodation": "#6A5A8A",
    "other": "#B8925A",
    "reservations": "#C0703F",
    "plans": "#7A1F2E",
}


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


def display_status(
    status,
    message,
):
    """
    Display a budget status using the appropriate
    Streamlit component.
    """

    if status == "success":
        st.success(message)

    elif status == "warning":
        st.warning(message)

    elif status == "error":
        st.error(message)

    else:
        st.info(message)


# ============================================================
# BUDGET SUMMARY
# ============================================================

def show_budget_summary(
    budget,
):
    """
    Display the main budget numbers.
    """

    col1, col2, col3 = (
        st.columns(3)
    )

    with col1:

        st.metric(
            "Trip Budget",
            money(
                budget[
                    "total_budget"
                ]
            ),
        )

    with col2:

        st.metric(
            "Planned Cost",
            money(
                budget[
                    "planned_total"
                ]
            ),
        )

    with col3:

        st.metric(
            "Remaining",
            money(
                budget[
                    "remaining"
                ]
            ),
        )

    status, message = (
        get_budget_status(
            budget
        )
    )

    display_status(
        status,
        message,
    )


# ============================================================
# BUDGET PROGRESS
# ============================================================

def show_budget_progress(
    budget,
):
    """
    Display how much of the saved trip budget is
    currently allocated.
    """

    total_budget = safe_float(
        budget[
            "total_budget"
        ]
    )

    planned_total = safe_float(
        budget[
            "planned_total"
        ]
    )

    if total_budget <= 0:

        st.info(
            "Set a total trip budget to see "
            "budget usage."
        )

        return

    percentage = (
        planned_total
        / total_budget
    ) * 100

    # Streamlit progress must stay between
    # 0.0 and 1.0 even when the trip is over budget.
    progress_value = min(
        max(
            percentage / 100,
            0.0,
        ),
        1.0,
    )

    st.progress(
        progress_value
    )

    if percentage <= 100:

        st.caption(
            f"{percentage:.1f}% of the trip "
            "budget is currently planned."
        )

    else:

        st.caption(
            f"Planned costs currently equal "
            f"{percentage:.1f}% of the trip budget."
        )


# ============================================================
# FIXED COSTS
# ============================================================

def show_fixed_costs(
    trip,
    budget,
):
    """
    Show the trip-wide fixed costs.
    """

    st.subheader(
        "Fixed Costs"
    )

    st.caption(
        "Major costs saved directly with the trip."
    )

    col1, col2, col3 = (
        st.columns(3)
    )

    with col1:

        with st.container(
            border=True
        ):

            st.markdown(
                "#### Flight"
            )

            st.metric(
                "Cost",
                money(
                    budget[
                        "flight_cost"
                    ]
                ),
            )

            if bool(
                trip[
                    "flight_booked"
                ]
            ):

                st.success(
                    "Booked"
                )

            else:

                st.info(
                    "Not marked as booked"
                )

    with col2:

        with st.container(
            border=True
        ):

            st.markdown(
                "#### Accommodation"
            )

            st.metric(
                "Cost",
                money(
                    budget[
                        "accommodation_cost"
                    ]
                ),
            )

            if bool(
                trip[
                    "accommodation_booked"
                ]
            ):

                st.success(
                    "Booked"
                )

            else:

                st.info(
                    "Not marked as booked"
                )

    with col3:

        with st.container(
            border=True
        ):

            st.markdown(
                "#### Other"
            )

            st.metric(
                "Cost",
                money(
                    budget[
                        "other_fixed_costs"
                    ]
                ),
            )

            st.caption(
                "Other known trip-wide costs."
            )

    st.write(
        "**Total fixed costs:** "
        f"{money(budget['fixed_costs'])}"
    )


# ============================================================
# RESERVATION COSTS
# ============================================================

def show_reservation_costs(
    reservations,
):
    """
    Show saved reservation expenses.
    """

    st.subheader(
        "Reservations"
    )

    if not reservations:

        st.info(
            "No reservation costs have been "
            "added yet."
        )

        return

    for reservation in reservations:

        with st.container(
            border=True
        ):

            col1, col2 = (
                st.columns(
                    [4, 1]
                )
            )

            with col1:

                title = (
                    f"🔒 {reservation['name']}"
                    if bool(
                        reservation[
                            "protected"
                        ]
                    )
                    else reservation[
                        "name"
                    ]
                )

                st.markdown(
                    f"**{title}**"
                )

                st.caption(
                    str(
                        reservation[
                            "reservation_type"
                        ]
                        or "Reservation"
                    )
                )

            with col2:

                st.markdown(
                    f"**{money(reservation['cost'])}**"
                )


# ============================================================
# ITINERARY COSTS
# ============================================================

def show_itinerary_costs(
    plans,
):
    """
    Show expenses created by itinerary plans.
    """

    st.subheader(
        "Itinerary Plans"
    )

    if not plans:

        st.info(
            "No itinerary costs have been "
            "added yet."
        )

        return

    for plan in plans:

        with st.container(
            border=True
        ):

            col1, col2 = (
                st.columns(
                    [4, 1]
                )
            )

            with col1:

                title = (
                    f"🔒 {plan['name']}"
                    if bool(
                        plan[
                            "protected"
                        ]
                    )
                    else plan[
                        "name"
                    ]
                )

                st.markdown(
                    f"**{title}**"
                )

                details = []

                if plan[
                    "plan_type"
                ]:

                    details.append(
                        str(
                            plan[
                                "plan_type"
                            ]
                        )
                    )

                if plan[
                    "plan_date"
                ]:

                    details.append(
                        str(
                            plan[
                                "plan_date"
                            ]
                        )
                    )

                if details:

                    st.caption(
                        " • ".join(
                            details
                        )
                    )

            with col2:

                st.markdown(
                    f"**{money(plan['cost'])}**"
                )


# ============================================================
# COST BREAKDOWN
# ============================================================

def show_cost_breakdown(
    budget,
):
    """
    Display the main cost categories together.
    """

    st.subheader(
        "Cost Breakdown"
    )

    rows = [
        {
            "Category":
                "Flight",

            "Amount":
                money(
                    budget[
                        "flight_cost"
                    ]
                ),
        },
        {
            "Category":
                "Accommodation",

            "Amount":
                money(
                    budget[
                        "accommodation_cost"
                    ]
                ),
        },
        {
            "Category":
                "Other Fixed Costs",

            "Amount":
                money(
                    budget[
                        "other_fixed_costs"
                    ]
                ),
        },
        {
            "Category":
                "Reservations",

            "Amount":
                money(
                    budget[
                        "reservation_costs"
                    ]
                ),
        },
        {
            "Category":
                "Itinerary Plans",

            "Amount":
                money(
                    budget[
                        "plan_costs"
                    ]
                ),
        },
    ]

    st.dataframe(
        rows,
        use_container_width=True,
        hide_index=True,
    )

    st.write(
        "**Total Planned Cost:** "
        f"{money(budget['planned_total'])}"
    )


# ============================================================
# REMAINING BUDGET
# ============================================================

def show_remaining_budget(
    budget,
):
    """
    Explain what remains after all currently saved
    trip costs.
    """

    st.subheader(
        "Remaining Budget"
    )

    total_budget = safe_float(
        budget[
            "total_budget"
        ]
    )

    if total_budget <= 0:

        st.info(
            "A total trip budget has not been "
            "set yet."
        )

        return

    remaining = safe_float(
        budget[
            "remaining"
        ]
    )

    if remaining < 0:

        st.warning(
            "The current trip is "
            f"{money(abs(remaining))} over "
            "the saved budget."
        )

        st.write(
            "You can review fixed costs, "
            "reservations, or itinerary plans "
            "to see where the current planned "
            "spending is coming from."
        )

        return

    st.success(
        f"{money(remaining)} remains "
        "available in the trip budget."
    )

    if total_budget > 0:

        remaining_percentage = (
            remaining
            / total_budget
        ) * 100

        st.caption(
            f"{remaining_percentage:.1f}% of "
            "the total trip budget remains."
        )


# ============================================================
# BUDGET CHECK
# ============================================================

def show_budget_check(
    budget,
):
    """
    Give a simple concrete budget check without
    inventing an artificial financial score.
    """

    total_budget = safe_float(
        budget[
            "total_budget"
        ]
    )

    remaining = safe_float(
        budget[
            "remaining"
        ]
    )

    if total_budget <= 0:
        return

    st.subheader(
        "Budget Check"
    )

    if remaining < 0:

        st.warning(
            "Planned costs are above the current "
            "trip budget."
        )

    elif remaining == 0:

        st.info(
            "The full trip budget is currently "
            "allocated."
        )

    elif (
        remaining
        <= total_budget * 0.10
    ):

        st.warning(
            "Less than 10% of the trip budget "
            "remains unallocated."
        )

    else:

        st.success(
            "The current plan still has room "
            "in the trip budget."
        )


# ============================================================
# MAIN BUDGET VIEW
# ============================================================

def show_budget(
    trip,
):
    """
    Main Budget tab.

    All values come from the shared
    calculate_budget() service.
    """

    trip_id = trip[
        "id"
    ]

    reservations = (
        get_trip_reservations(
            trip_id
        )
    )

    plans = (
        get_itinerary_plans(
            trip_id
        )
    )

    budget = calculate_budget(
        trip,
        reservations,
        plans,
    )

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    section_header(
        "Budget",
        "How fixed costs, reservations, and itinerary plans fit "
        "within the trip budget. Every page uses this same calculation.",
    )

    # --------------------------------------------------------
    # SUMMARY: donut + numbers
    # --------------------------------------------------------

    chart_col, numbers_col = st.columns(
        [1, 1.3],
        gap="large",
    )

    segments = [
        ("Flight", budget["flight_cost"], BUDGET_COLORS["flight"]),
        ("Accommodation", budget["accommodation_cost"], BUDGET_COLORS["accommodation"]),
        ("Other fixed costs", budget["other_fixed_costs"], BUDGET_COLORS["other"]),
        ("Reservations", budget["reservation_costs"], BUDGET_COLORS["reservations"]),
        ("Itinerary plans", budget["plan_costs"], BUDGET_COLORS["plans"]),
    ]

    with chart_col:

        with st.container(border=True):

            remaining = safe_float(budget["remaining"])

            st.markdown(
                donut_html(
                    segments,
                    budget["total_budget"],
                    money(remaining),
                    "remaining" if remaining >= 0 else "over budget",
                    size=200,
                ),
                unsafe_allow_html=True,
            )

            st.markdown(
                legend_html(
                    [
                        (label, money(value), color)
                        for label, value, color in segments
                        if safe_float(value) > 0
                    ]
                    + [("Unallocated", money(max(remaining, 0)), "var(--vm-accent-light)")]
                ),
                unsafe_allow_html=True,
            )

    with numbers_col:

        show_budget_summary(
            budget
        )

        show_budget_progress(
            budget
        )

        reserve = safe_float(
            trip["budget_reserve"]
        )

        if reserve > 0:

            if safe_float(budget["remaining"]) >= reserve:
                st.caption(
                    f"✓ Keeping your {money(reserve)} reserve rule "
                    f"({money(safe_float(budget['remaining']) - reserve)} to spare)."
                )
            else:
                st.caption(
                    f"⚠️ {money(reserve - safe_float(budget['remaining']))} below "
                    f"your {money(reserve)} reserve rule."
                )

    st.write("")

    # --------------------------------------------------------
    # DETAILS
    # --------------------------------------------------------

    breakdown_tab, fixed_tab, reservations_tab, itinerary_tab, checks_tab = st.tabs(
        [
            "Breakdown",
            "Fixed Costs",
            f"Reservations ({len(reservations)})",
            f"Itinerary ({len(plans)})",
            "Checks",
        ]
    )

    with breakdown_tab:
        show_cost_breakdown(
            budget
        )

    with fixed_tab:
        show_fixed_costs(
            trip,
            budget,
        )

    with reservations_tab:
        show_reservation_costs(
            reservations
        )

    with itinerary_tab:
        show_itinerary_costs(
            plans
        )

    with checks_tab:

        show_remaining_budget(
            budget
        )

        show_budget_check(
            budget
        )
