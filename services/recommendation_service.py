import json
import os
import shutil
import subprocess


# ============================================================
# CONFIGURATION
# ============================================================

RACKET_FILE = os.path.join(
    "racket",
    "recommendation_engine.rkt",
)

WINDOWS_RACKET_PATH = (
    r"C:\Program Files\Racket\racket.exe"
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


def normalize_text(value):
    """
    Normalize text for comparisons.
    """

    if value is None:
        return ""

    return str(value).strip().lower()


def activity_to_dict(activity):
    """
    Convert a SQLite Row or dictionary into a
    normal Python dictionary.
    """

    if isinstance(activity, dict):
        return dict(activity)

    try:
        return dict(activity)

    except (TypeError, ValueError):
        return {}


# ============================================================
# FIND RACKET
# ============================================================

def find_racket():
    """
    Find the Racket executable.

    First check PATH.

    Then check the normal Windows installation
    location used on the user's computer.
    """

    racket_path = shutil.which(
        "racket"
    )

    if racket_path:
        return racket_path

    if os.path.exists(
        WINDOWS_RACKET_PATH
    ):
        return WINDOWS_RACKET_PATH

    return None


# ============================================================
# PREFERENCE NORMALIZATION
# ============================================================

def normalize_preferences(
    preferences=None,
):
    """
    Normalize recommendation preferences.

    Expected values:
        interests
        max_activity_cost
        min_rating
        remaining_budget
    """

    preferences = (
        preferences
        if isinstance(
            preferences,
            dict,
        )
        else {}
    )

    interests = preferences.get(
        "interests",
        [],
    )

    if not isinstance(
        interests,
        list,
    ):
        interests = []

    clean_interests = [
        normalize_text(
            interest
        )
        for interest
        in interests
        if normalize_text(
            interest
        )
    ]

    max_activity_cost = (
        preferences.get(
            "max_activity_cost"
        )
    )

    if max_activity_cost in (
        None,
        "",
        "All",
    ):
        clean_max_cost = None

    else:
        clean_max_cost = safe_float(
            max_activity_cost
        )

    min_rating = preferences.get(
        "min_rating"
    )

    if min_rating in (
        None,
        "",
        "All",
    ):
        clean_min_rating = None

    else:
        clean_min_rating = safe_float(
            min_rating
        )

    remaining_budget = (
        preferences.get(
            "remaining_budget"
        )
    )

    if remaining_budget in (
        None,
        "",
    ):
        clean_remaining = None

    else:
        clean_remaining = safe_float(
            remaining_budget
        )

    return {
        "interests":
            clean_interests,

        "max_activity_cost":
            clean_max_cost,

        "min_rating":
            clean_min_rating,

        "remaining_budget":
            clean_remaining,
    }


# ============================================================
# PYTHON SCORE
# ============================================================

def calculate_python_score(
    activity,
    preferences,
):
    """
    Mirror the functional Racket scoring rules.

    Score:
        +4 category matches interest
        +2 within preferred activity cost
        +2 meets minimum rating
        +2 within remaining trip budget
        +1 featured

    The numeric score is used internally only.
    """

    activity = activity_to_dict(
        activity
    )

    preferences = (
        normalize_preferences(
            preferences
        )
    )

    score = 0
    reasons = []

    category = normalize_text(
        activity.get(
            "category"
        )
    )

    cost = safe_float(
        activity.get(
            "cost"
        )
    )

    rating = safe_float(
        activity.get(
            "rating"
        )
    )

    featured = bool(
        activity.get(
            "featured",
            False,
        )
    )

    # --------------------------------------------------------
    # INTEREST MATCH
    # --------------------------------------------------------

    if (
        category
        and category
        in preferences["interests"]
    ):

        score += 4

        reasons.append(
            "Matches one of your interests."
        )

    # --------------------------------------------------------
    # ACTIVITY COST PREFERENCE
    # --------------------------------------------------------

    max_cost = preferences[
        "max_activity_cost"
    ]

    if (
        max_cost is not None
        and cost <= max_cost
    ):

        score += 2

        reasons.append(
            "Fits your preferred activity cost."
        )

    # --------------------------------------------------------
    # RATING
    # --------------------------------------------------------

    minimum_rating = preferences[
        "min_rating"
    ]

    if (
        minimum_rating is not None
        and rating >= minimum_rating
    ):

        score += 2

        reasons.append(
            "Meets your preferred rating."
        )

    # --------------------------------------------------------
    # REMAINING TRIP BUDGET
    # --------------------------------------------------------

    remaining_budget = preferences[
        "remaining_budget"
    ]

    if (
        remaining_budget is not None
        and cost <= remaining_budget
    ):

        score += 2

        reasons.append(
            "Fits within your remaining trip budget."
        )

    # --------------------------------------------------------
    # FEATURED
    # --------------------------------------------------------

    if featured:

        score += 1

        reasons.append(
            "Featured Voyamesh activity."
        )

    # --------------------------------------------------------
    # DEFAULT EXPLANATION
    # --------------------------------------------------------

    if not reasons:

        reasons.append(
            "Available for your destination "
            "and current filters."
        )

    return {
        "score":
            score,

        "reasons":
            reasons,
    }


# ============================================================
# PYTHON FALLBACK RECOMMENDER
# ============================================================

def rank_with_python(
    activities,
    preferences,
):
    """
    Rank activities with Python using the same
    scoring rules as the Racket recommender.
    """

    ranked = []

    for activity in activities:

        activity_data = (
            activity_to_dict(
                activity
            )
        )

        scoring = (
            calculate_python_score(
                activity_data,
                preferences,
            )
        )

        activity_data[
            "_recommendation_score"
        ] = scoring[
            "score"
        ]

        activity_data[
            "why_this_fits"
        ] = scoring[
            "reasons"
        ]

        ranked.append(
            activity_data
        )

    ranked.sort(
        key=lambda item: (
            -safe_float(
                item.get(
                    "_recommendation_score"
                )
            ),
            -safe_float(
                item.get(
                    "rating"
                )
            ),
            safe_float(
                item.get(
                    "cost"
                )
            ),
            normalize_text(
                item.get(
                    "name"
                )
            ),
        )
    )

    return ranked


# ============================================================
# PREPARE RACKET PAYLOAD
# ============================================================

def build_racket_payload(
    activities,
    preferences,
):
    """
    Build JSON data sent to the Racket program
    through standard input.
    """

    clean_activities = []

    for activity in activities:

        data = activity_to_dict(
            activity
        )

        clean_activities.append(
            {
                "id":
                    data.get(
                        "id"
                    ),

                "destination":
                    data.get(
                        "destination",
                        "",
                    ),

                "name":
                    data.get(
                        "name",
                        "",
                    ),

                "category":
                    data.get(
                        "category",
                        "",
                    ),

                "description":
                    data.get(
                        "description",
                        "",
                    ),

                "cost":
                    safe_float(
                        data.get(
                            "cost"
                        )
                    ),

                "rating":
                    safe_float(
                        data.get(
                            "rating"
                        )
                    ),

                "duration_hours":
                    safe_float(
                        data.get(
                            "duration_hours",
                            1,
                        )
                    ),

                "location":
                    data.get(
                        "location",
                        "",
                    ),

                "indoor":
                    bool(
                        data.get(
                            "indoor",
                            False,
                        )
                    ),

                "featured":
                    bool(
                        data.get(
                            "featured",
                            False,
                        )
                    ),
            }
        )

    return {
        "activities":
            clean_activities,

        "preferences":
            normalize_preferences(
                preferences
            ),
    }


# ============================================================
# RUN RACKET
# ============================================================

def rank_with_racket(
    activities,
    preferences,
):
    """
    Run the functional Racket recommendation
    engine.

    Returns:
        ranked activity list on success
        None on failure

    A failure is intentionally non-fatal because
    Explore can fall back to Python.
    """

    racket_path = find_racket()

    if not racket_path:
        return None

    if not os.path.exists(
        RACKET_FILE
    ):
        return None

    payload = build_racket_payload(
        activities,
        preferences,
    )

    try:

        result = subprocess.run(
            [
                racket_path,
                RACKET_FILE,
            ],

            input=json.dumps(
                payload
            ),

            text=True,

            encoding="utf-8",

            errors="replace",

            capture_output=True,

            timeout=10,

            check=False,
        )

        if result.returncode != 0:
            return None

        output = (
            result.stdout.strip()
        )

        if not output:
            return None

        ranked = json.loads(
            output
        )

        if not isinstance(
            ranked,
            list,
        ):
            return None

        clean_ranked = []

        for activity in ranked:

            if not isinstance(
                activity,
                dict,
            ):
                continue

            # Keep the numeric score internal.
            # Explore should show Why This Fits,
            # not a score.
            reasons = activity.get(
                "why_this_fits",
                [],
            )

            if not isinstance(
                reasons,
                list,
            ):
                reasons = [
                    str(reasons)
                ]

            activity[
                "why_this_fits"
            ] = reasons

            clean_ranked.append(
                activity
            )

        return clean_ranked

    except (
        subprocess.SubprocessError,
        OSError,
        json.JSONDecodeError,
        TypeError,
        ValueError,
    ):
        return None


# ============================================================
# MAIN RECOMMENDATION FUNCTION
# ============================================================

def rank_recommendations(
    activities,
    preferences=None,
):
    """
    Main recommendation interface used by Explore.

    Racket is attempted first to demonstrate the
    functional programming integration required by
    the project.

    Python is used as a safe fallback.
    """

    activities = list(
        activities or []
    )

    preferences = (
        normalize_preferences(
            preferences
        )
    )

    if not activities:
        return []

    # --------------------------------------------------------
    # RACKET FIRST
    # --------------------------------------------------------

    racket_results = (
        rank_with_racket(
            activities,
            preferences,
        )
    )

    if racket_results is not None:
        return racket_results

    # --------------------------------------------------------
    # PYTHON FALLBACK
    # --------------------------------------------------------

    return rank_with_python(
        activities,
        preferences,
    )


# ============================================================
# COMPATIBILITY ALIAS
# ============================================================

def get_recommendations(
    activities,
    preferences=None,
):
    """
    Compatibility wrapper.

    This lets older view code call
    get_recommendations() while using the same
    recommendation engine.
    """

    return rank_recommendations(
        activities,
        preferences,
    )


# ============================================================
# WHY THIS FITS
# ============================================================

def get_why_this_fits(
    activity,
):
    """
    Return a clean explanation string for Explore.
    """

    activity = activity_to_dict(
        activity
    )

    reasons = activity.get(
        "why_this_fits",
        [],
    )

    if isinstance(
        reasons,
        str,
    ):
        return reasons

    if not isinstance(
        reasons,
        list,
    ):
        return (
            "Available for your destination "
            "and current filters."
        )

    clean_reasons = [
        str(reason).strip()
        for reason in reasons
        if str(reason).strip()
    ]

    if not clean_reasons:

        return (
            "Available for your destination "
            "and current filters."
        )

    return " ".join(
        clean_reasons
    )