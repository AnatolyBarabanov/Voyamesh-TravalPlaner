"""
AI Assistant page.

Hosts the two Step 5 AI agents:

    Company Structuring Assistant  -> feature plans / organization answers
    DSL Racket Builder             -> natural language -> validated DSL

Both follow the Voyamesh rule: AI suggests -> deterministic checks ->
preview -> human approval -> apply. Every request is written to the
AI activity log for the Paradigm Auditing Department.
"""

import json
import os

import streamlit as st

from motion import plane_loader

from ai.ai_provider import get_provider
from ai.company_structuring_assistant import (
    FEATURE_MODE,
    MODES,
    ORGANIZATION_MODE,
    generate_structure,
    plan_to_markdown,
)
from ai.company_knowledge import AI_AGENTS, COMPONENTS
from ai.dsl_racket_builder import (
    COMMAND_HELP,
    DSL_LABELS,
    GRAMMAR,
    ITINERARY_RULES,
    TRIP_PREFERENCES,
    apply_program_to_trip,
    build_dsl_from_request,
    check_and_explain,
    match_plan_names,
    run_validated_program,
)
from database import (
    get_ai_activity,
    get_itinerary_plans,
    get_user_trips,
    log_ai_activity,
    set_ai_activity_decision,
)
from ui_components import escape, page_header, pill_html, render_banner


# ============================================================
# EXAMPLES
# ============================================================

CSA_EXAMPLES = {
    FEATURE_MODE: [
        "Add protected itinerary plans.",
        "Let travelers split the trip budget between travelers.",
        "Add a map of each day's itinerary.",
    ],
    ORGANIZATION_MODE: [
        "Who should own testing of the DSL Racket Builder?",
        "Who keeps records of prompts for AI-assisted code?",
        "How should we prepare marketing for launch and collect user feedback?",
    ],
}

DSL_EXAMPLES = [
    "I like history and food, want activities under $100, and prefer a relaxed trip.",
    "Don't allow overlapping plans, keep two hours free, and keep at least $300 of my budget.",
    'Museums and art rated 4.5+, prioritize comfort. Max 3 activities per day and protect "Colosseum Tour".',
]

FIELD_LABELS = {
    "interests": "interests",
    "travel_pace": "travel pace",
    "max_activity_cost": "maximum activity cost",
    "min_rating": "minimum rating",
    "priorities": "priorities",
    "prevent_overlaps": "prevent overlaps",
    "max_daily_activities": "maximum activities per day",
    "keep_free_time_hours": "free time",
    "budget_reserve": "budget reserve",
}

DSL_TARGETS = {
    "auto": "Auto-detect",
    TRIP_PREFERENCES: DSL_LABELS[TRIP_PREFERENCES],
    ITINERARY_RULES: DSL_LABELS[ITINERARY_RULES],
}


# ============================================================
# SHARED PIECES
# ============================================================

def show_provider_status(provider):

    if provider.is_live:
        text = f"Live AI · {provider.describe()}"
        dot = "vm-ai-dot"
    else:
        text = (
            "Offline mode · set ANTHROPIC_API_KEY or OPENAI_API_KEY "
            "to use a live model"
        )
        dot = "vm-ai-dot vm-ai-dot-offline"

    st.markdown(
        f'<span class="vm-ai-status"><span class="{dot}"></span>'
        f"{escape(text)}</span>",
        unsafe_allow_html=True,
    )


def show_flow(steps, human_steps=()):
    parts = []
    for index, step in enumerate(steps):
        css = "vm-flow-step vm-flow-human" if step in human_steps else "vm-flow-step"
        parts.append(f'<span class="{css}">{escape(step)}</span>')
        if index < len(steps) - 1:
            parts.append("<span>→</span>")
    st.markdown(
        '<div class="vm-flow">' + "".join(parts) + "</div>",
        unsafe_allow_html=True,
    )


def source_pill(source):
    tone = "success" if source == "AI" else "warning"
    return pill_html(source, tone)


def set_state(key, value):
    st.session_state[key] = value


# ============================================================
# COMPANY STRUCTURING ASSISTANT
# ============================================================

def run_structuring(user_id, provider):

    request = st.session_state.get("csa_request", "")
    mode = st.session_state.get("csa_mode", FEATURE_MODE)

    with plane_loader("Structuring the plan"):
        result = generate_structure(request, mode, provider)

    log_id = None

    if result.ok:
        log_id = log_ai_activity(
            user_id,
            "Company Structuring Assistant",
            request,
            provider=f"{result.source} · {result.provider}",
            raw_output=result.raw_ai_output,
            result_data=result.plan,
            mode=MODES[mode],
        )

    st.session_state["csa_result"] = result
    st.session_state["csa_log_id"] = log_id
    st.session_state["csa_decision"] = None


