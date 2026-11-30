"""
Tests for the two Step 5 AI integrations:

    AI #1  Company Structuring Assistant
    AI #2  DSL Racket Builder

No test calls a real AI service. Live-provider behavior is tested with
fake providers and a fake HTTP layer, covering normal output, malformed
output, unsupported DSL commands, and provider failure.
"""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from ai import ai_provider
from ai.ai_provider import (
    AIProvider,
    AIProviderError,
    AnthropicProvider,
    OfflineProvider,
    OpenAIProvider,
    get_provider,
    strip_code_fences,
)
from ai.company_structuring_assistant import (
    FEATURE_MODE,
    ORGANIZATION_MODE,
    extract_json_object,
    generate_structure,
    plan_to_markdown,
)
from ai.dsl_racket_builder import (
    ITINERARY_RULES,
    TRIP_PREFERENCES,
    build_dsl_from_request,
    check_and_explain,
    extract_candidates,
    find_racket,
    interpret_rules_python,
    run_validated_program,
    trip_updates_from_program,
    validate_program,
)
from services.preference_dsl_service import normalize_pace


# ============================================================
# FAKE PROVIDERS
# ============================================================

class FakeProvider(AIProvider):
    """
    Live provider that returns a fixed reply.
    """

    name = "Fake AI"
    model = "test-model"
    is_live = True

    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def complete(self, system_prompt, user_prompt):
        self.calls.append((system_prompt, user_prompt))
        return self.reply


class FailingProvider(AIProvider):

    name = "Broken AI"
    is_live = True

    def complete(self, system_prompt, user_prompt):
        raise AIProviderError("connection refused")


class FakeResponse:

    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


# ============================================================
# PROVIDER LAYER
# ============================================================

class TestAIProvider(unittest.TestCase):

    def test_offline_when_no_keys(self):
        provider = get_provider({})
        self.assertIsInstance(provider, OfflineProvider)
        self.assertFalse(provider.is_live)

    def test_anthropic_detected_from_key(self):
        provider = get_provider({"ANTHROPIC_API_KEY": "key"})
        self.assertIsInstance(provider, AnthropicProvider)
        self.assertTrue(provider.is_live)

    def test_openai_detected_from_key(self):
        provider = get_provider({"OPENAI_API_KEY": "key"})
        self.assertIsInstance(provider, OpenAIProvider)

    def test_explicit_offline_overrides_keys(self):
        provider = get_provider({
            "VOYAMESH_AI_PROVIDER": "offline",
            "ANTHROPIC_API_KEY": "key",
        })
        self.assertIsInstance(provider, OfflineProvider)

    def test_misconfigured_provider_falls_back_offline(self):
        provider = get_provider({"VOYAMESH_AI_PROVIDER": "anthropic"})
        self.assertIsInstance(provider, OfflineProvider)

    def test_model_override(self):
        provider = get_provider({
            "ANTHROPIC_API_KEY": "key",
            "VOYAMESH_AI_MODEL": "custom-model",
        })
        self.assertEqual(provider.model, "custom-model")

    def test_offline_provider_refuses_to_complete(self):
        with self.assertRaises(AIProviderError):
            OfflineProvider().complete("system", "user")

    def test_anthropic_response_parsed(self):
        reply = FakeResponse(200, {"content": [{"type": "text", "text": "(trip-preferences)"}]})
        with mock.patch.object(ai_provider.requests, "post", return_value=reply) as post:
            text = AnthropicProvider("key").complete("system", "user")
        self.assertEqual(text, "(trip-preferences)")
        self.assertEqual(post.call_args.kwargs["headers"]["x-api-key"], "key")

    def test_openai_response_parsed(self):
        reply = FakeResponse(200, {"choices": [{"message": {"content": " hello "}}]})
        with mock.patch.object(ai_provider.requests, "post", return_value=reply):
            self.assertEqual(OpenAIProvider("key").complete("s", "u"), "hello")

    def test_http_error_becomes_provider_error(self):
        reply = FakeResponse(401, {"error": "invalid key"})
        with mock.patch.object(ai_provider.requests, "post", return_value=reply):
            with self.assertRaises(AIProviderError):
                AnthropicProvider("key").complete("s", "u")

    def test_network_error_becomes_provider_error(self):
        error = ai_provider.requests.ConnectionError("offline")
        with mock.patch.object(ai_provider.requests, "post", side_effect=error):
            with self.assertRaises(AIProviderError):
                OpenAIProvider("key").complete("s", "u")

    def test_empty_reply_is_an_error(self):
        reply = FakeResponse(200, {"content": []})
        with mock.patch.object(ai_provider.requests, "post", return_value=reply):
            with self.assertRaises(AIProviderError):
                AnthropicProvider("key").complete("s", "u")

    def test_strip_code_fences(self):
        self.assertEqual(strip_code_fences("```racket\n(x)\n```"), "(x)")
        self.assertEqual(strip_code_fences("(x)"), "(x)")


