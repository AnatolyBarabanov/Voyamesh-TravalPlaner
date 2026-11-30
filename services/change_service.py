from datetime import datetime, timedelta

from services.itinerary_rules_service import (
    interpret_itinerary_rules,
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


def parse_time(time_value):
    """
    Convert a stored HH:MM time into a datetime
    object for schedule calculations.

    Returns None if the value cannot be parsed.
    """

    if not time_value:
        return None

    # Streamlit time object
    if hasattr(
        time_value,
        "hour",
    ) and hasattr(
        time_value,
        "minute",
    ):

        return datetime(
            2000,
            1,
            1,
            time_value.hour,
            time_value.minute,
        )

    value = str(
        time_value
    ).strip()

    formats = [
        "%H:%M",
        "%H:%M:%S",
        "%I:%M %p",
    ]

    for time_format in formats:

        try:
            return datetime.strptime(
                value,
                time_format,
            )

        except ValueError:
            continue

    return None


def format_time(time_value):
    """
    Format a time for the UI.

    Example:
        17:30 -> 5:30 PM
    """

    parsed = parse_time(
        time_value
    )

    if parsed is None:
        return (
            str(time_value)
            if time_value
            else ""
        )

    return parsed.strftime(
        "%I:%M %p"
    ).lstrip("0")


def add_minutes(
    time_value,
    minutes,
):
    """
    Add or subtract minutes from a time.

    Returns HH:MM.
    """

    parsed = parse_time(
        time_value
    )

    if parsed is None:
        return ""

    updated = (
        parsed
        + timedelta(
            minutes=minutes
        )
    )

    return updated.strftime(
        "%H:%M"
    )


# ============================================================
# SCHEDULE OVERLAP
# ============================================================

def times_overlap(
    first_start,
    first_end,
    second_start,
    second_end,
):
    """
    Return True when two time ranges overlap.

    Missing or invalid times are treated as
    non-overlapping because Voyamesh does not have
    enough information to prove a conflict.
    """

    first_start_time = parse_time(
        first_start
    )

    first_end_time = parse_time(
        first_end
    )

    second_start_time = parse_time(
        second_start
    )

    second_end_time = parse_time(
        second_end
    )

    if any(
        value is None
        for value in [
            first_start_time,
            first_end_time,
            second_start_time,
            second_end_time,
        ]
    ):
        return False

    # Invalid ranges should not produce fake
    # schedule conflicts.
    if (
        first_end_time
        <= first_start_time
        or second_end_time
        <= second_start_time
    ):
        return False

    return (
        first_start_time
        < second_end_time
        and second_start_time
        < first_end_time
    )


# ============================================================
# FIND SCHEDULE CONFLICTS
# ============================================================

def find_schedule_conflicts(
    start_time,
    end_time,
    items,
):
    """
    Find items that overlap a proposed time range.
    """

    conflicts = []

    for item in items:

        item_data = dict(
            item
        )

        if times_overlap(
            start_time,
            end_time,
            item_data.get(
                "start_time"
            ),
            item_data.get(
                "end_time"
            ),
        ):

            conflicts.append(
                item_data
            )

    return conflicts


# ============================================================
# NEW PLAN ANALYSIS
# ============================================================

def analyze_new_plan(
    cost,
    remaining_budget,
    start_time,
    end_time,
    existing_items,
):
    """
    Analyze a new itinerary item before it is added.

    This interface is kept for Explore so the
    recommendation confirmation screen remains
    compatible.
    """

    cost = safe_float(
        cost
    )

    remaining_budget = (
        safe_float(
            remaining_budget
        )
    )

    projected_remaining = (
        remaining_budget
        - cost
    )

    conflicts = (
        find_schedule_conflicts(
            start_time,
            end_time,
            existing_items,
        )
    )

    protected_conflicts = [
        conflict
        for conflict in conflicts
        if bool(
            conflict.get(
                "protected",
                False,
            )
        )
    ]

    warnings = []

    # --------------------------------------------------------
    # BUDGET
    # --------------------------------------------------------

    if projected_remaining < 0:

        warnings.append(
            "Adding this plan would put the "
            f"trip ${abs(projected_remaining):,.2f} "
            "over budget."
        )

    # --------------------------------------------------------
    # SCHEDULE
    # --------------------------------------------------------

    if conflicts:

        warnings.append(
            "This plan overlaps with "
            f"{len(conflicts)} existing "
            "scheduled item"
            f"{'' if len(conflicts) == 1 else 's'}."
        )

    # --------------------------------------------------------
    # PROTECTED PLAN
    # --------------------------------------------------------

    if protected_conflicts:

        warnings.append(
            "At least one conflicting plan is "
            "protected and will not be moved "
            "automatically."
        )

    return {
        "projected_remaining":
            projected_remaining,

        "conflicts":
            conflicts,

        "protected_conflicts":
            protected_conflicts,

        "warnings":
            warnings,

        "has_conflicts":
            bool(conflicts),
    }


# ============================================================
# COMPARE PLAN CHANGES
# ============================================================

def compare_plan_changes(
    original,
    proposed,
):
    """
    Return the fields that changed between the
    original plan and the proposed plan.
    """

    fields = [
        "name",
        "plan_type",
        "plan_date",
        "start_time",
        "end_time",
        "cost",
        "location",
        "notes",
        "protected",
    ]

    changes = []

    for field in fields:

        old_value = original.get(
            field
        )

        new_value = proposed.get(
            field
        )

        if field == "cost":

            old_value = safe_float(
                old_value
            )

            new_value = safe_float(
                new_value
            )

        elif field == "protected":

            old_value = bool(
                old_value
            )

            new_value = bool(
                new_value
            )

        else:

            old_value = (
                ""
                if old_value is None
                else str(old_value)
            )

            new_value = (
                ""
                if new_value is None
                else str(new_value)
            )

        if old_value != new_value:

            changes.append(
                {
                    "field":
                        field,

                    "old":
                        old_value,

                    "new":
                        new_value,
                }
            )

    return changes


# ============================================================
# IDENTIFY AFFECTED PLANS
# ============================================================

def identify_affected_plans(
    proposed_plan,
    other_items,
):
    """
    Find plans affected by the proposed edit.

    Current prototype dependency:
        same date + schedule overlap

    Later versions can add travel-time and location
    dependencies without changing the UI workflow.
    """

    affected = []

    proposed_date = str(
        proposed_plan.get(
            "plan_date",
            "",
        )
    )

    for item in other_items:

        item_data = dict(
            item
        )

        item_date = str(
            item_data.get(
                "plan_date",
                "",
            )
        )

        if item_date != proposed_date:
            continue

        if not times_overlap(
            proposed_plan.get(
                "start_time"
            ),
            proposed_plan.get(
                "end_time"
            ),
            item_data.get(
                "start_time"
            ),
            item_data.get(
                "end_time"
            ),
        ):
            continue

        item_data[
            "relationship"
        ] = "schedule_conflict"

        item_data[
            "protected"
        ] = bool(
            item_data.get(
                "protected",
                False,
            )
        )

        affected.append(
            item_data
        )

    return affected


# ============================================================
# PLAN DURATION
# ============================================================

def plan_duration_minutes(
    start_time,
    end_time,
):
    """
    Return the duration between two times.

    Returns 0 if the times are invalid.
    """

    start = parse_time(
        start_time
    )

    end = parse_time(
        end_time
    )

    if (
        start is None
        or end is None
        or end <= start
    ):
        return 0

    return int(
        (
            end - start
        ).total_seconds()
        / 60
    )


# ============================================================
# ALTERNATIVE 1
# MOVE CHANGED PLAN
# ============================================================

def build_keep_protected_alternative(
    proposed_plan,
    protected_conflict,
):
    """
    Suggest moving the plan the user is editing so
    a protected plan remains untouched.

    The changed plan is placed 15 minutes before
    the protected item while keeping its duration.
    """

    duration = plan_duration_minutes(
        proposed_plan.get(
            "start_time"
        ),
        proposed_plan.get(
            "end_time"
        ),
    )

    protected_start = (
        protected_conflict.get(
            "start_time"
        )
    )

    if (
        duration <= 0
        or not protected_start
    ):
        return None

    new_end = add_minutes(
        protected_start,
        -15,
    )

    new_start = add_minutes(
        new_end,
        -duration,
    )

    if (
        not new_start
        or not new_end
    ):
        return None

    return {
        "type":
            "move_changed_plan",

        "title":
            (
                "Move the changed plan earlier"
            ),

        "description":
            (
                f"Move {proposed_plan.get('name', 'this plan')} "
                f"to {format_time(new_start)}–"
                f"{format_time(new_end)} so the protected "
                f"plan {protected_conflict.get('name', '')} "
                "stays unchanged."
            ),

        "target_plan_id":
            proposed_plan.get(
                "id"
            ),

        "new_start_time":
            new_start,

        "new_end_time":
            new_end,

        "protected_plan_id":
            protected_conflict.get(
                "id"
            ),
    }


# ============================================================
# ALTERNATIVE 2
# MOVE UNPROTECTED AFFECTED PLAN
# ============================================================

def build_move_unprotected_alternative(
    proposed_plan,
    conflict,
):
    """
    Suggest moving an unprotected connected plan
    after the proposed plan.

    Adds a 15-minute gap.
    """

    if bool(
        conflict.get(
            "protected",
            False,
        )
    ):
        return None

    # Reservations are not automatically changed.
    if (
        conflict.get(
            "source"
        )
        != "itinerary"
    ):
        return None

    duration = plan_duration_minutes(
        conflict.get(
            "start_time"
        ),
        conflict.get(
            "end_time"
        ),
    )

    proposed_end = (
        proposed_plan.get(
            "end_time"
        )
    )

    if (
        duration <= 0
        or not proposed_end
    ):
        return None

    new_start = add_minutes(
        proposed_end,
        15,
    )

    new_end = add_minutes(
        new_start,
        duration,
    )

    if (
        not new_start
        or not new_end
    ):
        return None

    return {
        "type":
            "move_affected_plan",

        "title":
            (
                "Move the flexible connected plan"
            ),

        "description":
            (
                f"Keep {proposed_plan.get('name', 'the changed plan')} "
                "at its proposed time and move "
                f"{conflict.get('name', 'the connected plan')} "
                f"to {format_time(new_start)}–"
                f"{format_time(new_end)}."
            ),

        "target_plan_id":
            conflict.get(
                "id"
            ),

        "new_start_time":
            new_start,

        "new_end_time":
            new_end,
    }


# ============================================================
# GENERATE ALTERNATIVES
# ============================================================

def generate_change_alternatives(
    proposed_plan,
    affected_plans,
):
    """
    Generate simple schedule alternatives.

    These are proposals only. Nothing is changed
    until the user explicitly approves an option.
    """

    alternatives = []

    # --------------------------------------------------------
    # PROTECTED CONFLICTS
    # --------------------------------------------------------

    for affected in affected_plans:

        if bool(
            affected.get(
                "protected",
                False,
            )
        ):

            alternative = (
                build_keep_protected_alternative(
                    proposed_plan,
                    affected,
                )
            )

            if alternative:
                alternatives.append(
                    alternative
                )

    # --------------------------------------------------------
    # FLEXIBLE CONFLICTS
    # --------------------------------------------------------

    for affected in affected_plans:

        if bool(
            affected.get(
                "protected",
                False,
            )
        ):
            continue

        alternative = (
            build_move_unprotected_alternative(
                proposed_plan,
                affected,
            )
        )

        if alternative:
            alternatives.append(
                alternative
            )

    # --------------------------------------------------------
    # KEEP CONFLICT
    # --------------------------------------------------------

    if affected_plans:

        alternatives.append(
            {
                "type":
                    "keep_conflict",

                "title":
                    "Keep the schedule as proposed",

                "description":
                    (
                        "Apply the proposed change without "
                        "moving connected plans. The schedule "
                        "conflict will remain and appear in "
                        "Change Center."
                    ),
            }
        )

    return alternatives


# ============================================================
# IMPACT EXPLANATION
# ============================================================

def build_impact_explanation(
    affected_plans,
    cost_difference,
    projected_remaining,
):
    """
    Build human-readable explanations for the
    Change Preview.
    """

    explanations = []

    # --------------------------------------------------------
    # SCHEDULE
    # --------------------------------------------------------

    if affected_plans:

        protected_count = sum(
            1
            for item in affected_plans
            if bool(
                item.get(
                    "protected",
                    False,
                )
            )
        )

        flexible_count = (
            len(affected_plans)
            - protected_count
        )

        explanations.append(
            f"The proposed time affects "
            f"{len(affected_plans)} connected "
            f"plan{'' if len(affected_plans) == 1 else 's'}."
        )

        if protected_count:

            explanations.append(
                f"{protected_count} affected "
                f"plan{'' if protected_count == 1 else 's'} "
                "are protected and will not be "
                "automatically moved."
            )

        if flexible_count:

            explanations.append(
                f"{flexible_count} affected "
                f"plan{'' if flexible_count == 1 else 's'} "
                "are flexible and can be included "
                "in an alternative proposal."
            )

    else:

        explanations.append(
            "The proposed time does not overlap "
            "with another saved plan."
        )

    # --------------------------------------------------------
    # COST
    # --------------------------------------------------------

    if cost_difference > 0:

        explanations.append(
            "This change increases planned trip "
            f"costs by ${cost_difference:,.2f}."
        )

    elif cost_difference < 0:

        explanations.append(
            "This change reduces planned trip "
            f"costs by ${abs(cost_difference):,.2f}."
        )

    else:

        explanations.append(
            "This change does not affect the "
            "planned trip cost."
        )

    # --------------------------------------------------------
    # PROJECTED BUDGET
    # --------------------------------------------------------

    if projected_remaining < 0:

        explanations.append(
            "After this change, the trip would be "
            f"${abs(projected_remaining):,.2f} "
            "over budget."
        )

    else:

        explanations.append(
            "After this change, "
            f"${projected_remaining:,.2f} would "
            "remain in the trip budget."
        )

    return explanations

# ============================================================
# ITINERARY RULES DSL
# ============================================================

def build_change_engine_rules(
    other_items,
    custom_rules=None,
):
    """
    Build the rule configuration used by the
    Voyamesh Change Engine.

    The rules are passed through the Racket
    Itinerary Rules DSL before the Change Engine
    uses them.

    Existing Voyamesh behavior is preserved:
    - schedule overlaps are checked
    - protected plans remain protected

    Additional DSL rules can be supplied later
    through custom_rules.
    """

    protected_plans = []

    for item in other_items:

        item_data = dict(
            item
        )

        if bool(
            item_data.get(
                "protected",
                False,
            )
        ):

            name = str(
                item_data.get(
                    "name",
                    "",
                )
            ).strip()

            if (
                name
                and name not in protected_plans
            ):

                protected_plans.append(
                    name
                )

    rules = {
        "no_overlap":
            True,

        "protected_plans":
            protected_plans,
    }

    if custom_rules:

        for key in [
            "no_overlap",
            "max_daily_activities",
            "keep_free_time_hours",
            "budget_limit",
        ]:

            if key in custom_rules:

                rules[
                    key
                ] = custom_rules[
                    key
                ]

        extra_protected = (
            custom_rules.get(
                "protected_plans",
                [],
            )
        )

        if isinstance(
            extra_protected,
            list,
        ):

            for name in extra_protected:

                name = str(
                    name
                ).strip()

                if (
                    name
                    and name not in rules[
                        "protected_plans"
                    ]
                ):

                    rules[
                        "protected_plans"
                    ].append(
                        name
                    )

    return rules


def get_change_engine_rules(
    other_items,
    custom_rules=None,
):
    """
    Send the current Change Engine rules through
    the Racket Itinerary Rules DSL.

    itinerary_rules_service automatically uses
    its Python fallback if Racket is unavailable.
    """

    raw_rules = (
        build_change_engine_rules(
            other_items,
            custom_rules,
        )
    )

    return interpret_itinerary_rules(
        raw_rules
    )


def apply_dsl_protection(
    items,
    itinerary_rules,
):
    """
    Apply protection information returned by the
    Itinerary Rules DSL.

    Database protection remains authoritative.
    A DSL-protected name can add protection, but
    the DSL never removes protection stored in
    the database.
    """

    protected_names = {
        str(
            name
        ).strip().lower()

        for name in itinerary_rules.get(
            "protected_plans",
            [],
        )

        if str(
            name
        ).strip()
    }

    updated_items = []

    for item in items:

        item_data = dict(
            item
        )

        name = str(
            item_data.get(
                "name",
                "",
            )
        ).strip().lower()

        database_protected = bool(
            item_data.get(
                "protected",
                False,
            )
        )

        dsl_protected = (
            name in protected_names
        )

        item_data[
            "protected"
        ] = (
            database_protected
            or dsl_protected
        )

        updated_items.append(
            item_data
        )

    return updated_items


# ============================================================
# DSL RULE CHECKS
# ============================================================

def get_items_for_date(
    plan_date,
    items,
):
    """
    Return itinerary/reservation items scheduled
    on the same date.
    """

    target_date = str(
        plan_date or ""
    )

    return [
        dict(item)
        for item in items
        if str(
            dict(item).get(
                "plan_date",
                "",
            )
        ) == target_date
    ]


def check_max_daily_activities(
    proposed_plan,
    other_items,
    max_daily_activities,
):
    """
    Check the DSL max-daily-activities rule.

    The proposed primary plan counts as one activity.
    """

    if (
        max_daily_activities is False
        or max_daily_activities is None
    ):
        return None

    try:
        maximum = int(
            max_daily_activities
        )

    except (
        TypeError,
        ValueError,
    ):
        return None

    if maximum <= 0:
        return None

    same_day_items = (
        get_items_for_date(
            proposed_plan.get(
                "plan_date"
            ),
            other_items,
        )
    )

    total = (
        len(same_day_items)
        + 1
    )

    if total <= maximum:
        return None

    return (
        f"This day would contain {total} scheduled "
        f"items, which is above the itinerary rule "
        f"limit of {maximum}."
    )


def calculate_free_time_hours(
    proposed_plan,
    other_items,
):
    """
    Estimate free time between scheduled items on
    the proposed day.

    Free time means gaps between valid scheduled
    items. Time before the first plan and after the
    last plan is not counted.
    """

    same_day_items = (
        get_items_for_date(
            proposed_plan.get(
                "plan_date"
            ),
            other_items,
        )
    )

    items = [
        dict(item)
        for item in same_day_items
    ]

    items.append(
        dict(
            proposed_plan
        )
    )

    valid_ranges = []

    for item in items:

        start = parse_time(
            item.get(
                "start_time"
            )
        )

        end = parse_time(
            item.get(
                "end_time"
            )
        )

        if (
            start is None
            or end is None
            or end <= start
        ):
            continue

        valid_ranges.append(
            (
                start,
                end,
            )
        )

    if len(valid_ranges) < 2:
        return 0.0

    valid_ranges.sort(
        key=lambda value:
            value[0]
    )

    free_minutes = 0

    previous_end = (
        valid_ranges[0][1]
    )

    for start, end in valid_ranges[1:]:

        if start > previous_end:

            free_minutes += int(
                (
                    start
                    - previous_end
                ).total_seconds()
                / 60
            )

        if end > previous_end:
            previous_end = end

    return (
        free_minutes
        / 60
    )


def check_free_time_rule(
    proposed_plan,
    other_items,
    required_hours,
):
    """
    Check the DSL keep-free-time rule.
    """

    if (
        required_hours is False
        or required_hours is None
    ):
        return None

    try:
        required = float(
            required_hours
        )

    except (
        TypeError,
        ValueError,
    ):
        return None

    if required <= 0:
        return None

    available = (
        calculate_free_time_hours(
            proposed_plan,
            other_items,
        )
    )

    if available >= required:
        return None

    return (
        f"This schedule leaves about "
        f"{available:.1f} hours of free time "
        f"between activities. The itinerary rule "
        f"asks for at least {required:.1f} hours."
    )


def check_budget_reserve_rule(
    projected_remaining,
    budget_limit,
):
    """
    Check the DSL budget-limit rule.

    In Voyamesh, budget-limit represents the
    minimum trip budget that should remain after
    the proposed change.
    """

    if (
        budget_limit is False
        or budget_limit is None
    ):
        return None

    try:
        minimum_remaining = float(
            budget_limit
        )

    except (
        TypeError,
        ValueError,
    ):
        return None

    if minimum_remaining < 0:
        return None

    if (
        projected_remaining
        >= minimum_remaining
    ):
        return None

    difference = (
        minimum_remaining
        - projected_remaining
    )

    return (
        "This change would leave "
        f"${projected_remaining:,.2f} in the trip "
        "budget, which is "
        f"${difference:,.2f} below the itinerary "
        f"rule reserve of "
        f"${minimum_remaining:,.2f}."
    )

# ============================================================
# COMPLETE PLAN CHANGE ANALYSIS
# ============================================================

def analyze_plan_change(
    original_plan,
    proposed_plan,
    other_items,
    current_remaining_budget,
    custom_rules=None,
):
    """
    Analyze an itinerary edit before anything is
    written to the database.
    """

    original = dict(
        original_plan
    )

    proposed = dict(
        proposed_plan
    )

    # --------------------------------------------------------
    # ITINERARY RULES DSL
    # --------------------------------------------------------

    itinerary_rules = (
        get_change_engine_rules(
            other_items,
            custom_rules,
        )
    )

    rule_aware_items = (
        apply_dsl_protection(
            other_items,
            itinerary_rules,
        )
    )

    changes = compare_plan_changes(
        original,
        proposed,
    )

    original_cost = safe_float(
        original.get(
            "cost"
        )
    )

    proposed_cost = safe_float(
        proposed.get(
            "cost"
        )
    )

    cost_difference = (
        proposed_cost
        - original_cost
    )

    projected_remaining = (
        safe_float(
            current_remaining_budget
        )
        - cost_difference
    )

    if itinerary_rules.get(
            "no_overlap",
            False,
    ):

        affected_plans = (
            identify_affected_plans(
                proposed,
                rule_aware_items,
            )
        )

    else:

        affected_plans = []

    protected_conflicts = [
        item
        for item in affected_plans
        if bool(
            item.get(
                "protected",
                False,
            )
        )
    ]

    unprotected_conflicts = [
        item
        for item in affected_plans
        if not bool(
            item.get(
                "protected",
                False,
            )
        )
    ]

    warnings = []

    # --------------------------------------------------------
    # DSL: MAX DAILY ACTIVITIES
    # --------------------------------------------------------

    daily_warning = (
        check_max_daily_activities(
            proposed,
            rule_aware_items,
            itinerary_rules.get(
                "max_daily_activities"
            ),
        )
    )

    if daily_warning:
        warnings.append(
            daily_warning
        )

    # --------------------------------------------------------
    # DSL: FREE TIME
    # --------------------------------------------------------

    free_time_warning = (
        check_free_time_rule(
            proposed,
            rule_aware_items,
            itinerary_rules.get(
                "keep_free_time_hours"
            ),
        )
    )

    if free_time_warning:
        warnings.append(
            free_time_warning
        )

    # --------------------------------------------------------
    # DSL: BUDGET RESERVE
    # --------------------------------------------------------

    rule_budget_warning = (
        check_budget_reserve_rule(
            projected_remaining,
            itinerary_rules.get(
                "budget_limit"
            ),
        )
    )

    if rule_budget_warning:
        warnings.append(
            rule_budget_warning
        )

    # --------------------------------------------------------
    # ORIGINAL PLAN IS PROTECTED
    # --------------------------------------------------------

    if bool(
        original.get(
            "protected",
            False,
        )
    ):

        warnings.append(
            "You are manually editing a protected "
            "plan. Voyamesh allows this because you "
            "are explicitly approving the change."
        )

    # --------------------------------------------------------
    # PROTECTED CONNECTED PLANS
    # --------------------------------------------------------

    if protected_conflicts:

        warnings.append(
            "The proposed change conflicts with a "
            "protected plan. Voyamesh will not move "
            "that protected plan automatically."
        )

    # --------------------------------------------------------
    # FLEXIBLE CONNECTED PLANS
    # --------------------------------------------------------

    if unprotected_conflicts:

        warnings.append(
            "The proposed change affects flexible "
            "plans. Voyamesh can suggest adjustments "
            "before anything is applied."
        )

    # --------------------------------------------------------
    # BUDGET
    # --------------------------------------------------------

    if projected_remaining < 0:

        warnings.append(
            "The proposed change would put the "
            f"trip ${abs(projected_remaining):,.2f} "
            "over budget."
        )

    alternatives = (
        generate_change_alternatives(
            proposed,
            affected_plans,
        )
    )

    impact_explanation = (
        build_impact_explanation(
            affected_plans,
            cost_difference,
            projected_remaining,
        )
    )

    return {
        "itinerary_rules":
            itinerary_rules,

        "rule_checks": {
            "max_daily_activities":
                daily_warning,

            "keep_free_time":
                free_time_warning,

            "budget_limit":
                rule_budget_warning,
        },

        "changes":
            changes,

        "cost_difference":
            cost_difference,

        "projected_remaining":
            projected_remaining,

        "affected_plans":
            affected_plans,

        # Compatibility with earlier itinerary code.
        "conflicts":
            affected_plans,

        "protected_conflicts":
            protected_conflicts,

        "unprotected_conflicts":
            unprotected_conflicts,

        "warnings":
            warnings,

        "alternatives":
            alternatives,

        "impact_explanation":
            impact_explanation,

        "has_changes":
            bool(changes),

        "has_conflicts":
            bool(affected_plans),

        "has_protected_conflicts":
            bool(
                protected_conflicts
            ),
    }


# ============================================================
# BUILD SELECTED ALTERNATIVE
# ============================================================

def build_alternative_proposal(
    original_plan,
    proposed_plan,
    alternative,
    affected_plans,
):
    """
    Convert a selected alternative into the final
    set of proposed database changes.

    Returns:
        primary_plan
        connected_changes
        alternative
    """

    primary_plan = dict(
        proposed_plan
    )

    connected_changes = []

    if not alternative:

        return {
            "primary_plan":
                primary_plan,

            "connected_changes":
                connected_changes,

            "alternative":
                None,
        }

    alternative_type = (
        alternative.get(
            "type"
        )
    )

    # --------------------------------------------------------
    # MOVE THE PLAN BEING EDITED
    # --------------------------------------------------------

    if (
        alternative_type
        == "move_changed_plan"
    ):

        primary_plan[
            "start_time"
        ] = alternative.get(
            "new_start_time",
            primary_plan.get(
                "start_time",
                "",
            ),
        )

        primary_plan[
            "end_time"
        ] = alternative.get(
            "new_end_time",
            primary_plan.get(
                "end_time",
                "",
            ),
        )

    # --------------------------------------------------------
    # MOVE A FLEXIBLE CONNECTED PLAN
    # --------------------------------------------------------

    elif (
        alternative_type
        == "move_affected_plan"
    ):

        target_id = (
            alternative.get(
                "target_plan_id"
            )
        )

        target = None

        for affected in affected_plans:

            if (
                affected.get(
                    "id"
                )
                == target_id
            ):
                target = dict(
                    affected
                )
                break

        if target is not None:

            # Protected plans are never automatically
            # moved.
            if bool(
                target.get(
                    "protected",
                    False,
                )
            ):
                return {
                    "primary_plan":
                        primary_plan,

                    "connected_changes":
                        [],

                    "alternative":
                        alternative,

                    "error":
                        (
                            "The selected connected "
                            "plan is protected."
                        ),
                }

            # Reservations are not automatically
            # changed.
            if (
                target.get(
                    "source"
                )
                != "itinerary"
            ):
                return {
                    "primary_plan":
                        primary_plan,

                    "connected_changes":
                        [],

                    "alternative":
                        alternative,

                    "error":
                        (
                            "Reservations cannot be "
                            "automatically moved."
                        ),
                }

            updated_target = dict(
                target
            )

            updated_target[
                "start_time"
            ] = alternative.get(
                "new_start_time",
                target.get(
                    "start_time",
                    "",
                ),
            )

            updated_target[
                "end_time"
            ] = alternative.get(
                "new_end_time",
                target.get(
                    "end_time",
                    "",
                ),
            )

            connected_changes.append(
                {
                    "original":
                        target,

                    "proposed":
                        updated_target,
                }
            )

    # --------------------------------------------------------
    # KEEP CONFLICT
    # --------------------------------------------------------

    elif (
        alternative_type
        == "keep_conflict"
    ):

        # No connected plans are changed.
        pass

    return {
        "primary_plan":
            primary_plan,

        "connected_changes":
            connected_changes,

        "alternative":
            alternative,
    }


# ============================================================
# VALIDATE FINAL CHANGE SET
# ============================================================

def validate_change_set(
    primary_plan,
    connected_changes,
    all_other_items,
):
    """
    Validate the final selected proposal after any
    connected plans have been moved.

    This gives the user a second schedule check
    before Apply.
    """

    primary = dict(
        primary_plan
    )

    connected_changes = (
        connected_changes
        or []
    )

    # IDs of connected itinerary plans that are being
    # replaced by their proposed versions.
    connected_ids = {
        change[
            "original"
        ].get(
            "id"
        )

        for change
        in connected_changes

        if change.get(
            "original"
        )
    }

    # --------------------------------------------------------
    # BUILD FINAL VERSION OF OTHER ITEMS
    # --------------------------------------------------------

    final_items = []

    for item in all_other_items:

        item_data = dict(
            item
        )

        item_id = item_data.get(
            "id"
        )

        source = item_data.get(
            "source"
        )

        if (
            source == "itinerary"
            and item_id in connected_ids
        ):
            continue

        final_items.append(
            item_data
        )

    for change in connected_changes:

        proposed_connected = dict(
            change[
                "proposed"
            ]
        )

        proposed_connected[
            "source"
        ] = "itinerary"

        final_items.append(
            proposed_connected
        )

    # --------------------------------------------------------
    # PRIMARY PLAN CONFLICTS
    # --------------------------------------------------------

    primary_conflicts = (
        identify_affected_plans(
            primary,
            final_items,
        )
    )

    # --------------------------------------------------------
    # CONNECTED PLAN CONFLICTS
    # --------------------------------------------------------

    connected_conflicts = []

    for change in connected_changes:

        connected_plan = dict(
            change[
                "proposed"
            ]
        )

        connected_plan_id = (
            connected_plan.get(
                "id"
            )
        )

        items_for_connected = []

        for item in final_items:

            item_data = dict(
                item
            )

            if (
                item_data.get(
                    "source"
                )
                == "itinerary"
                and item_data.get(
                    "id"
                )
                == connected_plan_id
            ):
                continue

            items_for_connected.append(
                item_data
            )

        # The primary plan is not part of
        # all_other_items, so add it here.
        primary_for_check = dict(
            primary
        )

        primary_for_check[
            "source"
        ] = "itinerary"

        items_for_connected.append(
            primary_for_check
        )

        conflicts = (
            identify_affected_plans(
                connected_plan,
                items_for_connected,
            )
        )

        if conflicts:

            connected_conflicts.append(
                {
                    "plan":
                        connected_plan,

                    "conflicts":
                        conflicts,
                }
            )

    # --------------------------------------------------------
    # WARNINGS
    # --------------------------------------------------------

    warnings = []

    if primary_conflicts:

        warnings.append(
            "The final primary plan still has a "
            "schedule conflict."
        )

    if connected_conflicts:

        warnings.append(
            "At least one connected plan still has "
            "a schedule conflict after the proposed "
            "adjustment."
        )

    protected_conflicts = [
        conflict
        for conflict
        in primary_conflicts
        if bool(
            conflict.get(
                "protected",
                False,
            )
        )
    ]

    if protected_conflicts:

        warnings.append(
            "The final schedule still conflicts "
            "with a protected plan."
        )

    return {
        "primary_conflicts":
            primary_conflicts,

        "connected_conflicts":
            connected_conflicts,

        "warnings":
            warnings,

        "is_clean":
            (
                not primary_conflicts
                and not connected_conflicts
            ),
    }