def show_feature_plan(plan):

    st.markdown(f"### {plan['feature']}")

    if plan.get("purpose"):
        st.write(plan["purpose"])

    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("**Affected components**")
        for name in plan["affected_components"]:
            files = ", ".join(f"`{f}`" for f in COMPONENTS[name]["files"])
            st.markdown(f"- {name} — {files}")

        if plan.get("paradigms"):
            st.markdown("**Programming paradigms**")
            st.markdown(
                " ".join(pill_html(p, "primary") for p in plan["paradigms"]),
                unsafe_allow_html=True,
            )

    with right:
        st.markdown("**Departments**")
        for entry in plan["departments"]:
            role = f": {entry['role']}" if entry.get("role") else ""
            st.markdown(f"- **{entry['department']}**{role}")

    st.markdown("**Implementation**")
    st.markdown(
        "\n".join(
            f"{number}. {step}"
            for number, step in enumerate(plan["implementation_steps"], 1)
        )
    )

    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("**Testing**")
        st.markdown("\n".join(f"- {item}" for item in plan["testing"]))

    with right:
        if plan.get("risks"):
            st.markdown("**Risks**")
            st.markdown("\n".join(f"- {item}" for item in plan["risks"]))


def show_organization_plan(plan):

    st.markdown(f"### {plan['topic']}")

    if plan.get("summary"):
        st.write(plan["summary"])

    columns = st.columns(min(len(plan["departments"]), 2) or 1, gap="large")

    for index, entry in enumerate(plan["departments"]):
        with columns[index % len(columns)]:
            with st.container(border=True):
                st.markdown(f"**{entry['department']}**")
                st.markdown(
                    "\n".join(f"- {item}" for item in entry["responsibilities"])
                    or "_Responsibilities to be defined._"
                )

    if plan.get("collaboration"):
        st.markdown("**Collaboration**")
        st.markdown("\n".join(f"- {item}" for item in plan["collaboration"]))

    if plan.get("ai_agents"):
        st.markdown("**Supporting AI agents**")
        st.markdown(
            "\n".join(f"- **{name}** — {AI_AGENTS[name]}" for name in plan["ai_agents"])
        )

    st.markdown("**Human review**")
    st.write(plan["human_review"])

    if plan.get("next_steps"):
        st.markdown("**Next steps**")
        st.markdown(
            "\n".join(f"{n}. {step}" for n, step in enumerate(plan["next_steps"], 1))
        )


def show_structuring_assistant(user_id, provider):

    st.markdown(
        "Turns a feature idea into a development plan, or answers a "
        "question about how Voyamesh Systems is organized. Names are "
        "checked against the real departments and code components."
    )

    show_flow(
        ["Request", "AI draft", "Schema check", "Preview", "CEO approval", "Saved"],
        human_steps=("CEO approval",),
    )

    mode = st.radio(
        "Mode",
        list(MODES),
        format_func=MODES.get,
        horizontal=True,
        key="csa_mode",
    )

    st.text_area(
        "Feature idea" if mode == FEATURE_MODE else "Organization question",
        key="csa_request",
        height=110,
        placeholder=CSA_EXAMPLES[mode][0],
    )

    example_columns = st.columns(len(CSA_EXAMPLES[mode]))

    for column, example in zip(example_columns, CSA_EXAMPLES[mode]):
        with column:
            st.button(
                example,
                key=f"csa_example_{mode}_{example[:20]}",
                on_click=set_state,
                args=("csa_request", example),
                use_container_width=True,
            )

    if st.button(
        "Generate Plan" if mode == FEATURE_MODE else "Get Recommendation",
        icon=":material/auto_awesome:",
        type="primary",
        key="csa_generate",
    ):
        run_structuring(user_id, provider)

    result = st.session_state.get("csa_result")

    if result is None:
        return

    for notice in result.notices:
        st.info(notice)

    if not result.ok:
        return

    st.write("")

    with st.container(border=True):

        st.markdown(
            f'<div class="vm-eyebrow">{escape(MODES[result.mode])} preview</div>'
            + source_pill(result.source),
            unsafe_allow_html=True,
        )

        if result.mode == FEATURE_MODE:
            show_feature_plan(result.plan)
        else:
            show_organization_plan(result.plan)

        if result.warnings:
            with st.expander(f"Validation adjustments ({len(result.warnings)})"):
                for warning in result.warnings:
                    st.markdown(f"- {warning}")

        if result.raw_ai_output:
            with st.expander("Raw AI output (for auditing)"):
                st.code(result.raw_ai_output, language="json")

    decision = st.session_state.get("csa_decision")
    log_id = st.session_state.get("csa_log_id")

    approve_col, reject_col, download_col = st.columns(3)

    with approve_col:
        if st.button(
            "Approve & Save",
            icon=":material/check:",
            type="primary",
            use_container_width=True,
            disabled=decision is not None,
            key="csa_approve",
        ):
            set_ai_activity_decision(log_id, user_id, "Approved")
            st.session_state["csa_decision"] = "Approved"
            st.rerun()

    with reject_col:
        if st.button(
            "Reject",
            icon=":material/close:",
            use_container_width=True,
            disabled=decision is not None,
            key="csa_reject",
        ):
            set_ai_activity_decision(log_id, user_id, "Rejected")
            st.session_state["csa_decision"] = "Rejected"
            st.rerun()

    with download_col:
        st.download_button(
            "Download Markdown",
            data=plan_to_markdown(result),
            file_name="voyamesh_plan.md",
            mime="text/markdown",
            icon=":material/download:",
            use_container_width=True,
            key="csa_download",
        )

    if decision == "Approved":
        st.success("Approved and saved to the AI activity log.")
    elif decision == "Rejected":
        st.warning("Rejected. The suggestion stays in the log as rejected.")