# ============================================================
# DSL VALIDATION
# ============================================================

class TestDSLValidation(unittest.TestCase):

    def test_valid_trip_preferences(self):
        result = validate_program(
            "(trip-preferences (interests Food History) "
            "(max-activity-cost 100) (minimum-rating 4.0) "
            "(pace relaxed) (priority Budget) (priority Food))"
        )
        self.assertTrue(result.valid, result.errors)
        self.assertEqual(result.dsl_type, TRIP_PREFERENCES)
        self.assertEqual(
            result.canonical,
            "(trip-preferences\n"
            "  (interests Food History)\n"
            "  (max-activity-cost 100)\n"
            "  (minimum-rating 4.0)\n"
            "  (pace relaxed)\n"
            "  (priority Budget)\n"
            "  (priority Food))",
        )

    def test_valid_itinerary_rules(self):
        result = validate_program(
            '(itinerary-rules (no-overlap) (max-daily-activities 3) '
            '(keep-free-time 2) (budget-limit 300) (protect "Colosseum Tour"))'
        )
        self.assertTrue(result.valid, result.errors)
        self.assertEqual(result.dsl_type, ITINERARY_RULES)

    def test_comments_and_whitespace_are_allowed(self):
        result = validate_program("; my rules\n(itinerary-rules\n  (no-overlap))")
        self.assertTrue(result.valid)
        self.assertEqual(result.canonical, "(itinerary-rules\n  (no-overlap))")

    def test_strings_are_escaped_in_canonical_output(self):
        result = validate_program('(itinerary-rules (protect "Say \\"hi\\""))')
        self.assertTrue(result.valid, result.errors)
        self.assertIn('(protect "Say \\"hi\\"")', result.canonical)

    def assertRejected(self, text, fragment=None):
        result = validate_program(text)
        self.assertFalse(result.valid, f"should reject: {text}")
        self.assertEqual(result.canonical, "")
        if fragment:
            self.assertTrue(
                any(fragment in error for error in result.errors),
                result.errors,
            )
        return result

    def test_rejects_unsupported_command(self):
        self.assertRejected(
            "(itinerary-rules (delete-everything))",
            "Unknown command 'delete-everything'",
        )

    def test_rejects_command_from_the_other_dsl(self):
        self.assertRejected("(trip-preferences (no-overlap))", "Unknown command")

    def test_rejects_arbitrary_racket(self):
        self.assertRejected('(define x (system "rm -rf /"))', "not a Voyamesh DSL")
        self.assertRejected("#lang racket\n(trip-preferences)", "#lang")
        self.assertRejected("(trip-preferences (pace 'relaxed))", "not allowed")
        self.assertRejected("(trip-preferences (interests `(Food)))", "not allowed")
        self.assertRejected("(trip-preferences (interests #t))", "not allowed")
        self.assertRejected("(trip-preferences [pace relaxed])", "not allowed")

    def test_rejects_nested_lists(self):
        self.assertRejected(
            '(itinerary-rules (protect (system "ls")))',
            "nested lists",
        )

    def test_rejects_bad_values(self):
        self.assertRejected("(trip-preferences (pace extremely-fast))", "pace must be")
        self.assertRejected("(trip-preferences (pace Relaxed))", "pace must be")
        self.assertRejected("(trip-preferences (minimum-rating 7))", "0 to 5")
        self.assertRejected("(trip-preferences (max-activity-cost -5))", "0 or higher")
        self.assertRejected("(itinerary-rules (max-daily-activities 0))", "whole number")
        self.assertRejected("(itinerary-rules (max-daily-activities 2.5))", "whole number")
        self.assertRejected("(itinerary-rules (budget-limit -50))", "0 or higher")
        self.assertRejected('(itinerary-rules (protect ""))', "plan name")
        self.assertRejected("(itinerary-rules (protect Colosseum))", "plan name")
        self.assertRejected("(itinerary-rules (no-overlap 1))", "does not take")

    def test_rejects_duplicate_single_commands(self):
        self.assertRejected(
            "(trip-preferences (pace relaxed) (pace active))",
            "more than once",
        )

    def test_rejects_structure_problems(self):
        self.assertRejected("", "empty")
        self.assertRejected("(trip-preferences (pace relaxed)", "Missing ')'")
        self.assertRejected("(trip-preferences) (itinerary-rules)", "Only one program")
        self.assertRejected('(itinerary-rules (protect "open', "closing quote")
        self.assertRejected("(trip-preferences " + "(priority Food) " * 40 + ")", "limited")
        self.assertRejected("(trip-preferences (pace relaxed))" + " " * 2000, "limited")

    def test_expected_type_is_enforced(self):
        result = validate_program("(trip-preferences)", expected_type=ITINERARY_RULES)
        self.assertFalse(result.valid)

    def test_unknown_interest_is_only_a_warning(self):
        result = validate_program("(trip-preferences (interests Skydiving))")
        self.assertTrue(result.valid)
        self.assertTrue(result.warnings)

    def test_check_and_explain(self):
        result, explanation = check_and_explain(
            '(itinerary-rules (no-overlap) (protect "Colosseum Tour"))'
        )
        self.assertTrue(result.valid)
        self.assertEqual(len(explanation), 2)
        self.assertIn("Colosseum Tour", explanation[1])


