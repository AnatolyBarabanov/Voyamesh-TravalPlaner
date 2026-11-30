"""
Ask Voyamesh — the traveler-facing trip assistant
=================================================

Answers questions about ONE trip, for example:

    "Give me cheaper alternatives."
    "Why is Tuesday too crowded?"
    "What changes if I move the museum to 3pm?"
    "Find something indoors instead of the city walk."
    "Keep my Colosseum tour but make the afternoon more relaxed."

Architecture (the Voyamesh AI rule):

    Question
      -> AI (or offline parser) INTERPRETS it: intent, plan, day, time
      -> deterministic Python computes the answer from the real trip data
      -> suggestions are handed to the EXISTING Change Engine preview
         or Add-to-Trip confirmation
      -> the traveler approves -> applied with change history + Undo

The AI never writes trip data and never invents numbers: every price,
time, count and budget figure comes from SQLite through this module.

This module has no Streamlit dependency. The view passes in the trip
data and an `analyze` callable (the Change Engine) so it can be tested.
"""

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Callable, List, Optional

from ai.ai_provider import AIProviderError, get_provider, strip_code_fences
from models import ItineraryPlan


# ============================================================
# CONSTANTS
# ============================================================

INTENTS = (
    "cheaper",
    "indoor",
    "crowded",
    "relax",
    "what_if",
    "budget",
    "recommend",
    "help",
)

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}

TIME_WORDS = {
    "morning": "09:00",
    "noon": "12:00",
    "lunch": "12:30",
    "afternoon": "14:00",
    "evening": "18:00",
    "night": "20:00",
}

CATEGORY_WORDS = {
    "food": "Food", "eat": "Food", "dinner": "Food", "lunch": "Food",
    "cooking": "Food", "restaurant": "Food",
    "history": "History", "historic": "History", "ancient": "History",
    "museum": "Museums", "museums": "Museums",
    "art": "Art", "gallery": "Art",
    "nature": "Nature", "park": "Nature", "garden": "Nature", "outdoor": "Nature",
    "shopping": "Shopping", "shop": "Shopping",
    "nightlife": "Nightlife", "bar": "Nightlife",
    "architecture": "Architecture", "church": "Architecture",
    "relaxation": "Relaxation", "spa": "Relaxation",
    "culture": "Local Culture", "local": "Local Culture",
}

STOP_WORDS = set(
    "the a an my our to of in on at for and or but with into from is are "
    "was be it this that me i we you can could would should please give "
    "find something some any what why how when where which who move make "
    "instead keep rest more less too very day trip plan plans activity "
    "activities changes change happens happen if than then there".split()
) | set(WEEKDAYS) | set(TIME_WORDS)

EXAMPLE_QUESTIONS = [
    "Give me cheaper alternatives.",
    "Why is my busiest day too crowded?",
    "What changes if I move the museum to 3pm?",
    "Find something indoors instead.",
    "Keep my protected plans but make the afternoon more relaxed.",
    "How much budget do I have left?",
    "Suggest food activities for a free day.",
]

DAY_START = 9 * 60
DAY_END = 21 * 60


# ============================================================
# DATA CLASSES
# ============================================================

@dataclass
class TripContext:
    trip: dict
    plans: List[dict]
    reservations: List[dict]
    activities: List[dict]
    budget: dict
    trip_dates: List[date]


@dataclass
class Interpretation:
    intent: str
    plan_id: Optional[int] = None
    day: Optional[date] = None
    time: Optional[str] = None
    category: Optional[str] = None
    keep_plan_id: Optional[int] = None
    source: str = "Offline parser"


@dataclass
class Suggestion:
    kind: str            # "swap", "move", or "add"
    title: str
    detail: str
    data: dict = field(default_factory=dict)


@dataclass
class AskResult:
    question: str
    interpretation: Interpretation
    answer: List[str] = field(default_factory=list)
    suggestions: List[Suggestion] = field(default_factory=list)
    notices: List[str] = field(default_factory=list)


# ============================================================
# SMALL HELPERS
# ============================================================

def _float(value, default=0.0):
    try:
        return float(value if value not in (None, "") else default)
    except (TypeError, ValueError):
        return default


def money(value):
    return f"${_float(value):,.0f}" if float(_float(value)).is_integer() else f"${_float(value):,.2f}"


def to_minutes(value):
    if value in (None, ""):
        return None
    text = str(value).strip()
    for pattern in ("%H:%M", "%H:%M:%S", "%I:%M %p"):
        try:
            parsed = datetime.strptime(text, pattern)
            return parsed.hour * 60 + parsed.minute
        except ValueError:
            continue
    return None


