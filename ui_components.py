"""
Shared Voyamesh interface pieces: page headers, status pills,
destination covers, the Create Trip stepper, and the login hero.

Destination covers use real photos when they exist:

    assets/destinations/rome.jpg        (or .jpeg / .png / .webp)
    assets/destinations/new-york.jpg
    assets/login.jpg                    (login background)

Without photos, each destination gets a drawn sunset-and-skyline
cover so the interface never shows an empty box.
"""

import base64
import html
import os
from functools import lru_cache

import streamlit as st


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
ASSET_FOLDER = os.path.join(PROJECT_ROOT, "assets")
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


# ============================================================
# TEXT HELPERS
# ============================================================

def escape(value):
    return html.escape(str(value if value is not None else ""))


def split_destination(destination):
    """
    "Rome, Italy" -> ("Rome", "Italy")
    """

    text = str(destination or "").strip()

    if "," in text:
        city, country = text.split(",", 1)
        return city.strip(), country.strip()

    return text, ""


def slugify(text):
    return "-".join(
        "".join(ch for ch in word if ch.isalnum())
        for word in str(text).lower().split()
    ).strip("-")


# ============================================================
# IMAGES
# ============================================================

@lru_cache(maxsize=64)
def _encode_image(path, modified_time):
    extension = os.path.splitext(path)[1].lower().lstrip(".")
    mime = "jpeg" if extension in ("jpg", "jpeg") else extension
    with open(path, "rb") as image:
        data = base64.b64encode(image.read()).decode("ascii")
    return f"data:image/{mime};base64,{data}"


def find_image(*relative_names):
    """
    Return a data URI for the first existing asset, or None.
    `relative_names` are paths without extension, relative to assets/.
    """

    for name in relative_names:
        for extension in IMAGE_EXTENSIONS:
            path = os.path.join(ASSET_FOLDER, name + extension)
            if os.path.exists(path):
                return _encode_image(path, os.path.getmtime(path))
    return None


# ============================================================
# DRAWN DESTINATION COVERS
# ============================================================
#
# Each style: gradient colors (top -> bottom), silhouette color,
# and an SVG drawing on a 400 x 160 canvas.