# ============================================================
# DSL BUILDER
# ============================================================

class TestDSLBuilder(unittest.TestCase):

    def test_offline_itinerary_rules_example(self):
        result = build_dsl_from_request(
            "Don't allow overlapping plans, keep two hours free, "
            "and keep at least $300 of my budget.",
            provider=OfflineProvider(),
        )
        self.assertEqual(result.source, "Offline parser")
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(
            result.candidates[0].validation.canonical,
            "(itinerary-rules\n"
            "  (no-overlap)\n"
            "  (keep-free-time 2)\n"
            "  (budget-limit 300))",
        )

    def test_offline_trip_preference_example(self):
        result = build_dsl_from_request(
            "I like history and food, want activities under $100, "
            "and prefer a relaxed trip.",
            provider=OfflineProvider(),
        )
        self.assertEqual(
            result.candidates[0].validation.canonical,
            "(trip-preferences\n"
            "  (interests History Food)\n"
            "  (max-activity-cost 100)\n"
            "  (pace relaxed))",
        )

    def test_offline_builds_both_dsls_when_auto(self):
        result = build_dsl_from_request(
            'Museums rated 4.5+, max 3 activities per day, protect "Colosseum Tour".',
            provider=OfflineProvider(),
        )
        types = [c.validation.dsl_type for c in result.candidates]
        self.assertEqual(types, [TRIP_PREFERENCES, ITINERARY_RULES])
        self.assertTrue(all(c.validation.valid for c in result.candidates))

    def test_target_limits_output(self):
        result = build_dsl_from_request(
            "Museums rated 4.5+, max 3 activities per day.",
            target=ITINERARY_RULES,
            provider=OfflineProvider(),
        )
        self.assertEqual([c.validation.dsl_type for c in result.candidates], [ITINERARY_RULES])

    def test_unrecognized_request(self):
        result = build_dsl_from_request("hello there", provider=OfflineProvider())
        self.assertFalse(result.candidates)
        self.assertTrue(result.notices)

    def test_empty_and_long_requests(self):
        self.assertFalse(build_dsl_from_request("", provider=OfflineProvider()).candidates)
        self.assertFalse(build_dsl_from_request("x" * 5000, provider=OfflineProvider()).candidates)

    def test_ai_output_with_fences_and_prose(self):
        provider = FakeProvider(
            "Sure! Here you go:\n```racket\n"
            "(trip-preferences (interests Food) (pace relaxed))\n```\n"
            "(Let me know if you need anything else.)"
        )
        result = build_dsl_from_request("food, relaxed", provider=provider)
        self.assertEqual(result.source, "AI")
        self.assertEqual(len(result.candidates), 1)
        self.assertTrue(result.candidates[0].validation.valid)
        self.assertTrue(result.notices)
        self.assertEqual(len(provider.calls), 1)

    def test_malicious_ai_output_is_rejected(self):
        provider = FakeProvider(
            '#lang racket\n(require racket/system)\n(system "rm -rf /")\n'
            '(itinerary-rules (no-overlap) (run-shell "ls"))'
        )
        result = build_dsl_from_request("no overlaps", provider=provider)
        self.assertEqual(result.source, "AI")
        self.assertTrue(result.candidates)
        self.assertFalse(result.has_valid_program)

        for candidate in result.candidates:
            outcome = run_validated_program(candidate.validation)
            self.assertFalse(outcome.success)

    def test_ai_output_without_program_falls_back(self):
        provider = FakeProvider("I'm not sure what you mean.")
        result = build_dsl_from_request(
            "keep two hours free", provider=provider
        )
        self.assertEqual(result.source, "Offline fallback")
        self.assertTrue(result.has_valid_program)

    def test_provider_failure_falls_back(self):
        result = build_dsl_from_request(
            "relaxed pace with food", provider=FailingProvider()
        )
        self.assertEqual(result.source, "Offline fallback")
        self.assertTrue(any("unavailable" in notice for notice in result.notices))
        self.assertTrue(result.has_valid_program)

    def test_extract_candidates_ignores_prose_parentheses(self):
        candidates, _ = extract_candidates(
            "Here (as requested) is the program: (itinerary-rules (no-overlap))"
        )
        self.assertEqual(candidates, ["(itinerary-rules (no-overlap))"])


