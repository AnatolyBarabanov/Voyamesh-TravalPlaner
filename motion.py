"""
Voyamesh motion layer.

A small script, added once to the page, that gives the interface
motion Streamlit cannot do with CSS alone:

  - numbers count up in the stat cards
  - destination covers tilt toward the pointer, with a glare
  - bordered cards get a soft spotlight that follows the pointer
  - cards further down the page fade up as they scroll into view
  - pages and trip tabs slide in when you switch between them
  - buttons show a ripple where you click
  - a celebration burst (planes and confetti) after big moments:
    a trip created, an activity added, a change applied

Safety rules the script follows, because Streamlit (React) owns the page:
  - it never adds, removes or reorders Streamlit's own elements;
  - it only sets data-* attributes and CSS variables on them,
    changes the text of an existing number, or draws in its own
    overlay layer outside the app;
  - it never moves anything that contains the floating assistant;
  - it does nothing when Animations is switched off in the sidebar.

Visual only: if the script fails to load, the app works exactly the same.
"""

import json

import streamlit as st

try:
    import streamlit.components.v1 as components
except Exception:  # pragma: no cover - test stubs without components
    components = None


BURST_KEY = "vm_motion_burst"
BURST_COUNT_KEY = "vm_motion_burst_count"
ANIMATIONS_KEY = "vm_animations"

# Bump when MOTION_JS changes, so an open page loads the new version.
MOTION_VERSION = "13"


# ============================================================
# THE SCRIPT (runs in the main page, not in the iframe)
# ============================================================