SKYLINES = {
    "rome": (
        ("#F7CF94", "#E59C69", "#B4584B"),
        "rgba(70, 22, 28, 0.80)",
        """
        <path d="M0 160 L0 124 Q90 104 190 118 T400 112 L400 160 Z"/>
        <rect x="118" y="104" width="52" height="22"/>
        <rect x="230" y="104" width="52" height="22"/>
        <rect x="168" y="92" width="64" height="30"/>
        <path d="M168 93 Q200 40 232 93 Z"/>
        <rect x="196" y="47" width="8" height="10"/>
        <rect x="199" y="38" width="2" height="10"/>
        <ellipse cx="52" cy="104" rx="6" ry="26"/>
        <ellipse cx="68" cy="110" rx="5" ry="20"/>
        <ellipse cx="338" cy="102" rx="6" ry="28"/>
        <ellipse cx="354" cy="110" rx="5" ry="20"/>
        <path d="M0 160 L0 142 L400 142 L400 160 Z"/>
        """,
    ),
    "paris": (
        ("#F4D8CC", "#CC8E9B", "#6A5A80"),
        "rgba(40, 28, 55, 0.78)",
        """
        <path d="M0 160 L0 128 L60 128 L60 118 L95 118 L95 126 L150 126 L150 132 L250 132 L250 120 L300 120 L300 128 L400 128 L400 160 Z"/>
        <path d="M197 22 L203 22 L208 60 L214 60 L214 66 L211 66 L226 150 L214 150 Q200 112 186 150 L174 150 L189 66 L186 66 L186 60 L192 60 Z"/>
        <rect x="183" y="96" width="34" height="5"/>
        """,
    ),
    "tokyo": (
        ("#FBDCC8", "#E58D84", "#86384C"),
        "rgba(58, 14, 30, 0.82)",
        """
        <path d="M230 160 L300 70 Q310 60 320 70 L400 150 L400 160 Z" fill="rgba(255,255,255,0.25)"/>
        <path d="M0 160 L0 132 L400 132 L400 160 Z"/>
        <rect x="186" y="52" width="4" height="14"/>
        <path d="M160 72 L216 72 L206 64 L170 64 Z"/>
        <rect x="172" y="72" width="32" height="12"/>
        <path d="M152 90 L224 90 L212 82 L164 82 Z"/>
        <rect x="168" y="90" width="40" height="13"/>
        <path d="M144 110 L232 110 L218 101 L158 101 Z"/>
        <rect x="164" y="110" width="48" height="24"/>
        <rect x="40" y="96" width="22" height="36"/>
        <rect x="70" y="84" width="16" height="48"/>
        <rect x="300" y="100" width="26" height="32"/>
        """,
    ),
    "barcelona": (
        ("#FCE2AA", "#F0A45E", "#BF563D"),
        "rgba(86, 32, 22, 0.78)",
        """
        <path d="M0 160 L0 130 L400 130 L400 160 Z"/>
        <path d="M150 130 L150 70 Q154 50 158 70 L158 130 Z"/>
        <path d="M168 130 L168 52 Q173 26 178 52 L178 130 Z"/>
        <path d="M222 130 L222 52 Q227 26 232 52 L232 130 Z"/>
        <path d="M242 130 L242 70 Q246 50 250 70 L250 130 Z"/>
        <path d="M192 130 L192 40 Q200 8 208 40 L208 130 Z"/>
        <rect x="150" y="104" width="100" height="26"/>
        <rect x="30" y="108" width="40" height="22"/>
        <rect x="320" y="104" width="44" height="26"/>
        """,
    ),
    "santorini": (
        ("#D3EAF7", "#92C4E4", "#3F7FB4"),
        "rgba(255, 255, 255, 0.95)",
        """
        <path d="M0 160 L0 120 Q120 104 230 118 Q320 128 400 112 L400 160 Z" fill="rgba(120, 80, 60, 0.55)"/>
        <rect x="70" y="108" width="40" height="26"/>
        <rect x="120" y="98" width="34" height="34"/>
        <rect x="164" y="112" width="44" height="24"/>
        <rect x="236" y="104" width="36" height="30"/>
        <rect x="282" y="114" width="40" height="22"/>
        <path d="M120 98 Q137 74 154 98 Z" fill="#2F6FB0"/>
        <path d="M236 104 Q254 82 272 104 Z" fill="#2F6FB0"/>
        <rect x="136" y="70" width="2" height="8"/>
        <path d="M0 160 L0 146 L400 146 L400 160 Z" fill="rgba(40, 90, 150, 0.6)"/>
        """,
    ),
    "new-york": (
        ("#DCE1EA", "#9CA9C2", "#4A5777"),
        "rgba(28, 34, 54, 0.82)",
        """
        <path d="M0 160 L0 120 L30 120 L30 96 L52 96 L52 112 L74 112 L74 84 L96 84 L96 118 L118 118 L118 92
                 L140 92 L140 70 L156 70 L156 104 L176 104 L176 60 L186 60 L188 36 L190 60 L200 60 L200 108
                 L222 108 L222 80 L246 80 L246 100 L266 100 L266 66 L290 66 L290 112 L312 112 L312 90
                 L334 90 L334 120 L360 120 L360 100 L384 100 L384 124 L400 124 L400 160 Z"/>
        """,
    ),
    "london": (
        ("#E6E1D8", "#B9B1A6", "#6B6560"),
        "rgba(38, 34, 36, 0.80)",
        """
        <path d="M0 160 L0 128 L400 128 L400 160 Z"/>
        <circle cx="300" cy="96" r="34" fill="none" stroke="rgba(38,34,36,0.8)" stroke-width="3"/>
        <path d="M300 96 L280 132 M300 96 L320 132" stroke="rgba(38,34,36,0.8)" stroke-width="3"/>
        <rect x="140" y="56" width="20" height="74"/>
        <path d="M140 56 L150 30 L160 56 Z"/>
        <rect x="160" y="100" width="70" height="30"/>
        <rect x="40" y="106" width="60" height="24"/>
        """,
    ),
    "default": (
        ("#F0DABA", "#CC9C70", "#7A4E3A"),
        "rgba(60, 34, 26, 0.75)",
        """
        <path d="M0 160 L0 120 L70 76 L120 108 L190 58 L260 110 L320 86 L400 124 L400 160 Z"/>
        """,
    ),
}

ALIASES = {
    "nyc": "new-york",
    "new york city": "new-york",
    "manhattan": "new-york",
    "thira": "santorini",
    "oia": "santorini",
}


def skyline_key(destination):
    text = str(destination or "").lower()
    for alias, key in ALIASES.items():
        if alias in text:
            return key
    for key in SKYLINES:
        if key != "default" and key.replace("-", " ") in text:
            return key
    return "default"


