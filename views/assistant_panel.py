"""
Floating Ask Voyamesh panel.

A round "Ask Voyamesh" button pinned to the bottom-right corner of every
page. Clicking it opens a small chat window on top of the page, so the
traveler can ask about a trip without leaving what they are doing.

It reuses the Ask Voyamesh tab's logic and shares its chat history, so the
same rule applies: AI interprets the question, code computes the answer,
and suggestions open in the normal Change Preview for the traveler to
approve. Turn it off with the "Floating assistant" switch in the sidebar.
"""

import streamlit as st

from ai.ask_voyamesh import EXAMPLE_QUESTIONS
from database import get_user_trips
from views.ask_voyamesh import ask_question, show_result


def _choose_trip(user_id, current_trip):
    """
    The trip the panel answers about: the open trip, or one the
    traveler picks when they are on another page.
    """

    if current_trip is not None:
        st.caption(f"About **{current_trip['trip_name']}** · {current_trip['destination']}")
        return current_trip

    trips = [dict(trip) for trip in get_user_trips(user_id)]

    if not trips:
        st.caption("Create a trip first, then ask about it here.")
        return None

    by_id = {trip["id"]: trip for trip in trips}

    trip_id = st.selectbox(
        "Trip",
        list(by_id),
        format_func=lambda value: f"{by_id[value]['trip_name']} · {by_id[value]['destination']}",
        key="assistant_panel_trip",
    )

    return by_id.get(trip_id)


def _panel_body(user_id, current_trip):

    st.markdown(
        '<div class="vm-assistant-title">Ask Voyamesh</div>'
        '<div class="vm-assistant-sub">AI interprets · code computes · you decide</div>',
        unsafe_allow_html=True,
    )

    trip = _choose_trip(user_id, current_trip)

    if trip is None:
        return

    history_key = f"ask_history_{trip['id']}"
    history = st.session_state.setdefault(history_key, [])

    with st.form(f"assistant_form_{trip['id']}", clear_on_submit=True, border=False):
        question = st.text_input(
            "Your question",
            placeholder="Why is Friday too crowded?",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button(
            "Ask",
            icon=":material/send:",
            type="primary",
            use_container_width=True,
        )

    if history and st.button(
        "Clear chat",
        icon=":material/delete_sweep:",
        key=f"assistant_clear_{trip['id']}",
    ):
        history.clear()

    if submitted and question.strip():
        ask_question(trip, question.strip(), history)

    if not history:
        st.caption("Try one of these:")
        for index, example in enumerate(EXAMPLE_QUESTIONS[:4]):
            if st.button(
                example,
                use_container_width=True,
                key=f"assistant_example_{trip['id']}_{index}",
            ):
                ask_question(trip, example, history)

    # Newest answer first, so it shows without scrolling.
    for turn_index in reversed(range(len(history))):
        show_result(trip, history[turn_index], turn_index, key_prefix="panel")


def show_assistant_panel(user_id, current_trip=None):
    """
    Draw the floating button and its chat window. Any error here is
    caught, so the panel can never break the page underneath it.
    """

    if not user_id or not st.session_state.get("assistant_panel_on", True):
        return

    # The Ask Voyamesh tab already shows the full chat.
    if current_trip is not None and st.session_state.get("trip_tab") == "Ask Voyamesh":
        return

    with st.container(key="vm_ai_fab"):
        with st.popover("✦ Ask Voyamesh"):
            try:
                _panel_body(user_id, current_trip)
            except Exception as error:
                # st.rerun() and st.stop() work by raising; let them through.
                if type(error).__name__ in ("RerunException", "StopException", "RerunData"):
                    raise
                st.caption("The assistant is unavailable right now. Use the Ask Voyamesh tab instead.")
