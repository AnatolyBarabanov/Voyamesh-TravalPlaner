"""
Paradigm Audit regression tests (November 2026).

Replays the three preserved AI outputs from docs/audit/ through the
DSL Racket Builder and checks that each audit finding is now reported.
"""

import os
import unittest

from ai import dsl_racket_builder as builder

AUDIT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "audit")

REQUESTS = {
    "R1": ("auto",
           "I'm going to Rome with my kids. We love history and good food, nothing over $80 per "
           "activity, ratings at least 4 stars, and please don't overload us — max 3 things a day, "
           "no overlapping plans, and never move our Vatican Museums tour or the Colosseum tour."),
    "R2": ("itinerary-rules",
           "Make sure every evening after 6pm stays free, keep $250 aside for emergencies, and don't "
           "let activities overlap. Also loop through each day and drop the cheapest activity if a "
           "day has more than 4."),
    "R3": ("trip-preferences",
           "Something relaxed but not boring. I care about comfort and local experiences and I'm "
           "into street art and architecture. Budget friendly."),
}


class ReplayProvider:
    """Returns the preserved AI output instead of calling a model."""

    is_live = True
    name = "Replay"

    def __init__(self, text):
        self.text = text

    def complete(self, system_prompt, user_prompt):
        return self.text

    def describe(self):
        return "Replay of preserved AI output"


def replay(key):
    target, request = REQUESTS[key]
    with open(os.path.join(AUDIT_DIR, f"{key}_ai_output.txt"), encoding="utf-8") as handle:
        output = handle.read()
    return builder.build_dsl_from_request(request, target, ReplayProvider(output))


class AuditFindingTests(unittest.TestCase):

    def test_prompts_are_preserved_exactly(self):
        with open(os.path.join(AUDIT_DIR, "system_prompt.txt"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), builder.SYSTEM_PROMPT)
        for key, (target, request) in REQUESTS.items():
            with open(os.path.join(AUDIT_DIR, f"{key}_user_prompt.txt"), encoding="utf-8") as handle:
                self.assertEqual(handle.read(), builder.build_user_prompt(request, target))

    def test_all_outputs_pass_the_grammar(self):
        for key in REQUESTS:
            result = replay(key)
            self.assertTrue(result.candidates, key)
            self.assertTrue(all(c.validation.valid for c in result.candidates), key)

    def test_finding_1_invented_interest_is_flagged(self):
        notes = " ".join(replay("R1").notices)
        self.assertIn("Family", notes)

    def test_finding_2_imperative_steps_are_reported(self):
        notes = " ".join(replay("R2").notices)
        self.assertIn("drop", notes)
        self.assertIn("loop through", notes)

    def test_finding_3_time_window_is_reported(self):
        notes = " ".join(replay("R2").notices)
        self.assertIn("6pm", notes)

    def test_finding_4_protect_names_match_real_plans(self):
        plans = ["Colosseum Guided Tour", "Vatican Museums", "Trastevere Food Tour"]
        matches = builder.match_plan_names(["Vatican Museums Tour", "Colosseum Tour"], plans)
        self.assertEqual([m[1] for m in matches], ["Vatican Museums", "Colosseum Guided Tour"])
        self.assertEqual([m[2] for m in matches], ["close", "close"])

    def test_ambiguous_or_unknown_names_are_not_guessed(self):
        plans = ["Trastevere Food Tour", "Testaccio Food Tour"]
        self.assertEqual(builder.match_plan_names(["Food Tour"], plans)[0][2], "none")
        self.assertEqual(builder.match_plan_names(["Opera"], plans)[0][1], None)

    def test_clean_output_has_no_false_alarms(self):
        self.assertEqual(replay("R3").notices, [])


if __name__ == "__main__":
    unittest.main()
