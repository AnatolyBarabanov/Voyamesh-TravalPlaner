"""
Tests for Ask Voyamesh, the traveler-facing trip assistant.

The assistant must interpret questions, compute answers from the real
trip data, never touch protected plans, and degrade gracefully when the
AI provider fails or returns nonsense.
"""

import json
import unittest
from datetime import date, timedelta

from ai.ai_provider import AIProvider, AIProviderError, OfflineProvider
from ai.ask_voyamesh import (
    TripContext,
    ask,
    build_proposed_plan,
    find_free_slot,
    interpret_offline,
    match_plan,
    parse_day,
    parse_time,
)


TRIP_DATES = [date(2027, 6, 10) + timedelta(days=offset) for offset in range(5)]

ACTIVITIES = [
    {"id": 1, "name": "Colosseum Guided Tour", "category": "History", "cost": 75, "rating": 4.8,
     "duration_hours": 3, "location": "Colosseum", "indoor": 0, "featured": 1},
    {"id": 2, "name": "Vatican Museums", "category": "Museums", "cost": 40, "rating": 4.9,
     "duration_hours": 3, "location": "Vatican", "indoor": 1, "featured": 1},
    {"id": 3, "name": "Trastevere Food Tour", "category": "Food", "cost": 110, "rating": 4.7,
     "duration_hours": 3, "location": "Trastevere", "indoor": 0, "featured": 0},
    {"id": 4, "name": "Pasta Making Class", "category": "Food", "cost": 65, "rating": 4.9,
     "duration_hours": 3, "location": "Central Rome", "indoor": 1, "featured": 1},
    {"id": 5, "name": "Roman Forum", "category": "History", "cost": 25, "rating": 4.6,
     "duration_hours": 2, "location": "Forum", "indoor": 0, "featured": 0},
    {"id": 6, "name": "Borghese Gallery", "category": "Art", "cost": 35, "rating": 4.8,
     "duration_hours": 2, "location": "Villa Borghese", "indoor": 1, "featured": 0},
    {"id": 7, "name": "Gelato Walk", "category": "Food", "cost": 20, "rating": 4.4,
     "duration_hours": 1.5, "location": "Centro", "indoor": 0, "featured": 0},
]


def plan(plan_id, name, day, start, end, cost, plan_type="Activity", protected=False):
    return {
        "id": plan_id, "trip_id": 1, "plan_type": plan_type, "name": name,
        "plan_date": TRIP_DATES[day].isoformat(), "start_time": start, "end_time": end,
        "cost": cost, "location": "", "notes": "", "protected": int(protected),
        "protection_reason": "Booked" if protected else "",
    }


def make_context(plans=None, remaining=375.0, total=2500.0):
    plans = plans if plans is not None else [
        plan(1, "Colosseum Guided Tour", 1, "09:00", "12:00", 75, "History", protected=True),
        plan(2, "Vatican Museums", 1, "12:30", "15:30", 40, "Museums"),
        plan(3, "Trastevere Food Tour", 1, "15:30", "18:30", 110, "Food"),
        plan(4, "City Walk", 1, "18:00", "19:00", 0, "Other"),
    ]

    return TripContext(
        trip={
            "id": 1, "max_daily_activities": 3, "keep_free_time_hours": 2,
            "budget_reserve": 300, "min_rating": 4.0,
        },
        plans=plans,
        reservations=[{
            "id": 9, "name": "Hotel Artemide", "reservation_type": "Hotel",
            "reservation_date": TRIP_DATES[0].isoformat(), "start_time": "15:00",
            "end_time": "16:00", "cost": 900, "protected": 1,
            "protection_reason": "Non-refundable",
        }],
        activities=[dict(a) for a in ACTIVITIES],
        budget={"total_budget": total, "planned_total": total - remaining, "remaining": remaining},
        trip_dates=TRIP_DATES,
    )


class FakeAI(AIProvider):

    name = "Fake"
    is_live = True

    def __init__(self, reply=None, error=False):
        self.reply = reply
        self.error = error

    def complete(self, system_prompt, user_prompt):
        if self.error:
            raise AIProviderError("timeout")
        return self.reply


OFFLINE = OfflineProvider()


# ============================================================
# PARSING
# ============================================================

