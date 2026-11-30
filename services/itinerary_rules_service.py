import json
import os
import shutil
import subprocess


# ============================================================
# PATHS
# ============================================================

RACKET_RULES_RUNNER = os.path.join(
    "racket",
    "itinerary_rules_runner.rkt",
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
# HELPERS
# ============================================================

def safe_float(
    value,
    default=None,
):
    """
    Safely convert a value to float.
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


def safe_int(
    value,
    default=None,
):
    """
    Safely convert a value to integer.
    """

    if value in (
        None,
        "",
    ):
        return default

    try:
        return int(
            value
        )

    except (
        TypeError,
        ValueError,
    ):
        return default


def escape_racket_string(
    value,
):
    """
    Escape text before placing it inside a Racket string.
    """

    text = str(
        value
    )

    text = text.replace(
        "\\",
        "\\\\",
    )

    text = text.replace(
        '"',
        '\\"',
    )

    return text


# ============================================================
# BUILD ITINERARY RULES DSL
# ============================================================

def build_itinerary_rules_dsl(
    rules,
):
    """
    Convert Python rule data into a Voyamesh
    Itinerary Rules DSL program.

    Example:

    (itinerary-rules
      (no-overlap)
      (max-daily-activities 4)
      (keep-free-time 2)
      (budget-limit 300)
      (protect "Colosseum Tour"))
    """

    lines = [
        "(itinerary-rules"
    ]

    # --------------------------------------------------------
    # NO OVERLAP
    # --------------------------------------------------------

    if rules.get(
        "no_overlap",
        False,
    ):
        lines.append(
            "  (no-overlap)"
        )

    # --------------------------------------------------------
    # MAX DAILY ACTIVITIES
    # --------------------------------------------------------

    max_daily = safe_int(
        rules.get(
            "max_daily_activities"
        )
    )

    if (
        max_daily is not None
        and max_daily > 0
    ):
        lines.append(
            "  "
            f"(max-daily-activities {max_daily})"
        )

    # --------------------------------------------------------
    # FREE TIME
    # --------------------------------------------------------

    free_time = safe_float(
        rules.get(
            "keep_free_time_hours"
        ),
        0.0,
    )

    if (
        free_time is not None
        and free_time >= 0
    ):
        lines.append(
            "  "
            f"(keep-free-time {free_time})"
        )

    # --------------------------------------------------------
    # BUDGET LIMIT
    # --------------------------------------------------------

    budget_limit = safe_float(
        rules.get(
            "budget_limit"
        )
    )

    if (
        budget_limit is not None
        and budget_limit >= 0
    ):
        lines.append(
            "  "
            f"(budget-limit {budget_limit})"
        )

    # --------------------------------------------------------
    # PROTECTED PLANS
    # --------------------------------------------------------

    protected_plans = rules.get(
        "protected_plans",
        [],
    )

    if protected_plans is None:
        protected_plans = []

    for plan_name in protected_plans:

        name = escape_racket_string(
            plan_name
        )

        if name.strip():

            lines.append(
                "  "
                f'(protect "{name}")'
            )

    lines.append(
        ")"
    )

    return "\n".join(
        lines
    )


# ============================================================
# RUN RACKET DSL
# ============================================================

def interpret_rules_with_racket(
    rules,
):
    """
    Send itinerary rules through the real Racket DSL.

    Returns a dictionary when successful.
    Returns None if Racket cannot execute the DSL.
    """

    racket = find_racket()

    if racket is None:
        return None

    if not os.path.exists(
        RACKET_RULES_RUNNER
    ):
        return None

    dsl_program = (
        build_itinerary_rules_dsl(
            rules
        )
    )

    try:

        result = subprocess.run(
            [
                racket,
                RACKET_RULES_RUNNER,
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
# PYTHON FALLBACK
# ============================================================

def normalize_rules_python(
    rules,
):
    """
    Python fallback if Racket is unavailable.
    """

    protected_plans = rules.get(
        "protected_plans",
        [],
    )

    if not isinstance(
        protected_plans,
        list,
    ):
        protected_plans = []

    return {
        "no_overlap":
            bool(
                rules.get(
                    "no_overlap",
                    False,
                )
            ),

        "max_daily_activities":
            safe_int(
                rules.get(
                    "max_daily_activities"
                )
            ),

        "keep_free_time_hours":
            safe_float(
                rules.get(
                    "keep_free_time_hours"
                ),
                0.0,
            ),

        "budget_limit":
            safe_float(
                rules.get(
                    "budget_limit"
                )
            ),

        "protected_plans":
            protected_plans,
    }


# ============================================================
# MAIN SERVICE FUNCTION
# ============================================================

def interpret_itinerary_rules(
    rules,
):
    """
    Main interface used by Voyamesh.

    The Racket Itinerary Rules DSL is the primary
    interpreter. Python is used only as a fallback.
    """

    racket_result = (
        interpret_rules_with_racket(
            rules
        )
    )

    if racket_result is not None:
        return racket_result

    return normalize_rules_python(
        rules
    )