def from_minutes(minutes):
    minutes = max(0, min(int(minutes), 23 * 60 + 59))
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def pretty_time(value):
    minutes = to_minutes(value)
    if minutes is None:
        return "untimed"
    hour, minute = divmod(minutes, 60)
    suffix = "AM" if hour < 12 else "PM"
    hour = hour % 12 or 12
    return f"{hour}:{minute:02d} {suffix}"


def pretty_day(day, trip_dates=None):
    if day is None:
        return "that day"
    label = day.strftime("%a, %b ") + str(day.day)
    if trip_dates and day in trip_dates:
        label = f"Day {trip_dates.index(day) + 1} ({label})"
    return label


def parse_iso(value):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _stem(word):
    for suffix in ("ies", "es", "s"):
        if word.endswith(suffix) and len(word) > len(suffix) + 2:
            return word[: -len(suffix)] + ("y" if suffix == "ies" else "")
    return word


def _tokens(text):
    return {
        _stem(word)
        for word in re.findall(r"[a-z]+", str(text).lower())
        if word not in STOP_WORDS and len(word) > 2
    }


# ============================================================
# SCHEDULE
# ============================================================

def schedule_items(context):
    """
    Plans + reservations in the same shape the Change Engine uses.
    """

    items = []

    for plan in context.plans:
        item = dict(plan)
        item["source"] = "itinerary"
        items.append(item)

    for reservation in context.reservations:
        reservation = dict(reservation)
        items.append({
            "id": reservation.get("id"),
            "source": "reservation",
            "name": reservation.get("name", "Reservation"),
            "plan_type": reservation.get("reservation_type", "Reservation"),
            "plan_date": reservation.get("reservation_date", ""),
            "start_time": reservation.get("start_time", ""),
            "end_time": reservation.get("end_time", ""),
            "cost": _float(reservation.get("cost")),
            "location": "",
            "notes": "",
            "protected": bool(reservation.get("protected", False)),
            "protection_reason": reservation.get("protection_reason", ""),
        })

    return items


def items_on(day, items):
    key = day.isoformat()
    return sorted(
        (item for item in items if str(item.get("plan_date")) == key),
        key=lambda item: to_minutes(item.get("start_time")) if to_minutes(item.get("start_time")) is not None else 9999,
    )


def busy_ranges(day_items):
    ranges = []
    for item in day_items:
        start = to_minutes(item.get("start_time"))
        end = to_minutes(item.get("end_time"))
        if start is not None and end is not None and end > start:
            ranges.append((start, end))
    return sorted(ranges)


def free_gap_hours(day_items):
    ranges = busy_ranges(day_items)
    gaps = 0
    for (_, first_end), (second_start, _) in zip(ranges, ranges[1:]):
        if second_start > first_end:
            gaps += second_start - first_end
    return gaps / 60


def overlaps(day_items):
    timed = [
        (item, to_minutes(item.get("start_time")), to_minutes(item.get("end_time")))
        for item in day_items
    ]
    timed = [(i, s, e) for i, s, e in timed if s is not None and e is not None and e > s]
    pairs = []
    for index, (first, first_start, first_end) in enumerate(timed):
        for second, second_start, second_end in timed[index + 1:]:
            if first_start < second_end and second_start < first_end:
                pairs.append((first, second))
    return pairs


def find_free_slot(day_items, duration_minutes, preferred_start=None, ignore_id=None):
    """
    First start time on the day where an item of this length fits
    without overlapping anything. Returns "HH:MM" or None.
    """

    ranges = busy_ranges(
        [item for item in day_items if ignore_id is None or item.get("id") != ignore_id or item.get("source") != "itinerary"]
    )

    candidates = []
    if preferred_start is not None:
        candidates.append(preferred_start)
    candidates += list(range(DAY_START, DAY_END, 30))

    for start in candidates:
        end = start + duration_minutes
        if end > DAY_END + 60:
            continue
        if all(end <= busy_start or start >= busy_end for busy_start, busy_end in ranges):
            return from_minutes(start)

    return None


def plan_duration(plan, default=90):
    start = to_minutes(plan.get("start_time"))
    end = to_minutes(plan.get("end_time"))
    if start is not None and end is not None and end > start:
        return end - start
    return default


def day_load(context, items):
    return {day: len(items_on(day, items)) for day in context.trip_dates}


def busiest_day(context, items):
    loads = day_load(context, items)
    if not loads:
        return None
    return max(loads, key=lambda day: (loads[day], -context.trip_dates.index(day)))


