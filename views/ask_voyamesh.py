"""
Ask Voyamesh tab inside a trip.

The assistant answers questions and proposes changes. Proposed
changes are NOT applied here — they open the existing screens:

    swap / move  -> Itinerary Change Preview (Apply, history, Undo)
    add          -> Explore "Add to Trip" confirmation
"""

from datetime import datetime

import streamlit as st

from motion import plane_loader

from ai.ai_provider import get_provider
from ai.ask_voyamesh import (
    EXAMPLE_QUESTIONS,
    TripContext,
    ask,
    build_proposed_plan,
)
from database import (
    get_itinerary_plan,
    get_itinerary_plans,
    get_trip_reservations,
    log_ai_activity,
    search_trip_activities,
)
from services.budget_service import calculate_budget
from services.change_service import analyze_plan_change
from services.trip_service import get_trip_dates
from ui_components import section_header
from views.ai_tools import load_ai_settings
from views.itinerary import build_other_schedule_items, build_trip_rules


SUGGESTION_BUTTONS = {
    "swap": ("Preview swap", ":material/swap_horiz:"),
    "move": ("Preview move", ":material/schedule:"),
    "add": ("Review & add", ":material/add:"),
}

SUGGESTION_ICONS = {
    "swap": "⇄",
    "move": "↦",
    "add": "+",
}


# ============================================================
# CONTEXT
# ============================================================

def build_context(trip):
    trip_id = trip["id"]

    plans = [dict(plan) for plan in get_itinerary_plans(trip_id)]
    reservations = [dict(r) for r in get_trip_reservations(trip_id)]

    budget = calculate_budget(trip, reservations, plans)

    activities = [
        dict(activity)
        for activity in search_trip_activities(trip["destination"], "All", "All", False, "All")[0]
    ]

    return TripContext(
        trip=dict(trip),
        plans=plans,
        reservations=reservations,
        activities=activities,
        budget=budget,
        trip_dates=get_trip_dates(trip),
    )


def make_analyzer(trip, context):
    """
    Wrap the real Change Engine for the assistant's "what if" answers.
    """

    def analyze(original, proposed):
        return analyze_plan_change(
            original,
            proposed,
            build_other_schedule_items(trip["id"], original["id"]),
            context.budget["remaining"],
            custom_rules=build_trip_rules(trip),
        )

    return analyze


# ============================================================
# ACTIONS
# ============================================================

def open_change_preview(trip, suggestion):
    """
    Hand a swap / move suggestion to the Itinerary Change Preview.
    """

    plan = get_itinerary_plan(suggestion.data["plan_id"], trip["id"])

    if plan is None:
        st.error("That plan no longer exists. Ask again to refresh the suggestions.")
        return

    context = build_context(trip)
    proposed = build_proposed_plan(dict(plan), suggestion)
    analysis = make_analyzer(trip, context)(dict(plan), proposed)

    if not analysis["has_changes"]:
        st.info("That suggestion matches the current plan already.")
        return

    st.session_state["editing_plan_id"] = None
    st.session_state["pending_plan_change"] = {
        "original": dict(plan),
        "proposed": proposed,
        "analysis": analysis,
    }

    try:
        st.session_state["selected_itinerary_date"] = datetime.strptime(
            proposed["plan_date"], "%Y-%m-%d"
        ).date()
    except (KeyError, TypeError, ValueError):
        pass

    st.session_state["main_view"] = "Trip"
    st.session_state["selected_trip_id"] = trip["id"]
    st.session_state["trip_tab"] = "Itinerary"
    st.rerun()


def open_add_confirmation(suggestion, trip=None):
    """
    Hand an add suggestion to Explore's Add-to-Trip confirmation.
    """

    data = suggestion.data

    if trip is not None:
        st.session_state["main_view"] = "Trip"
        st.session_state["selected_trip_id"] = trip["id"]

    st.session_state["explore_activity_id"] = data["activity_id"]

    if data.get("date"):
        day = datetime.strptime(data["date"], "%Y-%m-%d").date()
        st.session_state["explore_add_date"] = day
        st.session_state["selected_itinerary_date"] = day

    if data.get("start"):
        st.session_state["explore_add_start"] = datetime.strptime(data["start"], "%H:%M").time()

    st.session_state["trip_tab"] = "Explore"
    st.rerun()