# Sky details per destination: (sun x, sun y, sun color, show clouds).
SKY_DETAILS = {
    "rome": (272, 62, "#FFF1D6", True),
    "paris": (120, 66, "#FFE9E4", True),
    "tokyo": (118, 60, "#FFE2D2", False),
    "barcelona": (276, 58, "#FFF4D2", True),
    "santorini": (276, 56, "#FFFFFF", True),
    "new-york": (266, 64, "#F4F1EA", True),
    "london": (122, 64, "#F7F2EA", True),
    "default": (262, 66, "#FFF3DE", True),
}

# Distant ridge drawn behind every skyline for depth.
FAR_RIDGE = (
    '<path d="M0 160 L0 112 Q50 96 100 106 T200 100 T300 104 T400 98 L400 160 Z" '
    'opacity="0.32"/>'
)

# The Voyamesh "mesh": a few connected nodes, echoing the logo.
MESH_NODES = [(212, 22), (240, 10), (270, 24), (300, 12), (252, 40), (292, 42)]
MESH_LINKS = [(0, 1), (1, 2), (2, 3), (1, 4), (2, 4), (2, 5), (4, 5), (3, 5)]


def _mesh_svg(opacity=0.5):
    lines = "".join(
        f'<line x1="{MESH_NODES[a][0]}" y1="{MESH_NODES[a][1]}" '
        f'x2="{MESH_NODES[b][0]}" y2="{MESH_NODES[b][1]}"/>'
        for a, b in MESH_LINKS
    )
    dots = "".join(
        f'<circle cx="{x}" cy="{y}" r="{2.6 if i != 2 else 3.6}"/>'
        for i, (x, y) in enumerate(MESH_NODES)
    )
    return (
        f'<g opacity="{opacity}" stroke="#FFFFFF" stroke-width="0.8" fill="#FFFFFF">'
        f"{lines}{dots}</g>"
    )


def _sky_svg(key):
    """
    Full-size layer behind the skyline: sun glow, clouds, birds, mesh.
    """

    sun_x, sun_y, sun_color, clouds = SKY_DETAILS.get(key, SKY_DETAILS["default"])
    gid = f"vmglow-{key}"

    parts = [
        f'<defs><radialGradient id="{gid}">'
        f'<stop offset="0%" stop-color="{sun_color}" stop-opacity="0.95"/>'
        f'<stop offset="35%" stop-color="{sun_color}" stop-opacity="0.45"/>'
        f'<stop offset="100%" stop-color="{sun_color}" stop-opacity="0"/>'
        "</radialGradient></defs>",
        f'<circle class="vm-sun-glow" cx="{sun_x}" cy="{sun_y}" r="70" fill="url(#{gid})"/>',
        f'<circle cx="{sun_x}" cy="{sun_y}" r="15" fill="{sun_color}" opacity="0.9"/>',
    ]

    if clouds:
        parts.append(
            '<g class="vm-clouds" fill="#FFFFFF" opacity="0.38">'
            '<ellipse cx="110" cy="58" rx="30" ry="6"/><ellipse cx="126" cy="53" rx="16" ry="7"/>'
            '<ellipse cx="320" cy="78" rx="26" ry="5"/><ellipse cx="333" cy="74" rx="12" ry="5"/>'
            "</g>"
        )

    parts.append(
        '<g class="vm-birds" fill="none" stroke="rgba(40,20,20,0.45)" stroke-width="1.2" stroke-linecap="round">'
        '<path d="M178 44 q4 -4 8 0 q4 -4 8 0"/><path d="M196 36 q3 -3 6 0 q3 -3 6 0"/>'
        "</g>"
    )

    parts.append(_mesh_svg())

    return (
        '<svg class="vm-sky" viewBox="0 0 400 160" preserveAspectRatio="xMidYMid slice" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        + "".join(parts)
        + "</svg>"
    )


def _skyline_svg(key, fit="slice"):
    _, fill, shapes = SKYLINES[key]
    # One line only: indented lines could be read as Markdown code blocks.
    shapes = " ".join(shapes.split())
    return (
        '<svg class="vm-skyline" viewBox="0 0 400 160" '
        'preserveAspectRatio="xMidYMax slice" xmlns="http://www.w3.org/2000/svg" '
        f'fill="{fill}" aria-hidden="true">{FAR_RIDGE}{shapes}</svg>'
    )


def _gradient(key):
    top, middle, bottom = SKYLINES[key][0]
    return f"linear-gradient(180deg, {top} 0%, {middle} 55%, {bottom} 100%)"


