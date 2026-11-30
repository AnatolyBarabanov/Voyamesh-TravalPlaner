import streamlit as st


# ============================================================
# LIGHT THEME
# ============================================================
#
# Warm parchment surfaces, deep burgundy actions, and an espresso
# brand block — matched to the Voyamesh design mockup.

LIGHT_THEME = {
    "background": "#F8F3EB",
    "surface": "#FFFDF9",
    "surface_secondary": "#EFE6D9",

    "primary": "#7A1F2E",
    "primary_hover": "#5E1622",
    "primary_soft": "#F3E3E3",
    "primary_border": "#C99BA2",

    "accent": "#B8862F",
    "accent_light": "#F1E6D3",

    "teal": "#1F6F73",
    "teal_soft": "#DCEDEB",

    "text": "#2A2220",
    "text_secondary": "#6F655C",
    "text_muted": "#9A8F84",

    "border": "#E4D8C7",
    "input_background": "#FFFDF9",
    "sidebar": "#F1E9DD",

    "brand_block": "#2B2220",
    "brand_text": "#F6EEE3",

    "success": "#3F7A55",
    "success_soft": "#E4F0E6",
    "warning": "#A3661B",
    "warning_soft": "#F6EAD6",
    "info": "#1F6F73",
    "info_soft": "#DCEDEB",

    "shadow": "0 1px 2px rgba(43, 34, 32, 0.04), 0 6px 20px rgba(43, 34, 32, 0.05)",
}


# ============================================================
# DARK THEME
# ============================================================

DARK_THEME = {
    "background": "#161211",
    "surface": "#201A18",
    "surface_secondary": "#2A2220",

    "primary": "#B4485D",
    "primary_hover": "#C95F73",
    "primary_soft": "#3A2228",
    "primary_border": "#6E3440",

    "accent": "#E0B25E",
    "accent_light": "#3A3029",

    "teal": "#63B7B2",
    "teal_soft": "#16302F",

    "text": "#F3ECE2",
    "text_secondary": "#C2B6A9",
    "text_muted": "#8F857B",

    "border": "#3B312D",
    "input_background": "#241D1B",
    "sidebar": "#1B1614",

    "brand_block": "#0E0B0A",
    "brand_text": "#F3ECE2",

    "success": "#7DBB8F",
    "success_soft": "#1F2E23",
    "warning": "#E0A85A",
    "warning_soft": "#33281A",
    "info": "#63B7B2",
    "info_soft": "#16302F",

    "shadow": "0 1px 2px rgba(0, 0, 0, 0.25), 0 6px 20px rgba(0, 0, 0, 0.20)",
}


# ============================================================
# THEME MANAGEMENT
# ============================================================

def initialize_theme():
    """
    Initialize the theme once per Streamlit session.
    """

    if st.session_state.get("theme") not in (
        "light",
        "dark",
    ):
        st.session_state["theme"] = "light"


def get_theme(theme_name=None):
    """
    Return the colors for the selected theme.
    """

    if theme_name is None:
        theme_name = st.session_state.get(
            "theme",
            "light",
        )

    if theme_name == "dark":
        return DARK_THEME

    return LIGHT_THEME


def toggle_theme():
    """
    Switch between light and dark themes.
    """

    initialize_theme()

    if st.session_state["theme"] == "light":
        st.session_state["theme"] = "dark"
    else:
        st.session_state["theme"] = "light"


def get_theme_icon():
    """
    Return a Material icon for the theme-switching button.
    """

    initialize_theme()

    if st.session_state["theme"] == "dark":
        return ":material/light_mode:"

    return ":material/dark_mode:"


def get_theme_button_text():
    """
    Return the label for the theme-switching button.
    """

    initialize_theme()

    if st.session_state["theme"] == "dark":
        return "Light Mode"

    return "Dark Mode"


# ============================================================
# STYLESHEET
# ============================================================

CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');

:root {
    --vm-background: __background__;
    --vm-surface: __surface__;
    --vm-surface-secondary: __surface_secondary__;

    --vm-primary: __primary__;
    --vm-primary-hover: __primary_hover__;
    --vm-primary-soft: __primary_soft__;
    --vm-primary-border: __primary_border__;

    --vm-accent: __accent__;
    --vm-accent-light: __accent_light__;

    --vm-teal: __teal__;
    --vm-teal-soft: __teal_soft__;

    --vm-text: __text__;
    --vm-text-secondary: __text_secondary__;
    --vm-text-muted: __text_muted__;

    --vm-border: __border__;
    --vm-input: __input_background__;
    --vm-sidebar: __sidebar__;

    --vm-brand-block: __brand_block__;
    --vm-brand-text: __brand_text__;

    --vm-success: __success__;
    --vm-success-soft: __success_soft__;
    --vm-warning: __warning__;
    --vm-warning-soft: __warning_soft__;
    --vm-info: __info__;
    --vm-info-soft: __info_soft__;

    --vm-shadow: __shadow__;

    --vm-serif: 'Playfair Display', Georgia, 'Times New Roman', serif;
    --vm-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}


/* =====================================================
   BASE
   ===================================================== */

html,
body,
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stHeader"],
[data-testid="stBottom"] {
    background-color: var(--vm-background);
    color: var(--vm-text);
}

.stApp,
.stApp p,
.stApp li,
.stApp label,
.stApp input,
.stApp textarea,
.stApp button,
.stApp [data-testid="stMarkdownContainer"] {
    font-family: var(--vm-sans);
}

/* Keep Streamlit's icon font intact. */
[data-testid="stIconMaterial"],
.material-symbols-rounded {
    font-family: 'Material Symbols Rounded' !important;
}

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1320px;
}

p, li, label,
[data-testid="stMarkdownContainer"] {
    color: var(--vm-text);
}

[data-testid="stCaptionContainer"],
small {
    color: var(--vm-text-secondary) !important;
}

a { color: var(--vm-primary); }
a:hover { color: var(--vm-primary-hover); }

hr { border-color: var(--vm-border) !important; }

::selection {
    background-color: var(--vm-primary-soft);
    color: var(--vm-text);
}


/* =====================================================
   TYPOGRAPHY
   ===================================================== */

h1, h2, h3,
.stApp h1, .stApp h2, .stApp h3 {
    font-family: var(--vm-serif) !important;
    color: var(--vm-text) !important;
    letter-spacing: -0.01em;
    font-weight: 600 !important;
}

h4, h5, h6 {
    font-family: var(--vm-sans) !important;
    color: var(--vm-text) !important;
    font-weight: 600 !important;
}

h1 { font-size: 2.35rem !important; }
h2 { font-size: 1.75rem !important; }
h3 { font-size: 1.3rem !important; }


/* =====================================================
   SIDEBAR
   ===================================================== */

[data-testid="stSidebar"],
[data-testid="stSidebarContent"] {
    background-color: var(--vm-sidebar);
}

[data-testid="stSidebar"] {
    border-right: 1px solid var(--vm-border);
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label {
    color: var(--vm-text);
}

[data-testid="stSidebar"] hr {
    margin: 0.9rem 0;
}

.vm-brand-block {
    background: var(--vm-brand-block);
    border-radius: 12px;
    padding: 1.15rem 1rem 1rem 1rem;
    margin: 0 0 1.1rem 0;
    text-align: center;
}

.vm-brand-block .vm-brand-name {
    font-family: var(--vm-serif);
    color: var(--vm-brand-text);
    font-size: 1.45rem;
    font-weight: 600;
    letter-spacing: 0.22em;
    line-height: 1.1;
    padding-left: 0.22em;
}

.vm-brand-block .vm-brand-sub {
    color: var(--vm-accent);
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.42em;
    margin-top: 0.3rem;
    padding-left: 0.42em;
}

.vm-brand-block .vm-brand-slogan {
    color: rgba(246, 238, 227, 0.62);
    font-size: 0.72rem;
    margin-top: 0.65rem;
    font-style: italic;
    font-family: var(--vm-serif);
}

.vm-sidebar-label {
    color: var(--vm-text-muted) !important;
    font-size: 0.68rem;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    margin: 0.4rem 0 0.35rem 0.35rem;
}

/* Sidebar navigation: flat, left-aligned items */
[data-testid="stSidebar"] .stButton button[kind="secondary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] {
    background: transparent !important;
    border: 1px solid transparent !important;
    color: var(--vm-text) !important;
    justify-content: flex-start !important;
    padding: 0.45rem 0.7rem !important;
    font-weight: 500 !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] .stButton button > div,
[data-testid="stSidebar"] .stButton button p {
    justify-content: flex-start !important;
    text-align: left !important;
}

[data-testid="stSidebar"] .stButton button[kind="secondary"]:hover,
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
    background: var(--vm-primary-soft) !important;
    color: var(--vm-primary) !important;
}