# ============================================================
# DSL RACKET BUILDER
# ============================================================

def run_builder(user_id, provider):

    request = st.session_state.get("dsl_request", "")
    target = st.session_state.get("dsl_target", "auto")

    with plane_loader("Building the DSL program"):
        result = build_dsl_from_request(request, target, provider)

    log_id = None

    if result.candidates:
        log_id = log_ai_activity(
            user_id,
            "DSL Racket Builder",
            request,
            provider=f"{result.source} · {result.provider}",
            raw_output=result.raw_ai_output,
            result_data={
                "candidates": [
                    {
                        "dsl": c.validation.dsl_type,
                        "valid": c.validation.valid,
                        "program": c.validation.canonical or c.raw_text,
                        "errors": c.validation.errors,
                    }
                    for c in result.candidates
                ]
            },
            mode=DSL_TARGETS.get(target, "Auto-detect"),
        )

    st.session_state["dsl_result"] = result
    st.session_state["dsl_log_id"] = log_id
    st.session_state["dsl_runs"] = {}
    st.session_state["dsl_applied"] = {}


def show_candidate(index, candidate, user_id):

    validation = candidate.validation
    runs = st.session_state.setdefault("dsl_runs", {})
    applied = st.session_state.setdefault("dsl_applied", {})
    log_id = st.session_state.get("dsl_log_id")

    with st.container(border=True):

        label = DSL_LABELS.get(validation.dsl_type, "Unrecognized program")
        status = (
            pill_html("Valid", "success", "✓")
            if validation.valid
            else pill_html("Rejected", "danger", "✕")
        )

        st.markdown(
            f'<div class="vm-eyebrow">Candidate {index + 1} · {escape(label)}</div>'
            + status,
            unsafe_allow_html=True,
        )

        if validation.valid:

            code_col, meaning_col = st.columns([1, 1], gap="large")

            with code_col:
                st.code(validation.canonical, language="scheme")

            with meaning_col:
                st.markdown("**What this program means**")
                st.markdown("\n".join(f"- {line}" for line in candidate.explanation))

            for warning in validation.warnings:
                st.warning(warning, icon=":material/info:")

            if candidate.raw_text.strip() != validation.canonical.strip():
                with st.expander("Original candidate text"):
                    st.code(candidate.raw_text, language="scheme")
                    st.caption(
                        "Only the re-printed program above is sent to Racket, "
                        "never the original text."
                    )

        else:

            st.code(candidate.raw_text, language="scheme")

            for error in validation.errors:
                st.error(error, icon=":material/block:")

            st.caption(
                "This candidate failed validation, so it cannot be "
                "sent to the Racket interpreter."
            )

            return

        # ---------------- Approve -> interpret ----------------

        run = runs.get(index)

        if run is None:

            if st.button(
                "Approve & Run in Racket",
                icon=":material/play_arrow:",
                type="primary",
                key=f"dsl_run_{index}",
            ):
                runs[index] = run_validated_program(validation)
                if log_id:
                    set_ai_activity_decision(
                        log_id,
                        user_id,
                        "Approved",
                        f"Candidate {index + 1} interpreted",
                    )
                st.rerun()

            return

        if not run.success:
            st.error(f"{run.engine}: {run.error}")
            return

        if run.engine == "Racket":
            st.success("Interpreted by the Racket DSL interpreter.", icon=":material/check_circle:")
        else:
            st.info(
                "Racket was not found on this computer, so the Python mirror "
                "interpreter produced this result.",
                icon=":material/info:",
            )

        st.json(run.data, expanded=True)

        # ---------------- Apply to a trip ----------------

        if index in applied:
            outcome = applied[index]
            if outcome.updated:
                changed = ", ".join(
                    FIELD_LABELS.get(name, name) for name in outcome.fields
                ) or "protected plans"
                st.success(f"Saved to {outcome.trip_name}: {changed}.")
            else:
                st.warning("Nothing was changed on the trip.")
            if outcome.protected_matched:
                st.caption("Protected: " + ", ".join(outcome.protected_matched))
            if outcome.protected_missing:
                st.warning(
                    "No itinerary plan named "
                    + ", ".join(f"“{name}”" for name in outcome.protected_missing)
                    + " was found, so nothing was protected for it."
                )
            return

        trips = get_user_trips(user_id)

        if not trips:
            st.caption("Create a trip to apply this program to it.")
            return

        st.markdown("**Apply to a trip** (optional)")

        trip_names = {trip["id"]: trip["trip_name"] for trip in trips}

        trip_col, confirm_col = st.columns([1.2, 1], vertical_alignment="bottom")

        with trip_col:
            trip_id = st.selectbox(
                "Trip",
                list(trip_names),
                format_func=trip_names.get,
                key=f"dsl_apply_trip_{index}",
            )

        # Audit fix: show which real plans the protect names point to,
        # before anything is saved.
        protect_names = list(run.data.get("protected_plans", []) or [])
        if protect_names:
            plan_names = [plan["name"] for plan in get_itinerary_plans(trip_id)]
            lines = []
            for name, match, how in match_plan_names(protect_names, plan_names):
                if how == "exact":
                    lines.append(f"- “{name}” → will be protected")
                elif how == "close":
                    lines.append(f"- “{name}” → will protect **{match}** (closest plan name)")
                else:
                    lines.append(f"- “{name}” → no plan with this name in the trip; nothing will be protected")
            st.markdown("**Protected plans in this trip**\n" + "\n".join(lines))

        with confirm_col:
            confirmed = st.checkbox(
                "I reviewed this and want to update the trip",
                key=f"dsl_apply_confirm_{index}",
            )

        if st.button(
            "Apply to Trip",
            icon=":material/save:",
            disabled=not confirmed,
            key=f"dsl_apply_{index}",
        ):
            outcome = apply_program_to_trip(trip_id, user_id, validation, run.data)
            outcome.trip_name = trip_names[trip_id]
            applied[index] = outcome
            if log_id and outcome.updated:
                set_ai_activity_decision(
                    log_id,
                    user_id,
                    "Applied",
                    f"Candidate {index + 1} applied to trip {trip_id}",
                )
            st.rerun()