MOTION_JS = r"""
function vmMotionInstall(window, document) {
  // Use the main page's timers and observers, even when this code
  // runs inside the hidden iframe (a hidden frame's own are paused).
  var requestAnimationFrame = window.requestAnimationFrame.bind(window);
  var setTimeout = window.setTimeout.bind(window);
  var getComputedStyle = window.getComputedStyle.bind(window);
  var performance = window.performance;
  var IntersectionObserver = window.IntersectionObserver;
  var MutationObserver = window.MutationObserver;
  var Path2D = window.Path2D;
  var NodeFilter = window.NodeFilter;

  var old = window.__vmMotion;
  if (old && old.version === "__VERSION__" && old.realm === "page") return old;
  if (old) {                      // an older copy: switch it off first
    (old.listeners || []).forEach(function (l) {
      try { l[0].removeEventListener(l[1], l[2], l[3]); } catch (e) {}
    });
    try { old.observer.disconnect(); } catch (e) {}
    try { old.io.disconnect(); } catch (e) {}
  }

  var doc = document;
  var M = window.__vmMotion = {
    version: "__VERSION__", realm: "page", view: null, enabled: true,
    burstSeen: null, listeners: []
  };
  var still = function () { return !M.enabled; };
  function on(target, type, fn, opts) {
    target.addEventListener(type, fn, opts);
    M.listeners.push([target, type, fn, opts]);
  }

  var FAB = ".st-key-vm_ai_fab";
  var holdsFab = function (el) { return el.matches(FAB) || !!el.querySelector(FAB); };

  // ---------- overlay layer (outside the React tree) ----------
  var layer = doc.getElementById("vm-motion-layer");
  if (!layer) {
    layer = doc.createElement("div");
    layer.id = "vm-motion-layer";
    layer.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:999990;overflow:hidden";
    doc.body.appendChild(layer);
  }

  // ---------- 1. count-up numbers ----------
  var NUM = /^([^\d-]*)(-?[\d,]*\.?\d+)([\s\S]*)$/;
  var shown = new WeakMap();      // text node -> number it ends on
  var wrote = new WeakMap();      // text node -> text we last wrote
  var runs = new WeakMap();       // text node -> current animation token

  function parse(text) {
    var m = NUM.exec(String(text).trim());
    if (!m) return null;
    var raw = m[2];
    return {
      pre: m[1], post: m[3],
      value: parseFloat(raw.replace(/,/g, "")),
      decimals: (raw.split(".")[1] || "").length,
      commas: raw.indexOf(",") >= 0
    };
  }

  function format(p, v) {
    var t = v.toFixed(p.decimals);
    if (p.commas) {
      var parts = t.split(".");
      t = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (parts[1] !== undefined ? "." + parts[1] : "");
    }
    return p.pre + t + p.post;
  }

  function countUp(node, from) {
    var finalText = node.nodeValue;
    var p = parse(finalText);
    if (!p || isNaN(p.value)) return;
    shown.set(node, p.value);
    if (still() || from === p.value) return;
    var token = {};
    runs.set(node, token);
    var start = performance.now(), duration = 900;
    function frame(now) {
      if (runs.get(node) !== token) return;          // a newer value took over
      var k = Math.min(1, (now - start) / duration);
      var eased = 1 - Math.pow(1 - k, 3);
      var text = k < 1 ? format(p, from + (p.value - from) * eased) : finalText;
      wrote.set(node, text);
      node.nodeValue = text;
      if (k < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  function numberNode(el) {
    var walker = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    var n;
    while ((n = walker.nextNode())) { if (/\d/.test(n.nodeValue)) return n; }
    return null;
  }

  function scanNumbers(root) {
    root.querySelectorAll('[data-testid="stMetricValue"], .vm-count').forEach(function (el) {
      var node = numberNode(el);
      if (node && !shown.has(node)) countUp(node, 0);
    });
  }

  // ---------- 2. tilt + glare on covers ----------
  function onMove(e) {
    if (still()) return;
    var cover = e.target.closest && e.target.closest(".vm-cover");
    if (cover) {
      var r = cover.getBoundingClientRect();
      var x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      cover.style.setProperty("--vm-ry", ((x - 0.5) * 10).toFixed(2) + "deg");
      cover.style.setProperty("--vm-rx", ((0.5 - y) * 8).toFixed(2) + "deg");
      cover.style.setProperty("--vm-gx", (x * 100).toFixed(1) + "%");
      cover.style.setProperty("--vm-gy", (y * 100).toFixed(1) + "%");
      cover.setAttribute("data-vm-tilt", "on");
    }
    var card = spotCard(e.target);
    if (card) {
      var c = card.getBoundingClientRect();
      card.style.setProperty("--vm-mx", (e.clientX - c.left) + "px");
      card.style.setProperty("--vm-my", (e.clientY - c.top) + "px");
      card.setAttribute("data-vm-spot", "on");
    }
  }

  function onOut(e) {
    var cover = e.target.closest && e.target.closest(".vm-cover");
    if (cover && !cover.contains(e.relatedTarget)) {
      cover.style.setProperty("--vm-rx", "0deg");
      cover.style.setProperty("--vm-ry", "0deg");
      cover.removeAttribute("data-vm-tilt");
    }
    var card = spotCard(e.target);
    if (card && !card.contains(e.relatedTarget)) card.removeAttribute("data-vm-spot");
  }

  // ---------- 3. spotlight cards: Streamlit containers with a border ----------
  var bordered = new WeakMap();
  function isBordered(el) {
    if (bordered.has(el)) return bordered.get(el);
    var cs = getComputedStyle(el);
    var yes = parseFloat(cs.borderTopWidth) > 0 && cs.borderTopStyle !== "none" && !holdsFab(el);
    bordered.set(el, yes);
    return yes;
  }
  var CARD_SEL = '[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stVerticalBlock"], [data-testid="stExpander"]';
  function spotCard(target) {
    var el = target && target.closest ? target.closest(CARD_SEL) : null;
    while (el) {
      if (el.closest('[data-testid="stSidebar"]')) return null;
      if (isBordered(el)) return el;
      el = el.parentElement ? el.parentElement.closest(CARD_SEL) : null;
    }
    return null;
  }

  // ---------- 4. scroll reveal ----------
  var seen = new WeakSet();
  var io = M.io = IntersectionObserver ? new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.setAttribute("data-vm-reveal", "in"); io.unobserve(en.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 }) : null;

  function scanReveal(root) {
    if (!io) return;
    var main = root.querySelector('[data-testid="stMain"]') || root;
    var items = main.querySelectorAll('.vm-cover, .vm-empty, [data-testid="stMetric"], ' + CARD_SEL);
    items.forEach(function (el) {
      if (seen.has(el)) return;
      seen.add(el);
      if (el.closest('[data-vm-reveal]') && el.closest('[data-vm-reveal]') !== el) return; // parent reveals it
      if (!el.matches(".vm-cover, .vm-empty, [data-testid=\"stMetric\"]") && !isBordered(el)) return;
      if (holdsFab(el) || still()) return;
      var r = el.getBoundingClientRect();
      if (r.top > window.innerHeight) {          // only things below the fold
        el.setAttribute("data-vm-reveal", "pending");
        io.observe(el);
      }
    });
  }

  // Fast scrolling can jump past a card without it ever "intersecting":
  // reveal anything that is already above the bottom of the screen.
  var catchUp = false;
  on(doc, "scroll", function () {
    if (catchUp) return;
    catchUp = true;
    setTimeout(function () {
      catchUp = false;
      doc.querySelectorAll('[data-vm-reveal="pending"]').forEach(function (el) {
        if (el.getBoundingClientRect().top < window.innerHeight) {
          el.setAttribute("data-vm-reveal", "in");
          if (io) io.unobserve(el);
        }
      });
    }, 120);
  }, { capture: true, passive: true });

  // ---------- 5. page and tab transitions ----------
  function setView(view) {
    var before = M.view;
    M.view = view;
    if (before === null || before === view || still()) return;
    setTimeout(function () {
      var blocks = doc.querySelectorAll('[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > *');
      var i = 0;
      blocks.forEach(function (el) {
        if (holdsFab(el) || el.offsetHeight === 0) return;
        el.animate(
          [{ opacity: 0, translate: "0 14px" }, { opacity: 1, translate: "0 0" }],
          { duration: 480, delay: Math.min(i++, 6) * 45, easing: "cubic-bezier(0.22, 1, 0.36, 1)", fill: "backwards" }
        );
      });
    }, 30);
  }

  // ---------- 6. click ripple ----------
  on(doc, "pointerdown", function (e) {
    if (still()) return;
    var btn = e.target.closest && e.target.closest('button[kind], [data-testid^="stBaseButton"]');
    if (!btn || btn.disabled) return;
    var r = btn.getBoundingClientRect();
    var cs = getComputedStyle(btn);
    var box = doc.createElement("div");
    box.style.cssText = "position:fixed;overflow:hidden;left:" + r.left + "px;top:" + r.top + "px;width:" + r.width +
      "px;height:" + r.height + "px;border-radius:" + cs.borderRadius;
    var size = Math.max(r.width, r.height) * 2.2;
    var dot = doc.createElement("div");
    var primary = /primary/.test(btn.getAttribute("kind") || btn.getAttribute("data-testid") || "");
    dot.style.cssText = "position:absolute;border-radius:50%;width:" + size + "px;height:" + size + "px;left:" +
      (e.clientX - r.left - size / 2) + "px;top:" + (e.clientY - r.top - size / 2) + "px;background:" +
      (primary ? "rgba(255,255,255,0.35)" : "rgba(122,31,46,0.16)");
    box.appendChild(dot);
    layer.appendChild(box);
    dot.animate([{ transform: "scale(0)", opacity: 1 }, { transform: "scale(1)", opacity: 0 }],
      { duration: 650, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }).onfinish = function () { box.remove(); };
  }, true);

  // ---------- 7. celebration burst ----------
  var PLANE = new Path2D("M-9 -1.2 L5 -1.2 Q10 -1 11 0 Q10 1 5 1.2 L-9 1.2 Z M-1 -1.2 L-5 -9 L-2 -9 L4 -1.2 Z M-1 1.2 L-5 9 L-2 9 L4 1.2 Z M-9 -1.2 L-11 -5 L-9 -5 L-6 -1.2 Z M-9 1.2 L-11 5 L-9 5 L-6 1.2 Z");
  var COLORS = ["#7A1F2E", "#1F6F73", "#E8C27A", "#B4485D", "#5FB3B0", "#F6EFE3"];

  M.burst = function () {
    if (still()) return;
    var canvas = doc.createElement("canvas");
    var dpr = window.devicePixelRatio || 1;
    var W = window.innerWidth, H = window.innerHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    canvas.style.cssText = "position:fixed;inset:0;width:100%;height:100%";
    layer.appendChild(canvas);
    var ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    var ox = W / 2, oy = H * 0.42, parts = [];
    for (var i = 0; i < 90; i++) {
      var a = Math.random() * Math.PI * 2, s = 4 + Math.random() * 9;
      parts.push({ x: ox, y: oy, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 4, r: Math.random() * 6,
        vr: (Math.random() - 0.5) * 0.3, w: 5 + Math.random() * 6, h: 3 + Math.random() * 4,
        c: COLORS[i % COLORS.length], plane: false });
    }
    for (var j = 0; j < 5; j++) {
      var ang = -Math.PI / 2 + (j - 2) * 0.45;
      parts.push({ x: ox, y: oy, vx: Math.cos(ang) * 9, vy: Math.sin(ang) * 9, r: ang, vr: 0,
        c: j % 2 ? "#1F6F73" : "#7A1F2E", plane: true });
    }
    var start = performance.now();
    function frame(now) {
      var t = (now - start) / 1000;
      ctx.clearRect(0, 0, W, H);
      ctx.globalAlpha = Math.max(0, 1 - Math.max(0, t - 1.1) / 0.7);
      parts.forEach(function (p) {
        p.x += p.vx; p.y += p.vy;
        if (p.plane) { p.vx *= 1.01; p.vy *= 1.01; }
        else { p.vx *= 0.97; p.vy = p.vy * 0.97 + 0.35; p.r += p.vr; }
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.r); ctx.fillStyle = p.c;
        if (p.plane) { ctx.scale(1.6, 1.6); ctx.fill(PLANE); }
        else ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
        ctx.restore();
      });
      if (t < 1.8) requestAnimationFrame(frame); else canvas.remove();
    }
    requestAnimationFrame(frame);
  };

  // ---------- wiring ----------
  on(doc, "pointermove", onMove, { passive: true });
  on(doc, "pointerout", onOut, { passive: true });

  // ---------- state from Python: "view|on|burst" in a hidden div ----------
  function readState() {
    var el = doc.querySelector(".vm-motion-state");
    if (!el) return;
    var parts = (el.textContent || "").trim().split("|");
    if (parts.length < 3) return;
    M.enabled = parts[1] === "1";
    if (!M.enabled) {
      doc.querySelectorAll('[data-vm-reveal="pending"]').forEach(function (x) {
        x.setAttribute("data-vm-reveal", "in");
      });
    }
    if (parts[0] !== M.view) setView(parts[0]);
    var burst = parts[2];
    if (burst !== "0" && burst !== M.burstSeen) M.burst();
    M.burstSeen = burst;
  }

  var queued = false;
  function scan() {
    queued = false;
    try { readState(); scanNumbers(doc); scanReveal(doc); } catch (err) { /* visual only */ }
  }
  M.observer = new MutationObserver(function (records) {
    records.forEach(function (rec) {
      var n = rec.target;
      if (rec.type === "characterData" && shown.has(n) && n.nodeValue !== wrote.get(n)) {
        countUp(n, shown.get(n));
      }
    });
    if (!queued) { queued = true; requestAnimationFrame(scan); }
  });
  M.observer.observe(doc.body, { childList: true, subtree: true, characterData: true });
  scan();
  if (window.console) window.console.info("[Voyamesh] animations ready");
  return M;
}
"""


