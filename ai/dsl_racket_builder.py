"""
Voyamesh AI #2 — DSL Racket Builder
===================================

Turns natural language into programs written in Voyamesh's two custom
Racket DSLs, and helps developers check and understand DSL code.

    "I like history and food, want activities under $100, relaxed pace"
        ->
    (trip-preferences
      (interests History Food)
      (max-activity-cost 100)
      (pace relaxed))

SECURITY MODEL
--------------
The AI is never allowed to produce Racket that gets executed directly.

    Natural language
        -> AI (or offline parser) proposes CANDIDATE text
        -> Python tokenizer accepts ONLY: ( ) symbols numbers "strings"
           (no #lang, quotes, backquotes, commas, #-forms, brackets, ...)
        -> grammar check against the allowed commands of ONE DSL
        -> a CANONICAL program is re-printed from the parsed tree
           (the AI's original text is never forwarded)
        -> preview + human approval in the UI
        -> canonical program sent to the EXISTING Racket runner on stdin,
           where the authoritative interpreter validates it again

The runners only call (read) + the DSL interpreter, so even a program
that slipped past this module could not execute arbitrary code.
"""

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import List, Optional

from ai.ai_provider import (
    AIProviderError,
    get_provider,
    strip_code_fences,
)


# ============================================================
# CONSTANTS
# ============================================================

TRIP_PREFERENCES = "trip-preferences"
ITINERARY_RULES = "itinerary-rules"

DSL_TYPES = (TRIP_PREFERENCES, ITINERARY_RULES)

DSL_LABELS = {
    TRIP_PREFERENCES: "Trip Preference DSL",
    ITINERARY_RULES: "Itinerary Rules DSL",
}

MAX_PROGRAM_LENGTH = 2000
MAX_REQUEST_LENGTH = 1200
MAX_RULES = 30
MAX_SYMBOL_LENGTH = 40
MAX_STRING_LENGTH = 80

VALID_PACES = ("relaxed", "balanced", "active")

# Values offered by the Create Trip workflow. Unknown values are allowed
# by the Racket DSL, so they produce warnings rather than errors.
KNOWN_INTERESTS = [
    "Food", "History", "Museums", "Nature", "Shopping", "Nightlife",
    "Art", "Architecture", "Adventure", "Relaxation", "Family",
    "Local Culture",
]

KNOWN_PRIORITIES = [
    "Budget", "Comfort", "Convenience", "Food", "Activities",
    "Sightseeing", "Relaxation", "Local Experiences",
]

PACE_TO_TRIP_LABEL = {
    "relaxed": "Relaxed",
    "balanced": "Balanced",
    "active": "Busy",
}

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

RACKET_RUNNERS = {
    TRIP_PREFERENCES: os.path.join(
        PROJECT_ROOT, "racket", "trip_preference_runner.rkt"
    ),
    ITINERARY_RULES: os.path.join(
        PROJECT_ROOT, "racket", "itinerary_rules_runner.rkt"
    ),
}

WINDOWS_RACKET_PATH = r"C:\Program Files\Racket\racket.exe"


# ============================================================
# GRAMMAR
# ============================================================
#
# Each command: (argument kind, may it repeat?)
#
#   "none"          -> (no-overlap)
#   "symbols"       -> zero or more symbols
#   "symbol"        -> exactly one symbol
#   "pace"          -> one of relaxed / balanced / active
#   "number>=0"     -> one nonnegative number
#   "rating"        -> one number from 0 to 5
#   "int>0"         -> one positive whole number
#   "string"        -> one non-empty "quoted string"
#
# This mirrors racket/trip_preference_dsl.rkt and
# racket/itinerary_rules_dsl.rkt.

GRAMMAR = {
    TRIP_PREFERENCES: {
        "interests": ("symbols", False),
        "max-activity-cost": ("number>=0", False),
        "minimum-rating": ("rating", False),
        "pace": ("pace", False),
        "priority": ("symbol", True),
    },
    ITINERARY_RULES: {
        "no-overlap": ("none", False),
        "max-daily-activities": ("int>0", False),
        "keep-free-time": ("number>=0", False),
        "budget-limit": ("number>=0", False),
        "protect": ("string", True),
    },
}

COMMAND_HELP = {
    "interests": "(interests Food History ...) — activity categories",
    "max-activity-cost": "(max-activity-cost 100) — highest preferred activity price",
    "minimum-rating": "(minimum-rating 4.5) — lowest rating from 0 to 5",
    "pace": "(pace relaxed | balanced | active)",
    "priority": "(priority Budget) — one priority per command",
    "no-overlap": "(no-overlap) — plans may not overlap",
    "max-daily-activities": "(max-daily-activities 3) — whole number above 0",
    "keep-free-time": "(keep-free-time 2) — hours of free time per day",
    "budget-limit": "(budget-limit 300) — money to keep in reserve",
    "protect": '(protect "Colosseum Tour") — plan that must not move',
}


# ============================================================
# PARSED VALUES
# ============================================================

@dataclass(frozen=True)
class Symbol:
    name: str


@dataclass(frozen=True)
class String:
    value: str


@dataclass(frozen=True)
class Number:
    value: float
    text: str

    @property
    def is_integer_literal(self):
        return re.fullmatch(r"-?\d+", self.text) is not None


class DSLSyntaxError(Exception):
    """
    Raised by the tokenizer / reader for text that is not a valid
    Voyamesh DSL s-expression.
    """


# ============================================================
# TOKENIZER
# ============================================================

SYMBOL_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
NUMBER_PATTERN = re.compile(r"-?\d+(?:\.\d+)?")