# ============================================================
# DISPLAY
# ============================================================

def show_result(trip, result, turn_index, key_prefix="ask"):

    with st.chat_message("user", avatar=":material/person:"):
        st.markdown(result.question)

    with st.chat_message("assistant", avatar=":material/auto_awesome:"):

        st.markdown("\n\n".join(result.answer))

        for notice in result.notices:
            st.caption(notice)

        for index, suggestion in enumerate(result.suggestions):

            with st.container(border=True):

                text_col, button_col = st.columns([3, 1], vertical_alignment="center")

                with text_col:
                    st.markdown(
                        f"**{SUGGESTION_ICONS.get(suggestion.kind, '')} {suggestion.title}**"
                    )
                    if suggestion.detail:
                        st.caption(suggestion.detail)

                with button_col:
                    label, icon = SUGGESTION_BUTTONS[suggestion.kind]
                    if st.button(
                        label,
                        icon=icon,
                        use_container_width=True,
                        type="primary" if index == 0 else "secondary",
                        key=f"{key_prefix}_{trip['id']}_{turn_index}_{index}",
                    ):
                        if suggestion.kind == "add":
                            open_add_confirmation(suggestion, trip)
                        else:
                            open_change_preview(trip, suggestion)

        if result.suggestions:
            st.caption(
                "Nothing changes until you approve it in the preview. "
                "Applied changes can be undone in the Changes tab."
            )


def ask_question(trip, question, history):
    context = build_context(trip)
    provider = get_provider(load_ai_settings())

    with plane_loader("Thinking"):
        result = ask(question, context, provider, make_analyzer(trip, context))

    history.append(result)

    user_id = st.session_state.get("user_id")

    if user_id:
        log_ai_activity(
            user_id,
            "Ask Voyamesh",
            question,
            provider=f"{result.interpretation.source} · {provider.describe()}",
            result_data={
                "trip_id": trip["id"],
                "intent": result.interpretation.intent,
                "answer": result.answer,
                "suggestions": [s.title for s in result.suggestions],
            },
            mode=result.interpretation.intent,
        )


# ============================================================
# MAIN
# ============================================================

def show_ask_voyamesh(trip):

    history_key = f"ask_history_{trip['id']}"
    history = st.session_state.setdefault(history_key, [])

    header_col, clear_col = st.columns([5, 1], vertical_alignment="bottom")

    with header_col:
        section_header(
            "Ask Voyamesh",
            "Ask about this trip's schedule, budget, or activities. "
            "Suggestions open in a preview — your protected plans never move on their own.",
        )

    with clear_col:
        if history and st.button(
            "Clear",
            icon=":material/delete_sweep:",
            use_container_width=True,
            key=f"ask_clear_{trip['id']}",
        ):
            st.session_state[history_key] = []
            st.rerun()

    pending_question = st.session_state.pop(f"ask_pending_{trip['id']}", None)

    if pending_question:
        ask_question(trip, pending_question, history)

    if not history:

        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            st.markdown(
                f"Hi! I know your **{trip['trip_name']}** itinerary, budget, "
                "and itinerary rules. Try one of these:"
            )

            columns = st.columns(2)

            for index, question in enumerate(EXAMPLE_QUESTIONS[:6]):
                with columns[index % 2]:
                    if st.button(
                        question,
                        use_container_width=True,
                        key=f"ask_example_{trip['id']}_{index}",
                    ):
                        st.session_state[f"ask_pending_{trip['id']}"] = question
                        st.rerun()

    for turn_index, result in enumerate(history):
        show_result(trip, result, turn_index)

    question = st.chat_input(
        "Ask about this trip…",
        key=f"ask_input_{trip['id']}",
    )

    if question:
        st.session_state[f"ask_pending_{trip['id']}"] = question
        st.rerun()