# ============================================================
# INTERPRETATION + APPLYING TO A TRIP
# ============================================================

class TestDSLInterpretation(unittest.TestCase):

    def test_python_mirror_matches_racket_structure(self):
        prefs = validate_program("(trip-preferences (interests Food) (pace active))")
        self.assertEqual(
            interpret_rules_python(prefs.dsl_type, prefs.rules),
            {
                "interests": ["Food"],
                "max_activity_cost": None,
                "min_rating": 0,
                "travel_pace": "active",
                "priorities": [],
            },
        )

        rules = validate_program('(itinerary-rules (max-daily-activities 3) (protect "A"))')
        self.assertEqual(
            interpret_rules_python(rules.dsl_type, rules.rules),
            {
                "no_overlap": False,
                "max_daily_activities": 3,
                "keep_free_time_hours": 0,
                "budget_limit": None,
                "protected_plans": ["A"],
            },
        )

    def test_fallback_when_racket_missing(self):
        validation = validate_program("(itinerary-rules (no-overlap))")
        outcome = run_validated_program(validation, racket_path=None)
        self.assertTrue(outcome.success)
        self.assertEqual(outcome.engine, "Python fallback")
        self.assertTrue(outcome.data["no_overlap"])

    def test_invalid_program_never_runs(self):
        validation = validate_program("(itinerary-rules (format-disk))")
        outcome = run_validated_program(validation)
        self.assertFalse(outcome.success)

    @unittest.skipUnless(find_racket(), "Racket is not installed")
    def test_real_racket_interpreter(self):
        validation = validate_program(
            '(itinerary-rules (no-overlap) (max-daily-activities 3) '
            '(protect "Colosseum Tour"))'
        )
        outcome = run_validated_program(validation)
        self.assertTrue(outcome.success, outcome.error)
        self.assertEqual(outcome.engine, "Racket")
        self.assertEqual(outcome.data["max_daily_activities"], 3)
        self.assertEqual(outcome.data["protected_plans"], ["Colosseum Tour"])

    @unittest.skipUnless(find_racket(), "Racket is not installed")
    def test_real_racket_matches_python_mirror(self):
        validation = validate_program(
            "(trip-preferences (interests Food Local-Culture) "
            "(max-activity-cost 80) (minimum-rating 4.5) (pace active) "
            "(priority Budget))"
        )
        racket = run_validated_program(validation)
        python = interpret_rules_python(validation.dsl_type, validation.rules)
        self.assertEqual(racket.engine, "Racket")
        self.assertEqual(racket.data, python)

    def test_trip_updates_only_change_written_commands(self):
        validation = validate_program("(trip-preferences (pace active))")
        data = interpret_rules_python(validation.dsl_type, validation.rules)
        fields, protected = trip_updates_from_program(validation, data)
        self.assertEqual(fields, {"travel_pace": "Busy"})
        self.assertEqual(protected, [])

    def test_trip_updates_restore_labels(self):
        validation = validate_program(
            "(trip-preferences (interests Local-Culture food) (priority Local-Experiences))"
        )
        data = interpret_rules_python(validation.dsl_type, validation.rules)
        fields, _ = trip_updates_from_program(validation, data)
        self.assertEqual(json.loads(fields["interests"]), ["Local Culture", "Food"])
        self.assertEqual(json.loads(fields["priorities"]), ["Local Experiences"])

    def test_rule_updates(self):
        validation = validate_program(
            '(itinerary-rules (no-overlap) (keep-free-time 1.5) '
            '(budget-limit 250) (protect "Colosseum Tour"))'
        )
        data = interpret_rules_python(validation.dsl_type, validation.rules)
        fields, protected = trip_updates_from_program(validation, data)
        self.assertEqual(
            fields,
            {
                "prevent_overlaps": 1,
                "keep_free_time_hours": 1.5,
                "budget_reserve": 250.0,
            },
        )
        self.assertEqual(protected, ["Colosseum Tour"])

    def test_busy_pace_reaches_dsl_as_active(self):
        self.assertEqual(normalize_pace("Busy"), "active")
        self.assertEqual(normalize_pace("Balanced"), "balanced")
        self.assertEqual(normalize_pace("unknown"), "balanced")


