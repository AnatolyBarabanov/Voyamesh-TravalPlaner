import streamlit as st

from auth import (
    login_user,
    register_user,
)

from database import (
    get_trip,
    get_user_trips,
    initialize_database,
)

from styles import (
    get_theme_button_text,
    get_theme_icon,
    highlight_navigation,
    initialize_theme,
    load_styles,
    toggle_theme,
)

from ui_components import (
    brand_block_html,
    campus_footer_html,
    page_icon,
    render_banner,
    cover_html,
    escape,
    login_hero_html,
    page_header,
    status_pill_html,
    user_chip_html,
)

from views.budget import show_budget
from views.change_center import show_change_center
from views.create_trip import show_create_trip
from views.dashboard import show_dashboard
from views.explore import show_explore
from views.itinerary import show_itinerary
from views.trip_overview import show_trip_overview
from views.ai_tools import show_ai_tools
from views.ask_voyamesh import show_ask_voyamesh
from views.assistant_panel import show_assistant_panel
from motion import render_motion


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Voyamesh Systems",
    page_icon=page_icon(),
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DATABASE + THEME
# ============================================================

initialize_database()


@st.cache_resource(show_spinner=False)
def seed_demo_account_once():
    """
    On a hosted copy (Streamlit Community Cloud), create the demo account
    and its trips on first start, so the instructor can log in right away.
    Turned on by VOYAMESH_SEED_DEMO = "1" in the app's secrets or the
    environment; a local install keeps using `python seed_demo.py`.
    """

    import os

    flag = os.environ.get("VOYAMESH_SEED_DEMO", "")

    try:
        flag = flag or str(st.secrets.get("VOYAMESH_SEED_DEMO", ""))
    except Exception:
        pass

    if flag.strip() != "1":
        return False

    try:
        import seed_demo
        seed_demo.main()
        return True
    except Exception:
        return False


seed_demo_account_once()

initialize_theme()

load_styles()


# ============================================================
# SESSION STATE
# ============================================================

