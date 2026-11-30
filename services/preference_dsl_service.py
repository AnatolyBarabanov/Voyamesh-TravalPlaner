import json
import os
import shutil
import subprocess


# ============================================================
# PATHS
# ============================================================

RACKET_DSL_RUNNER = os.path.join(
    "racket",
    "trip_preference_runner.rkt",
)

WINDOWS_RACKET_PATH = (
    r"C:\Program Files\Racket\racket.exe"
)


# ============================================================
# RACKET
# ============================================================

def find_racket():
    """
    Find the Racket executable.

    First check PATH, then check the normal Windows
    installation location.
    """

    racket = shutil.which(
        "racket"
    )

    if racket:
        return racket

    if os.path.exists(
        WINDOWS_RACKET_PATH
    ):
        return WINDOWS_RACKET_PATH

    return None


# ============================================================
# VALUE HELPERS
# ============================================================

def safe_float(
    value,
    default=None,
):
    """
    Convert a value to float without crashing.
    """

    if value in (
        None,
        "",
    ):
        return default

    try:
        return float(
            value
        )

    except (
        TypeError,
        ValueError,
    ):
        return default


def normalize_list(
    value,
):
    """
    Convert preference values into a normal Python list.

    This supports lists as well as JSON strings stored
    in SQLite.
    """

    if value is None:
        return []

    if isinstance(
        value,
        list,
    ):
        return value

    if isinstance(
        value,
        tuple,
    ):
        return list(
            value
        )

    if isinstance(
        value,
        str,
    ):

        text = value.strip()

        if not text:
            return []

        # Try JSON first because interests and priorities
        # may come from SQLite as JSON strings.
        try:

            parsed = json.loads(
                text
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

        # Simple fallback for comma-separated text.
        return [
            item.strip()
            for item in text.split(",")
            if item.strip()
        ]

    return []


# ============================================================
# DSL TOKEN
# ============================================================

def dsl_symbol(
    value,
):
    """
    Convert a normal value into a safe Racket symbol.

    The current Voyamesh categories are simple values such
    as Art, Food, History, and Nature.

    Spaces are removed so a category remains one DSL token.
    """

    text = str(
        value
    ).strip()

    text = text.replace(
        " ",
        "-"
    )

    # Keep only characters that are safe for our small DSL.
    cleaned = "".join(
        character
        for character in text
        if (
            character.isalnum()
            or character in "-_"
        )
    )

    if not cleaned:
        return "Other"

    return cleaned


# ============================================================
# NORMALIZE PACE
# ============================================================

def normalize_pace(
    value,
):
    """
    Convert the application travel pace to one of the
    values accepted by the Racket DSL.
    """

    text = str(
        value or ""
    ).strip().lower()

    if text in {
        "relaxed",
        "balanced",
        "active",
    }:
        return text

    # Create Trip labels the active pace "Busy".
    if text in {
        "busy",
        "packed",
    }:
        return "active"

    return "balanced"


# ============================================================
# BUILD TRIP PREFERENCE DSL
# ============================================================

def build_trip_preference_dsl(
    preferences,
):
    """
    Convert Python preference data into a Voyamesh
    Trip Preference DSL program.

    Example result:

    (trip-preferences
      (interests Art History)
      (max-activity-cost 75)
      (minimum-rating 4.0)
      (pace relaxed)
      (priority Art))
    """

    interests = normalize_list(
        preferences.get(
            "interests"
        )
    )

    priorities = normalize_list(
        preferences.get(
            "priorities"
        )
    )

    max_cost = safe_float(
        preferences.get(
            "max_activity_cost"
        )
    )

    min_rating = safe_float(
        preferences.get(
            "min_rating"
        ),
        0.0,
    )

    pace = normalize_pace(
        preferences.get(
            "travel_pace"
        )
    )

    lines = [
        "(trip-preferences"
    ]

    # --------------------------------------------------------
    # INTERESTS
    # --------------------------------------------------------

    if interests:

        interest_tokens = " ".join(
            dsl_symbol(
                item
            )
            for item in interests
        )

        lines.append(
            f"  (interests {interest_tokens})"
        )

    else:

        lines.append(
            "  (interests)"
        )

    # --------------------------------------------------------
    # MAX ACTIVITY COST
    # --------------------------------------------------------

    if max_cost is not None:

        lines.append(
            "  "
            f"(max-activity-cost {max_cost})"
        )

    # --------------------------------------------------------
    # MINIMUM RATING
    # --------------------------------------------------------

    lines.append(
        "  "
        f"(minimum-rating {min_rating})"
    )

    # --------------------------------------------------------
    # TRAVEL PACE
    # --------------------------------------------------------

    lines.append(
        f"  (pace {pace})"
    )

    # --------------------------------------------------------
    # PRIORITIES
    # --------------------------------------------------------

    for priority in priorities:

        lines.append(
            "  "
            f"(priority "
            f"{dsl_symbol(priority)})"
        )

    lines.append(
        ")"
    )

    return "\n".join(
        lines
    )


# ============================================================
# RUN DSL THROUGH RACKET
# ============================================================

def interpret_preferences_with_racket(
    preferences,
):
    """
    Send real Voyamesh traveler preferences through
    the Racket Trip Preference DSL interpreter.

    Returns the interpreted dictionary on success.

    Returns None if Racket is unavailable or the
    interpreter cannot run.
    """

    racket = find_racket()

    if racket is None:
        return None

    if not os.path.exists(
        RACKET_DSL_RUNNER
    ):
        return None

    dsl_program = (
        build_trip_preference_dsl(
            preferences
        )
    )

    try:

        result = subprocess.run(
            [
                racket,
                RACKET_DSL_RUNNER,
            ],
            input=dsl_program,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=10,
            check=False,
        )

    except (
        OSError,
        subprocess.SubprocessError,
    ):
        return None

    if result.returncode != 0:
        return None

    output = result.stdout.strip()

    if not output:
        return None

    try:

        parsed = json.loads(
            output
        )

    except json.JSONDecodeError:
        return None

    if not isinstance(
        parsed,
        dict,
    ):
        return None

    return parsed


# ============================================================
# FALLBACK
# ============================================================

def normalize_preferences_python(
    preferences,
):
    """
    Python fallback.

    Racket is the primary DSL interpreter. This fallback
    prevents the application from becoming unusable if
    Racket is temporarily unavailable.
    """

    return {
        "interests":
            normalize_list(
                preferences.get(
                    "interests"
                )
            ),

        "max_activity_cost":
            safe_float(
                preferences.get(
                    "max_activity_cost"
                )
            ),

        "min_rating":
            safe_float(
                preferences.get(
                    "min_rating"
                ),
                0.0,
            ),

        "travel_pace":
            normalize_pace(
                preferences.get(
                    "travel_pace"
                )
            ),

        "priorities":
            normalize_list(
                preferences.get(
                    "priorities"
                )
            ),
    }


# ============================================================
# MAIN SERVICE FUNCTION
# ============================================================

def interpret_trip_preferences(
    preferences,
):
    """
    Main interface used by Voyamesh.

    Racket Trip Preference DSL is attempted first.
    Python is only used as a fallback.
    """

    racket_result = (
        interpret_preferences_with_racket(
            preferences
        )
    )

    if racket_result is not None:
        return racket_result

    return normalize_preferences_python(
        preferences
    )