# ============================================================
# COMPANY STRUCTURING ASSISTANT
# ============================================================

VALID_FEATURE_JSON = json.dumps({
    "feature": "Protected Plans",
    "purpose": "Prevent important plans from being automatically changed.",
    "affected_components": ["Database (SQLite)", "Itinerary", "Change Engine", "Flux Capacitor"],
    "departments": [
        {"department": "General Software Development Department", "role": "Build it."},
        {"department": "Time Travel Department", "role": "?"},
    ],
    "implementation_steps": [
        "Store protection state.",
        "Add Protect/Unprotect control.",
        "Check protection in Change Engine.",
    ],
    "testing": ["Protected plan cannot auto-move."],
    "risks": ["Users may over-protect."],
    "paradigms": ["Imperative", "Declarative (SQL)"],
})


class TestCompanyStructuringAssistant(unittest.TestCase):

    def test_offline_feature_plan(self):
        result = generate_structure(
            "Add protected itinerary plans.", FEATURE_MODE, OfflineProvider()
        )
        self.assertEqual(result.source, "Offline planner")
        plan = result.plan
        self.assertEqual(plan["feature"], "Protected Itinerary Plans")
        self.assertIn("Change Engine", plan["affected_components"])
        self.assertIn("Database (SQLite)", plan["affected_components"])
        departments = [d["department"] for d in plan["departments"]]
        self.assertIn("Quality Assurance", departments)
        self.assertGreaterEqual(len(plan["implementation_steps"]), 3)
        self.assertTrue(plan["testing"])

    def test_offline_racket_feature_involves_auditing(self):
        plan = generate_structure(
            "Add an indoor-only filter to recommendations", FEATURE_MODE, OfflineProvider()
        ).plan
        departments = [d["department"] for d in plan["departments"]]
        self.assertIn("Racket Development", departments)
        self.assertIn("Paradigm Auditing", departments)
        self.assertIn("Functional (Racket)", plan["paradigms"])

    def test_offline_organization_answers(self):
        cases = {
            "Who should own testing of the DSL Racket Builder?": "Racket Development",
            "Who keeps records of prompts for AI-assisted code?": "Paradigm Auditing",
            "How should we prepare marketing for launch and collect user feedback?": "Marketing & Sales",
            "Who organizes deadlines for the final presentation?": "Administrative",
        }
        for question, lead in cases.items():
            plan = generate_structure(question, ORGANIZATION_MODE, OfflineProvider()).plan
            self.assertEqual(plan["departments"][0]["department"], lead, question)
            self.assertIn("CEO / Software Architect", plan["human_review"])

    def test_ai_plan_is_validated(self):
        result = generate_structure(
            "Add protected plans", FEATURE_MODE, FakeProvider(VALID_FEATURE_JSON)
        )
        self.assertEqual(result.source, "AI")
        plan = result.plan
        self.assertEqual(
            plan["affected_components"],
            ["Database (SQLite)", "Itinerary", "Change Engine"],
        )
        departments = [d["department"] for d in plan["departments"]]
        self.assertEqual(departments, ["General Software Development", "Quality Assurance"])
        self.assertEqual(plan["paradigms"], ["Imperative (Python)", "Declarative (SQL)"])
        self.assertTrue(any("Flux Capacitor" in w for w in result.warnings))
        self.assertTrue(any("Time Travel" in w for w in result.warnings))

    def test_ai_plan_in_fences_with_prose(self):
        provider = FakeProvider("Here is the plan:\n```json\n" + VALID_FEATURE_JSON + "\n```")
        result = generate_structure("Add protected plans", FEATURE_MODE, provider)
        self.assertEqual(result.source, "AI")

    def test_malformed_ai_output_falls_back(self):
        for reply in ("not json at all", '{"feature": "x"', '{"feature": "x", "implementation_steps": []}', "[1, 2]"):
            result = generate_structure(
                "Add protected itinerary plans.", FEATURE_MODE, FakeProvider(reply)
            )
            self.assertEqual(result.source, "Offline fallback", reply)
            self.assertTrue(result.plan["implementation_steps"])
            self.assertTrue(result.notices)

    def test_organization_ai_output_requires_known_department(self):
        reply = json.dumps({
            "topic": "Testing",
            "departments": [{"department": "Ministry of Silly Walks", "responsibilities": ["Walk"]}],
        })
        result = generate_structure("Who tests?", ORGANIZATION_MODE, FakeProvider(reply))
        self.assertEqual(result.source, "Offline fallback")

    def test_organization_ai_output_keeps_human_review(self):
        reply = json.dumps({
            "topic": "Testing",
            "summary": "QA leads.",
            "departments": [{"department": "QA", "responsibilities": []},
                            {"department": "Quality Assurance", "responsibilities": ["Test it"]}],
            "ai_agents": ["DSL Racket Builder", "Skynet"],
            "human_review": "",
        })
        result = generate_structure("Who tests?", ORGANIZATION_MODE, FakeProvider(reply))
        self.assertEqual(result.source, "AI")
        self.assertEqual(result.plan["ai_agents"], ["DSL Racket Builder"])
        self.assertIn("CEO / Software Architect", result.plan["human_review"])

    def test_provider_failure_falls_back(self):
        result = generate_structure("Add trip sharing", FEATURE_MODE, FailingProvider())
        self.assertEqual(result.source, "Offline fallback")
        self.assertTrue(result.plan)

    def test_empty_request(self):
        result = generate_structure("   ", FEATURE_MODE, OfflineProvider())
        self.assertFalse(result.ok)
        self.assertTrue(result.notices)

    def test_markdown_export(self):
        result = generate_structure("Add protected itinerary plans.", FEATURE_MODE, OfflineProvider())
        markdown = plan_to_markdown(result)
        self.assertIn("# Feature Plan: Protected Itinerary Plans", markdown)
        self.assertIn("## Implementation", markdown)
        self.assertIn("## Testing", markdown)

        org = generate_structure("Who tests the DSLs?", ORGANIZATION_MODE, OfflineProvider())
        self.assertIn("## Human Review", plan_to_markdown(org))

    def test_extract_json_object(self):
        self.assertEqual(extract_json_object('x {"a": 1} y'), {"a": 1})