def tokenize(text):
    """
    Split DSL text into tokens.

    Deliberately much smaller than Racket's reader: anything that is
    not a parenthesis, symbol, number, or simple string is rejected.
    """

    tokens = []
    index = 0
    length = len(text)

    while index < length:

        character = text[index]

        # Whitespace
        if character.isspace():
            index += 1
            continue

        # Line comment (allowed, then discarded)
        if character == ";":
            while index < length and text[index] != "\n":
                index += 1
            continue

        if character in "()":
            tokens.append(character)
            index += 1
            continue

        # String literal
        if character == '"':

            index += 1
            value = []

            while True:

                if index >= length:
                    raise DSLSyntaxError("A string is missing its closing quote.")

                current = text[index]

                if current == "\n":
                    raise DSLSyntaxError("Strings cannot span multiple lines.")

                if current == "\\":

                    if index + 1 < length and text[index + 1] in '"\\':
                        value.append(text[index + 1])
                        index += 2
                        continue

                    raise DSLSyntaxError(
                        "Only \\\" and \\\\ escapes are allowed in strings."
                    )

                if current == '"':
                    index += 1
                    break

                value.append(current)
                index += 1

            string_value = "".join(value)

            if len(string_value) > MAX_STRING_LENGTH:
                raise DSLSyntaxError(
                    f"Strings are limited to {MAX_STRING_LENGTH} characters."
                )

            tokens.append(String(string_value))
            continue

        # Number
        number_match = NUMBER_PATTERN.match(text, index)

        if number_match and (
            number_match.end() == length
            or text[number_match.end()] in " \t\r\n()"
        ):
            number_text = number_match.group(0)
            tokens.append(Number(float(number_text), number_text))
            index = number_match.end()
            continue

        # Symbol
        symbol_match = SYMBOL_PATTERN.match(text, index)

        if symbol_match and (
            symbol_match.end() == length
            or text[symbol_match.end()] in " \t\r\n()"
        ):
            name = symbol_match.group(0)

            if len(name) > MAX_SYMBOL_LENGTH:
                raise DSLSyntaxError(
                    f"Names are limited to {MAX_SYMBOL_LENGTH} characters."
                )

            tokens.append(Symbol(name))
            index = symbol_match.end()
            continue

        # Everything else: #lang, quote, quasiquote, unquote, brackets,
        # braces, |pipes|, #:keywords, #t, etc.
        snippet_match = re.match(r"[^\s()]{1,12}", text[index:])
        snippet = snippet_match.group(0) if snippet_match else character

        raise DSLSyntaxError(
            f"'{snippet}' is not allowed in a Voyamesh DSL program."
        )

    return tokens


# ============================================================
# READER
# ============================================================

def read_program(text):
    """
    Read exactly one top-level list:

        (head (command arg ...) (command arg ...) ...)

    Rules may contain only atoms, so the maximum depth is 2.
    """

    if len(text) > MAX_PROGRAM_LENGTH:
        raise DSLSyntaxError(
            f"Programs are limited to {MAX_PROGRAM_LENGTH} characters."
        )

    tokens = tokenize(text)

    if not tokens:
        raise DSLSyntaxError("The program is empty.")

    position = 0

    def expect_open():
        nonlocal position
        if position >= len(tokens) or tokens[position] != "(":
            raise DSLSyntaxError("Expected '(' to start a list.")
        position += 1

    expect_open()

    if position >= len(tokens) or not isinstance(tokens[position], Symbol):
        raise DSLSyntaxError(
            "A program must start with (trip-preferences ...) "
            "or (itinerary-rules ...)."
        )

    head = tokens[position].name
    position += 1

    if head not in DSL_TYPES:
        raise DSLSyntaxError(
            f"'{head}' is not a Voyamesh DSL. Programs must start with "
            "(trip-preferences ...) or (itinerary-rules ...)."
        )

    rules = []

    while True:

        if position >= len(tokens):
            raise DSLSyntaxError("Missing ')' at the end of the program.")

        token = tokens[position]

        if token == ")":
            position += 1
            break

        if token != "(":
            raise DSLSyntaxError(
                "Every rule must be written inside parentheses, "
                f"for example {COMMAND_HELP.get('pace')}."
            )

        position += 1
        rule = []

        while True:

            if position >= len(tokens):
                raise DSLSyntaxError("A rule is missing its closing ')'.")

            item = tokens[position]

            if item == ")":
                position += 1
                break

            if item == "(":
                raise DSLSyntaxError("Rules cannot contain nested lists.")

            rule.append(item)
            position += 1

        rules.append(rule)

        if len(rules) > MAX_RULES:
            raise DSLSyntaxError(f"Programs are limited to {MAX_RULES} rules.")

    if position != len(tokens):
        raise DSLSyntaxError(
            "Only one program is allowed. Extra text was found after it."
        )

    return head, rules


# ============================================================
# VALIDATION RESULT
# ============================================================

@dataclass
class ValidationResult:
    valid: bool
    dsl_type: Optional[str] = None
    canonical: str = ""
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    # [(command_name, [values...])] — only present when valid
    rules: list = field(default_factory=list)

    @property
    def label(self):
        return DSL_LABELS.get(self.dsl_type, "Unknown DSL")


def _format_atom(atom):
    if isinstance(atom, Symbol):
        return atom.name
    if isinstance(atom, Number):
        return atom.text
    if isinstance(atom, String):
        escaped = atom.value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return str(atom)


def _describe_atom(atom):
    if isinstance(atom, Symbol):
        return f"name '{atom.name}'"
    if isinstance(atom, Number):
        return f"number {atom.text}"
    if isinstance(atom, String):
        return f'text "{atom.value}"'
    return "value"


def _label_key(text):
    return re.sub(r"[\s_-]+", "", str(text)).lower()