# ============================================================
# PYTHON SIDE
# ============================================================

def celebrate():
    """
    Ask for a celebration burst on the next page render
    (call it right before st.rerun() or a page switch).
    """

    st.session_state[BURST_KEY] = True
    st.session_state[BURST_COUNT_KEY] = st.session_state.get(BURST_COUNT_KEY, 0) + 1


def host_html():
    """
    The hidden iframe's page. It stays the same on every run, so the
    iframe is not reloaded: Python talks to the script through
    state_html() instead.

    It first tries to add the script to the main page. If the page does
    not allow that, it runs the same code from inside the iframe, aimed
    at the main page (same origin, so it has access).
    """

    code = MOTION_JS.replace("__VERSION__", MOTION_VERSION)
    page_code = code + "\nvmMotionInstall(window, document);\n"

    return (
        "<!doctype html><html><body><script>\n"
        f"{code}\n"
        "(function () {\n"
        "  var P, D;\n"
        "  try { P = window.parent; D = P.document; } catch (e) {\n"
        "    console.warn('[Voyamesh] animations need same-origin access', e); return;\n"
        "  }\n"
        f"  var V = {json.dumps(MOTION_VERSION)};\n"
        "  var ok = function () { return P.__vmMotion && P.__vmMotion.version === V; };\n"
        "  if (!ok() || P.__vmMotion.realm !== 'page') {\n"
        "    try {\n"
        "      var s = D.createElement('script');\n"
        f"      s.textContent = {json.dumps(page_code)};\n"
        "      D.head.appendChild(s);\n"
        "    } catch (e) {}\n"
        "  }\n"
        "  if (!ok() || P.__vmMotion.realm !== 'page') {\n"
        "    try {\n"
        "      vmMotionInstall(P, D).realm = 'iframe';\n"
        "    } catch (e) { console.warn('[Voyamesh] animations could not start', e); }\n"
        "  }\n"
        "})();\n"
        "</script></body></html>"
    )