# ============================================================
# DATABASE SUPPORT
# ============================================================

class TestAIDatabase(unittest.TestCase):

    def setUp(self):
        import database

        self.database = database
        self.folder = tempfile.mkdtemp()
        self.patches = [
            mock.patch.object(database, "DATABASE_FOLDER", self.folder),
            mock.patch.object(database, "DATABASE_PATH", os.path.join(self.folder, "test.db")),
        ]
        for patch in self.patches:
            patch.start()
        database.initialize_database()

        database.create_user("Toli", "toli@example.com", "hash")
        self.user_id = database.get_user_by_email("toli@example.com")["id"]
        database.create_user("Other", "other@example.com", "hash")
        self.other_id = database.get_user_by_email("other@example.com")["id"]

        database.create_trip(self.user_id, {
            "trip_name": "Rome", "destination": "Rome, Italy",
            "start_date": "2027-06-10", "end_date": "2027-06-12",
            "travel_pace": "Balanced",
        })
        self.trip_id = database.get_user_trips(self.user_id)[0]["id"]
        database.create_itinerary_plan(self.trip_id, {
            "plan_type": "Activity", "name": "Colosseum Tour",
            "plan_date": "2027-06-11", "start_time": "10:00", "end_time": "12:00",
        })

    def tearDown(self):
        for patch in self.patches:
            patch.stop()
        shutil.rmtree(self.folder, ignore_errors=True)

    def test_update_trip_fields_uses_whitelist(self):
        updated = self.database.update_trip_fields(
            self.trip_id, self.user_id,
            {"travel_pace": "Relaxed", "user_id": 999, "trip_name": "Hacked"},
        )
        self.assertTrue(updated)
        trip = self.database.get_trip(self.trip_id, self.user_id)
        self.assertEqual(trip["travel_pace"], "Relaxed")
        self.assertEqual(trip["trip_name"], "Rome")
        self.assertEqual(trip["user_id"], self.user_id)

    def test_update_trip_fields_requires_owner(self):
        updated = self.database.update_trip_fields(
            self.trip_id, self.other_id, {"travel_pace": "Relaxed"}
        )
        self.assertFalse(updated)

    def test_apply_program_to_trip(self):
        from ai.dsl_racket_builder import apply_program_to_trip

        validation = validate_program(
            '(itinerary-rules (max-daily-activities 2) '
            '(protect "colosseum tour") (protect "Missing Plan"))'
        )
        data = interpret_rules_python(validation.dsl_type, validation.rules)

        blocked = apply_program_to_trip(self.trip_id, self.other_id, validation, data)
        self.assertFalse(blocked.updated)

        outcome = apply_program_to_trip(self.trip_id, self.user_id, validation, data)
        self.assertTrue(outcome.updated)
        self.assertEqual(outcome.protected_matched, ["colosseum tour"])
        self.assertEqual(outcome.protected_missing, ["Missing Plan"])

        trip = self.database.get_trip(self.trip_id, self.user_id)
        self.assertEqual(trip["max_daily_activities"], 2)
        plan = self.database.get_itinerary_plans(self.trip_id)[0]
        self.assertEqual(plan["protected"], 1)

    def test_ai_activity_log(self):
        log_id = self.database.log_ai_activity(
            self.user_id, "DSL Racket Builder", "no overlaps",
            provider="Offline", result_data={"ok": True}, mode="Auto",
        )
        self.database.set_ai_activity_decision(log_id, self.user_id, "Approved", "note")
        self.database.set_ai_activity_decision(log_id, self.other_id, "Rejected")

        rows = self.database.get_ai_activity(self.user_id)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["decision"], "Approved")
        self.assertEqual(json.loads(rows[0]["result_data"]), {"ok": True})
        self.assertEqual(self.database.get_ai_activity(self.other_id), [])


if __name__ == "__main__":
    unittest.main()