def _check_arguments(command, kind, args, errors):
    """
    Check one rule's arguments. Appends to `errors` and returns
    the cleaned values for the canonical program.
    """

    def need_exactly_one():
        if len(args) != 1:
            errors.append(
                f"({command} ...) needs exactly one value. "
                f"Use {COMMAND_HELP[command]}."
            )
            return None
        return args[0]

    if kind == "none":
        if args:
            errors.append(f"({command}) does not take a value.")
        return []

    if kind == "symbols":
        bad = [a for a in args if not isinstance(a, Symbol)]
        if bad:
            errors.append(
                f"({command} ...) only accepts names such as Food or History, "
                f"not {_describe_atom(bad[0])}."
            )
        return args

    value = need_exactly_one()

    if value is None:
        return args

    if kind == "symbol":
        if not isinstance(value, Symbol):
            errors.append(
                f"({command} ...) needs a name such as Budget, "
                f"not {_describe_atom(value)}."
            )

    elif kind == "pace":
        if not isinstance(value, Symbol) or value.name not in VALID_PACES:
            errors.append(
                "pace must be relaxed, balanced, or active "
                f"(lowercase), not {_describe_atom(value)}."
            )

    elif kind == "number>=0":
        if not isinstance(value, Number) or value.value < 0:
            errors.append(f"{command} must be a number that is 0 or higher.")

    elif kind == "rating":
        if not isinstance(value, Number) or not 0 <= value.value <= 5:
            errors.append("minimum-rating must be a number from 0 to 5.")

    elif kind == "int>0":
        if (
            not isinstance(value, Number)
            or not value.is_integer_literal
            or value.value <= 0
        ):
            errors.append(f"{command} must be a whole number greater than 0.")

    elif kind == "string":
        if not isinstance(value, String) or not value.value.strip():
            errors.append(
                f'{command} needs a plan name in quotes, e.g. (protect "Colosseum Tour").'
            )

    return args


def validate_program(text, expected_type=None):
    """
    Validate DSL text against the allowed grammar.

    Never executes anything. Returns a ValidationResult whose
    `canonical` text is rebuilt from the parsed tree.
    """

    text = str(text or "")

    try:
        head, raw_rules = read_program(text)

    except DSLSyntaxError as error:
        return ValidationResult(valid=False, errors=[str(error)])

    if head not in GRAMMAR:
        return ValidationResult(
            valid=False,
            errors=[
                f"'{head}' is not a Voyamesh DSL. Programs must start with "
                "(trip-preferences ...) or (itinerary-rules ...)."
            ],
        )

    if expected_type and head != expected_type:
        return ValidationResult(
            valid=False,
            dsl_type=head,
            errors=[
                f"Expected the {DSL_LABELS[expected_type]}, "
                f"but this is the {DSL_LABELS[head]}."
            ],
        )

    grammar = GRAMMAR[head]
    errors = []
    warnings = []
    seen = set()
    cleaned_rules = []

    for rule in raw_rules:

        if not rule or not isinstance(rule[0], Symbol):
            errors.append("Every rule must start with a command name.")
            continue

        command = rule[0].name
        args = rule[1:]

        if command not in grammar:
            allowed = ", ".join(grammar)
            errors.append(
                f"Unknown command '{command}' for the {DSL_LABELS[head]}. "
                f"Allowed commands: {allowed}."
            )
            continue

        kind, repeatable = grammar[command]

        if command in seen and not repeatable:
            errors.append(f"({command} ...) appears more than once.")
            continue

        seen.add(command)

        before = len(errors)
        checked = _check_arguments(command, kind, args, errors)

        if len(errors) == before:
            cleaned_rules.append((command, list(checked)))

    # --------------------------------------------------------
    # Helpful (non-blocking) warnings
    # --------------------------------------------------------

    known_interest_keys = {_label_key(item) for item in KNOWN_INTERESTS}
    known_priority_keys = {
        _label_key(item) for item in KNOWN_PRIORITIES + KNOWN_INTERESTS
    }

    for command, args in cleaned_rules:

        if command == "interests":
            for atom in args:
                if _label_key(atom.name) not in known_interest_keys:
                    warnings.append(
                        f"'{atom.name}' is not one of the Voyamesh interest "
                        "categories, so it may not match any activity."
                    )
            if not args:
                warnings.append("(interests) is empty.")

        if command == "priority":
            if _label_key(args[0].name) not in known_priority_keys:
                warnings.append(
                    f"'{args[0].name}' is not a standard Voyamesh priority."
                )

    if not cleaned_rules and not errors:
        warnings.append("The program has no rules, so it only uses defaults.")

    if errors:
        return ValidationResult(
            valid=False, dsl_type=head, errors=errors, warnings=warnings
        )

    return ValidationResult(
        valid=True,
        dsl_type=head,
        canonical=format_program(head, cleaned_rules),
        warnings=warnings,
        rules=cleaned_rules,
    )


def format_program(head, rules):
    """
    Print a program in the same layout used by the Voyamesh services.
    """

    lines = [f"({head}"]

    for command, args in rules:
        parts = [command] + [_format_atom(atom) for atom in args]
        lines.append("  (" + " ".join(parts) + ")")

    lines[-1] = lines[-1] + ")"

    return "\n".join(lines)


# ============================================================
# EXPLAIN
# ============================================================

def explain_rules(dsl_type, rules):
    """
    Plain-language explanation of a validated program.
    """

    sentences = []

    for command, args in rules:

        if command == "interests":
            names = [_display_label(a.name, KNOWN_INTERESTS) for a in args]
            sentences.append(
                "Recommend activities related to " + _join(names) + "."
                if names else "No specific interests are set."
            )

        elif command == "max-activity-cost":
            sentences.append(
                f"Prefer activities that cost ${args[0].value:,.0f} or less."
            )

        elif command == "minimum-rating":
            sentences.append(
                f"Only suggest activities rated {args[0].text} or higher."
            )

        elif command == "pace":
            descriptions = {
                "relaxed": "a relaxed pace with fewer activities and more free time",
                "balanced": "a balanced mix of activities and free time",
                "active": "an active pace with more activities each day",
            }
            sentences.append(f"Plan for {descriptions[args[0].name]}.")

        elif command == "priority":
            sentences.append(
                f"Treat {_display_label(args[0].name, KNOWN_PRIORITIES)} "
                "as a priority."
            )

        elif command == "no-overlap":
            sentences.append("Plans are not allowed to overlap in time.")

        elif command == "max-daily-activities":
            sentences.append(
                f"Warn when a day has more than {args[0].text} activities."
            )

        elif command == "keep-free-time":
            sentences.append(
                f"Keep at least {args[0].text} hour(s) of free time each day."
            )

        elif command == "budget-limit":
            sentences.append(
                f"Warn if a change would leave less than "
                f"${args[0].value:,.0f} of the trip budget."
            )

        elif command == "protect":
            sentences.append(
                f"Never move \u201c{args[0].value}\u201d automatically."
            )

    if not sentences:
        sentences.append("This program only uses the DSL's default values.")

    return sentences


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _display_label(symbol_name, known):
    key = _label_key(symbol_name)
    for label in known:
        if _label_key(label) == key:
            return label
    return symbol_name.replace("-", " ")