def show_dsl_checker():

    st.markdown(
        "Paste DSL code to check it against the grammar and get a "
        "plain-language explanation. Nothing is executed."
    )

    st.text_area(
        "DSL program",
        key="dsl_check_input",
        height=140,
        placeholder='(itinerary-rules\n  (no-overlap)\n  (protect "Colosseum Tour"))',
    )

    if st.button("Check & Explain", icon=":material/fact_check:", key="dsl_check"):

        result, explanation = check_and_explain(
            st.session_state.get("dsl_check_input", "")
        )

        if result.valid:
            st.success(f"Valid {result.label} program.", icon=":material/check_circle:")
            st.code(result.canonical, language="scheme")
            st.markdown("\n".join(f"- {line}" for line in explanation))
            for warning in result.warnings:
                st.warning(warning)
        else:
            for error in result.errors:
                st.error(error, icon=":material/block:")


def show_grammar_reference():

    for dsl_type, commands in GRAMMAR.items():
        st.markdown(f"**{DSL_LABELS[dsl_type]}** — `({dsl_type} …)`")
        st.markdown("\n".join(f"- `{COMMAND_HELP[name]}`" for name in commands))


def show_dsl_builder(user_id, provider):

    st.markdown(
        "Describe preferences or itinerary rules in plain language. "
        "The builder proposes a program in one of Voyamesh's Racket DSLs, "
        "checks it against the allowed grammar, and only runs it through "
        "the existing interpreter after you approve."
    )

    show_flow(
        ["Plain language", "AI candidate", "Grammar check", "Preview",
         "Your approval", "Racket interpreter"],
        human_steps=("Your approval",),
    )

    st.radio(
        "Language",
        list(DSL_TARGETS),
        format_func=DSL_TARGETS.get,
        horizontal=True,
        key="dsl_target",
    )

    st.text_area(
        "What should the program say?",
        key="dsl_request",
        height=110,
        placeholder=DSL_EXAMPLES[0],
    )

    example_columns = st.columns(len(DSL_EXAMPLES))

    for column, example in zip(example_columns, DSL_EXAMPLES):
        with column:
            st.button(
                example[:48] + ("…" if len(example) > 48 else ""),
                help=example,
                key=f"dsl_example_{example[:20]}",
                on_click=set_state,
                args=("dsl_request", example),
                use_container_width=True,
            )

    if st.button(
        "Build DSL",
        icon=":material/code:",
        type="primary",
        key="dsl_build",
    ):
        run_builder(user_id, provider)

    result = st.session_state.get("dsl_result")

    if result is not None:

        st.write("")

        st.markdown(
            '<div class="vm-eyebrow">Result</div>' + source_pill(result.source),
            unsafe_allow_html=True,
        )

        for notice in result.notices:
            st.info(notice)

        for index, candidate in enumerate(result.candidates):
            show_candidate(index, candidate, user_id)

        if result.raw_ai_output:
            with st.expander("Raw AI output (for auditing)"):
                st.code(result.raw_ai_output)

    st.write("")

    with st.expander("Check or explain existing DSL code", icon=":material/fact_check:"):
        show_dsl_checker()

    with st.expander("DSL grammar reference", icon=":material/menu_book:"):
        show_grammar_reference()