def cover_html(destination, height=150, show_label=False, radius=12):
    """
    HTML for a destination cover (photo if available, drawn otherwise).
    """

    city, country = split_destination(destination)
    photo = find_image(f"destinations/{slugify(city)}") if city else None
    label = ""

    if show_label and city:
        label = (
            '<div class="vm-cover-label">'
            f'<div class="vm-cover-city">{escape(city)}</div>'
            + (f'<div class="vm-cover-country">{escape(country)}</div>' if country else "")
            + "</div>"
        )

    if photo:
        return (
            f'<div class="vm-cover vm-cover-photo" style="height:{height}px;'
            f'border-radius:{radius}px;background-image:url(\'{photo}\');">{label}</div>'
        )

    key = skyline_key(destination)

    return (
        f'<div class="vm-cover" style="height:{height}px;border-radius:{radius}px;'
        f'background:{_gradient(key)};">{_sky_svg(key)}{_skyline_svg(key)}{label}</div>'
    )


def render_cover(destination, height=150, show_label=False):
    st.markdown(cover_html(destination, height, show_label), unsafe_allow_html=True)


# ============================================================
# HEADERS AND PILLS
# ============================================================

def page_header(title, subtitle=None, eyebrow=None):
    parts = []
    if eyebrow:
        parts.append(f'<div class="vm-eyebrow">{escape(eyebrow)}</div>')
    parts.append(f'<div class="vm-page-title">{escape(title)}</div>')
    if subtitle:
        parts.append(f'<div class="vm-page-subtitle">{escape(subtitle)}</div>')
    st.markdown("".join(parts), unsafe_allow_html=True)


def section_header(title, caption=None):
    html_text = f'<div class="vm-section-title">{escape(title)}</div>'
    if caption:
        html_text += f'<div class="vm-section-caption">{escape(caption)}</div>'
    st.markdown(html_text, unsafe_allow_html=True)


STATUS_TONES = {
    "draft": "draft",
    "planning": "planning",
    "planned": "planned",
    "booked": "planned",
    "confirmed": "planned",
    "completed": "success",
}


def pill_html(text, tone="neutral", icon=""):
    prefix = f"{icon} " if icon else ""
    return f'<span class="vm-pill vm-pill-{tone}">{prefix}{escape(text)}</span>'


def status_pill_html(status):
    status = str(status or "Planning")
    tone = STATUS_TONES.get(status.lower(), "neutral")
    icons = {"draft": "◔", "planning": "○", "planned": "✓"}
    return pill_html(status, tone, icons.get(status.lower(), ""))


# ============================================================
# STEPPER
# ============================================================

def stepper_html(labels, current):
    """
    Numbered progress steps with check marks for finished steps.
    `current` is 1-based.
    """

    parts = ['<div class="vm-stepper">']

    for index, label in enumerate(labels, start=1):

        if index < current:
            state, mark = "vm-step-done", "✓"
        elif index == current:
            state, mark = "vm-step-current", str(index)
        else:
            state, mark = "", str(index)

        if index > 1:
            line_state = "vm-step-line-done" if index <= current else ""
            parts.append(f'<div class="vm-step-line {line_state}"></div>')

        parts.append(
            f'<div class="vm-step {state}">'
            f'<div class="vm-step-dot">{mark}</div>'
            f'<div class="vm-step-label">{escape(label)}</div>'
            "</div>"
        )

    parts.append("</div>")

    return "".join(parts)


# ============================================================
# BRAND
# ============================================================

SLOGAN = "Every Part of Your Journey, Connected."


COURSE_LINE = "CMPSC 460 · Fall 2026"

BRAND_ICON_PATH = os.path.join(ASSET_FOLDER, "brand", "logo_icon.png")


def logo_img_html(variant="mark", css_class="vm-logo", alt="Voyamesh logo"):
    """
    <img> for a brand file in assets/brand/ (empty string if it is missing).
    Variants: mark (burgundy), mark_light (cream, for dark backgrounds),
    full_color, psu_abington.
    """

    names = {
        "mark": "logo_mark",
        "mark_light": "logo_mark_light",
        "full_color": "logo_full_color",
        "psu_abington": "psu_abington",
    }
    source = find_image(f"brand/{names.get(variant, variant)}")
    if not source:
        return ""
    return f'<img class="{css_class}" src="{source}" alt="{escape(alt)}">'


def page_icon():
    """
    Browser-tab icon: the logo if present, otherwise a symbol.
    """

    return BRAND_ICON_PATH if os.path.exists(BRAND_ICON_PATH) else "✦"