def state_html(view, enabled=True, burst_nonce=0):
    """
    Hidden "view|on|burst" text the script reads after every run.
    """

    from html import escape

    view = str(view).replace("|", "/")
    return (
        f'<div class="vm-motion-state">{escape(view)}|{1 if enabled else 0}|{int(burst_nonce)}</div>'
    )


def _draw_host(page):
    """
    Put the script page in an invisible iframe. Newer Streamlit has
    st.iframe (st.components.v1.html is deprecated there); older
    versions only have components.html.
    """

    if hasattr(st, "iframe"):
        try:
            st.iframe(page, height=1, tab_index=-1, alt="Voyamesh animations")
        except TypeError:
            st.iframe(page, height=1)
    elif components is not None:
        components.html(page, height=0)


def animations_on():
    return bool(st.session_state.get(ANIMATIONS_KEY, True))


def render_motion(view):
    """
    Draw the (invisible) motion host. Call once per run, at the end.
    """

    burst = bool(st.session_state.pop(BURST_KEY, False))
    nonce = st.session_state.get(BURST_COUNT_KEY, 0) if burst else 0

    try:
        with st.container(key="vm_motion_host"):
            st.markdown(state_html(view, animations_on(), nonce), unsafe_allow_html=True)
            _draw_host(host_html())
    except Exception:
        pass