def initialize_session_state():
    """
    Create the main session-state values used by
    Voyamesh navigation.
    """

    defaults = {
        "authenticated": False,
        "user_id": None,
        "user_name": None,
        "user_email": None,

        "main_view": "Dashboard",

        "selected_trip_id": None,
        "trip_tab": "Overview",

        "auth_mode": "Login",

        "explore_activity_id": None,
        "editing_plan_id": None,
        "pending_plan_change": None,
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


initialize_session_state()


# ============================================================
# TRIP WORKSPACE STATE
# ============================================================

def clear_trip_workspace_state():
    """
    Clear temporary state related to a specific trip.

    This prevents an unfinished edit or Explore
    confirmation from one trip from appearing in
    another trip.
    """

    keys = [
        "explore_activity_id",
        "editing_plan_id",
        "pending_plan_change",
        "selected_itinerary_date",

        "explore_add_date",
        "explore_add_start",

        "new_plan_type",
        "new_plan_name",
        "new_plan_start",
        "new_plan_end",
        "new_plan_cost",
        "new_plan_location",
        "new_plan_notes",
        "new_plan_protected",
        "new_plan_reason",

        "clear_add_plan_next_run",
    ]

    for key in keys:
        st.session_state.pop(
            key,
            None,
        )


# ============================================================
# MAIN NAVIGATION
# ============================================================

def open_dashboard():
    """
    Return to the main Dashboard.
    """

    st.session_state["main_view"] = "Dashboard"

    st.session_state["selected_trip_id"] = None

    st.session_state["trip_tab"] = "Overview"

    clear_trip_workspace_state()

    st.rerun()


def open_my_trips():
    """
    Open the My Trips page.
    """

    st.session_state["main_view"] = "My Trips"

    st.session_state["selected_trip_id"] = None

    st.session_state["trip_tab"] = "Overview"

    clear_trip_workspace_state()

    st.rerun()


def open_create_trip():
    """
    Open the Create Trip workflow.
    """

    st.session_state["main_view"] = "Create Trip"

    st.session_state["selected_trip_id"] = None

    st.session_state["trip_tab"] = "Overview"

    clear_trip_workspace_state()

    st.rerun()


def open_ai_assistant():
    """
    Open the AI Assistant (Company Structuring Assistant
    and DSL Racket Builder).
    """

    st.session_state["main_view"] = "AI Assistant"

    st.session_state["selected_trip_id"] = None

    st.session_state["trip_tab"] = "Overview"

    clear_trip_workspace_state()

    st.rerun()


def open_trip(
    trip_id,
    tab="Overview",
):
    """
    Open a specific trip.
    """

    current_trip_id = st.session_state.get(
        "selected_trip_id"
    )

    if current_trip_id != trip_id:
        clear_trip_workspace_state()

    st.session_state["selected_trip_id"] = trip_id

    st.session_state["main_view"] = "Trip"

    st.session_state["trip_tab"] = tab

    st.rerun()


def switch_trip_tab(
    tab,
):
    """
    Change the section inside the current trip.
    """

    st.session_state["trip_tab"] = tab

    # Close Explore's focused confirmation screen
    # when intentionally leaving Explore.
    if tab != "Explore":
        st.session_state["explore_activity_id"] = None

    # Close itinerary editing/change preview when
    # intentionally leaving Itinerary.
    if tab != "Itinerary":

        st.session_state["editing_plan_id"] = None

        st.session_state["pending_plan_change"] = None

    st.rerun()


# ============================================================
# LOGOUT
# ============================================================

def logout():
    """
    End the current login session.

    Keep the selected theme after logout.
    """

    current_theme = st.session_state.get(
        "theme",
        "light",
    )

    st.session_state.clear()

    st.session_state["theme"] = current_theme

    st.session_state["authenticated"] = False
    st.session_state["user_id"] = None
    st.session_state["user_name"] = None
    st.session_state["user_email"] = None

    st.session_state["main_view"] = "Dashboard"

    st.session_state["selected_trip_id"] = None
    st.session_state["trip_tab"] = "Overview"

    st.session_state["auth_mode"] = "Login"

    st.rerun()


# ============================================================
# LOGIN
# ============================================================

def show_login():
    """
    Login form.
    """

    st.markdown(
        '<div class="vm-section-title">Welcome back</div>'
        '<div class="vm-section-caption">'
        "Log in to continue planning your trips."
        "</div>",
        unsafe_allow_html=True,
    )

    with st.form(
        "login_form",
        border=False,
    ):

        email = st.text_input(
            "Email",
            placeholder="you@example.com",
        )

        password = st.text_input(
            "Password",
            type="password",
        )

        submitted = st.form_submit_button(
            "Log In",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        if (
            not email.strip()
            or not password
        ):

            st.error(
                "Enter your email and password."
            )

            return

        user = login_user(
            email,
            password,
        )

        if user is None:

            st.error(
                "The email or password is incorrect."
            )

            return

        st.session_state["authenticated"] = True

        st.session_state["user_id"] = user["id"]
        st.session_state["user_name"] = user["name"]
        st.session_state["user_email"] = user["email"]

        st.session_state["main_view"] = "Dashboard"

        st.session_state["selected_trip_id"] = None
        st.session_state["trip_tab"] = "Overview"

        st.rerun()


# ============================================================
# REGISTER
# ============================================================

def show_register():
    """
    Registration form.
    """

    st.markdown(
        '<div class="vm-section-title">Start planning</div>'
        '<div class="vm-section-caption">'
        "Create a free Voyamesh account."
        "</div>",
        unsafe_allow_html=True,
    )

    with st.form(
        "register_form",
        border=False,
    ):

        name = st.text_input(
            "Name",
            placeholder="Your name",
        )

        email = st.text_input(
            "Email",
            placeholder="you@example.com",
        )

        password = st.text_input(
            "Password",
            type="password",
            help="Use at least 8 characters.",
        )

        submitted = st.form_submit_button(
            "Create Account",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        success, message = register_user(
            name,
            email,
            password,
        )

        if success:

            st.success(
                message
            )

            st.session_state["auth_mode"] = "Login"

            # The radio widget already exists in this run, so its
            # value is switched at the start of the next run.
            st.session_state["auth_switch_to_login"] = True

            st.session_state["auth_flash"] = message

            st.rerun()

        else:

            st.error(
                message
            )


# ============================================================
# AUTHENTICATION SCREEN
# ============================================================

def show_authentication():
    """
    Complete login / registration screen.
    """

    if st.session_state.pop(
        "auth_switch_to_login",
        False,
    ):
        st.session_state["auth_mode_radio"] = "Login"

    left, right = st.columns(
        [1.2, 1],
        gap="large",
    )

    # --------------------------------------------------------
    # BRAND HERO
    # --------------------------------------------------------

    with left:

        st.markdown(
            login_hero_html(),
            unsafe_allow_html=True,
        )

    # --------------------------------------------------------
    # LOGIN / CREATE ACCOUNT
    # --------------------------------------------------------

    with right:

        st.write("")
        st.write("")

        with st.container(
            border=True
        ):

            auth_mode = st.radio(
                "Account",
                [
                    "Login",
                    "Create Account",
                ],
                horizontal=True,
                index=(
                    0
                    if st.session_state["auth_mode"]
                    == "Login"
                    else 1
                ),
                format_func=lambda option: (
                    "Log In"
                    if option == "Login"
                    else option
                ),
                label_visibility="collapsed",
                key="auth_mode_radio",
            )

            st.session_state["auth_mode"] = auth_mode

            flash = st.session_state.pop(
                "auth_flash",
                None,
            )

            if flash:
                st.success(
                    flash
                )

            if auth_mode == "Login":

                show_login()

            else:

                show_register()


# ============================================================
# SIDEBAR BRAND
# ============================================================

def show_sidebar_brand():
    """
    Voyamesh branding in the sidebar.
    """

    st.sidebar.markdown(
        brand_block_html(),
        unsafe_allow_html=True,
    )


# ============================================================
# SIDEBAR GLOBAL NAVIGATION
# ============================================================

NAVIGATION_KEYS = {
    "Dashboard": "nav_dashboard",
    "My Trips": "nav_my_trips",
    "Trip": "nav_my_trips",
    "AI Assistant": "nav_ai_assistant",
}


def show_global_navigation():
    """
    Global Voyamesh navigation.

    Trip-specific navigation is intentionally NOT
    shown here.
    """

    highlight_navigation(
        NAVIGATION_KEYS.get(
            st.session_state.get(
                "main_view"
            )
        )
    )

    if st.sidebar.button(
        "Dashboard",
        icon=":material/space_dashboard:",
        use_container_width=True,
        key="nav_dashboard",
    ):

        open_dashboard()

    if st.sidebar.button(
        "My Trips",
        icon=":material/luggage:",
        use_container_width=True,
        key="nav_my_trips",
    ):

        open_my_trips()

    if st.sidebar.button(
        "AI Assistant",
        icon=":material/auto_awesome:",
        use_container_width=True,
        key="nav_ai_assistant",
    ):

        open_ai_assistant()

    st.sidebar.write("")

    if st.sidebar.button(
        "Create Trip",
        icon=":material/add:",
        type="primary",
        use_container_width=True,
        key="nav_create_trip",
    ):

        open_create_trip()


# ============================================================
# SIDEBAR ACCOUNT
# ============================================================

def show_account_sidebar():
    """
    Account information and appearance controls.
    """

    st.sidebar.divider()

    user_name = (
        st.session_state.get(
            "user_name"
        )
        or "Traveler"
    )

    user_email = (
        st.session_state.get(
            "user_email"
        )
        or ""
    )

    st.sidebar.markdown(
        user_chip_html(
            user_name,
            user_email,
        ),
        unsafe_allow_html=True,
    )

    st.sidebar.toggle(
        "Floating assistant",
        value=True,
        key="assistant_panel_on",
        help="Show the Ask Voyamesh button in the bottom-right corner.",
    )

    st.sidebar.toggle(
        "Animations",
        value=True,
        key="vm_animations",
        help="Motion effects: counters, tilting covers, page transitions and more.",
    )

    if st.sidebar.button(
        get_theme_button_text(),
        icon=get_theme_icon(),
        use_container_width=True,
        key="theme_toggle",
    ):

        toggle_theme()

        st.rerun()

    if st.sidebar.button(
        "Log Out",
        icon=":material/logout:",
        use_container_width=True,
        key="logout_button",
    ):

        logout()


# ============================================================
# COMPLETE SIDEBAR
# ============================================================

def show_sidebar():
    """
    Main Voyamesh sidebar.

    The sidebar stays simple and global:

    VOYAMESH
    SYSTEMS
    slogan

    Navigation
    Dashboard
    My Trips
    AI Assistant
    Create Trip

    Account
    User
    Theme
    Logout

    Current Trip information and trip navigation
    stay on the main page.
    """

    show_sidebar_brand()

    show_global_navigation()

    show_account_sidebar()

    st.sidebar.markdown(
        campus_footer_html(),
        unsafe_allow_html=True,
    )


# ============================================================
# MY TRIPS
# ============================================================

def format_trip_dates(
    start_date,
    end_date,
):
    """
    2027-06-10, 2027-06-17 -> "Jun 10 – Jun 17, 2027"
    """

    from datetime import datetime

    try:

        start = datetime.strptime(
            str(start_date),
            "%Y-%m-%d",
        )

        end = datetime.strptime(
            str(end_date),
            "%Y-%m-%d",
        )

    except (
        TypeError,
        ValueError,
    ):

        return f"{start_date} → {end_date}"

    if start.year == end.year:

        return (
            f"{start.strftime('%b')} {start.day} – "
            f"{end.strftime('%b')} {end.day}, {end.year}"
        )

    return (
        f"{start.strftime('%b')} {start.day}, {start.year} – "
        f"{end.strftime('%b')} {end.day}, {end.year}"
    )


def show_my_trips(
    user_id,
):
    """
    Show all trips owned by the logged-in user.
    """

    trips = get_user_trips(
        user_id
    )

    header_left, header_right = st.columns(
        [4, 1],
        vertical_alignment="bottom",
    )

    with header_left:

        render_banner(
            "My Trips",
            "Open an existing trip or start planning a new one.",
            eyebrow="Your journeys",
        )

    with header_right:

        if st.button(
            "Create Trip",
            icon=":material/add:",
            type="primary",
            use_container_width=True,
            key="my_trips_create",
        ):

            open_create_trip()

    st.write("")

    # --------------------------------------------------------
    # NO TRIPS
    # --------------------------------------------------------

    if not trips:

        st.info(
            "You do not have any trips yet."
        )

        if st.button(
            "Create Your First Trip",
            type="primary",
            key="my_trips_first_trip",
        ):

            open_create_trip()

        return

    # --------------------------------------------------------
    # TRIP CARDS
    # --------------------------------------------------------

    columns_per_row = 3

    for row_start in range(
        0,
        len(trips),
        columns_per_row,
    ):

        columns = st.columns(
            columns_per_row
        )

        for column, trip in zip(
            columns,
            trips[row_start:row_start + columns_per_row],
        ):

            with column:

                with st.container(
                    border=True
                ):

                    traveler_word = (
                        "traveler"
                        if trip["travelers"] == 1
                        else "travelers"
                    )

                    st.markdown(
                        cover_html(
                            trip["destination"],
                            height=140,
                        )
                        + '<div class="vm-card-title">'
                        + escape(trip["trip_name"])
                        + "</div>"
                        + '<div class="vm-card-meta">'
                        + escape(trip["destination"])
                        + " · "
                        + escape(
                            format_trip_dates(
                                trip["start_date"],
                                trip["end_date"],
                            )
                        )
                        + f" · {trip['travelers']} {traveler_word}"
                        + "</div>"
                        + status_pill_html(
                            trip["status"]
                        ),
                        unsafe_allow_html=True,
                    )

                    st.write("")

                    if st.button(
                        "Open Trip",
                        use_container_width=True,
                        key=(
                            "my_trip_open_"
                            f"{trip['id']}"
                        ),
                    ):

                        open_trip(
                            trip["id"]
                        )

        st.write("")


# ============================================================
# CURRENT TRIP HEADER
# ============================================================

def show_trip_workspace_header(
    trip,
):
    """
    Show the Current Trip information and all
    trip-specific navigation on the MAIN PAGE.

    This intentionally does not use the sidebar.
    """

    # --------------------------------------------------------
    # CURRENT TRIP INFORMATION
    # --------------------------------------------------------

    left, middle, right = st.columns(
        [4, 1.6, 1],
        vertical_alignment="center",
    )

    with left:

        page_header(
            trip["trip_name"],
            (
                f"{trip['destination']} · "
                + format_trip_dates(
                    trip["start_date"],
                    trip["end_date"],
                )
            ),
            eyebrow="Current Trip",
        )

    with middle:

        st.markdown(
            cover_html(
                trip["destination"],
                height=96,
            ),
            unsafe_allow_html=True,
        )

    with right:

        if st.button(
            "All Trips",
            icon=":material/arrow_back:",
            use_container_width=True,
            key="workspace_all_trips",
        ):

            open_my_trips()

    st.write("")

    # --------------------------------------------------------
    # TRIP WORKSPACE NAVIGATION
    # --------------------------------------------------------

    current_tab = st.session_state.get(
        "trip_tab",
        "Overview",
    )

    tabs = [
        "Overview",
        "Itinerary",
        "Explore",
        "Budget",
        "Changes",
        "Ask Voyamesh",
    ]

    tab_icons = {
        "Overview": ":material/dashboard:",
        "Itinerary": ":material/event_note:",
        "Explore": ":material/explore:",
        "Budget": ":material/payments:",
        "Changes": ":material/history:",
        "Ask Voyamesh": ":material/auto_awesome:",
    }

    columns = st.columns(
        len(tabs)
    )

    for column, tab in zip(
        columns,
        tabs,
    ):

        with column:

            button_type = (
                "primary"
                if current_tab == tab
                else "secondary"
            )

            if st.button(
                tab,
                icon=tab_icons[tab],
                type=button_type,
                use_container_width=True,
                key=(
                    "workspace_tab_"
                    f"{tab.lower().replace(' ', '_')}"
                ),
            ):

                switch_trip_tab(
                    tab
                )

    st.divider()


# ============================================================
# TRIP WORKSPACE
# ============================================================

def show_trip_workspace(
    trip,
):
    """
    Display the selected section of the current trip.
    """

    show_trip_workspace_header(
        trip
    )

    tab = st.session_state.get(
        "trip_tab",
        "Overview",
    )

    # --------------------------------------------------------
    # OVERVIEW
    # --------------------------------------------------------

    if tab == "Overview":

        show_trip_overview(
            trip
        )

    # --------------------------------------------------------
    # ITINERARY
    # --------------------------------------------------------

    elif tab == "Itinerary":

        show_itinerary(
            trip
        )

    # --------------------------------------------------------
    # EXPLORE
    # --------------------------------------------------------

    elif tab == "Explore":

        show_explore(
            trip
        )

    # --------------------------------------------------------
    # BUDGET
    # --------------------------------------------------------

    elif tab == "Budget":

        show_budget(
            trip
        )

    # --------------------------------------------------------
    # CHANGE CENTER
    # --------------------------------------------------------

    elif tab == "Changes":

        show_change_center(
            trip
        )

    # --------------------------------------------------------
    # ASK VOYAMESH
    # --------------------------------------------------------

    elif tab == "Ask Voyamesh":

        show_ask_voyamesh(
            trip
        )

    # --------------------------------------------------------
    # INVALID STATE
    # --------------------------------------------------------

    else:

        st.session_state["trip_tab"] = "Overview"

        st.rerun()


# ============================================================
# AUTHENTICATED APPLICATION
# ============================================================

def show_authenticated_app():
    """
    Main Voyamesh controller after the user logs in.
    """

    user_id = st.session_state[
        "user_id"
    ]

    main_view = st.session_state.get(
        "main_view",
        "Dashboard",
    )

    selected_trip_id = st.session_state.get(
        "selected_trip_id"
    )

    current_trip = None

    # --------------------------------------------------------
    # LOAD CURRENT TRIP
    # --------------------------------------------------------

    if (
        main_view == "Trip"
        and selected_trip_id
    ):

        current_trip = get_trip(
            selected_trip_id,
            user_id,
        )

        # Trip either does not exist or does not
        # belong to this account.
        if current_trip is None:

            st.session_state["main_view"] = "Dashboard"

            st.session_state["selected_trip_id"] = None

            st.session_state["trip_tab"] = "Overview"

            clear_trip_workspace_state()

            st.warning(
                "That trip could not be opened."
            )

            main_view = "Dashboard"

    # --------------------------------------------------------
    # SIDEBAR
    #
    # IMPORTANT:
    # Current Trip information is NOT passed into
    # the sidebar anymore.
    # --------------------------------------------------------

    show_sidebar()

    # --------------------------------------------------------
    # DASHBOARD
    # --------------------------------------------------------

    if main_view == "Dashboard":

        show_dashboard(
            user_id,
            open_trip,
            open_create_trip,
            open_my_trips,
        )

    # --------------------------------------------------------
    # MY TRIPS
    # --------------------------------------------------------

    elif main_view == "My Trips":

        show_my_trips(
            user_id
        )

    # --------------------------------------------------------
    # CREATE TRIP
    # --------------------------------------------------------

    elif main_view == "Create Trip":

        show_create_trip(
            user_id,
            open_trip,
        )

    # --------------------------------------------------------
    # AI ASSISTANT
    # --------------------------------------------------------

    elif main_view == "AI Assistant":

        show_ai_tools(
            user_id
        )

    # --------------------------------------------------------
    # CURRENT TRIP
    # --------------------------------------------------------

    elif (
        main_view == "Trip"
        and current_trip is not None
    ):

        show_trip_workspace(
            current_trip
        )

    # --------------------------------------------------------
    # FALLBACK
    # --------------------------------------------------------

    else:

        st.session_state["main_view"] = "Dashboard"

        st.rerun()

    # Floating Ask Voyamesh button (bottom-right, on every page).
    # Drawn last, so it never pushes the page content down.
    show_assistant_panel(user_id, current_trip)

    # Motion layer (invisible): counters, tilt, reveals, transitions.
    view = main_view
    if main_view == "Trip":
        view = f"Trip:{st.session_state.get('trip_tab', 'Overview')}"
    render_motion(view)


# ============================================================
# APPLICATION ENTRY POINT
# ============================================================

if not st.session_state[
    "authenticated"
]:

    show_authentication()

    render_motion("Login")

else:

    show_authenticated_app()