def lightest_day(context, items, exclude=None):
    loads = day_load(context, items)
    choices = [day for day in loads if day != exclude]
    if not choices:
        return None
    return min(choices, key=lambda day: (loads[day], context.trip_dates.index(day)))


def max_daily(context):
    value = context.trip["max_daily_activities"] if "max_daily_activities" in context.trip.keys() else None
    try:
        value = int(value)
        return value if value > 0 else None
    except (TypeError, ValueError):
        return None


# ============================================================
# MATCHING
# ============================================================

def match_plan(text, plans):
    """
    Find the itinerary plan a question refers to ("the museum",
    "Colosseum tour", "city walk"). Returns a plan dict or None.
    """

    lowered = str(text).lower()
    request_tokens = _tokens(text)
    best, best_score = None, 0

    for plan in plans:
        name = str(plan.get("name", ""))
        if not name:
            continue
        score = 0
        if name.lower() in lowered:
            score += 10
        name_tokens = _tokens(name) | _tokens(plan.get("plan_type", "")) | _tokens(plan.get("location", ""))
        score += 2 * len(request_tokens & _tokens(name))
        score += len(request_tokens & name_tokens)
        if score > best_score:
            best, best_score = plan, score

    return best if best_score >= 2 else None


def match_keep_plan(text, plans):
    match = re.search(r"\bkeep(?:ing)?\s+(?:my\s+|the\s+|our\s+)?(.+?)(?:\s+but\b|,|$)", str(text), re.IGNORECASE)
    if not match:
        return None
    return match_plan(match.group(1), plans)


def parse_day(text, trip_dates):
    lowered = str(text).lower()

    match = re.search(r"\bday\s+(\d{1,2})\b", lowered)
    if match:
        index = int(match.group(1)) - 1
        if 0 <= index < len(trip_dates):
            return trip_dates[index]

    match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lowered)
    if match:
        day = parse_iso(match.group(1))
        if day in trip_dates:
            return day

    match = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})\b", lowered)
    if match:
        for day in trip_dates:
            if day.month == MONTHS[match.group(1)] and day.day == int(match.group(2)):
                return day

    for index, name in enumerate(WEEKDAYS):
        if re.search(rf"\b{name}\b", lowered):
            for day in trip_dates:
                if day.weekday() == index:
                    return day

    if re.search(r"\b(first day|arrival day)\b", lowered) and trip_dates:
        return trip_dates[0]
    if re.search(r"\b(last day|final day|departure day)\b", lowered) and trip_dates:
        return trip_dates[-1]

    return None


def parse_time(text):
    lowered = str(text).lower()

    match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)", lowered)
    if match:
        hour = int(match.group(1)) % 12
        minute = int(match.group(2) or 0)
        if match.group(3).startswith("p"):
            hour += 12
        if 0 <= hour < 24 and 0 <= minute < 60:
            return f"{hour:02d}:{minute:02d}"

    match = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", lowered)
    if match:
        return f"{int(match.group(1)):02d}:{match.group(2)}"

    for word, value in TIME_WORDS.items():
        if re.search(rf"\b{word}\b", lowered):
            return value

    return None


def parse_category(text):
    for word, category in CATEGORY_WORDS.items():
        if re.search(rf"\b{word}\b", str(text).lower()):
            return category
    return None


# ============================================================
# INTERPRETATION (offline)
# ============================================================

INTENT_PATTERNS = [
    ("what_if", r"what (?:changes|happens|would happen)|what if|if i (?:move|shift|change)|\bmove\b.+\bto\b|\breschedule\b"),
    ("cheaper", r"cheap|less expensive|save money|lower (?:the )?cost|too expensive|costs? less|budget[- ]friendly|affordable"),
    ("indoor", r"indoor|inside|\brain|raining|bad weather|weather"),
    ("relax", r"relax|lighter|slow (?:it )?down|less busy|less packed|more free time|calmer|take it easy"),
    ("crowded", r"crowded|too busy|so busy|packed|too many|overload|busiest|why is"),
    ("budget", r"budget|money left|how much (?:have i|did i|is)|spent|over budget|remaining|afford"),
    ("recommend", r"suggest|recommend|what should|ideas?|something to do|things to do|what can i do|free day|fill"),
]