def brand_block_html():
    return (
        '<div class="vm-brand-block">'
        + logo_img_html("mark_light", "vm-brand-logo")
        + '<div class="vm-brand-name">VOYAMESH</div>'
        '<div class="vm-brand-sub">SYSTEMS</div>'
        f'<div class="vm-brand-slogan">{escape(SLOGAN)}</div>'
        "</div>"
    )


def campus_footer_html():
    """
    Penn State Abington logo and the course line (sidebar footer).
    """

    return (
        '<div class="vm-campus">'
        + logo_img_html("psu_abington", "vm-campus-logo", "Penn State Abington")
        + f'<div class="vm-campus-text">{escape(COURSE_LINE)}</div>'
        "</div>"
    )


# ============================================================
# TRAVEL ILLUSTRATIONS (line art in the brand colors)
# ============================================================

# A small plane pointing right, centred on (0, 0).
PLANE_SHAPE = (
    "M-9 -1.2 L5 -1.2 Q10 -1 11 0 Q10 1 5 1.2 L-9 1.2 Z "
    "M-1 -1.2 L-5 -9 L-2 -9 L4 -1.2 Z M-1 1.2 L-5 9 L-2 9 L4 1.2 Z "
    "M-9 -1.2 L-11 -5 L-9 -5 L-6 -1.2 Z M-9 1.2 L-11 5 L-9 5 L-6 1.2 Z"
)

# A map pin with its point at (0, 0).
PIN_SHAPE = "M0 0 C-7 -9 -7 -17 0 -17 C7 -17 7 -9 0 0 Z"


def _route_svg():
    """
    Dashed flight route with a plane and two pins, for the dark banner.
    """

    return (
        '<g class="vm-route-line" fill="none" stroke="#E8C27A" stroke-width="1.4" '
        'stroke-dasharray="4 5" opacity="0.8">'
        '<path d="M150 108 C200 66 250 104 312 58"/></g>'
        '<g class="vm-route-pin" fill="#5FB3B0"><path transform="translate(150 112) scale(0.8)" d="'
        + PIN_SHAPE + '"/><circle cx="150" cy="104" r="2.2" fill="#2B1B1E"/></g>'
        '<g class="vm-route-plane"><path transform="translate(316 55) rotate(-38) scale(0.75)" '
        'fill="#F6EFE3" d="' + PLANE_SHAPE + '"/></g>'
    )


ILLUSTRATIONS = {
    # Suitcase with straps and a travel sticker.
    "suitcase": (
        '<path class="vm-reveal" d="M20 112 C60 92 120 128 180 96" fill="none" style="stroke:var(--vm-teal)" '
        'stroke-width="2" stroke-dasharray="5 6" opacity="0.6"/>'
        '<rect class="vm-draw" pathLength="1" x="74" y="24" width="52" height="16" rx="8" fill="none" '
        'style="stroke:var(--vm-text-secondary)" stroke-width="4"/>'
        '<g class="vm-fill-in">'
        '<rect x="56" y="36" width="88" height="80" rx="12" style="fill:var(--vm-primary)"/>'
        '<rect x="76" y="36" width="8" height="80" style="fill:var(--vm-teal)"/>'
        '<rect x="116" y="36" width="8" height="80" style="fill:var(--vm-teal)"/>'
        '<circle cx="100" cy="76" r="11" style="fill:var(--vm-accent)"/>'
        '<path transform="translate(100 76) rotate(-30) scale(0.6)" d="' + PLANE_SHAPE + '" '
        'style="fill:var(--vm-primary)"/>'
        '<circle cx="70" cy="122" r="5" style="fill:var(--vm-text-secondary)"/>'
        '<circle cx="130" cy="122" r="5" style="fill:var(--vm-text-secondary)"/>'
        '</g>'
    ),
    # Folded map with a dashed route between two pins.
    "map": (
        '<path class="vm-draw" pathLength="1" '
        'd="M30 34 L76 22 L124 34 L170 22 L170 112 L124 124 L76 112 L30 124 Z" '
        'style="fill:var(--vm-surface);stroke:var(--vm-teal)" stroke-width="3" stroke-linejoin="round"/>'
        '<path class="vm-draw" pathLength="1" d="M76 22 L76 112 M124 34 L124 124" '
        'style="stroke:var(--vm-teal)" stroke-width="2" opacity="0.5"/>'
        '<path class="vm-reveal" d="M52 98 C80 60 110 104 146 56" fill="none" style="stroke:var(--vm-primary)" '
        'stroke-width="3" stroke-dasharray="6 6" stroke-linecap="round"/>'
        '<g class="vm-pin-drop">'
        '<path transform="translate(52 104)" d="' + PIN_SHAPE + '" style="fill:var(--vm-teal)"/>'
        '<circle cx="52" cy="92" r="3" style="fill:var(--vm-surface)"/></g>'
        '<g class="vm-pin-drop vm-pin-late">'
        '<path transform="translate(146 62)" d="' + PIN_SHAPE + '" style="fill:var(--vm-primary)"/>'
        '<circle cx="146" cy="50" r="3" style="fill:var(--vm-surface)"/></g>'
    ),
    # Compass with a burgundy and gold needle.
    "compass": (
        '<circle class="vm-draw" pathLength="1" cx="100" cy="70" r="48" '
        'style="fill:var(--vm-surface);stroke:var(--vm-teal)" stroke-width="4"/>'
        '<circle cx="100" cy="70" r="38" fill="none" style="stroke:var(--vm-teal)" '
        'stroke-width="1.5" stroke-dasharray="2 6" opacity="0.7"/>'
        '<g class="vm-needle">'
        '<path d="M100 30 L110 70 L100 70 Z" style="fill:var(--vm-primary)"/>'
        '<path d="M100 30 L90 70 L100 70 Z" style="fill:var(--vm-primary)" opacity="0.75"/>'
        '<path d="M100 110 L110 70 L100 70 Z" style="fill:var(--vm-accent)"/>'
        '<path d="M100 110 L90 70 L100 70 Z" style="fill:var(--vm-accent)" opacity="0.75"/>'
        '</g>'
        '<circle cx="100" cy="70" r="5" style="fill:var(--vm-text)"/>'
    ),
}