class TestParsing(unittest.TestCase):

    def test_parse_day(self):
        self.assertEqual(parse_day("why is friday busy", TRIP_DATES), date(2027, 6, 11))
        self.assertEqual(parse_day("on day 3", TRIP_DATES), TRIP_DATES[2])
        self.assertEqual(parse_day("June 13 please", TRIP_DATES), date(2027, 6, 13))
        self.assertEqual(parse_day("2027-06-14", TRIP_DATES), TRIP_DATES[4])
        self.assertEqual(parse_day("the last day", TRIP_DATES), TRIP_DATES[-1])
        self.assertIsNone(parse_day("day 40", TRIP_DATES))
        self.assertIsNone(parse_day("no date here", TRIP_DATES))

    def test_parse_time(self):
        self.assertEqual(parse_time("move it to 3pm"), "15:00")
        self.assertEqual(parse_time("at 9:30 a.m."), "09:30")
        self.assertEqual(parse_time("12am"), "00:00")
        self.assertEqual(parse_time("at 16:45"), "16:45")
        self.assertEqual(parse_time("in the afternoon"), "14:00")
        self.assertIsNone(parse_time("whenever"))

    def test_match_plan(self):
        plans = make_context().plans
        self.assertEqual(match_plan("move the museum", plans)["id"], 2)
        self.assertEqual(match_plan("cheaper than the food tour", plans)["id"], 3)
        self.assertEqual(match_plan("Colosseum Guided Tour", plans)["id"], 1)
        self.assertIsNone(match_plan("something nice", plans))

    def test_intents(self):
        context = make_context()
        cases = {
            "Give me cheaper alternatives.": "cheaper",
            "Why is Tuesday too crowded?": "crowded",
            "What changes if I move the museum?": "what_if",
            "Find something indoors instead.": "indoor",
            "Make the afternoon more relaxed": "relax",
            "How much budget do I have left?": "budget",
            "Suggest something to do": "recommend",
            "hello": "help",
        }
        for question, intent in cases.items():
            self.assertEqual(interpret_offline(question, context).intent, intent, question)

    def test_keep_plan_is_not_the_target(self):
        result = interpret_offline(
            "Keep my Colosseum tour but make the afternoon more relaxed", make_context()
        )
        self.assertEqual(result.keep_plan_id, 1)
        self.assertIsNone(result.plan_id)

    def test_free_slot(self):
        items = [
            {"plan_date": "x", "start_time": "09:00", "end_time": "12:00"},
            {"plan_date": "x", "start_time": "13:00", "end_time": "15:00"},
        ]
        self.assertEqual(find_free_slot(items, 60), "12:00")
        self.assertEqual(find_free_slot(items, 120), "15:00")


# ============================================================
# ANSWERS
# ============================================================

