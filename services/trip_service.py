from datetime import datetime, timedelta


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


def parse_date(value):
    """
    Convert a stored date into a Python date object.

    Supports:
        YYYY-MM-DD
        datetime
        date-like objects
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


# ============================================================
# TRIP DATES
# ============================================================

def get_trip_dates(trip):
    """
    Return every calendar date included in the trip.

    Example:
        June 10 through June 12

    returns:
        June 10
        June 11
        June 12
    """

    start_date = parse_date(
        trip["start_date"]
    )

    end_date = parse_date(
        trip["end_date"]
    )

    if (
        start_date is None
        or end_date is None
    ):
        return []

    if end_date < start_date:
        return []

    dates = []

    current_date = start_date

    while current_date <= end_date:

        dates.append(
            current_date
        )

        current_date += timedelta(
            days=1
        )

    return dates


# ============================================================
# PLANNING PROGRESS
# ============================================================

def calculate_planning_progress(
    trip,
    reservations,
    plans,
):
    """
    Calculate how many trip days currently contain
    at least one itinerary plan or reservation.

    IMPORTANT:
    This function returns a dictionary because the
    Dashboard and Trip Overview use the individual
    values as well as the percentage.

    Returns:
        {
            "total_days": int,
            "planned_days": int,
            "open_days": int,
            "percentage": int
        }
    """

    trip_dates = get_trip_dates(
        trip
    )

    total_days = len(
        trip_dates
    )

    if total_days == 0:

        return {
            "total_days": 0,
            "planned_days": 0,
            "open_days": 0,
            "percentage": 0,
        }

    planned_dates = set()

    # --------------------------------------------------------
    # ITINERARY PLANS
    # --------------------------------------------------------

    for plan in plans:

        plan_date = parse_date(
            plan["plan_date"]
        )

        if plan_date:
            planned_dates.add(
                plan_date
            )

    # --------------------------------------------------------
    # RESERVATIONS
    # --------------------------------------------------------

    for reservation in reservations:

        reservation_date = (
            parse_date(
                reservation[
                    "reservation_date"
                ]
            )
        )

        if reservation_date:
            planned_dates.add(
                reservation_date
            )

    # --------------------------------------------------------
    # ONLY COUNT DATES INSIDE THE TRIP
    # --------------------------------------------------------

    trip_date_set = set(
        trip_dates
    )

    planned_dates = (
        planned_dates
        & trip_date_set
    )

    planned_days = len(
        planned_dates
    )

    open_days = max(
        total_days - planned_days,
        0,
    )

    percentage = round(
        (
            planned_days
            / total_days
        )
        * 100
    )

    return {
        "total_days":
            total_days,

        "planned_days":
            planned_days,

        "open_days":
            open_days,

        "percentage":
            percentage,
    }


# ============================================================
# PROTECTED PLAN COUNT
# ============================================================

def get_protected_count(
    reservations,
    plans,
):
    """
    Count all protected reservations and itinerary
    plans.
    """

    protected_reservations = sum(
        1
        for reservation in reservations
        if bool(
            reservation["protected"]
        )
    )

    protected_plans = sum(
        1
        for plan in plans
        if bool(
            plan["protected"]
        )
    )

    return (
        protected_reservations
        + protected_plans
    )


# ============================================================
# SCHEDULE HELPERS
# ============================================================

def has_plan_name(
    plans,
    search_terms,
):
    """
    Check whether an itinerary plan contains one of
    the supplied words.

    Used only for simple planning checks.
    """

    terms = [
        str(term).lower()
        for term in search_terms
    ]

    for plan in plans:

        name = str(
            plan["name"] or ""
        ).lower()

        plan_type = str(
            plan["plan_type"] or ""
        ).lower()

        combined = (
            name
            + " "
            + plan_type
        )

        if any(
            term in combined
            for term in terms
        ):
            return True

    return False


def has_reservation_type(
    reservations,
    search_terms,
):
    """
    Check reservations for a matching type/name.
    """

    terms = [
        str(term).lower()
        for term in search_terms
    ]

    for reservation in reservations:

        name = str(
            reservation["name"]
            or ""
        ).lower()

        reservation_type = str(
            reservation[
                "reservation_type"
            ]
            or ""
        ).lower()

        combined = (
            name
            + " "
            + reservation_type
        )

        if any(
            term in combined
            for term in terms
        ):
            return True

    return False


# ============================================================
# TRIP HEALTH
# ============================================================

def build_trip_health(
    trip,
    reservations,
    plans,
):
    """
    Build concrete planning checks.

    Each item is returned as:
        (status, message)

    status values:
        success
        warning
        error
        info

    We intentionally do not create a fake numeric
    "Trip Health score."
    """

    health = []

    progress = (
        calculate_planning_progress(
            trip,
            reservations,
            plans,
        )
    )

    # --------------------------------------------------------
    # TRIP DATES
    # --------------------------------------------------------

    trip_dates = get_trip_dates(
        trip
    )

    if not trip_dates:

        health.append(
            (
                "error",
                "The trip dates need to be checked.",
            )
        )

        return health

    # --------------------------------------------------------
    # PLANNING COVERAGE
    # --------------------------------------------------------

    if (
        progress["planned_days"]
        == 0
    ):

        health.append(
            (
                "warning",
                "No trip days have plans yet.",
            )
        )

    elif (
        progress["open_days"]
        > 0
    ):

        open_days = (
            progress[
                "open_days"
            ]
        )

        day_word = (
            "day"
            if open_days == 1
            else "days"
        )

        health.append(
            (
                "info",
                f"{open_days} {day_word} "
                "still have no scheduled plans.",
            )
        )

    else:

        health.append(
            (
                "success",
                "Every trip day has at least "
                "one planned item.",
            )
        )

    # --------------------------------------------------------
    # BUDGET
    # --------------------------------------------------------

    total_budget = safe_float(
        trip["total_budget"]
    )

    fixed_costs = (
        safe_float(
            trip["flight_cost"]
        )
        +
        safe_float(
            trip[
                "accommodation_cost"
            ]
        )
        +
        safe_float(
            trip[
                "other_fixed_costs"
            ]
        )
    )

    reservation_costs = sum(
        safe_float(
            reservation["cost"]
        )
        for reservation
        in reservations
    )

    plan_costs = sum(
        safe_float(
            plan["cost"]
        )
        for plan
        in plans
    )

    planned_total = (
        fixed_costs
        + reservation_costs
        + plan_costs
    )

    if total_budget <= 0:

        health.append(
            (
                "info",
                "A trip budget has not been "
                "set yet.",
            )
        )

    elif planned_total > total_budget:

        over_budget = (
            planned_total
            - total_budget
        )

        health.append(
            (
                "error",
                "Current planned costs are "
                f"${over_budget:,.2f} over "
                "the trip budget.",
            )
        )

    else:

        remaining = (
            total_budget
            - planned_total
        )

        health.append(
            (
                "success",
                "The current plan is within "
                f"budget with ${remaining:,.2f} "
                "remaining.",
            )
        )

    # --------------------------------------------------------
    # FLIGHT
    # --------------------------------------------------------

    flight_booked = bool(
        trip["flight_booked"]
    )

    flight_in_schedule = (
        has_plan_name(
            plans,
            [
                "flight",
                "airport",
            ],
        )
        or
        has_reservation_type(
            reservations,
            [
                "flight",
                "airport",
            ],
        )
    )

    if flight_booked:

        health.append(
            (
                "success",
                "Flight is marked as booked.",
            )
        )

    elif flight_in_schedule:

        health.append(
            (
                "info",
                "Flight or airport plans are "
                "included in the trip, but the "
                "flight is not marked as booked.",
            )
        )

    else:

        health.append(
            (
                "info",
                "Flight is not marked as booked.",
            )
        )

    # --------------------------------------------------------
    # ACCOMMODATION
    # --------------------------------------------------------

    accommodation_booked = bool(
        trip[
            "accommodation_booked"
        ]
    )

    accommodation_in_schedule = (
        has_plan_name(
            plans,
            [
                "hotel",
                "accommodation",
                "check-in",
                "check in",
            ],
        )
        or
        has_reservation_type(
            reservations,
            [
                "hotel",
                "accommodation",
                "check-in",
                "check in",
            ],
        )
    )

    if accommodation_booked:

        health.append(
            (
                "success",
                "Accommodation is marked as "
                "booked.",
            )
        )

    elif accommodation_in_schedule:

        health.append(
            (
                "info",
                "Accommodation appears in the "
                "trip, but it is not marked as "
                "booked.",
            )
        )

    else:

        health.append(
            (
                "info",
                "Accommodation is not marked "
                "as booked.",
            )
        )

    # --------------------------------------------------------
    # PROTECTED PLANS
    # --------------------------------------------------------

    protected_count = (
        get_protected_count(
            reservations,
            plans,
        )
    )

    if protected_count > 0:

        plan_word = (
            "plan"
            if protected_count == 1
            else "plans"
        )

        health.append(
            (
                "success",
                f"{protected_count} protected "
                f"{plan_word} will be preserved "
                "when Voyamesh suggests changes.",
            )
        )

    else:

        health.append(
            (
                "info",
                "No plans are protected yet.",
            )
        )

    return health