def interpret_offline(question, context):
    lowered = str(question).lower()
    intent = "help"

    for name, pattern in INTENT_PATTERNS:
        if re.search(pattern, lowered):
            intent = name
            break

    plan = match_plan(question, context.plans)
    keep = match_keep_plan(question, context.plans)

    if keep is not None and plan is not None and keep.get("id") == plan.get("id"):
        plan = None

    return Interpretation(
        intent=intent,
        plan_id=plan.get("id") if plan else None,
        day=parse_day(question, context.trip_dates),
        time=parse_time(question),
        category=parse_category(question),
        keep_plan_id=keep.get("id") if keep else None,
    )


# ============================================================
# INTERPRETATION (AI)
# ============================================================

def build_system_prompt(context):
    plan_lines = "\n".join(
        f"- {plan.get('name')} ({plan.get('plan_date')} {plan.get('start_time') or ''})"
        for plan in context.plans
    ) or "- (no itinerary plans yet)"

    dates = ", ".join(
        f"{day.isoformat()} ({day.strftime('%A')})" for day in context.trip_dates
    )

    return (
        "You interpret a traveler's question about their Voyamesh trip. "
        "Do not answer it. Return ONE JSON object only, no prose:\n"
        '{"intent": one of ' + json.dumps(list(INTENTS)) + ', '
        '"plan": exact plan name from the list or null, '
        '"keep_plan": exact plan name the traveler wants kept or null, '
        '"day": "YYYY-MM-DD" from the trip dates or null, '
        '"time": "HH:MM" 24-hour or null, '
        '"category": activity category or null}\n\n'
        "Intents: cheaper = cheaper alternatives; indoor = indoor alternatives; "
        "crowded = why a day is too busy; relax = make a day lighter; "
        "what_if = effects of moving a plan; budget = budget questions; "
        "recommend = suggest activities; help = anything else.\n\n"
        f"Trip dates: {dates}\nItinerary plans:\n{plan_lines}"
    )


def interpret_with_ai(question, context, provider):
    raw = strip_code_fences(provider.complete(build_system_prompt(context), question))

    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object")

    data = json.loads(raw[start:end + 1])

    intent = str(data.get("intent", "")).strip().lower()
    if intent not in INTENTS:
        raise ValueError(f"unknown intent {intent!r}")

    by_name = {str(plan.get("name", "")).strip().lower(): plan for plan in context.plans}

    def plan_id(name):
        plan = by_name.get(str(name or "").strip().lower())
        return plan.get("id") if plan else None

    day = parse_iso(data.get("day"))
    if day not in context.trip_dates:
        day = None

    time_value = data.get("time")
    if time_value is not None and to_minutes(time_value) is None:
        time_value = None

    category = data.get("category")
    category = str(category).strip()[:40] if category else None

    return Interpretation(
        intent=intent,
        plan_id=plan_id(data.get("plan")),
        day=day,
        time=from_minutes(to_minutes(time_value)) if time_value else None,
        category=category,
        keep_plan_id=plan_id(data.get("keep_plan")),
        source="AI",
    )


# ============================================================
# ANSWER HANDLERS
# ============================================================

def can_suggest_moving(item):
    """
    Only itinerary plans that the domain model says may be moved
    automatically (ItineraryPlan.can_auto_move) are ever suggested
    for a swap or move. Reservations are never moved.
    """

    if item.get("source", "itinerary") != "itinerary":
        return False

    return ItineraryPlan.from_row(item).can_auto_move()


def _plan_by_id(context, plan_id):
    for plan in context.plans:
        if plan.get("id") == plan_id:
            return plan
    return None


def _planned_names(context):
    return {str(plan.get("name", "")).strip().lower() for plan in context.plans}


def _activity_for_plan(context, plan):
    name = str(plan.get("name", "")).strip().lower()
    for activity in context.activities:
        if str(activity.get("name", "")).strip().lower() == name:
            return activity
    return None


def _swap_suggestion(plan, activity, reason):
    duration = int(round(_float(activity.get("duration_hours"), 1.5) * 60))
    start = to_minutes(plan.get("start_time"))
    new_end = from_minutes(start + duration) if start is not None else plan.get("end_time")

    saving = _float(plan.get("cost")) - _float(activity.get("cost"))
    savings_text = f" · saves {money(saving)}" if saving > 0 else ""

    return Suggestion(
        kind="swap",
        title=f"Replace {plan.get('name')} with {activity.get('name')}",
        detail=(
            f"{activity.get('category')} · ★ {_float(activity.get('rating')):.1f} · "
            f"{money(activity.get('cost'))}{savings_text}. {reason}"
        ),
        data={
            "plan_id": plan.get("id"),
            "changes": {
                "name": activity.get("name"),
                "plan_type": activity.get("category") or plan.get("plan_type"),
                "cost": _float(activity.get("cost")),
                "location": activity.get("location") or "",
                "end_time": new_end,
                "notes": f"Suggested by Ask Voyamesh (replaces {plan.get('name')}).",
            },
        },
    )