# ============================================================
# PLANE LOADER (replaces st.spinner for the AI features)
# ============================================================

def loader_html(text="Working"):
    """
    A small globe with a plane circling it, and the message.
    """

    from html import escape

    return (
        '<div class="vm-loader" role="status">'
        '<svg class="vm-loader-art" viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">'
        '<circle cx="32" cy="32" r="15" fill="none" style="stroke:var(--vm-teal)" stroke-width="2"/>'
        '<ellipse cx="32" cy="32" rx="7" ry="15" fill="none" style="stroke:var(--vm-teal)" '
        'stroke-width="1.2" opacity="0.6"/>'
        '<path d="M17 32 H47" style="stroke:var(--vm-teal)" stroke-width="1.2" opacity="0.6"/>'
        '<g class="vm-loader-orbit">'
        '<circle cx="32" cy="32" r="25" fill="none" style="stroke:var(--vm-primary)" stroke-width="1.4" '
        'stroke-dasharray="3 5" opacity="0.45"/>'
        '<path transform="translate(32 7) scale(0.75)" style="fill:var(--vm-primary)" '
        'd="M-9 -1.2 L5 -1.2 Q10 -1 11 0 Q10 1 5 1.2 L-9 1.2 Z M-1 -1.2 L-5 -9 L-2 -9 L4 -1.2 Z '
        'M-1 1.2 L-5 9 L-2 9 L4 1.2 Z M-9 -1.2 L-11 -5 L-9 -5 L-6 -1.2 Z M-9 1.2 L-11 5 L-9 5 L-6 1.2 Z"/>'
        "</g></svg>"
        f'<div class="vm-loader-text">{escape(str(text))}'
        '<span class="vm-loader-dots"><i>.</i><i>.</i><i>.</i></span></div>'
        "</div>"
    )


class plane_loader:
    """
    Use like st.spinner:

        with plane_loader("Thinking"):
            answer = slow_call()
    """

    def __init__(self, text="Working"):
        self.text = text
        self.slot = None

    def __enter__(self):
        try:
            self.slot = st.empty()
            self.slot.markdown(loader_html(self.text), unsafe_allow_html=True)
        except Exception:
            self.slot = None
        return self

    def __exit__(self, exc_type, exc, tb):
        if self.slot is not None:
            try:
                self.slot.empty()
            except Exception:
                pass
        return False
