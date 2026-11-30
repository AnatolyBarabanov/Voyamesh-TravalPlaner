# ============================================================
# BASIC HELPERS
# ============================================================

def safe_float(value):
    """
    Convert a value to float safely.

    Empty values, None, or invalid values become 0.
    """

    try:
        return float(value or 0)

    except (
        ValueError,
        TypeError,
    ):
        return 0.0


def money(value):
    """
    Format a number as US currency.

    Example:
        1250 -> $1,250.00
    """

    return (
        f"${safe_float(value):,.2f}"
    )


# ============================================================
# FIXED TRIP COSTS
# ============================================================

def calculate_fixed_costs(trip):
    """
    Calculate costs stored directly on the trip.

    These currently include:
        flight
        accommodation
        other fixed costs
    """

    flight_cost = safe_float(
        trip["flight_cost"]
    )

    accommodation_cost = (
        safe_float(
            trip[
                "accommodation_cost"
            ]
        )
    )

    other_fixed_costs = (
        safe_float(
            trip[
                "other_fixed_costs"
            ]
        )
    )

    return {
        "flight_cost":
            flight_cost,

        "accommodation_cost":
            accommodation_cost,

        "other_fixed_costs":
            other_fixed_costs,

        "fixed_costs":
            (
                flight_cost
                + accommodation_cost
                + other_fixed_costs
            ),
    }


# ============================================================
# RESERVATION COSTS
# ============================================================

def calculate_reservation_costs(
    reservations,
):
    """
    Calculate the total cost of saved reservations.
    """

    return sum(
        safe_float(
            reservation["cost"]
        )
        for reservation
        in reservations
    )


# ============================================================
# ITINERARY COSTS
# ============================================================

def calculate_plan_costs(
    plans,
):
    """
    Calculate the total cost of itinerary plans.
    """

    return sum(
        safe_float(
            plan["cost"]
        )
        for plan
        in plans
    )


# ============================================================
# COMPLETE TRIP BUDGET
# ============================================================

def calculate_budget(
    trip,
    reservations,
    plans,
):
    """
    Calculate the complete current trip budget.

    Returns the same dictionary structure used by
    Dashboard, Trip Overview, Itinerary, Explore,
    and Budget.
    """

    total_budget = safe_float(
        trip["total_budget"]
    )

    fixed = calculate_fixed_costs(
        trip
    )

    reservation_costs = (
        calculate_reservation_costs(
            reservations
        )
    )

    plan_costs = (
        calculate_plan_costs(
            plans
        )
    )

    planned_total = (
        fixed["fixed_costs"]
        + reservation_costs
        + plan_costs
    )

    remaining = (
        total_budget
        - planned_total
    )

    # --------------------------------------------------------
    # PERCENTAGE USED
    # --------------------------------------------------------

    if total_budget > 0:

        percentage_used = (
            planned_total
            / total_budget
        ) * 100

    else:

        percentage_used = 0.0

    # --------------------------------------------------------
    # AMOUNT OVER BUDGET
    # --------------------------------------------------------

    over_budget_amount = max(
        -remaining,
        0.0,
    )

    return {
        "total_budget":
            total_budget,

        "flight_cost":
            fixed[
                "flight_cost"
            ],

        "accommodation_cost":
            fixed[
                "accommodation_cost"
            ],

        "other_fixed_costs":
            fixed[
                "other_fixed_costs"
            ],

        "fixed_costs":
            fixed[
                "fixed_costs"
            ],

        "reservation_costs":
            reservation_costs,

        "plan_costs":
            plan_costs,

        "planned_total":
            planned_total,

        "remaining":
            remaining,

        "percentage_used":
            percentage_used,

        "over_budget":
            remaining < 0,

        "over_budget_amount":
            over_budget_amount,
    }


# ============================================================
# PROJECTED CHANGE
# ============================================================

def calculate_projected_budget(
    current_budget,
    old_cost,
    new_cost,
):
    """
    Calculate how an itinerary edit would affect
    the remaining trip budget.

    This does not change the database. It is only
    used for previewing a proposed change.
    """

    old_cost = safe_float(
        old_cost
    )

    new_cost = safe_float(
        new_cost
    )

    cost_difference = (
        new_cost
        - old_cost
    )

    current_remaining = (
        safe_float(
            current_budget[
                "remaining"
            ]
        )
    )

    projected_remaining = (
        current_remaining
        - cost_difference
    )

    return {
        "old_cost":
            old_cost,

        "new_cost":
            new_cost,

        "cost_difference":
            cost_difference,

        "current_remaining":
            current_remaining,

        "projected_remaining":
            projected_remaining,

        "over_budget":
            projected_remaining < 0,

        "over_budget_amount":
            max(
                -projected_remaining,
                0.0,
            ),
    }


# ============================================================
# BUDGET STATUS
# ============================================================

def get_budget_status(
    budget,
):
    """
    Return a simple status and message that views
    can display without duplicating budget logic.

    Status values:
        success
        warning
        info
    """

    total_budget = safe_float(
        budget.get(
            "total_budget",
            0,
        )
    )

    planned_total = safe_float(
        budget.get(
            "planned_total",
            0,
        )
    )

    remaining = safe_float(
        budget.get(
            "remaining",
            0,
        )
    )

    # --------------------------------------------------------
    # NO BUDGET
    # --------------------------------------------------------

    if total_budget <= 0:

        return (
            "info",
            "A trip budget has not been set yet.",
        )

    # --------------------------------------------------------
    # OVER BUDGET
    # --------------------------------------------------------

    if remaining < 0:

        return (
            "warning",
            "Current planned costs are "
            f"{money(abs(remaining))} "
            "over budget.",
        )

    # --------------------------------------------------------
    # WITHIN BUDGET
    # --------------------------------------------------------

    return (
        "success",
        "Current planned costs are within "
        f"budget with {money(remaining)} "
        "remaining.",
    )