def _add_suggestion(context, activity, day, items, reason=""):
    """
    Suggest adding an activity in the first free slot.

    `items` is updated with the suggested slot so the next
    suggestion does not land on the same time.
    """

    duration = int(round(_float(activity.get("duration_hours"), 1.5) * 60))
    day = day or lightest_day(context, items)
    start = find_free_slot(items_on(day, items), duration) if day else None

    if day and start:
        items.append({
            "source": "suggestion",
            "plan_date": day.isoformat(),
            "start_time": start,
            "end_time": from_minutes(to_minutes(start) + duration),
        })

    when = f"{pretty_day(day, context.trip_dates)}" + (f" at {pretty_time(start)}" if start else "")

    return Suggestion(
        kind="add",
        title=f"Add {activity.get('name')}",
        detail=(
            f"{activity.get('category')} · ★ {_float(activity.get('rating')):.1f} · "
            f"{money(activity.get('cost'))} · {_float(activity.get('duration_hours'), 1.5):g} h — "
            f"suggested for {when}. {reason}".strip()
        ),
        data={
            "activity_id": activity.get("id"),
            "date": day.isoformat() if day else None,
            "start": start or "10:00",
        },
    )


def _move_suggestion(context, plan, new_day, new_start, reason):
    duration = plan_duration(plan)
    start_minutes = to_minutes(new_start) if new_start else to_minutes(plan.get("start_time"))
    data_changes = {"plan_date": new_day.isoformat()}

    if start_minutes is not None:
        data_changes["start_time"] = from_minutes(start_minutes)
        data_changes["end_time"] = from_minutes(start_minutes + duration)

    when = pretty_day(new_day, context.trip_dates)
    if start_minutes is not None:
        when += f" at {pretty_time(from_minutes(start_minutes))}"

    return Suggestion(
        kind="move",
        title=f"Move {plan.get('name')} to {when}",
        detail=reason,
        data={"plan_id": plan.get("id"), "changes": data_changes},
    )


def handle_cheaper(context, interpretation, items):
    answer, suggestions = [], []

    target = _plan_by_id(context, interpretation.plan_id)

    if target is None:
        candidates = [
            plan for plan in context.plans
            if can_suggest_moving(plan) and _float(plan.get("cost")) > 0
            and (interpretation.day is None or plan.get("plan_date") == interpretation.day.isoformat())
        ]
        target = max(candidates, key=lambda plan: _float(plan.get("cost")), default=None)

    planned = _planned_names(context)

    if target is None:
        options = sorted(
            (a for a in context.activities if str(a.get("name", "")).lower() not in planned),
            key=lambda a: (_float(a.get("cost")), -_float(a.get("rating"))),
        )[:3]
        answer.append(
            "There's no flexible paid plan to replace yet, so here are the "
            "best low-cost activities for this destination."
        )
        suggestions += [_add_suggestion(context, a, interpretation.day, items) for a in options]
        return answer, suggestions

    target_cost = _float(target.get("cost"))
    current_activity = _activity_for_plan(context, target)
    category = (current_activity or {}).get("category") or target.get("plan_type")

    cheaper = [
        a for a in context.activities
        if _float(a.get("cost")) < target_cost
        and str(a.get("name", "")).lower() not in planned
    ]
    cheaper.sort(key=lambda a: (a.get("category") != category, -_float(a.get("rating")), _float(a.get("cost"))))
    cheaper = cheaper[:3]

    if not cheaper:
        answer.append(
            f"**{target.get('name')}** ({money(target_cost)}) is already one of the "
            "cheapest options for this destination."
        )
        return answer, suggestions

    answer.append(
        f"**{target.get('name')}** costs **{money(target_cost)}** — the most expensive "
        "flexible plan" + (" that day." if interpretation.day else " in your itinerary.")
        if interpretation.plan_id is None else
        f"**{target.get('name')}** costs **{money(target_cost)}**."
    )

    if not can_suggest_moving(target):
        answer.append(
            "It's 🔒 protected, so I won't replace it. You can add a cheaper "
            "option alongside it, or unprotect it on the Itinerary first."
        )
        suggestions += [_add_suggestion(context, a, interpretation.day, items) for a in cheaper]
    else:
        answer.append(
            f"These cost less and keep the same time slot ({pretty_day(parse_iso(target.get('plan_date')), context.trip_dates)}, "
            f"{pretty_time(target.get('start_time'))}). Each opens in Change Preview before anything changes."
        )
        suggestions += [
            _swap_suggestion(
                target, a,
                "Same category." if a.get("category") == category else "Different category, higher value.",
            )
            for a in cheaper
        ]

    return answer, suggestions