# ============================================================
# ACTIVITY LOG
# ============================================================

def show_activity_log(user_id):

    st.markdown(
        "Every AI request is recorded with its prompt, the AI output, "
        "the validated result, and your decision. These records support "
        "the Paradigm Auditing Department."
    )

    rows = get_ai_activity(user_id, limit=50)

    if not rows:
        st.caption("No AI activity yet.")
        return

    st.dataframe(
        [
            {
                "When": row["created_at"],
                "Tool": row["tool"],
                "Mode": row["mode"],
                "Request": row["request_text"][:90],
                "Source": row["provider"],
                "Decision": row["decision"],
            }
            for row in rows
        ],
        use_container_width=True,
        hide_index=True,
    )

    selected = st.selectbox(
        "Inspect a record",
        [row["id"] for row in rows],
        format_func=lambda log_id: next(
            f"#{row['id']} · {row['tool']} · {row['request_text'][:50]}"
            for row in rows if row["id"] == log_id
        ),
        key="ai_log_inspect",
    )

    row = next(row for row in rows if row["id"] == selected)

    with st.container(border=True):
        st.markdown(f"**Request:** {row['request_text']}")
        st.caption(
            f"{row['provider']} · Decision: {row['decision']}"
            + (f" — {row['decision_note']}" if row["decision_note"] else "")
        )
        try:
            st.json(json.loads(row["result_data"] or "{}"), expanded=False)
        except json.JSONDecodeError:
            st.code(row["result_data"])
        if row["raw_output"]:
            st.code(row["raw_output"])


# ============================================================
# PAGE
# ============================================================

AI_SETTING_NAMES = (
    "VOYAMESH_AI_PROVIDER",
    "VOYAMESH_AI_MODEL",
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
)


def load_ai_settings():
    """
    Read AI settings from environment variables, then from
    .streamlit/secrets.toml (secrets win when both exist).
    """

    settings = {
        name: os.environ[name]
        for name in AI_SETTING_NAMES
        if os.environ.get(name)
    }

    try:
        for name in AI_SETTING_NAMES:
            if name in st.secrets:
                settings[name] = str(st.secrets[name])
    except Exception:
        # No secrets file — environment variables only.
        pass

    return settings


def show_ai_tools(user_id):

    provider = get_provider(load_ai_settings())

    render_banner(
        "AI Assistant",
        "AI tools that support how Voyamesh Systems builds its software. "
        "They suggest — you review and approve.",
        eyebrow="Voyamesh Systems",
    )

    show_provider_status(provider)

    st.write("")

    structuring_tab, builder_tab, log_tab = st.tabs(
        [
            "Company Structuring Assistant",
            "DSL Racket Builder",
            "Activity Log",
        ]
    )

    with structuring_tab:
        show_structuring_assistant(user_id, provider)

    with builder_tab:
        show_dsl_builder(user_id, provider)

    with log_tab:
        show_activity_log(user_id)