def illustration_svg(kind, width=170):
    art = ILLUSTRATIONS.get(kind, ILLUSTRATIONS["map"])
    return (
        f'<svg class="vm-illustration" width="{width}" viewBox="0 0 200 140" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{art}</svg>'
    )


def empty_state_html(kind, title, text=""):
    """
    A friendly empty state: an illustration with a short title and line.
    """

    body = f'<div class="vm-empty-title">{escape(title)}</div>'
    if text:
        body += f'<div class="vm-empty-text">{escape(text)}</div>'
    return (
        '<div class="vm-empty">'
        + illustration_svg(kind)
        + f'<div class="vm-empty-body">{body}</div></div>'
    )


def banner_html(title, subtitle=None, eyebrow=None):
    """
    A dark brand banner with the logo watermark and mesh lines,
    used at the top of tool pages (AI Assistant, My Trips).
    """

    mesh = (
        '<svg class="vm-banner-mesh" viewBox="0 0 400 160" preserveAspectRatio="xMaxYMid slice" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        + _mesh_svg(0.35)
        + '<g opacity="0.25" stroke="#FFFFFF" stroke-width="0.6" fill="none">'
        '<path d="M150 150 Q260 60 400 90"/><path d="M180 160 Q300 100 400 130"/></g>'
        + _route_svg()
        + "</svg>"
    )

    text = ""
    if eyebrow:
        text += f'<div class="vm-banner-eyebrow">{escape(eyebrow)}</div>'
    text += f'<div class="vm-banner-title">{escape(title)}</div>'
    if subtitle:
        text += f'<div class="vm-banner-subtitle">{escape(subtitle)}</div>'

    return (
        '<div class="vm-banner">'
        f"{mesh}"
        + logo_img_html("mark_light", "vm-banner-logo", "")
        + f'<div class="vm-banner-text">{text}</div>'
        "</div>"
    )


def render_banner(title, subtitle=None, eyebrow=None):
    st.markdown(banner_html(title, subtitle, eyebrow), unsafe_allow_html=True)


def user_chip_html(name, email):
    initial = (str(name or "T").strip()[:1] or "T").upper()
    return (
        '<div class="vm-user-chip">'
        f'<div class="vm-avatar">{escape(initial)}</div>'
        "<div>"
        f'<div class="vm-user-name">{escape(name)}</div>'
        f'<div class="vm-user-email">{escape(email)}</div>'
        "</div></div>"
    )


# Route the plane follows across the login hero (viewBox 0 0 600 600).
HERO_ROUTE = "M-20 470 C140 330 260 520 380 360 S560 160 640 120"