def check_and_explain(text):
    """
    Developer helper for the Racket Development Department:
    validate pasted DSL code and explain it in plain language.
    """

    result = validate_program(text)

    explanation = (
        explain_rules(result.dsl_type, result.rules) if result.valid else []
    )

    return result, explanation


# ============================================================
# PYTHON MIRROR INTERPRETER
# ============================================================

def interpret_rules_python(dsl_type, rules):
    """
    Produce the same JSON structure as the Racket interpreters.
    Used only when Racket is not installed.
    """

    def first(command):
        for name, args in rules:
            if name == command:
                return args
        return None

    if dsl_type == TRIP_PREFERENCES:

        interests = first("interests")
        max_cost = first("max-activity-cost")
        rating = first("minimum-rating")
        pace = first("pace")

        return {
            "interests": [a.name for a in interests] if interests else [],
            "max_activity_cost": max_cost[0].value if max_cost else None,
            "min_rating": rating[0].value if rating else 0,
            "travel_pace": pace[0].name if pace else "balanced",
            "priorities": [
                args[0].name for name, args in rules if name == "priority"
            ],
        }

    max_daily = first("max-daily-activities")
    free_time = first("keep-free-time")
    budget = first("budget-limit")

    return {
        "no_overlap": first("no-overlap") is not None,
        "max_daily_activities": int(max_daily[0].value) if max_daily else None,
        "keep_free_time_hours": free_time[0].value if free_time else 0,
        "budget_limit": budget[0].value if budget else None,
        "protected_plans": [
            args[0].value for name, args in rules if name == "protect"
        ],
    }


# ============================================================
# RUN THROUGH THE EXISTING RACKET INTERPRETERS
# ============================================================

def find_racket():
    racket = shutil.which("racket")
    if racket:
        return racket
    if os.path.exists(WINDOWS_RACKET_PATH):
        return WINDOWS_RACKET_PATH
    return None


@dataclass
class InterpretationResult:
    success: bool
    engine: str              # "Racket" or "Python fallback"
    data: dict = field(default_factory=dict)
    error: str = ""


def run_validated_program(validation, racket_path="auto"):
    """
    Send an APPROVED, VALIDATED program to the existing Racket runner.

    Only `validation.canonical` is sent — never the AI's raw text.
    If Racket is not installed, the Python mirror interpreter is used
    and the result says so.
    """

    if not validation.valid:
        return InterpretationResult(
            success=False,
            engine="none",
            error="Only validated programs can be interpreted.",
        )

    racket = find_racket() if racket_path == "auto" else racket_path
    runner = RACKET_RUNNERS[validation.dsl_type]

    if racket and os.path.exists(runner):

        try:
            completed = subprocess.run(
                [racket, runner],
                input=validation.canonical,
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                timeout=15,
                check=False,
                cwd=PROJECT_ROOT,
            )

        except (OSError, subprocess.SubprocessError):
            completed = None

        if completed is not None:

            if completed.returncode == 0:
                try:
                    data = json.loads(completed.stdout.strip())
                    if isinstance(data, dict):
                        return InterpretationResult(True, "Racket", data)
                except json.JSONDecodeError:
                    pass

                return InterpretationResult(
                    False, "Racket", error="Racket returned output that was not JSON."
                )

            # The authoritative interpreter rejected the program.
            message = (completed.stderr or "").strip().splitlines()
            return InterpretationResult(
                False,
                "Racket",
                error=message[0] if message else "The Racket interpreter rejected the program.",
            )

        # Could not start Racket — fall through to the Python mirror.

    data = interpret_rules_python(validation.dsl_type, validation.rules)

    return InterpretationResult(True, "Python fallback", data)


# ============================================================
# OFFLINE NATURAL-LANGUAGE PARSER
# ============================================================

NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "a couple": 2, "an": 1, "a": 1,
}

NUM = r"(\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|a couple|an|a)"

INTEREST_KEYWORDS = {
    "Food": r"food|foodie|eat|eating|cuisine|culinary|restaurants?|cooking|pasta|pizza|gelato|wine",
    "History": r"history|historic|historical|ancient|ruins",
    "Museums": r"museums?",
    "Nature": r"nature|parks?|gardens?|hik(e|es|ing)|outdoors?|scenery",
    "Shopping": r"shopping|shops|boutiques?",
    "Nightlife": r"nightlife|bars|clubs|night out",
    "Art": r"art|arts|galler(y|ies)|paintings?",
    "Architecture": r"architecture|cathedrals?|churches|buildings",
    "Adventure": r"adventure|adventurous|adrenaline|kayak(ing)?",
    "Relaxation": r"relaxation|spa|unwind",
    "Family": r"family|kids|children",
    "Local Culture": r"local culture|culture|cultural|locals|authentic",
}