def handle_indoor(context, interpretation, items):
    answer, suggestions = [], []
    planned = _planned_names(context)

    indoor = [
        a for a in context.activities
        if bool(a.get("indoor")) and str(a.get("name", "")).lower() not in planned
    ]
    indoor.sort(key=lambda a: (-_float(a.get("rating")), _float(a.get("cost"))))

    target = _plan_by_id(context, interpretation.plan_id)

    if target is None and interpretation.day is not None:
        for plan in items_on(interpretation.day, [i for i in items if i.get("source") == "itinerary"]):
            activity = _activity_for_plan(context, plan)
            if activity is not None and not bool(activity.get("indoor")) and can_suggest_moving(plan):
                target = plan
                break

    if not indoor:
        answer.append("I couldn't find indoor activities for this destination that aren't already planned.")
        return answer, suggestions

    if target is not None and can_suggest_moving(target):
        cost = _float(target.get("cost"))
        indoor.sort(key=lambda a: (abs(_float(a.get("cost")) - cost) > 40, -_float(a.get("rating"))))
        answer.append(
            f"Indoor options that could replace **{target.get('name')}** in the same time slot:"
        )
        suggestions += [_swap_suggestion(target, a, "Indoors.") for a in indoor[:3]]
    else:
        if target is not None:
            answer.append(f"**{target.get('name')}** is 🔒 protected, so I'll suggest additions instead of a swap.")
        answer.append("Top-rated indoor activities you could add:")
        suggestions += [_add_suggestion(context, a, interpretation.day, items, "Indoors.") for a in indoor[:3]]

    return answer, suggestions


def handle_crowded(context, interpretation, items):
    answer, suggestions = [], []

    day = interpretation.day or busiest_day(context, items)
    if day is None:
        return ["This trip has no dates to check."], []

    day_items = items_on(day, items)
    limit = max_daily(context)
    free = free_gap_hours(day_items)
    wanted_free = _float(context.trip["keep_free_time_hours"]) if "keep_free_time_hours" in context.trip.keys() else 0
    clashes = overlaps(day_items)

    scheduled_minutes = sum(end - start for start, end in busy_ranges(day_items))

    answer.append(
        f"**{pretty_day(day, context.trip_dates)}** has **{len(day_items)}** scheduled "
        f"{'item' if len(day_items) == 1 else 'items'} "
        f"({scheduled_minutes / 60:.1f} hours booked)."
    )

    reasons = []
    if limit and len(day_items) > limit:
        reasons.append(f"That's above your limit of {limit} per day.")
    if len(day_items) >= 2 and wanted_free and free < wanted_free:
        reasons.append(f"Only {free:.1f} h of free time between plans; your rule asks for {wanted_free:g} h.")
    for first, second in clashes:
        reasons.append(f"**{first.get('name')}** and **{second.get('name')}** overlap in time.")

    if not reasons:
        answer.append(
            "It's within your itinerary rules"
            + (f" (limit {limit} per day" if limit else "")
            + (f", {free:.1f} h free between plans)." if limit else ".")
        )
    else:
        answer += [f"- {reason}" for reason in reasons]

    flexible = [i for i in day_items if can_suggest_moving(i)]
    protected = [i for i in day_items if i.get("protected")]

    if protected:
        answer.append("🔒 Stays put: " + ", ".join(f"**{p.get('name')}**" for p in protected) + ".")

    if (reasons or len(day_items) > 1) and flexible:
        target = flexible[-1]
        new_day = lightest_day(context, items, exclude=day)
        if new_day is not None:
            slot = find_free_slot(items_on(new_day, items), plan_duration(target), to_minutes(target.get("start_time")))
            suggestions.append(
                _move_suggestion(
                    context, target, new_day, slot,
                    f"{pretty_day(new_day, context.trip_dates)} is your lightest day "
                    f"({len(items_on(new_day, items))} items).",
                )
            )

    return answer, suggestions