def _hero_flight_svg():
    """
    A dashed flight route across the login hero with a plane that
    flies along it (animated in CSS with offset-path).
    """

    return (
        '<svg class="vm-hero-flight" viewBox="0 0 600 600" preserveAspectRatio="xMidYMid slice" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        f'<path class="vm-hero-route" d="{HERO_ROUTE}" fill="none" stroke="#FFF7EA" '
        'stroke-width="2" stroke-dasharray="6 8" stroke-linecap="round" opacity="0.75"/>'
        f'<g class="vm-hero-plane" style="offset-path:path(\'{HERO_ROUTE}\')">'
        f'<path transform="scale(1.5)" fill="#7A1F2E" d="{PLANE_SHAPE}"/></g>'
        "</svg>"
    )


def login_hero_html():
    photo = find_image("login")

    features = (
        '<div class="vm-hero-features">'
        '<div class="vm-hero-feature"><b>Plan</b>Every part of your trip in one place.</div>'
        '<div class="vm-hero-feature"><b>Protect</b>Lock the plans that must not move.</div>'
        '<div class="vm-hero-feature"><b>Adapt</b>Preview how one change affects the rest.</div>'
        "</div>"
    )

    content = (
        '<div class="vm-hero-content">'
        + logo_img_html("mark", "vm-hero-logo")
        + '<div class="vm-hero-brand">VOYAMESH</div>'
        '<div class="vm-hero-sub">SYSTEMS</div>'
        f'<div class="vm-hero-slogan">{escape(SLOGAN)}</div>'
        f"{features}"
        "</div>"
    )

    if photo:
        return (
            f'<div class="vm-hero vm-hero-photo" style="background-image:url(\'{photo}\');">'
            f"{_hero_flight_svg()}{content}</div>"
        )

    return (
        f'<div class="vm-hero" style="background:{_gradient("rome")};">'
        f'<svg class="vm-hero-mesh" viewBox="200 0 120 60" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{_mesh_svg(0.75)}</svg>'
        f'{_skyline_svg("rome", fit="meet")}{_hero_flight_svg()}{content}'
        f'<div class="vm-hero-campus">{campus_footer_html()}</div></div>'
    )


# ============================================================
# CATEGORY COLORS
# ============================================================

CATEGORY_COLORS = {
    "food": "#C0703F",
    "history": "#8A5A3B",
    "museums": "#5B6B8C",
    "museum": "#5B6B8C",
    "art": "#8C4F7A",
    "nature": "#4F7A55",
    "architecture": "#7A6A4F",
    "sightseeing": "#7A6A4F",
    "shopping": "#B0577A",
    "nightlife": "#4B4A7A",
    "relaxation": "#4F8A8A",
    "local culture": "#A0603A",
    "adventure": "#3F7A7A",
    "family": "#B08A3F",
    "activity": "#7A1F2E",
    "transportation": "#6B6B6B",
    "flight": "#3E6A8A",
    "hotel": "#6A5A8A",
    "restaurant": "#C0703F",
    "reservation": "#6A5A8A",
}


def category_color(category):
    return CATEGORY_COLORS.get(str(category or "").strip().lower(), "#8A7F74")


# Simple line icons (24 x 24) for activity categories.
CATEGORY_ICONS = {
    "food": '<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M16 3c-2 2-2 6 0 8v10"/>',
    "restaurant": '<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M16 3c-2 2-2 6 0 8v10"/>',
    "history": '<path d="M3 21h18M5 21V10M9.5 21V10M14.5 21V10M19 21V10M2 10h20L12 3z"/>',
    "museums": '<rect x="3" y="4" width="18" height="14" rx="1"/><path d="M6 15l4-5 3 4 2-2 3 3"/><circle cx="16" cy="8" r="1.4"/>',
    "museum": '<rect x="3" y="4" width="18" height="14" rx="1"/><path d="M6 15l4-5 3 4 2-2 3 3"/><circle cx="16" cy="8" r="1.4"/>',
    "art": '<path d="M12 3a9 9 0 1 0 0 18c1.5 0 2-1 2-2s-1-1.5-1-2.5 1-1.5 2-1.5h2a4 4 0 0 0 4-4c0-4.4-4-8-9-8z"/><circle cx="7.5" cy="11" r="1"/><circle cx="10" cy="7" r="1"/><circle cx="15" cy="7.5" r="1"/>',
    "nature": '<path d="M12 21v-5M12 3l6 9h-3l4 5H5l4-5H6z"/>',
    "architecture": '<path d="M4 21V9l8-5 8 5v12M9 21v-6h6v6M2 21h20"/>',
    "sightseeing": '<rect x="3" y="7" width="18" height="13" rx="2"/><circle cx="12" cy="13.5" r="3.5"/><path d="M8 7l1.5-3h5L16 7"/>',
    "shopping": '<path d="M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2"/>',
    "nightlife": '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
    "relaxation": '<path d="M2 16c2 0 2-1.5 4-1.5S8 16 10 16s2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5M2 20c2 0 2-1.5 4-1.5S8 20 10 20s2-1.5 4-1.5 2 1.5 4 1.5 2-1.5 4-1.5"/><circle cx="12" cy="8" r="3.5"/>',
    "adventure": '<path d="M3 20l6-11 4 6 3-4 5 9z"/>',
    "local culture": '<path d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "family": '<circle cx="8" cy="7" r="2.5"/><circle cx="16" cy="7" r="2.5"/><path d="M3 20v-4a5 5 0 0 1 10 0M11 20v-4a5 5 0 0 1 10 0"/>',
}
DEFAULT_ICON = '<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6-4.5-4.2 6.1-.7z"/>'