[data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] .stButton button[kind="primary"] {
    justify-content: center !important;
}

[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] > div,
[data-testid="stSidebar"] .stButton button[kind="primary"] > div {
    justify-content: center !important;
}

.vm-user-chip {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.4rem 0.35rem 0.6rem 0.35rem;
}

.vm-avatar {
    width: 2.1rem;
    height: 2.1rem;
    border-radius: 50%;
    background: var(--vm-primary);
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 600;
    font-size: 0.9rem;
    flex-shrink: 0;
}

.vm-user-chip .vm-user-name {
    font-weight: 600;
    font-size: 0.9rem;
    color: var(--vm-text);
    line-height: 1.2;
}

.vm-user-chip .vm-user-email {
    font-size: 0.75rem;
    color: var(--vm-text-secondary);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 11rem;
}


/* =====================================================
   PAGE HEADERS
   ===================================================== */

.vm-eyebrow {
    color: var(--vm-primary);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    margin-bottom: 0.3rem;
}

.vm-page-title {
    font-family: var(--vm-serif);
    font-size: 2.4rem;
    font-weight: 600;
    color: var(--vm-text);
    line-height: 1.15;
    margin: 0;
}

.vm-page-subtitle {
    color: var(--vm-text-secondary);
    font-size: 1rem;
    margin-top: 0.35rem;
    margin-bottom: 0.4rem;
}

.vm-section-title {
    font-family: var(--vm-serif);
    font-size: 1.45rem;
    font-weight: 600;
    color: var(--vm-text);
    margin: 0.4rem 0 0.15rem 0;
}

.vm-section-caption {
    color: var(--vm-text-secondary);
    font-size: 0.88rem;
    margin-bottom: 0.6rem;
}


/* =====================================================
   COVERS (destination imagery)
   ===================================================== */

.vm-cover {
    position: relative;
    width: 100%;
    border-radius: 12px;
    overflow: hidden;
    background-size: cover;
    background-position: center;
}

.vm-cover svg.vm-skyline {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100%;
    height: 62%;
}

.vm-cover .vm-cover-label {
    position: absolute;
    left: 0.9rem;
    top: 0.7rem;
    color: #FFFFFF;
    text-shadow: 0 1px 8px rgba(0, 0, 0, 0.35);
}

.vm-cover .vm-cover-city {
    font-family: var(--vm-serif);
    font-size: 1.15rem;
    font-weight: 600;
    line-height: 1.1;
}

.vm-cover .vm-cover-country {
    font-size: 0.75rem;
    opacity: 0.9;
}

.vm-cover.vm-cover-photo::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(0,0,0,0.35) 0%, rgba(0,0,0,0) 45%);
}

.vm-cover.vm-cover-photo .vm-cover-label { z-index: 2; }

.vm-card-title {
    font-weight: 600;
    font-size: 1rem;
    color: var(--vm-text);
    margin-top: 0.7rem;
    line-height: 1.3;
}

.vm-card-meta {
    color: var(--vm-text-secondary);
    font-size: 0.82rem;
    margin: 0.15rem 0 0.45rem 0;
}


/* =====================================================
   PILLS
   ===================================================== */

.vm-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    background: var(--vm-accent-light);
    color: var(--vm-text-secondary);
    border: 1px solid transparent;
    margin: 0 0.3rem 0.3rem 0;
}

.vm-pill-draft { background: var(--vm-warning-soft); color: var(--vm-warning); }
.vm-pill-planning { background: var(--vm-info-soft); color: var(--vm-info); }
.vm-pill-planned,
.vm-pill-success { background: var(--vm-success-soft); color: var(--vm-success); }
.vm-pill-warning { background: var(--vm-warning-soft); color: var(--vm-warning); }
.vm-pill-primary { background: var(--vm-primary-soft); color: var(--vm-primary); }
.vm-pill-danger { background: var(--vm-primary-soft); color: var(--vm-primary); }


/* =====================================================
   STEPPER (Create Trip)
   ===================================================== */

.vm-stepper {
    display: flex;
    align-items: flex-start;
    margin: 1.1rem 0 1.6rem 0;
    max-width: 760px;
}

.vm-step {
    display: flex;
    flex-direction: column;
    align-items: center;
    flex: 0 0 auto;
    width: 5.2rem;
}

.vm-step-dot {
    width: 1.9rem;
    height: 1.9rem;
    border-radius: 50%;
    border: 1.5px solid var(--vm-text-muted);
    color: var(--vm-text-secondary);
    background: var(--vm-surface);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.8rem;
    font-weight: 600;
}

.vm-step.vm-step-current .vm-step-dot,
.vm-step.vm-step-done .vm-step-dot {
    background: var(--vm-primary);
    border-color: var(--vm-primary);
    color: #FFFFFF;
}

.vm-step.vm-step-current .vm-step-dot {
    box-shadow: 0 0 0 4px var(--vm-primary-soft);
}

.vm-step-label {
    font-size: 0.75rem;
    color: var(--vm-text-secondary);
    margin-top: 0.45rem;
    text-align: center;
}

.vm-step.vm-step-current .vm-step-label {
    color: var(--vm-text);
    font-weight: 600;
}

.vm-step-line {
    flex: 1 1 auto;
    height: 2px;
    background: var(--vm-border);
    margin-top: 0.9rem;
    min-width: 1rem;
}

.vm-step-line.vm-step-line-done {
    background: var(--vm-primary);
}


/* =====================================================
   LOGIN HERO
   ===================================================== */

.vm-hero {
    position: relative;
    border-radius: 18px;
    overflow: hidden;
    min-height: 600px;
    background-size: cover;
    background-position: center;
}

.vm-hero svg.vm-skyline {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100%;
    height: 50%;
}

.vm-hero-content {
    position: relative;
    z-index: 2;
    padding: 3rem 2.6rem;
}

.vm-hero-brand {
    font-family: var(--vm-serif);
    font-size: 3.2rem;
    font-weight: 600;
    letter-spacing: 0.16em;
    color: #4A0F1A;
    line-height: 1;
}

.vm-hero-sub {
    color: #6B2A31;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.5em;
    margin-top: 0.55rem;
}

.vm-hero-slogan {
    font-family: var(--vm-serif);
    color: #3A1A1D;
    font-size: 1.35rem;
    margin-top: 1.1rem;
    max-width: 22rem;
    line-height: 1.35;
}

.vm-hero-features {
    margin-top: 2rem;
    display: flex;
    gap: 0.6rem;
    flex-wrap: wrap;
}

.vm-hero-feature {
    background: rgba(255, 252, 247, 0.9);
    border-radius: 10px;
    padding: 0.55rem 0.85rem;
    font-size: 0.8rem;
    color: #2A2220;
    max-width: 12rem;
}

.vm-hero-feature b {
    display: block;
    font-family: var(--vm-serif);
    font-size: 0.95rem;
    color: #7A1F2E;
}

.vm-cover svg.vm-sky,
.vm-hero svg.vm-sky {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
}

.vm-hero svg.vm-hero-mesh {
    position: absolute;
    right: 1.6rem;
    top: 1.6rem;
    width: 220px;
    height: 110px;
}

.vm-hero-logo {
    width: 132px;
    height: auto;
    display: block;
    margin-bottom: 1.1rem;
    filter: drop-shadow(0 2px 6px rgba(74, 15, 26, 0.18));
}

.vm-hero-campus {
    position: absolute;
    right: 1.4rem;
    bottom: 1.2rem;
    z-index: 3;
}

.vm-hero-campus .vm-campus {
    background: rgba(255, 252, 247, 0.92);
    border: none;
}

/* Activity card picture band */