PRIORITY_KEYWORDS = {
    "Budget": r"budget|money|cheap|saving|price",
    "Comfort": r"comfort|comfortable",
    "Convenience": r"convenien(ce|t)|easy",
    "Food": r"food|eating",
    "Activities": r"activities",
    "Sightseeing": r"sightseeing|sights|landmarks",
    "Relaxation": r"relaxation|rest|relaxing",
    "Local Experiences": r"local experiences?|locals",
}


def _number(text):
    text = text.strip().lower()
    if text in NUMBER_WORDS:
        return NUMBER_WORDS[text]
    return float(text.replace(",", ""))


def _number_text(value):
    value = float(value)
    return str(int(value)) if value.is_integer() else str(value)


def _symbol_for(label):
    return label.replace(" ", "-")


def parse_preferences_offline(request):
    """
    Deterministic keyword parser for the Trip Preference DSL.
    Returns DSL text or None when nothing was recognized.
    """

    text = request.lower()
    rules = []

    # Interests ------------------------------------------------
    found = []
    for label, pattern in INTEREST_KEYWORDS.items():
        match = re.search(rf"\b({pattern})\b", text)
        if match:
            found.append((match.start(), label))

    # "local culture" also contains "culture"; keep one.
    interests = []
    for _, label in sorted(found):
        if label not in interests:
            interests.append(label)

    # Priority-only mentions should not become interests.
    priority_clause = re.search(
        r"(priorit\w*|care (?:the )?most about|most important(?: thing)? (?:is|are)|focus on)\s+([^.;!?]+)",
        text,
    )

    if interests:
        rules.append(
            "(interests " + " ".join(_symbol_for(i) for i in interests) + ")"
        )

    # Max activity cost ---------------------------------------
    cost = re.search(
        r"(?:under|below|less than|cheaper than|at most|up to|no more than|max(?:imum)?(?: of)?)\s*\$\s*(\d[\d,]*(?:\.\d+)?)",
        text,
    ) or re.search(
        r"(?:under|below|less than|cheaper than|at most|up to|no more than)\s*(\d[\d,]*(?:\.\d+)?)\s*(?:dollars|usd|bucks|\$)",
        text,
    ) or re.search(
        r"\$\s*(\d[\d,]*(?:\.\d+)?)\s*(?:or less|max(?:imum)?|tops|each|per activity)",
        text,
    )

    if cost and not re.search(
        r"(keep|leave|reserve|save|left over|leftover|buffer)[^.]{0,20}" + re.escape(cost.group(0)),
        text,
    ):
        rules.append(f"(max-activity-cost {_number_text(_number(cost.group(1)))})")

    # Minimum rating ------------------------------------------
    rating = re.search(
        r"(\d(?:\.\d)?)\s*(?:\+|stars?|\u2605|or (?:higher|better|above|more))",
        text,
    ) or re.search(
        r"(?:rated|rating(?: of)?|ratings?)\s*(?:at least|above|over|of at least)?\s*(\d(?:\.\d)?)",
        text,
    )

    if rating:
        value = float(rating.group(1))
        if 0 <= value <= 5:
            rules.append(f"(minimum-rating {_number_text(value)})")

    # Pace ----------------------------------------------------
    if re.search(r"\b(relaxed|slow|laid[- ]back|chill|easy[- ]going|leisurely|not rushed)\b", text):
        rules.append("(pace relaxed)")
    elif re.search(r"\b(active|busy|packed|fast[- ]paced|action[- ]packed|full days?)\b", text):
        rules.append("(pace active)")
    elif re.search(r"\b(balanced|moderate|mix of)\b", text):
        rules.append("(pace balanced)")

    # Priorities ----------------------------------------------
    priorities = []

    if priority_clause:
        clause = priority_clause.group(2)
        for label, pattern in PRIORITY_KEYWORDS.items():
            if re.search(rf"\b({pattern})\b", clause) and label not in priorities:
                priorities.append(label)

    if re.search(r"\bon a (tight )?budget\b", text) and "Budget" not in priorities:
        priorities.append("Budget")

    for label in priorities:
        rules.append(f"(priority {_symbol_for(label)})")

    if not rules:
        return None

    return format_raw(TRIP_PREFERENCES, rules)


def parse_rules_offline(request):
    """
    Deterministic keyword parser for the Itinerary Rules DSL.
    Returns DSL text or None when nothing was recognized.
    """

    lowered = request.lower()
    rules = []

    # No overlap ----------------------------------------------
    if re.search(r"overlap|double[- ]book|clash", lowered):
        allows = re.search(r"\ballow(?:ing)?\s+(?:\w+\s+)?overlap", lowered)
        negated = re.search(r"(don'?t|do not|never|no|not)\s+(?:\w+\s+){0,2}allow", lowered)
        if not allows or negated:
            rules.append("(no-overlap)")

    # Max daily activities ------------------------------------
    daily = re.search(
        rf"(?:max(?:imum)?(?: of)?|at most|no more than|up to|limit(?: of| to)?|only|cap(?: at)?)\s*{NUM}\s*(?:activities|things|plans|items|stops|events)\s*(?:a|per|each)\s*day",
        lowered,
    ) or re.search(
        rf"{NUM}\s*(?:activities|things|plans|items|stops|events)\s*(?:a|per|each)\s*day\s*(?:max(?:imum)?|at most|tops)?",
        lowered,
    )

    if daily:
        value = _number(daily.group(1))
        if float(value).is_integer() and value > 0:
            rules.append(f"(max-daily-activities {int(value)})")

    # Free time -----------------------------------------------
    free = re.search(
        rf"{NUM}\s*(?:hours?|hrs?)\s*(?:of\s*)?(?:free|downtime|down time|rest|break|open)",
        lowered,
    ) or re.search(
        rf"(?:free time|downtime|rest)\s*(?:of\s*)?(?:at least\s*)?{NUM}\s*(?:hours?|hrs?)",
        lowered,
    ) or re.search(
        rf"keep\s*{NUM}\s*(?:hours?|hrs?)\s*free",
        lowered,
    )

    if free:
        rules.append(f"(keep-free-time {_number_text(_number(free.group(1)))})")

    # Budget reserve ------------------------------------------
    reserve = re.search(
        r"(?:keep|leave|save|reserve|hold back|set aside|buffer of|cushion of)\s*(?:at least\s*|a\s*)?\$?\s*(\d[\d,]*(?:\.\d+)?)",
        lowered,
    ) or re.search(
        r"\$\s*(\d[\d,]*(?:\.\d+)?)\s*(?:reserve|buffer|cushion|left|leftover|remaining|in reserve)",
        lowered,
    )

    if reserve:
        rules.append(f"(budget-limit {_number_text(_number(reserve.group(1)))})")

    # Protected plans -----------------------------------------
    protected = []

    for quoted in re.findall(r"[\"\u201c]([^\"\u201d]{1,80})[\"\u201d]", request):
        if quoted.strip():
            protected.append(quoted.strip())

    for match in re.finditer(
        r"(?:protect|don'?t (?:move|change|touch)|do not (?:move|change|touch)|never (?:move|change)|lock)\s+(?:my |the |our )?([A-Z][\w'&]*(?:\s+[A-Z][\w'&]*)*)",
        request,
    ):
        name = match.group(1).strip()
        if name and name not in protected:
            protected.append(name)

    for name in protected:
        safe = name.replace("\\", "").replace('"', "")
        rules.append(f'(protect "{safe}")')

    if not rules:
        return None

    return format_raw(ITINERARY_RULES, rules)