def handle_relax(context, interpretation, items):
    answer, suggestions = [], []

    day = interpretation.day
    keep = _plan_by_id(context, interpretation.keep_plan_id)

    if day is None and keep is not None:
        day = parse_iso(keep.get("plan_date"))
    if day is None:
        day = busiest_day(context, items)
    if day is None:
        return ["This trip has no dates to check."], []

    # "afternoon" / "evening" limit the window; other times do not.
    window_start = {"14:00": 12 * 60, "18:00": 17 * 60, "20:00": 17 * 60}.get(interpretation.time)

    day_items = items_on(day, items)
    flexible = [
        i for i in day_items
        if can_suggest_moving(i)
        and (keep is None or i.get("id") != keep.get("id"))
        and (window_start is None or (to_minutes(i.get("start_time")) or 0) >= window_start)
    ]

    kept = [i for i in day_items if i.get("protected")]
    if keep is not None and not any(
        k.get("source") == "itinerary" and k.get("id") == keep.get("id") for k in kept
    ):
        kept.append(keep)

    part_of_day = {12 * 60: "afternoon", 17 * 60: "evening"}.get(window_start, "day")

    answer.append(
        f"**{pretty_day(day, context.trip_dates)}** currently has "
        f"{len(day_items)} scheduled items."
    )

    if kept:
        answer.append("Kept exactly as they are: " + ", ".join(f"**{k.get('name')}**" for k in kept) + ".")

    if not flexible:
        answer.append(f"There's nothing flexible to move in the {part_of_day}.")
        return answer, suggestions

    answer.append(f"To make the {part_of_day} lighter, move these flexible plans to quieter days:")

    simulated = list(items)
    for target in reversed(flexible[-2:]):
        new_day = lightest_day(context, simulated, exclude=day)
        if new_day is None:
            break
        slot = find_free_slot(items_on(new_day, simulated), plan_duration(target), to_minutes(target.get("start_time")))
        suggestion = _move_suggestion(
            context, target, new_day, slot,
            f"Frees {plan_duration(target) / 60:.1f} h on {pretty_day(day)}.",
        )
        suggestions.append(suggestion)
        moved = dict(target)
        moved.update(suggestion.data["changes"])
        simulated = [i for i in simulated if not (i.get("source") == "itinerary" and i.get("id") == target.get("id"))] + [moved]

    return answer, suggestions


def handle_what_if(context, interpretation, items, analyze):
    target = _plan_by_id(context, interpretation.plan_id)

    if target is None:
        names = ", ".join(f"“{p.get('name')}”" for p in context.plans[:5])
        return (
            ["Which plan do you want to move? Mention it by name"
             + (f", for example {names}." if names else ".")],
            [],
        )

    new_day = interpretation.day or parse_iso(target.get("plan_date"))
    new_start = interpretation.time or target.get("start_time")

    if new_day == parse_iso(target.get("plan_date")) and new_start == target.get("start_time"):
        return (
            [f"Tell me where to move **{target.get('name')}** — a day (\"to Thursday\") or a time (\"to 3pm\")."],
            [],
        )

    suggestion = _move_suggestion(context, target, new_day, new_start, "")
    proposed = dict(target)
    proposed.update(suggestion.data["changes"])

    answer = [
        f"Moving **{target.get('name')}** from {pretty_day(parse_iso(target.get('plan_date')), context.trip_dates)} "
        f"{pretty_time(target.get('start_time'))} to "
        f"{pretty_day(new_day, context.trip_dates)} {pretty_time(proposed.get('start_time'))}:"
    ]

    if target.get("protected"):
        answer.append("- 🔒 This plan is protected. You can still move it yourself after reviewing the preview.")

    if analyze is not None:
        analysis = analyze(dict(target), proposed)
        affected = analysis.get("affected_plans") or []
        protected_hits = analysis.get("protected_conflicts") or []
        for item in affected:
            lock = "🔒 " if item.get("protected") else ""
            answer.append(f"- It would overlap {lock}**{item.get('name')}** ({pretty_time(item.get('start_time'))}).")
        if protected_hits:
            answer.append("- Protected plans won't be moved automatically; you'd choose how to resolve it.")
        for warning in analysis.get("rule_checks", {}).values():
            if warning:
                answer.append(f"- {warning}")
        if not affected and not any(analysis.get("rule_checks", {}).values()):
            answer.append("- No conflicts, and it stays within your itinerary rules.")
        suggestion.detail = "Opens the full Change Preview with alternatives and budget impact."
    else:
        suggestion.detail = "Opens the Change Preview to check conflicts and rules."

    suggestion.title = f"Preview moving {target.get('name')}"

    return answer, [suggestion]