.vm-cat-art {
    position: relative;
    overflow: hidden;
    border-radius: 10px;
    margin-bottom: 0.7rem;
    background:
        radial-gradient(circle at 18% 30%, rgba(255, 255, 255, 0.22), rgba(255, 255, 255, 0) 45%),
        linear-gradient(135deg, var(--cat) 0%, color-mix(in srgb, var(--cat) 62%, #1E1214) 100%);
}

.vm-cat-art svg.vm-cat-mesh {
    position: absolute;
    right: 0.8rem;
    top: 12%;
    width: 45%;
    height: 76%;
}

.vm-cat-art svg.vm-cat-icon {
    position: absolute;
    left: 1rem;
    top: 50%;
    transform: translateY(-50%);
    width: 44px;
    height: 44px;
}

/* Sidebar brand logo + campus footer */

.vm-brand-logo {
    width: 86px;
    height: auto;
    display: block;
    margin: 0 auto 0.7rem auto;
}

.vm-campus {
    display: flex;
    align-items: center;
    gap: 0.7rem;
    background: #FFFDF9;
    border: 1px solid var(--vm-border);
    border-radius: 10px;
    padding: 0.5rem 0.7rem;
    margin-top: 1rem;
}

.vm-campus-logo {
    height: 30px;
    width: auto;
}

.vm-campus-text {
    color: #5B4B45;
    font-size: 0.72rem;
    line-height: 1.3;
}

/* Dark brand banner (AI Assistant, My Trips) */

.vm-banner {
    position: relative;
    overflow: hidden;
    border-radius: 16px;
    background:
        radial-gradient(circle at 85% 20%, rgba(184, 69, 79, 0.45), rgba(184, 69, 79, 0) 55%),
        radial-gradient(circle at 8% 110%, rgba(31, 111, 115, 0.55), rgba(31, 111, 115, 0) 50%),
        linear-gradient(120deg, #2B1B1E 0%, #4A1A24 60%, #7A1F2E 100%);
    padding: 1.6rem 1.8rem;
    min-height: 150px;
    margin-bottom: 0.8rem;
}

.vm-banner svg.vm-banner-mesh {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
}

.vm-banner-logo {
    position: absolute;
    right: 1.6rem;
    top: 50%;
    transform: translateY(-50%);
    width: 128px;
    height: auto;
    opacity: 0.9;
}

.vm-banner-text {
    position: relative;
    z-index: 2;
    max-width: 70%;
}

.vm-banner-eyebrow {
    color: #E8C27A;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    margin-bottom: 0.3rem;
}

.vm-banner-title {
    font-family: var(--vm-serif);
    color: #F6EFE3;
    font-size: 2.3rem;
    font-weight: 600;
    line-height: 1.15;
}

.vm-banner-subtitle {
    color: #E9DCC6;
    font-size: 0.98rem;
    margin-top: 0.4rem;
    line-height: 1.45;
}

/* Floating Ask Voyamesh button and its chat window */
.st-key-vm_ai_fab {
    position: fixed;
    right: 1.6rem;
    bottom: 1.6rem;
    z-index: 1000;
    width: auto !important;
}

/* Doubled class: beats the general secondary-button colors below. */
.st-key-vm_ai_fab.st-key-vm_ai_fab button,
.st-key-vm_ai_fab.st-key-vm_ai_fab button:hover,
.st-key-vm_ai_fab.st-key-vm_ai_fab button:focus {
    border-radius: 999px !important;
    background: linear-gradient(120deg, #7A1F2E 0%, #4A1A24 100%) !important;
    background-color: #7A1F2E !important;
    color: #F6EFE3 !important;
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    padding: 0.7rem 1.3rem !important;
    font-weight: 600 !important;
    box-shadow: 0 10px 28px rgba(43, 27, 30, 0.35) !important;
}

.st-key-vm_ai_fab.st-key-vm_ai_fab button *,
.st-key-vm_ai_fab.st-key-vm_ai_fab button p {
    color: #F6EFE3 !important;
    fill: #F6EFE3 !important;
}

[data-testid="stPopoverBody"] {
    width: min(440px, 92vw) !important;
    max-height: 72vh;
    overflow-y: auto;
    border-radius: 16px !important;
    border-top: 4px solid var(--vm-teal) !important;
}

.vm-assistant-title {
    font-family: var(--vm-serif);
    font-size: 1.35rem;
    font-weight: 600;
    color: var(--vm-text);
}

.vm-assistant-sub {
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--vm-teal);
    margin-bottom: 0.4rem;
}

.vm-empty {
    display: flex;
    align-items: center;
    gap: 1.4rem;
    background: var(--vm-surface);
    border: 1px dashed var(--vm-border);
    border-radius: 16px;
    padding: 1.2rem 1.6rem;
    margin: 0.4rem 0 0.8rem;
}

.vm-empty .vm-illustration {
    flex: none;
    height: auto;
}

.vm-empty-title {
    font-family: var(--vm-serif);
    color: var(--vm-text);
    font-size: 1.3rem;
    font-weight: 600;
    margin-bottom: 0.25rem;
}

.vm-empty-text {
    color: var(--vm-text-secondary);
    font-size: 0.95rem;
    line-height: 1.5;
}

@media (max-width: 760px) {
    .vm-banner-logo { display: none; }
    .vm-banner-text { max-width: 100%; }
    .vm-banner-title { font-size: 1.8rem; }
}

.vm-hero.vm-hero-photo::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(255,240,220,0.55) 0%, rgba(255,240,220,0.05) 45%, rgba(0,0,0,0.25) 100%);
    z-index: 1;
}


/* =====================================================
   CONTAINERS / CARDS
   ===================================================== */

[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: var(--vm-border) !important;
    border-radius: 14px !important;
    background-color: var(--vm-surface);
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
    border-color: var(--vm-border) !important;
}

/* Bordered containers get the card shadow */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
    box-shadow: var(--vm-shadow);
}

[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
    box-shadow: none;
}

.voyamesh-card {
    background-color: var(--vm-surface);
    border: 1px solid var(--vm-border);
    border-radius: 14px;
    padding: 1.25rem;
    box-shadow: var(--vm-shadow);
}

.voyamesh-soft-card {
    background-color: var(--vm-surface-secondary);
    border: 1px solid var(--vm-border);
    border-radius: 14px;
    padding: 1.25rem;
}


/* =====================================================
   BUTTONS
   ===================================================== */

.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button,
.stLinkButton > a {
    border-radius: 8px !important;
    font-weight: 600 !important;
    min-height: 2.5rem;
    transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

button[kind="primary"],
button[kind="primaryFormSubmit"],
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
    background-color: var(--vm-primary) !important;
    border-color: var(--vm-primary) !important;
    color: #FFFFFF !important;
}

button[kind="primary"] p,
[data-testid="stBaseButton-primary"] p,
[data-testid="stBaseButton-primaryFormSubmit"] p {
    color: #FFFFFF !important;
}

button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover,
[data-testid="stBaseButton-primary"]:hover,
[data-testid="stBaseButton-primaryFormSubmit"]:hover {
    background-color: var(--vm-primary-hover) !important;
    border-color: var(--vm-primary-hover) !important;
}

button[kind="secondary"],
button[kind="secondaryFormSubmit"],
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-secondaryFormSubmit"],
.stDownloadButton > button {
    background-color: var(--vm-surface) !important;
    border: 1px solid var(--vm-primary-border) !important;
    color: var(--vm-primary) !important;
}

button[kind="secondary"] p,
[data-testid="stBaseButton-secondary"] p,
.stDownloadButton > button p {
    color: var(--vm-primary) !important;
}

button[kind="secondary"]:hover,
button[kind="secondaryFormSubmit"]:hover,
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
.stDownloadButton > button:hover {
    background-color: var(--vm-primary-soft) !important;
    border-color: var(--vm-primary) !important;
}

[data-testid="stBaseButton-tertiary"],
button[kind="tertiary"] {
    color: var(--vm-primary) !important;
    font-weight: 600 !important;
}

button:disabled {
    opacity: 0.45;
    cursor: not-allowed;
}


/* =====================================================
   INPUTS
   ===================================================== */

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stTextArea"] textarea {
    background-color: var(--vm-input) !important;
    color: var(--vm-text) !important;
    border-radius: 8px;
}

[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stTimeInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"] {
    background-color: var(--vm-input) !important;
    border-color: var(--vm-border) !important;
    border-radius: 8px !important;
}