def format_raw(head, rule_texts):
    return "\n".join([f"({head}"] + [f"  {r}" for r in rule_texts]) + ")"


# ============================================================
# AI PROMPT
# ============================================================

SYSTEM_PROMPT = """You are the DSL Racket Builder for Voyamesh Systems.
Convert the traveler's or developer's request into programs written in
Voyamesh's custom Racket DSLs. Output ONLY the DSL program(s): no prose,
no explanations, no markdown fences, no #lang line, no other Racket code.

TRIP PREFERENCE DSL
(trip-preferences
  (interests Food History)        ; zero or more names
  (max-activity-cost 100)         ; nonnegative number
  (minimum-rating 4.5)            ; number from 0 to 5
  (pace relaxed)                  ; relaxed | balanced | active
  (priority Budget))              ; one name per priority, may repeat
Known interests: Food History Museums Nature Shopping Nightlife Art
Architecture Adventure Relaxation Family Local-Culture
Known priorities: Budget Comfort Convenience Food Activities Sightseeing
Relaxation Local-Experiences

ITINERARY RULES DSL
(itinerary-rules
  (no-overlap)                    ; no value
  (max-daily-activities 3)        ; whole number above 0
  (keep-free-time 2)              ; hours, nonnegative number
  (budget-limit 300)              ; money to keep in reserve
  (protect "Colosseum Tour"))     ; quoted plan name, may repeat

Rules:
- Use only the commands above. Each command appears once, except
  priority and protect.
- Leave out anything the request does not mention. Never invent values.
- Names are single words; join multi-word names with hyphens.
- If the request mentions both preferences and itinerary rules, output
  one program of each kind, one after the other."""


def build_user_prompt(request, target):
    if target == TRIP_PREFERENCES:
        scope = "Output only a (trip-preferences ...) program."
    elif target == ITINERARY_RULES:
        scope = "Output only an (itinerary-rules ...) program."
    else:
        scope = "Choose whichever DSL(s) the request needs."
    return f"{scope}\n\nRequest:\n{request}"


# ============================================================
# EXTRACT CANDIDATE PROGRAMS FROM AI OUTPUT
# ============================================================

SUSPICIOUS_HEADS = (
    "define", "require", "system", "process", "eval", "lambda", "let",
    "module", "load", "delete", "file", "open", "shell", "exec",
)


def extract_candidates(text):
    """
    Find top-level parenthesized expressions in AI output.

    Keeps DSL programs and anything that looks like other Racket code
    (so the UI can show it as REJECTED). Ordinary prose in parentheses
    is ignored. Returns (candidates, notes).
    """

    text = strip_code_fences(text)
    candidates = []
    notes = []

    if "#lang" in text:
        notes.append("The AI included a #lang line; it was ignored.")

    index = 0
    length = len(text)

    while index < length:

        if text[index] != "(":
            index += 1
            continue

        depth = 0
        in_string = False
        end = None
        cursor = index

        while cursor < length:
            char = text[cursor]
            if in_string:
                if char == "\\":
                    cursor += 2
                    continue
                if char == '"':
                    in_string = False
            elif char == '"':
                in_string = True
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0:
                    end = cursor
                    break
            cursor += 1

        if end is None:
            fragment = text[index:].strip()
            if re.match(r"\(\s*(trip-preferences|itinerary-rules)\b", fragment):
                candidates.append(fragment)
            break

        expression = text[index:end + 1]
        head = re.match(r"\(\s*([^\s()]+)", expression)
        # Racket is case-sensitive: "(let ...)" is code, "(Let me know)" is prose.
        head_name = head.group(1) if head else ""

        if head_name in DSL_TYPES or head_name in SUSPICIOUS_HEADS:
            candidates.append(expression)

        index = end + 1

    leftover = text
    for candidate in candidates:
        leftover = leftover.replace(candidate, "")
    if leftover.replace("#lang racket", "").strip():
        notes.append("Extra text from the AI outside the DSL program was ignored.")

    return candidates, notes


# ============================================================
# REQUEST REVIEW (Paradigm Audit fixes, November 2026)
# ============================================================
#
# The audit found that AI output can pass the grammar check and still
# not mean what the person asked:
#   - an imperative instruction ("loop through each day and drop the
#     cheapest activity") was turned into a declarative limit without
#     saying that the "drop" step was not applied;
#   - a time window ("evenings after 6pm free") was silently left out;
#   - a value nobody asked for (interest Family) was added.
# These checks compare the request with the programs and tell the
# person what was not applied or was not asked for, before approval.