def handle_budget(context, interpretation, items):
    budget = context.budget
    total = _float(budget.get("total_budget"))
    planned = _float(budget.get("planned_total"))
    remaining = _float(budget.get("remaining"))
    reserve = _float(context.trip["budget_reserve"]) if "budget_reserve" in context.trip.keys() else 0

    if total <= 0:
        return ["This trip doesn't have a total budget yet. Add one when editing the trip."], []

    answer = [
        f"You've planned **{money(planned)}** of your **{money(total)}** budget "
        f"({planned / total * 100:.0f}%), leaving **{money(remaining)}**."
    ]

    if remaining < 0:
        answer.append(f"⚠️ You're **{money(-remaining)}** over budget.")
    elif reserve and remaining < reserve:
        answer.append(
            f"⚠️ That's **{money(reserve - remaining)}** below your {money(reserve)} reserve rule."
        )
    elif reserve:
        answer.append(f"✓ You're keeping your {money(reserve)} reserve, with {money(remaining - reserve)} to spare.")

    paid = sorted(context.plans, key=lambda plan: -_float(plan.get("cost")))[:3]
    if paid and _float(paid[0].get("cost")) > 0:
        answer.append(
            "Biggest itinerary costs: "
            + ", ".join(f"{p.get('name')} ({money(p.get('cost'))})" for p in paid if _float(p.get("cost")) > 0)
            + ". Ask “give me cheaper alternatives” to see savings."
        )

    return answer, []


def handle_recommend(context, interpretation, items):
    planned = _planned_names(context)
    remaining = _float(context.budget.get("remaining"))
    min_rating = _float(context.trip["min_rating"]) if "min_rating" in context.trip.keys() else 0

    category = interpretation.category
    options = [
        a for a in context.activities
        if str(a.get("name", "")).lower() not in planned
        and (category is None or str(a.get("category", "")).lower() == category.lower())
        and _float(a.get("rating")) >= min_rating
        and (remaining <= 0 or _float(a.get("cost")) <= max(remaining, 0) or not context.budget.get("total_budget"))
    ]
    options.sort(key=lambda a: (not bool(a.get("featured")), -_float(a.get("rating")), _float(a.get("cost"))))

    day = interpretation.day or lightest_day(context, items)

    if not options:
        return [
            "I couldn't find unplanned activities"
            + (f" in **{category}**" if category else "")
            + " that fit your rating preference and remaining budget."
        ], []

    answer = [
        "Top picks"
        + (f" for **{category}**" if category else "")
        + f" on **{pretty_day(day, context.trip_dates)}**"
        + (" (your lightest day)" if interpretation.day is None else "")
        + ":"
    ]

    return answer, [_add_suggestion(context, a, day, items) for a in options[:3]]


def handle_help(context, interpretation, items):
    return (
        [
            "I can help with this trip's schedule, budget, and activities. Try:",
        ]
        + [f"- “{question}”" for question in EXAMPLE_QUESTIONS[:5]],
        [],
    )


HANDLERS = {
    "cheaper": handle_cheaper,
    "indoor": handle_indoor,
    "crowded": handle_crowded,
    "relax": handle_relax,
    "budget": handle_budget,
    "recommend": handle_recommend,
    "help": handle_help,
}


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def ask(question, context, provider=None, analyze: Optional[Callable] = None):
    """
    Answer one traveler question. Never changes the database.
    """

    question = str(question or "").strip()[:500]
    notices = []

    if not question:
        interpretation = Interpretation("help")
        answer, suggestions = handle_help(context, interpretation, [])
        return AskResult(question, interpretation, answer, suggestions)

    provider = provider or get_provider()
    interpretation = None

    if provider.is_live:
        try:
            interpretation = interpret_with_ai(question, context, provider)
        except (AIProviderError, ValueError, json.JSONDecodeError, TypeError) as error:
            notices.append(f"Used the offline interpreter ({str(error)[:80]}).")

    if interpretation is None:
        interpretation = interpret_offline(question, context)

    items = schedule_items(context)

    if interpretation.intent == "what_if":
        answer, suggestions = handle_what_if(context, interpretation, items, analyze)
    else:
        answer, suggestions = HANDLERS[interpretation.intent](context, interpretation, items)

    return AskResult(question, interpretation, answer, suggestions, notices)


def build_proposed_plan(plan, suggestion):
    """
    Apply a swap / move suggestion's changes to a copy of the plan.
    The result goes to the Change Engine; nothing is saved here.
    """

    proposed = dict(plan)
    proposed.update(suggestion.data.get("changes", {}))
    proposed["protected"] = bool(plan.get("protected"))
    proposed["protection_reason"] = plan.get("protection_reason") or ""
    return proposed