input::placeholder,
textarea::placeholder {
    color: var(--vm-text-muted) !important;
    opacity: 1;
}

[data-baseweb="input"]:focus-within,
[data-baseweb="textarea"]:focus-within {
    border-color: var(--vm-primary) !important;
    box-shadow: 0 0 0 1px var(--vm-primary) !important;
}

[data-testid="stNumberInput"] button {
    background: var(--vm-surface-secondary) !important;
    color: var(--vm-text) !important;
    border: none !important;
}

[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background-color: var(--vm-input) !important;
    border-color: var(--vm-border) !important;
    color: var(--vm-text) !important;
    border-radius: 8px;
}

[data-baseweb="select"] input { color: var(--vm-text) !important; }
[data-baseweb="select"] svg { fill: var(--vm-text-secondary); }

[data-baseweb="tag"] {
    background-color: var(--vm-primary) !important;
    color: #FFFFFF !important;
    border-radius: 6px !important;
}

[data-baseweb="tag"] span { color: #FFFFFF !important; }

[data-baseweb="popover"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="popover"] [role="option"],
[data-baseweb="calendar"] {
    background-color: var(--vm-surface) !important;
    color: var(--vm-text) !important;
}

[data-baseweb="popover"] [role="listbox"] {
    border: 1px solid var(--vm-border);
}

[data-baseweb="popover"] [role="option"]:hover {
    background-color: var(--vm-primary-soft) !important;
}

[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label {
    color: var(--vm-text);
}

[data-testid="stCheckbox"] input,
[data-testid="stRadio"] input {
    accent-color: var(--vm-primary);
}

/* Pills / segmented controls (newer Streamlit) */
[data-testid="stButtonGroup"] button[aria-checked="true"],
[data-testid="stButtonGroup"] button[kind="pillsActive"],
[data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {
    background: var(--vm-primary) !important;
    border-color: var(--vm-primary) !important;
    color: #FFFFFF !important;
}


/* =====================================================
   AUTH TABS (radio styled as tabs)
   ===================================================== */

.st-key-auth_mode_radio [role="radiogroup"] {
    gap: 0 !important;
    border-bottom: 1px solid var(--vm-border);
    width: 100%;
    display: flex;
}

.st-key-auth_mode_radio [role="radiogroup"] > label {
    flex: 1 1 0;
    justify-content: center;
    padding: 0.55rem 0 0.7rem 0;
    margin: 0 !important;
    border-bottom: 2px solid transparent;
    cursor: pointer;
}

.st-key-auth_mode_radio [role="radiogroup"] > label > div:first-child {
    display: none !important;
}

.st-key-auth_mode_radio [role="radiogroup"] > label p {
    color: var(--vm-text-secondary) !important;
    font-weight: 500;
}

.st-key-auth_mode_radio [role="radiogroup"] > label:has(input:checked) {
    border-bottom-color: var(--vm-primary);
}

.st-key-auth_mode_radio [role="radiogroup"] > label:has(input:checked) p {
    color: var(--vm-primary) !important;
    font-weight: 600;
}


/* =====================================================
   TABS, EXPANDERS, METRICS, PROGRESS
   ===================================================== */

[data-testid="stTabs"] [role="tablist"] {
    border-bottom: 1px solid var(--vm-border);
    gap: 1.2rem;
}

[data-testid="stTabs"] button[role="tab"] p {
    color: var(--vm-text-secondary);
    font-weight: 500;
}

[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p {
    color: var(--vm-primary) !important;
    font-weight: 600;
}

[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    background-color: var(--vm-primary) !important;
}

[data-testid="stTabs"] [data-baseweb="tab-border"] {
    background-color: transparent !important;
}

[data-testid="stExpander"] details {
    background-color: var(--vm-surface);
    border: 1px solid var(--vm-border) !important;
    border-radius: 12px;
}

[data-testid="stExpander"] summary p {
    color: var(--vm-text);
    font-weight: 600;
}

[data-testid="stMetric"] {
    background: var(--vm-surface);
    border: 1px solid var(--vm-border);
    border-radius: 12px;
    padding: 0.85rem 1rem;
}

[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMetric"] {
    background: var(--vm-surface-secondary);
    border-color: transparent;
}

[data-testid="stMetricLabel"] p {
    color: var(--vm-text-secondary) !important;
    font-size: 0.8rem !important;
}

[data-testid="stMetricValue"] {
    color: var(--vm-text) !important;
    font-family: var(--vm-serif);
    font-size: 1.6rem !important;
}

[data-testid="stProgress"] > div > div {
    background-color: var(--vm-accent-light);
}

[data-testid="stProgress"] [role="progressbar"] > div > div {
    background-color: var(--vm-primary) !important;
}


/* =====================================================
   ALERTS
   ===================================================== */

[data-testid="stAlert"] {
    border-radius: 10px;
}

[data-testid="stAlertContainer"] {
    border-radius: 10px;
}

[data-testid="stAlert"] p {
    color: inherit;
}


/* =====================================================
   TABLES, CODE, POPOVERS, TOOLTIPS
   ===================================================== */

[data-testid="stTable"],
[data-testid="stTable"] table {
    background-color: var(--vm-surface);
    color: var(--vm-text);
}

[data-testid="stDataFrame"] {
    border-radius: 10px;
}

[data-testid="stCode"] pre,
.stCodeBlock pre {
    border-radius: 10px !important;
    border: 1px solid var(--vm-border);
}

[data-testid="stPopoverBody"] {
    background-color: var(--vm-surface);
    color: var(--vm-text);
    border-color: var(--vm-border);
}

[role="tooltip"] {
    background-color: var(--vm-surface-secondary);
    color: var(--vm-text);
    border: 1px solid var(--vm-border);
}


/* =====================================================
   AI ASSISTANT
   ===================================================== */

.vm-ai-status {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.8rem;
    color: var(--vm-text-secondary);
    background: var(--vm-surface);
    border: 1px solid var(--vm-border);
    border-radius: 999px;
    padding: 0.3rem 0.8rem;
}

.vm-ai-dot {
    width: 0.5rem;
    height: 0.5rem;
    border-radius: 50%;
    background: var(--vm-success);
}

.vm-ai-dot.vm-ai-dot-offline {
    background: var(--vm-accent);
}

.vm-flow {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.78rem;
    color: var(--vm-text-secondary);
    margin: 0.2rem 0 0.8rem 0;
}

.vm-flow span.vm-flow-step {
    background: var(--vm-surface-secondary);
    border-radius: 6px;
    padding: 0.15rem 0.5rem;
    color: var(--vm-text);
}

.vm-flow span.vm-flow-step.vm-flow-human {
    background: var(--vm-primary-soft);
    color: var(--vm-primary);
    font-weight: 600;
}

.vm-check-list {
    margin: 0.2rem 0 0.4rem 0;
    padding: 0;
    list-style: none;
}

.vm-check-list li {
    padding: 0.2rem 0;
    font-size: 0.9rem;
}


/* =====================================================
   TRIP WORKSPACE TABS (pill bar)
   ===================================================== */

[class*="st-key-workspace_tab_"] button {
    border-radius: 999px !important;
    min-height: 2.3rem !important;
    font-size: 0.85rem !important;
}

[class*="st-key-workspace_tab_"] button[kind="secondary"],
[class*="st-key-workspace_tab_"] [data-testid="stBaseButton-secondary"] {
    background: transparent !important;
    border-color: var(--vm-border) !important;
}

[class*="st-key-workspace_tab_"] button[kind="secondary"] p,
[class*="st-key-workspace_tab_"] [data-testid="stBaseButton-secondary"] p {
    color: var(--vm-text-secondary) !important;
}


/* =====================================================
   CHIPS, DONUT, LEGEND
   ===================================================== */

.vm-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.16rem 0.6rem;
    border-radius: 999px;
    color: color-mix(in srgb, var(--chip) 72%, var(--vm-text));
    background: color-mix(in srgb, var(--chip) 14%, transparent);
    margin: 0 0.3rem 0.3rem 0;
}

.vm-chip-dot {
    width: 0.45rem;
    height: 0.45rem;
    border-radius: 50%;
    background: var(--chip);
}

.vm-tag {
    display: inline-block;
    font-size: 0.78rem;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    border: 1px solid var(--vm-border);
    background: var(--vm-surface-secondary);
    color: var(--vm-text);
    margin: 0 0.3rem 0.35rem 0;
}

.vm-donut {
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 0.4rem auto;
}

.vm-donut-hole {
    width: 68%;
    height: 68%;
    border-radius: 50%;
    background: var(--vm-surface);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
}

.vm-donut-value {
    font-family: var(--vm-serif);
    font-size: 1.45rem;
    font-weight: 600;
    color: var(--vm-text);
    line-height: 1.1;
}

.vm-donut-label {
    font-size: 0.72rem;
    color: var(--vm-text-secondary);
    margin-top: 0.2rem;
}

.vm-legend { margin-top: 0.4rem; }

.vm-legend-row {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    padding: 0.32rem 0;
    border-bottom: 1px solid var(--vm-border);
    font-size: 0.86rem;
}

.vm-legend-row:last-child { border-bottom: none; }

.vm-legend-swatch {
    width: 0.7rem;
    height: 0.7rem;
    border-radius: 3px;
    flex-shrink: 0;
}

.vm-legend-label { flex: 1; color: var(--vm-text); }

.vm-legend-value {
    color: var(--vm-text);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}


/* =====================================================
   DAY STRIP + TIMELINE
   ===================================================== */

.vm-day-strip {
    display: flex;
    gap: 0.5rem;
    overflow-x: auto;
    padding-bottom: 0.3rem;
}

.vm-day {
    position: relative;
    flex: 1 0 4.2rem;
    max-width: 6rem;
    border-radius: 12px;
    padding: 0.55rem 0.4rem;
    text-align: center;
    border: 1px solid var(--vm-border);
    background: var(--vm-surface);
}

.vm-day.vm-day-filled {
    background: var(--vm-primary-soft);
    border-color: transparent;
}

.vm-day-weekday {
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--vm-text-secondary);
}

.vm-day-number {
    font-family: var(--vm-serif);
    font-size: 1.35rem;
    font-weight: 600;
    color: var(--vm-text);
}

.vm-day-dots {
    display: flex;
    gap: 3px;
    justify-content: center;
    min-height: 0.9rem;
    align-items: center;
}

.vm-day-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--vm-primary);
}