PROCEDURAL_PATTERN = re.compile(
    r"\b(loop(?:s|ing)?\s+(?:through|over)|for\s+each|iterate|drop|remove|delete|sort)\b",
    re.IGNORECASE,
)

TIME_WINDOW_PATTERN = re.compile(
    r"\b\d{1,2}(?::\d{2})?\s*(?:am|pm)\b|\b(?:evenings?|mornings?|afternoons?|nights?)\b",
    re.IGNORECASE,
)

# Words that show the request really asked for a value.
GROUNDING_WORDS = {
    "Food": ["food", "eat", "restaurant", "cuisine", "dining", "culinary"],
    "History": ["history", "historic", "ancient", "ruins"],
    "Museums": ["museum"],
    "Nature": ["nature", "park", "hike", "hiking", "outdoor", "garden"],
    "Shopping": ["shop", "market"],
    "Nightlife": ["nightlife", "bar", "club"],
    "Art": ["art", "gallery", "painting"],
    "Architecture": ["architecture", "building"],
    "Adventure": ["adventure", "thrill"],
    "Relaxation": ["relax", "spa", "calm"],
    "Family": ["family"],
    "Local-Culture": ["local culture", "culture"],
    "Budget": ["budget", "cheap", "affordable", "inexpensive", "save"],
    "Comfort": ["comfort"],
    "Convenience": ["convenien", "easy"],
    "Activities": ["activit"],
    "Sightseeing": ["sightseeing", "sights", "landmark"],
    "Local-Experiences": ["local experience", "authentic", "locals"],
}


def _grounded(name, text):
    words = GROUNDING_WORDS.get(name, [name.replace("-", " ").lower()])
    return any(re.search(r"\b" + re.escape(word), text) for word in words)


def review_request(request, candidates):
    """
    Notes about parts of the request that the valid programs do not
    express, and values the request never asked for.
    """

    text = str(request or "").lower()
    notes = []

    procedural = sorted({m.group(0).lower() for m in PROCEDURAL_PATTERN.finditer(text)})
    if procedural:
        notes.append(
            "Not applied: the request asks for steps (" + ", ".join(procedural) + "). "
            "The DSLs only state rules; they never edit plans. Rules can flag a "
            "problem, and you make the edit yourself in the Change Preview."
        )

    times = sorted({m.group(0).lower() for m in TIME_WINDOW_PATTERN.finditer(text)})
    if times:
        notes.append(
            "Not applied: time-of-day wishes (" + ", ".join(times) + ") cannot be "
            "written in the Itinerary Rules DSL. keep-free-time means free hours per "
            "day, not a time window."
        )

    numbers_in_request = {
        float(n) for n in re.findall(r"\d+(?:\.\d+)?", text)
    }

    for candidate in candidates:
        validation = candidate.validation
        if not validation.valid:
            continue
        for command, args in validation.rules:
            for arg in args:
                if command in ("interests", "priority") and isinstance(arg, Symbol):
                    if not _grounded(arg.name, text):
                        notes.append(
                            f"Check: “{arg.name}” ({command}) was not named in the request. "
                            "Remove it unless you meant it."
                        )
                elif isinstance(arg, Number):
                    if float(arg.value) not in numbers_in_request:
                        notes.append(
                            f"Check: the value {arg.text} in ({command} …) does not appear "
                            "in the request."
                        )

    return notes


# ============================================================
# PROTECTED PLAN NAMES (Paradigm Audit fix)
# ============================================================
#
# The AI writes plan names the way the traveler says them
# ("Colosseum Tour"), but the trip may call it "Colosseum Guided Tour".
# Exact matching then protects nothing. This matcher finds the plan
# the name clearly refers to, and the preview shows the match so the
# person confirms it before anything is saved.

NAME_FILLER_WORDS = {"tour", "tours", "guided", "visit", "the", "a", "an", "our", "my", "trip"}


def _name_core(name):
    words = re.findall(r"[a-z0-9]+", str(name).lower())
    core = {word for word in words if word not in NAME_FILLER_WORDS}
    return core or set(words)


def match_plan_names(names, plan_names):
    """
    Returns a list of (requested name, matched plan name or None, how),
    where how is "exact", "close" or "none".
    """

    results = []

    for name in names:

        key = str(name).strip().lower()
        exact = [plan for plan in plan_names if str(plan).strip().lower() == key]

        if exact:
            results.append((name, exact[0], "exact"))
            continue

        core = _name_core(name)
        close = [
            plan for plan in plan_names
            if core and (core <= _name_core(plan) or _name_core(plan) <= core)
        ]

        if len(set(close)) == 1:
            results.append((name, close[0], "close"))
        else:
            results.append((name, None, "none"))

    return results


# ============================================================
# BUILDER
# ============================================================

@dataclass
class Candidate:
    raw_text: str
    validation: ValidationResult
    explanation: List[str] = field(default_factory=list)


@dataclass
class BuildResult:
    request: str
    target: str
    source: str                      # "AI", "Offline parser", "Offline fallback"
    provider: str
    candidates: List[Candidate] = field(default_factory=list)
    notices: List[str] = field(default_factory=list)
    raw_ai_output: str = ""

    @property
    def has_valid_program(self):
        return any(c.validation.valid for c in self.candidates)


def _offline_texts(request, target):
    texts = []
    if target in ("auto", TRIP_PREFERENCES):
        program = parse_preferences_offline(request)
        if program:
            texts.append(program)
    if target in ("auto", ITINERARY_RULES):
        program = parse_rules_offline(request)
        if program:
            texts.append(program)
    return texts


def _candidates_from(texts, target):
    expected = None if target == "auto" else target
    candidates = []
    for text in texts:
        validation = validate_program(text, expected_type=expected)
        explanation = (
            explain_rules(validation.dsl_type, validation.rules)
            if validation.valid else []
        )
        candidates.append(Candidate(text, validation, explanation))
    return candidates