def category_art_html(category, height=88):
    """
    A colored header band for an activity card: category icon plus a
    faint mesh, so every card has a picture without needing photos.
    """

    color = category_color(category)
    icon = CATEGORY_ICONS.get(str(category or "").strip().lower(), DEFAULT_ICON)
    return (
        f'<div class="vm-cat-art" style="height:{height}px;--cat:{color};">'
        '<svg class="vm-cat-mesh" viewBox="196 2 126 56" preserveAspectRatio="xMaxYMid meet" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        + _mesh_svg(0.4)
        + "</svg>"
        '<svg class="vm-cat-icon" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
        'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{icon}</svg>"
        "</div>"
    )


def category_chip_html(category):
    color = category_color(category)
    return (
        f'<span class="vm-chip" style="--chip:{color};">'
        f'<span class="vm-chip-dot"></span>{escape(category or "Other")}</span>'
    )


# ============================================================
# DONUT + LEGEND (budget)
# ============================================================

def donut_html(segments, total, center_value, center_label, size=190):
    """
    segments: [(label, value, color)], drawn as fractions of `total`.
    Whatever is left of `total` is shown as the empty track.
    """

    total = max(float(total or 0), sum(max(float(v), 0) for _, v, _ in segments), 1e-9)
    stops = []
    position = 0.0

    for _, value, color in segments:
        value = max(float(value), 0)
        if value <= 0:
            continue
        end = position + value / total * 100
        stops.append(f"{color} {position:.2f}% {end:.2f}%")
        position = end

    stops.append(f"var(--vm-accent-light) {position:.2f}% 100%")

    return (
        f'<div class="vm-donut" style="width:{size}px;height:{size}px;'
        f'background:conic-gradient({", ".join(stops)});">'
        '<div class="vm-donut-hole">'
        f'<div class="vm-donut-value">{escape(center_value)}</div>'
        f'<div class="vm-donut-label">{escape(center_label)}</div>'
        "</div></div>"
    )


def legend_html(rows):
    """
    rows: [(label, value_text, color)]
    """

    parts = ['<div class="vm-legend">']
    for label, value_text, color in rows:
        parts.append(
            '<div class="vm-legend-row">'
            f'<span class="vm-legend-swatch" style="background:{color};"></span>'
            f'<span class="vm-legend-label">{escape(label)}</span>'
            f'<span class="vm-legend-value">{escape(value_text)}</span>'
            "</div>"
        )
    parts.append("</div>")
    return "".join(parts)


# ============================================================
# DAY STRIP (overview)
# ============================================================

def day_strip_html(days):
    """
    days: [(weekday, day_number, count, has_protected)]
    """

    parts = ['<div class="vm-day-strip">']
    for weekday, number, count, protected in days:
        state = "vm-day-filled" if count else "vm-day-open"
        dots = "".join('<span class="vm-day-dot"></span>' for _ in range(min(count, 5)))
        lock = '<span class="vm-day-lock">🔒</span>' if protected else ""
        parts.append(
            f'<div class="vm-day {state}">'
            f'<div class="vm-day-weekday">{escape(weekday)}</div>'
            f'<div class="vm-day-number">{escape(number)}</div>'
            f'<div class="vm-day-dots">{dots or "<span class=vm-day-open-text>open</span>"}</div>'
            f"{lock}</div>"
        )
    parts.append("</div>")
    return "".join(parts)


def time_block_html(start, end, color="#7A1F2E"):
    return (
        f'<div class="vm-time" style="--accent:{color};">'
        f'<div class="vm-time-start">{escape(start or "Anytime")}</div>'
        + (f'<div class="vm-time-end">{escape(end)}</div>' if end else "")
        + "</div>"
    )