.vm-day-open-text {
    font-size: 0.66rem;
    color: var(--vm-text-muted);
}

.vm-day-lock {
    position: absolute;
    top: 0.25rem;
    right: 0.35rem;
    font-size: 0.65rem;
}

.vm-time {
    border-left: 3px solid var(--accent);
    padding: 0.15rem 0 0.15rem 0.7rem;
}

.vm-time-start {
    font-family: var(--vm-serif);
    font-size: 1.15rem;
    font-weight: 600;
    color: var(--vm-text);
    line-height: 1.2;
}

.vm-time-end {
    font-size: 0.78rem;
    color: var(--vm-text-secondary);
}

.vm-item-title {
    font-weight: 600;
    font-size: 1.02rem;
    color: var(--vm-text);
    margin-bottom: 0.25rem;
}

.vm-item-meta {
    color: var(--vm-text-secondary);
    font-size: 0.84rem;
    margin-top: 0.2rem;
}

.vm-item-cost {
    font-family: var(--vm-serif);
    font-weight: 600;
    font-size: 1.05rem;
    color: var(--vm-text);
    text-align: right;
}

.vm-activity-band {
    height: 6px;
    border-radius: 6px;
    margin-bottom: 0.7rem;
}

.vm-rank {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--vm-teal);
}

.vm-reasons {
    list-style: none;
    padding: 0;
    margin: 0.3rem 0 0.2rem 0;
}

.vm-reasons li {
    font-size: 0.84rem;
    color: var(--vm-text);
    padding: 0.12rem 0;
}

.vm-reasons li::before {
    content: "✓ ";
    color: var(--vm-success);
    font-weight: 700;
}


/* Chat bubbles */
[data-testid="stChatMessage"] {
    background: transparent;
}

[data-testid="stChatInput"] textarea {
    font-family: var(--vm-sans);
}


/* =====================================================
   SCROLLBAR
   ===================================================== */

::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-track { background: var(--vm-background); }
::-webkit-scrollbar-thumb { background: var(--vm-border); border-radius: 10px; }
::-webkit-scrollbar-thumb:hover { background: var(--vm-text-muted); }


/* =====================================================
   RESPONSIVE
   ===================================================== */

@media (max-width: 768px) {

    .block-container {
        padding-top: 1.25rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .vm-page-title { font-size: 1.9rem; }
    .vm-hero { min-height: 360px; }
    .vm-hero-brand { font-size: 2.3rem; }
    .vm-hero-features { display: none; }
    .vm-step { width: 3.6rem; }
    .vm-step-label { font-size: 0.65rem; }
}


/* =====================================================
   MOTION & POLISH (round 10)
   Everything below is visual only. Delete this block to
   go back to the previous look.
   ===================================================== */

@keyframes vmRise {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: none; }
}

@keyframes vmFade {
    from { opacity: 0; }
    to   { opacity: 1; }
}

@keyframes vmShimmer {
    from { background-position: 200% 0; }
    to   { background-position: -200% 0; }
}

@keyframes vmSheen {
    from { background-position: -20% 0; }
    to   { background-position: 120% 0; }
}

@keyframes vmPulse {
    0%   { box-shadow: 0 10px 28px rgba(43, 27, 30, 0.35), 0 0 0 0 rgba(31, 111, 115, 0.55); }
    70%  { box-shadow: 0 10px 28px rgba(43, 27, 30, 0.35), 0 0 0 14px rgba(31, 111, 115, 0); }
    100% { box-shadow: 0 10px 28px rgba(43, 27, 30, 0.35), 0 0 0 0 rgba(31, 111, 115, 0); }
}

@keyframes vmFloat {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-5px); }
}

@keyframes vmDash {
    to { stroke-dashoffset: -90; }
}

@keyframes vmPop {
    0%   { transform: scale(0.96); }
    60%  { transform: scale(1.03); }
    100% { transform: scale(1); }
}

/* ---------- Soft, modern page background ---------- */

[data-testid="stApp"] {
    background:
        radial-gradient(900px 500px at 100% -5%, rgba(31, 111, 115, 0.08), transparent 60%),
        radial-gradient(800px 500px at -10% 110%, rgba(122, 31, 46, 0.07), transparent 60%),
        var(--vm-background) !important;
    background-attachment: fixed !important;
}

/* ---------- Content rises in when a page opens ----------
   Only top-level blocks; the floating assistant is left out,
   because a moving parent would unpin it from the corner. */