class TestAnswers(unittest.TestCase):

    def test_cheaper_swaps_most_expensive_flexible_plan(self):
        result = ask("Give me cheaper alternatives.", make_context(), OFFLINE)
        self.assertTrue(result.suggestions)
        for suggestion in result.suggestions:
            self.assertEqual(suggestion.kind, "swap")
            self.assertEqual(suggestion.data["plan_id"], 3)
            self.assertLess(suggestion.data["changes"]["cost"], 110)
        # Same category is preferred first.
        self.assertEqual(result.suggestions[0].data["changes"]["name"], "Pasta Making Class")

    def test_cheaper_never_swaps_a_protected_plan(self):
        result = ask("cheaper alternative to the Colosseum Guided Tour", make_context(), OFFLINE)
        self.assertTrue(result.suggestions)
        self.assertTrue(all(s.kind == "add" for s in result.suggestions))
        self.assertIn("protected", " ".join(result.answer))

    def test_cheaper_without_plans_suggests_additions(self):
        result = ask("cheaper options", make_context(plans=[]), OFFLINE)
        self.assertTrue(all(s.kind == "add" for s in result.suggestions))

    def test_crowded_day_explains_rules(self):
        result = ask("Why is Friday too crowded?", make_context(), OFFLINE)
        text = " ".join(result.answer)
        self.assertIn("above your limit of 3", text)
        self.assertIn("overlap", text)
        self.assertIn("Colosseum Guided Tour", text)  # protected, stays
        self.assertEqual(result.suggestions[0].kind, "move")
        self.assertNotEqual(result.suggestions[0].data["plan_id"], 1)

    def test_relax_keeps_named_and_protected_plans(self):
        result = ask(
            "Keep my Colosseum tour but make the afternoon more relaxed",
            make_context(), OFFLINE,
        )
        moved = {s.data["plan_id"] for s in result.suggestions}
        self.assertTrue(moved)
        self.assertNotIn(1, moved)
        for suggestion in result.suggestions:
            self.assertNotEqual(suggestion.data["changes"]["plan_date"], TRIP_DATES[1].isoformat())

    def test_what_if_uses_change_engine(self):
        calls = []

        def analyze(original, proposed):
            calls.append((original, proposed))
            return {
                "affected_plans": [{"name": "Trastevere Food Tour", "start_time": "15:30", "protected": 0}],
                "protected_conflicts": [],
                "rule_checks": {"max_daily_activities": None, "keep_free_time": "Too little free time."},
            }

        result = ask("What changes if I move the museum to 3pm?", make_context(), OFFLINE, analyze)
        self.assertEqual(len(calls), 1)
        original, proposed = calls[0]
        self.assertEqual(original["id"], 2)
        self.assertEqual(proposed["start_time"], "15:00")
        self.assertEqual(proposed["end_time"], "18:00")  # keeps 3h duration
        text = " ".join(result.answer)
        self.assertIn("Trastevere Food Tour", text)
        self.assertIn("Too little free time.", text)
        self.assertEqual(result.suggestions[0].kind, "move")

    def test_what_if_needs_a_plan(self):
        result = ask("what if I move it to 3pm", make_context(), OFFLINE)
        self.assertFalse(result.suggestions)
        self.assertIn("Which plan", result.answer[0])

    def test_budget_answer_uses_real_numbers(self):
        text = " ".join(ask("How much budget is left?", make_context(), OFFLINE).answer)
        self.assertIn("$2,125", text)
        self.assertIn("$375", text)
        self.assertIn("reserve", text)

        low = " ".join(ask("budget?", make_context(remaining=100), OFFLINE).answer)
        self.assertIn("below your $300 reserve", low)

    def test_recommend_by_category_avoids_planned_and_overlaps(self):
        result = ask("Suggest food activities", make_context(), OFFLINE)
        names = [s.title for s in result.suggestions]
        self.assertTrue(names)
        self.assertFalse(any("Trastevere" in name for name in names))  # already planned
        slots = [(s.data["date"], s.data["start"]) for s in result.suggestions]
        self.assertEqual(len(slots), len(set(slots)))

    def test_indoor_swaps_flexible_plan(self):
        result = ask("Find something indoors instead of the city walk", make_context(), OFFLINE)
        self.assertTrue(result.suggestions)
        for suggestion in result.suggestions:
            self.assertEqual(suggestion.kind, "swap")
            self.assertEqual(suggestion.data["plan_id"], 4)

    def test_help_and_empty_question(self):
        self.assertFalse(ask("", make_context(), OFFLINE).suggestions)
        self.assertIn("Try", ask("hello there", make_context(), OFFLINE).answer[0])

    def test_build_proposed_plan_keeps_protection(self):
        context = make_context()
        result = ask("Give me cheaper alternatives.", context, OFFLINE)
        original = context.plans[2]
        proposed = build_proposed_plan(original, result.suggestions[0])
        self.assertEqual(proposed["id"], original["id"])
        self.assertEqual(proposed["start_time"], original["start_time"])
        self.assertEqual(proposed["protected"], bool(original["protected"]))
        self.assertNotEqual(proposed["name"], original["name"])


# ============================================================
# AI INTERPRETATION
# ============================================================

class TestAIInterpretation(unittest.TestCase):

    def test_valid_ai_interpretation(self):
        reply = json.dumps({
            "intent": "what_if", "plan": "Vatican Museums",
            "day": "2027-06-13", "time": "10:00",
        })
        result = ask("shift the vatican thing to sunday morning", make_context(), FakeAI(reply))
        self.assertEqual(result.interpretation.source, "AI")
        self.assertEqual(result.interpretation.plan_id, 2)
        self.assertEqual(result.suggestions[0].data["changes"]["plan_date"], "2027-06-13")

    def test_ai_cannot_invent_plans_or_dates(self):
        reply = json.dumps({
            "intent": "what_if", "plan": "Secret Plan",
            "day": "2030-01-01", "time": "99:99",
        })
        result = ask("move something", make_context(), FakeAI(reply))
        self.assertIsNone(result.interpretation.plan_id)
        self.assertIsNone(result.interpretation.day)
        self.assertIsNone(result.interpretation.time)

    def test_bad_ai_output_falls_back_offline(self):
        for reply in ("not json", '{"intent": "delete_trip"}', "[]"):
            result = ask("Give me cheaper alternatives.", make_context(), FakeAI(reply))
            self.assertEqual(result.interpretation.source, "Offline parser", reply)
            self.assertEqual(result.interpretation.intent, "cheaper")
            self.assertTrue(result.notices)

    def test_provider_failure_falls_back_offline(self):
        result = ask("Why is Friday too crowded?", make_context(), FakeAI(error=True))
        self.assertEqual(result.interpretation.intent, "crowded")
        self.assertTrue(result.notices)


if __name__ == "__main__":
    unittest.main()