def build_dsl_from_request(request, target="auto", provider=None):
    """
    Main entry point used by the AI Assistant page.

    1. Ask the AI provider (or the offline parser) for candidate text.
    2. Extract and validate every candidate against the grammar.
    3. Return everything for preview. Nothing is interpreted or saved
       here — that happens only after the user approves.
    """

    request = str(request or "").strip()

    if target not in ("auto",) + DSL_TYPES:
        target = "auto"

    if not request:
        return BuildResult(
            request, target, "None", "",
            notices=["Describe the preferences or rules you want first."],
        )

    if len(request) > MAX_REQUEST_LENGTH:
        return BuildResult(
            request[:80], target, "None", "",
            notices=[f"Please keep requests under {MAX_REQUEST_LENGTH} characters."],
        )

    provider = provider or get_provider()
    notices = []

    if provider.is_live:

        try:
            raw = provider.complete(
                SYSTEM_PROMPT,
                build_user_prompt(request, target),
            )

            texts, notes = extract_candidates(raw)
            notices.extend(notes)

            if not texts:
                notices.append(
                    "The AI response did not contain a DSL program."
                )

            result = BuildResult(
                request, target, "AI", provider.describe(),
                candidates=_candidates_from(texts, target),
                notices=notices,
                raw_ai_output=raw,
            )

            result.notices.extend(review_request(request, result.candidates))

            if result.candidates:
                return result

            # Nothing usable from the AI — try the offline parser too.
            fallback = _offline_texts(request, target)
            if fallback:
                result.candidates = _candidates_from(fallback, target)
                result.source = "Offline fallback"
                result.notices.append(
                    "Used the offline parser because the AI output had no program."
                )
            return result

        except AIProviderError as error:
            notices.append(
                f"The AI service was unavailable ({error}). "
                "Used the offline parser instead."
            )
            source = "Offline fallback"

    else:
        source = "Offline parser"

    texts = _offline_texts(request, target)

    if not texts:
        notices.append(
            "No preferences or itinerary rules were recognized. Try "
            "mentioning interests, a price limit, a pace, a daily "
            "activity limit, free time, a budget reserve, or a plan "
            "to protect."
        )

    candidates = _candidates_from(texts, target)
    notices.extend(review_request(request, candidates))

    return BuildResult(
        request, target, source, provider.describe(),
        candidates=candidates,
        notices=notices,
    )


# ============================================================
# APPLY TO A TRIP (only after human approval)
# ============================================================

def trip_updates_from_program(validation, interpreted):
    """
    Convert an interpreted program into trip column updates.

    Only commands written in the program change the trip — a program
    with just (pace relaxed) does not erase the trip's interests.

    Returns (fields, protected_plan_names).
    """

    written = {command for command, _ in validation.rules}
    fields = {}
    protected = []

    if validation.dsl_type == TRIP_PREFERENCES:

        if "interests" in written:
            fields["interests"] = json.dumps([
                _display_label(name, KNOWN_INTERESTS)
                for name in interpreted.get("interests", [])
            ])

        if "max-activity-cost" in written:
            fields["max_activity_cost"] = float(interpreted["max_activity_cost"])

        if "minimum-rating" in written:
            fields["min_rating"] = float(interpreted["min_rating"])

        if "pace" in written:
            fields["travel_pace"] = PACE_TO_TRIP_LABEL.get(
                str(interpreted.get("travel_pace", "")).lower(), "Balanced"
            )

        if "priority" in written:
            fields["priorities"] = json.dumps([
                _display_label(name, KNOWN_PRIORITIES)
                for name in interpreted.get("priorities", [])
            ])

    else:

        if "no-overlap" in written:
            fields["prevent_overlaps"] = 1

        if "max-daily-activities" in written:
            fields["max_daily_activities"] = int(interpreted["max_daily_activities"])

        if "keep-free-time" in written:
            fields["keep_free_time_hours"] = float(interpreted["keep_free_time_hours"])

        if "budget-limit" in written:
            fields["budget_reserve"] = float(interpreted["budget_limit"])

        protected = list(interpreted.get("protected_plans", []))

    return fields, protected


@dataclass
class ApplyResult:
    updated: bool
    trip_name: str = ""
    fields: dict = field(default_factory=dict)
    protected_matched: List[str] = field(default_factory=list)
    protected_missing: List[str] = field(default_factory=list)


def apply_program_to_trip(trip_id, user_id, validation, interpreted):
    """
    Save an approved, interpreted program to a trip.

    Called only from the UI after the user confirms. Database
    access is imported here so the rest of this module stays
    testable without SQLite.
    """

    from database import (
        get_itinerary_plans,
        get_trip,
        set_itinerary_plan_protected,
        update_trip_fields,
    )

    # The trip must belong to this user.
    if get_trip(trip_id, user_id) is None:
        return ApplyResult(updated=False)

    fields, protected_names = trip_updates_from_program(validation, interpreted)

    updated = update_trip_fields(trip_id, user_id, fields) if fields else False

    matched = []
    missing = []

    if protected_names:

        plans = get_itinerary_plans(trip_id)
        plan_names = [plan["name"] for plan in plans]

        for name, match, how in match_plan_names(protected_names, plan_names):

            if match is None:
                missing.append(name)
                continue

            key = str(match).strip().lower()
            hits = [plan for plan in plans if str(plan["name"]).strip().lower() == key]

            for plan in hits:
                set_itinerary_plan_protected(
                    plan["id"],
                    trip_id,
                    True,
                    plan["protection_reason"] or "Protected by Itinerary Rules DSL",
                )

            matched.append(name if how == "exact" else f"{name} → {match}")
            updated = True

    return ApplyResult(
        updated=updated,
        fields=fields,
        protected_matched=matched,
        protected_missing=missing,
    )