[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:not(:has(.st-key-vm_ai_fab)) {
    animation: vmRise 0.55s cubic-bezier(0.22, 1, 0.36, 1) both;
}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(2) { animation-delay: 0.04s; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(3) { animation-delay: 0.08s; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(4) { animation-delay: 0.12s; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(5) { animation-delay: 0.16s; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(6) { animation-delay: 0.20s; }
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(n+7) { animation-delay: 0.24s; }

/* ---------- Page titles: burgundy-to-teal accent line ---------- */

.vm-page-title {
    position: relative;
    padding-bottom: 0.35rem;
}

.vm-page-title::after {
    content: "";
    position: absolute;
    left: 0;
    bottom: 0;
    width: 72px;
    height: 4px;
    border-radius: 4px;
    background: linear-gradient(90deg, var(--vm-primary), var(--vm-teal));
    animation: vmFade 0.8s ease 0.2s both;
}

/* ---------- Stat cards ---------- */

[data-testid="stMetric"] {
    background:
        linear-gradient(90deg, var(--vm-primary), var(--vm-teal)) top / 100% 3px no-repeat,
        var(--vm-surface) !important;
    border-radius: 16px !important;
    padding: 1rem 1.2rem !important;
    box-shadow: var(--vm-shadow);
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 14px 30px rgba(43, 27, 30, 0.12);
}

[data-testid="stMetricValue"] {
    font-size: 2rem !important;
}

/* ---------- Destination covers: lift on hover ---------- */

.vm-cover {
    transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.45s ease, filter 0.45s ease;
    box-shadow: 0 6px 18px rgba(43, 27, 30, 0.10);
}

.vm-cover:hover {
    transform: translateY(-4px) scale(1.012);
    box-shadow: 0 18px 38px rgba(43, 27, 30, 0.22);
    filter: saturate(1.08) brightness(1.03);
}

/* ---------- Bordered cards ---------- */

[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
    border-radius: 16px !important;
    transition: box-shadow 0.25s ease, border-color 0.25s ease;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    box-shadow: 0 10px 26px rgba(43, 27, 30, 0.08);
}

/* ---------- Buttons ---------- */

button[kind] {
    transition: transform 0.18s ease, box-shadow 0.25s ease, background-color 0.25s ease !important;
}

button[kind]:hover {
    transform: translateY(-1px);
}

button[kind]:active {
    transform: translateY(0) scale(0.98);
}

[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primaryFormSubmit"] {
    position: relative;
    overflow: hidden;
    background-image: linear-gradient(120deg, var(--vm-primary) 0%, var(--vm-primary-hover) 100%) !important;
    box-shadow: 0 6px 16px rgba(122, 31, 46, 0.22);
}

[data-testid="stBaseButton-primary"]::after,
[data-testid="stBaseButton-primaryFormSubmit"]::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, 0.28) 50%, transparent 70%);
    background-size: 250% 100%;
    background-position: -20% 0;
    pointer-events: none;
}

[data-testid="stBaseButton-primary"]:hover::after,
[data-testid="stBaseButton-primaryFormSubmit"]:hover::after {
    animation: vmSheen 0.9s ease;
}

/* ---------- Trip workspace tabs: one segmented bar ---------- */

[data-testid="stHorizontalBlock"]:has([class*="st-key-workspace_tab_"]) {
    background: var(--vm-surface-secondary);
    border: 1px solid var(--vm-border);
    border-radius: 999px;
    padding: 0.35rem;
    gap: 0.3rem !important;
    box-shadow: inset 0 1px 2px rgba(43, 27, 30, 0.05);
}

[class*="st-key-workspace_tab_"] [data-testid="stBaseButton-secondary"] {
    border-color: transparent !important;
    box-shadow: none !important;
}

[class*="st-key-workspace_tab_"] [data-testid="stBaseButton-secondary"]:hover {
    background: var(--vm-surface) !important;
}

[class*="st-key-workspace_tab_"] [data-testid="stBaseButton-primary"] {
    animation: vmPop 0.35s ease;
    box-shadow: 0 6px 16px rgba(122, 31, 46, 0.28) !important;
}

/* ---------- Streamlit tabs: sliding underline feel ---------- */

[data-testid="stTabs"] button[role="tab"] {
    transition: color 0.2s ease, background-color 0.2s ease;
    border-radius: 10px 10px 0 0;
}

[data-testid="stTabs"] button[role="tab"]:hover {
    background-color: var(--vm-primary-soft);
}

[data-baseweb="tab-highlight"] {
    background: linear-gradient(90deg, var(--vm-primary), var(--vm-teal)) !important;
    height: 3px !important;
    border-radius: 3px;
}

/* ---------- Sidebar navigation ---------- */

[data-testid="stSidebar"] [class*="st-key-nav_"] button {
    transition: transform 0.2s ease, background-color 0.2s ease !important;
}

[data-testid="stSidebar"] [class*="st-key-nav_"] button:hover {
    transform: translateX(4px);
}

[data-testid="stSidebar"] .vm-brand-block {
    background:
        radial-gradient(circle at 80% 0%, rgba(31, 111, 115, 0.35), transparent 55%),
        var(--vm-brand-block);
}

[data-testid="stSidebar"] .vm-brand-logo {
    animation: vmFloat 6s ease-in-out infinite;
}

/* ---------- Progress bars: brand gradient with a soft shimmer ---------- */

[data-testid="stProgress"] [role="progressbar"] > div > div {
    background: linear-gradient(90deg, var(--vm-primary), #B4485D, var(--vm-teal), var(--vm-primary)) !important;
    background-size: 300% 100% !important;
    animation: vmShimmer 6s linear infinite;
}

/* ---------- Inputs: teal focus glow ---------- */

[data-baseweb="input"]:focus-within,
[data-baseweb="select"] > div:focus-within,
[data-baseweb="textarea"]:focus-within {
    box-shadow: 0 0 0 3px rgba(31, 111, 115, 0.18) !important;
    border-color: var(--vm-teal) !important;
    transition: box-shadow 0.2s ease;
}

/* ---------- Banners: moving flight route, bobbing logo ---------- */

.vm-banner-mesh g[stroke-dasharray] {
    animation: vmDash 6s linear infinite;
}

.vm-banner-logo {
    animation: vmFloat 7s ease-in-out infinite;
}

/* ---------- Floating Ask Voyamesh: gentle pulse ---------- */

.st-key-vm_ai_fab.st-key-vm_ai_fab button {
    animation: vmPulse 2.8s ease-out infinite;
}

.st-key-vm_ai_fab.st-key-vm_ai_fab button:hover {
    animation: none;
    transform: translateY(-2px);
}

[data-testid="stPopoverBody"] {
    animation: vmRise 0.3s cubic-bezier(0.22, 1, 0.36, 1);
    box-shadow: 0 24px 60px rgba(43, 27, 30, 0.25) !important;
}

/* ---------- Pills and chips ---------- */

.vm-pill {
    transition: transform 0.2s ease;
}

.vm-pill:hover {
    transform: translateY(-1px);
}

/* ---------- Scrollbars ---------- */

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb {
    background: var(--vm-primary-border);
    border-radius: 999px;
    border: 2px solid var(--vm-background);
}
::-webkit-scrollbar-track { background: transparent; }

/* =====================================================
   WEB ANIMATION EFFECTS (round 11)
   Ideas from SVGator's "website animation examples":
   ambient background motion, animated gradients,
   self-drawing lines, glassmorphism, faux 3D, scroll
   reveals, skeleton loaders and expressive type.
   Visual only. Delete this block to go back to round 10.
   ===================================================== */

@keyframes vmDrift {
    0%   { transform: translate3d(0, 0, 0) scale(1); }
    50%  { transform: translate3d(-4vw, 3vh, 0) scale(1.08); }
    100% { transform: translate3d(0, 0, 0) scale(1); }
}

@keyframes vmGradientShift {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

@keyframes vmStroke {
    to { stroke-dashoffset: 0; }
}

@keyframes vmWipe {
    from { clip-path: inset(0 100% 0 0); }
    to   { clip-path: inset(0 0 0 0); }
}

@keyframes vmLetters {
    from { opacity: 0; letter-spacing: 0.6em; }
    to   { opacity: 1; letter-spacing: 0.22em; }
}

@keyframes vmFlyIn {
    from { opacity: 0; translate: -40px 24px; }
    to   { opacity: 1; translate: 0 0; }
}

@keyframes vmPinDrop {
    0%   { opacity: 0; translate: 0 -14px; }
    70%  { opacity: 1; translate: 0 2px; }
    100% { opacity: 1; translate: 0 0; }
}

@keyframes vmNeedle {
    0%   { rotate: -70deg; }
    55%  { rotate: 18deg; }
    80%  { rotate: -8deg; }
    100% { rotate: 0deg; }
}

@keyframes vmGlare {
    from { background-position: 150% 0; }
    to   { background-position: -50% 0; }
}

@keyframes vmScrollIn {
    from { opacity: 0; translate: 0 26px; scale: 0.98; }
    to   { opacity: 1; translate: 0 0; scale: 1; }
}

/* ---------- 1. Ambient background motion ----------
   Two soft colour clouds drift slowly behind the page.
   They sit behind everything and never catch clicks. */

[data-testid="stApp"] {
    isolation: isolate;
}

[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stBottom"] {
    background-color: transparent !important;
}

[data-testid="stApp"]::before {
    content: "";
    position: fixed;
    inset: -10%;
    z-index: -1;
    pointer-events: none;
    background:
        radial-gradient(38% 34% at 82% 12%, rgba(31, 111, 115, 0.13), transparent 70%),
        radial-gradient(34% 30% at 12% 88%, rgba(122, 31, 46, 0.11), transparent 70%),
        radial-gradient(26% 24% at 55% 55%, rgba(232, 194, 122, 0.10), transparent 70%);
    animation: vmDrift 28s ease-in-out infinite;
}

/* ---------- 2. Animated gradients ---------- */

/* Thin brand line across the very top of the window. */
[data-testid="stDecoration"] {
    background: linear-gradient(90deg, var(--vm-primary), var(--vm-teal), #E8C27A, var(--vm-primary)) !important;
    background-size: 300% 100% !important;
    animation: vmGradientShift 10s ease infinite;
    height: 3px !important;
}

/* Dark banners slowly shift their colours. */
.vm-banner {
    background-size: 100% 100%, 100% 100%, 220% 220% !important;
    animation: vmGradientShift 16s ease infinite;
}

/* ---------- 3. Self-drawing lines ---------- */

/* Banner: the flight route draws itself, the pin drops,
   then the plane flies in and the route keeps moving. */
.vm-banner-mesh g.vm-route-line[stroke-dasharray] {
    clip-path: inset(0 100% 0 0);
    animation:
        vmWipe 1.6s cubic-bezier(0.65, 0, 0.35, 1) 0.3s forwards,
        vmDash 6s linear 1.9s infinite;
}

.vm-banner-mesh .vm-route-pin {
    animation: vmPinDrop 0.6s ease-out 0.1s both;
}

.vm-banner-mesh .vm-route-plane {
    animation: vmFlyIn 0.8s cubic-bezier(0.22, 1, 0.36, 1) 1.5s both;
}

/* Empty-state illustrations sketch themselves in. */
.vm-illustration .vm-draw {
    stroke-dasharray: 1;
    stroke-dashoffset: 1;
    animation: vmStroke 1.4s cubic-bezier(0.65, 0, 0.35, 1) 0.2s forwards;
}

.vm-illustration .vm-reveal {
    clip-path: inset(0 100% 0 0);
    animation: vmWipe 1.2s ease 0.9s forwards;
}

.vm-illustration .vm-fill-in {
    animation: vmRise 0.6s cubic-bezier(0.22, 1, 0.36, 1) 0.5s both;
}

.vm-illustration .vm-pin-drop {
    animation: vmPinDrop 0.5s ease-out 0.8s both;
}

.vm-illustration .vm-pin-late {
    animation-delay: 1.9s;
}

.vm-illustration .vm-needle {
    transform-origin: 100px 70px;
    transform-box: view-box;
    animation: vmNeedle 1.6s cubic-bezier(0.34, 1.3, 0.64, 1) 0.6s both;
}

/* ---------- 4. Expressive typography ---------- */

/* Page titles wipe in from the left. */
.vm-page-title {
    animation: vmWipe 0.8s cubic-bezier(0.65, 0, 0.35, 1) both;
}

/* The VOYAMESH wordmark settles into place. */
.vm-brand-block .vm-brand-name {
    animation: vmLetters 1.1s cubic-bezier(0.22, 1, 0.36, 1) 0.2s both;
}

/* ---------- 5. Faux 3D + glare on destination covers ---------- */

.vm-cover:hover {
    transform: perspective(900px) rotateX(5deg) translateY(-5px) scale(1.012);
}

.vm-cover::before {
    content: "";
    position: absolute;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    background: linear-gradient(115deg, transparent 35%, rgba(255, 255, 255, 0.35) 50%, transparent 65%);
    background-size: 250% 100%;
    background-position: 150% 0;
    opacity: 0;
    transition: opacity 0.3s ease;
}

.vm-cover:hover::before {
    opacity: 1;
    animation: vmGlare 1s ease forwards;
}

/* ---------- 6. Glassmorphism ---------- */

[data-testid="stHeader"] {
    background-color: color-mix(in srgb, var(--vm-background) 70%, transparent) !important;
    backdrop-filter: blur(12px) saturate(1.2);
    -webkit-backdrop-filter: blur(12px) saturate(1.2);
}

[data-testid="stPopoverBody"] {
    background-color: color-mix(in srgb, var(--vm-surface) 88%, transparent) !important;
    backdrop-filter: blur(16px) saturate(1.3);
    -webkit-backdrop-filter: blur(16px) saturate(1.3);
}

/* ---------- 7. Skeleton loaders in brand colours ---------- */

[data-testid="stSkeleton"] {
    background: linear-gradient(90deg,
        var(--vm-surface-secondary) 25%,
        var(--vm-primary-soft) 50%,
        var(--vm-surface-secondary) 75%) !important;
    background-size: 200% 100% !important;
    animation: vmShimmer 1.6s linear infinite;
    border-radius: 12px;
}

/* ---------- 8. Microinteractions ---------- */

[data-testid="stExpander"] summary {
    transition: background-color 0.2s ease, padding-left 0.2s ease;
}

[data-testid="stExpander"] summary:hover {
    background-color: var(--vm-primary-soft);
    padding-left: 1.1rem;
}

[data-testid="stCheckbox"] label:active,
[data-testid="stToggle"] label:active {
    scale: 0.96;
}

/* =====================================================
   MOTION LAYER (round 12)
   Styles used by motion.py (counters, tilt, spotlight,
   scroll reveals) and new animated art: the login hero
   flight, drifting clouds and the plane loader.
   Delete this block (and the render_motion calls in
   app.py) to go back to round 11.
   ===================================================== */

@keyframes vmFly {
    from { offset-distance: 0%; opacity: 0; }
    8%   { opacity: 1; }
    92%  { opacity: 1; }
    to   { offset-distance: 100%; opacity: 0; }
}

@keyframes vmCloudDrift {
    0%, 100% { translate: 0 0; }
    50%      { translate: 14px 0; }
}

@keyframes vmBirds {
    0%, 100% { translate: 0 0; }
    50%      { translate: 6px -4px; }
}

@keyframes vmGlow {
    0%, 100% { opacity: 1; }
    50%      { opacity: 0.75; }
}

@keyframes vmTwinkle {
    0%, 100% { opacity: 1; }
    50%      { opacity: 0.35; }
}

@keyframes vmOrbit {
    to { rotate: 360deg; }
}

@keyframes vmDot {
    0%, 80%, 100% { opacity: 0.2; }
    40%           { opacity: 1; }
}

@keyframes vmHeroLetters {
    from { opacity: 0; letter-spacing: 0.5em; }
    to   { opacity: 1; letter-spacing: 0.16em; }
}

/* The motion host is an invisible iframe. */
.st-key-vm_motion_host,
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > .st-key-vm_motion_host),
[data-testid="stElementContainer"]:has(> .st-key-vm_motion_host) {
    display: none !important;
}

/* ---------- Covers follow the pointer (3D tilt + glare) ---------- */

.vm-cover,
.vm-cover:hover {
    transform:
        perspective(900px)
        rotateX(var(--vm-rx, 0deg))
        rotateY(var(--vm-ry, 0deg))
        translateY(var(--vm-lift, 0px))
        scale(var(--vm-scale, 1));
}

.vm-cover:hover {
    --vm-lift: -5px;
    --vm-scale: 1.015;
}

.vm-cover[data-vm-tilt] {
    transition: transform 0.12s linear, box-shadow 0.45s ease, filter 0.45s ease;
}

.vm-cover[data-vm-tilt]::before {
    animation: none;
    opacity: 1;
    background: radial-gradient(circle at var(--vm-gx, 50%) var(--vm-gy, 50%),
        rgba(255, 255, 255, 0.34), transparent 55%);
    background-size: 100% 100%;
}

/* ---------- Spotlight that follows the pointer on cards ---------- */

[data-vm-spot] {
    background-image: radial-gradient(420px circle at var(--vm-mx, 50%) var(--vm-my, 50%),
        color-mix(in srgb, var(--vm-teal) 9%, transparent), transparent 60%) !important;
}

/* ---------- Scroll reveals ---------- */

[data-vm-reveal="pending"] {
    opacity: 0;
    translate: 0 28px;
}

[data-vm-reveal="in"] {
    opacity: 1;
    translate: none;
    transition:
        opacity 0.7s cubic-bezier(0.22, 1, 0.36, 1),
        translate 0.7s cubic-bezier(0.22, 1, 0.36, 1);
}

/* ---------- Living skies on every drawn cover ---------- */

.vm-sky .vm-clouds {
    animation: vmCloudDrift 14s ease-in-out infinite;
}

.vm-sky .vm-birds {
    animation: vmBirds 6s ease-in-out infinite;
}

.vm-sky .vm-sun-glow {
    animation: vmGlow 5s ease-in-out infinite;
}

/* ---------- Login hero: entrance, flight, twinkling mesh ---------- */

.vm-hero svg.vm-hero-flight {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    z-index: 1;
    pointer-events: none;
}

.vm-hero-flight .vm-hero-route {
    stroke-dasharray: 6 8;
    animation: vmDash 5s linear infinite;
}

.vm-hero-flight .vm-hero-plane {
    offset-path: path("M-20 470 C140 330 260 520 380 360 S560 160 640 120");
    offset-rotate: auto;
    animation: vmFly 11s cubic-bezier(0.45, 0, 0.55, 1) 0.8s infinite both;
}

.vm-hero .vm-hero-logo   { animation: vmRise 0.7s cubic-bezier(0.22, 1, 0.36, 1) 0.05s both; }
.vm-hero .vm-hero-brand  { animation: vmHeroLetters 1.1s cubic-bezier(0.22, 1, 0.36, 1) 0.15s both; }
.vm-hero .vm-hero-sub    { animation: vmFade 0.8s ease 0.5s both; }
.vm-hero .vm-hero-slogan { animation: vmRise 0.7s cubic-bezier(0.22, 1, 0.36, 1) 0.6s both; }
.vm-hero .vm-hero-feature { animation: vmRise 0.6s cubic-bezier(0.22, 1, 0.36, 1) both; }
.vm-hero .vm-hero-feature:nth-child(1) { animation-delay: 0.85s; }
.vm-hero .vm-hero-feature:nth-child(2) { animation-delay: 1.0s; }
.vm-hero .vm-hero-feature:nth-child(3) { animation-delay: 1.15s; }

.vm-hero .vm-hero-feature {
    transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.vm-hero .vm-hero-feature:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 22px rgba(43, 27, 30, 0.18);
}

.vm-hero-mesh circle { animation: vmTwinkle 3.2s ease-in-out infinite; }
.vm-hero-mesh circle:nth-of-type(2) { animation-delay: 0.5s; }
.vm-hero-mesh circle:nth-of-type(3) { animation-delay: 1.0s; }
.vm-hero-mesh circle:nth-of-type(4) { animation-delay: 1.5s; }
.vm-hero-mesh circle:nth-of-type(5) { animation-delay: 2.0s; }
.vm-hero-mesh circle:nth-of-type(6) { animation-delay: 2.5s; }

/* ---------- Plane loader ---------- */

.vm-loader {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    padding: 0.7rem 1rem;
    border-radius: 14px;
    background: var(--vm-surface);
    border: 1px solid var(--vm-border);
    width: fit-content;
    animation: vmRise 0.35s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.vm-loader-orbit {
    transform-box: view-box;
    transform-origin: 32px 32px;
    animation: vmOrbit 1.8s linear infinite;
}

.vm-loader-text {
    font-family: var(--vm-serif);
    font-size: 1.05rem;
    color: var(--vm-text);
}

.vm-loader-dots i {
    font-style: normal;
    animation: vmDot 1.2s ease-in-out infinite;
}

.vm-loader-dots i:nth-child(2) { animation-delay: 0.2s; }
.vm-loader-dots i:nth-child(3) { animation-delay: 0.4s; }

/* =====================================================
   DASHBOARD WIDGETS (round 15)
   Countdown, Coming Up timeline, Planning Checklist,
   Recent Activity.
   ===================================================== */

.vm-countdown {
    margin-top: 0.6rem;
    padding: 0.9rem 1.1rem;
    border-radius: 14px;
    background: var(--vm-surface);
    border: 1px solid var(--vm-border);
    border-left: 5px solid var(--vm-primary);
}

.vm-countdown-in_progress { border-left-color: var(--vm-teal); }
.vm-countdown-past { border-left-color: var(--vm-text-muted); }

.vm-countdown-big {
    font-family: var(--vm-serif);
    font-size: 1.7rem;
    font-weight: 700;
    line-height: 1.1;
    color: var(--vm-primary);
}

.vm-countdown-in_progress .vm-countdown-big { color: var(--vm-teal); }

.vm-countdown-sub {
    color: var(--vm-text-secondary);
    font-size: 0.92rem;
    margin-top: 0.15rem;
}

.vm-countdown-next {
    margin-top: 0.55rem;
    font-size: 0.92rem;
    color: var(--vm-text);
}

.vm-countdown-next-label {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--vm-teal);
    margin-right: 0.3rem;
}

.vm-timeline-item {
    display: flex;
    gap: 0.8rem;
    align-items: flex-start;
    padding: 0.15rem 0;
}

.vm-timeline-icon {
    flex: 0 0 2.2rem;
    height: 2.2rem;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--vm-primary-soft);
    font-size: 1.05rem;
}

.vm-timeline-when {
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--vm-teal);
}

.vm-timeline-name {
    font-weight: 600;
    color: var(--vm-text);
    line-height: 1.3;
}

.vm-timeline-trip,
.vm-feed-meta,
.vm-check-hint {
    font-size: 0.82rem;
    color: var(--vm-text-secondary);
}

.vm-timeline-lock { font-size: 0.8rem; }

.vm-checklist {
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
    margin-top: 0.4rem;
}

.vm-check {
    display: flex;
    gap: 0.7rem;
    align-items: flex-start;
}

.vm-check-box {
    flex: 0 0 1.35rem;
    height: 1.35rem;
    border-radius: 6px;
    border: 2px solid var(--vm-border);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    font-weight: 800;
    color: #FFFFFF;
    margin-top: 0.1rem;
}

.vm-check-done .vm-check-box {
    background: var(--vm-teal);
    border-color: var(--vm-teal);
    animation: vmPop 0.35s ease both;
}

.vm-check-done .vm-check-label {
    color: var(--vm-text-secondary);
}

.vm-check-open .vm-check-label {
    font-weight: 600;
    color: var(--vm-text);
}

.vm-feed-item { padding: 0.1rem 0; }

.vm-feed-text {
    font-weight: 500;
    color: var(--vm-text);
    line-height: 1.35;
}

.vm-feed-undone .vm-feed-text {
    color: var(--vm-text-muted);
    text-decoration: line-through;
}

.vm-feed-tag {
    display: inline-block;
    margin-left: 0.35rem;
    padding: 0 0.45rem;
    border-radius: 999px;
    font-size: 0.7rem;
    background: var(--vm-surface-secondary);
    color: var(--vm-text-secondary);
    text-decoration: none;
}

/* ---------- Animations switch (sidebar) ----------
   build_css() puts the "off" rule here when Animations is off. */

/*__ANIMATIONS_OFF__*/

</style>
"""


# ============================================================
# APPLY VOYAMESH STYLES
# ============================================================

ANIMATIONS_OFF_CSS = """
*, *::before, *::after {
    animation: none !important;
    transition: none !important;
}
"""


def build_css(theme_name="light", animations=True):
    """
    Return the stylesheet with the selected theme's colors.
    (Separate from load_styles so it can be tested without Streamlit.)
    """

    theme = get_theme(theme_name)

    css = CSS

    for key, value in theme.items():
        css = css.replace(f"__{key}__", value)

    css = css.replace("/*__ANIMATIONS_OFF__*/", "" if animations else ANIMATIONS_OFF_CSS)

    return css


def load_styles(theme_name=None):
    """
    Apply the selected Voyamesh theme to Streamlit.
    """

    initialize_theme()

    if theme_name is None:
        theme_name = st.session_state["theme"]

    animations = bool(st.session_state.get("vm_animations", True))

    st.markdown(
        build_css(theme_name, animations),
        unsafe_allow_html=True,
    )


def highlight_navigation(active_key):
    """
    Highlight the active sidebar navigation item.

    Streamlit adds a `st-key-<key>` class to keyed elements,
    so the active button can be styled without JavaScript.
    """

    if not active_key:
        return

    st.markdown(
        f"""
        <style>
        .st-key-{active_key} button {{
            background: var(--vm-primary-soft) !important;
            border-color: transparent !important;
        }}
        .st-key-{active_key} button p,
        .st-key-{active_key} button span {{
            color: var(--vm-primary) !important;
            font-weight: 600 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
