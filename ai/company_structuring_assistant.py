"""
Voyamesh AI #1 — Company Structuring Assistant
=============================================

Supports the organization and planning of Voyamesh Systems (Step 5).
It has two modes:

    Feature Plan   "Add protected itinerary plans."
                   -> purpose, affected components, responsible
                      departments, implementation steps, testing,
                      risks, and programming paradigms involved.

    Organization   "Who should own testing of the DSL Racket Builder?"
                   -> responsible departments and responsibilities,
                      collaboration, AI agents, human review, next steps.

Flow:

    Request -> AI provider (or offline planner) -> JSON
            -> schema validation against real department / component
               names -> structured preview -> CEO / Software Architect
               approves or rejects -> saved to the AI activity log

The assistant only suggests. It never changes code or company data.
"""

import json
import re
from dataclasses import dataclass, field
from typing import List

from ai.ai_provider import AIProviderError, get_provider, strip_code_fences
from ai.company_knowledge import (
    AI_AGENTS,
    ALWAYS_TEST,
    CEO,
    COLLABORATIONS,
    COMPONENTS,
    DEPARTMENTS,
    PARADIGMS,
)


# ============================================================
# CONSTANTS
# ============================================================

FEATURE_MODE = "feature"
ORGANIZATION_MODE = "organization"

MODES = {
    FEATURE_MODE: "Feature Plan",
    ORGANIZATION_MODE: "Company Organization",
}

MAX_REQUEST_LENGTH = 1500
MAX_LIST_ITEMS = 10
MAX_TEXT_LENGTH = 400

STOP_WORDS = set(
    "a an the and or of to for in on with by from as at is are be it this "
    "that these those we our us i my me you your should would could can "
    "will do does how what who which when where why into about new add "
    "make need needs want also more most some any all each per than then "
    "work works working department departments voyamesh company".split()
)


# ============================================================
# RESULT
# ============================================================

@dataclass
class StructuringResult:
    mode: str
    request: str
    source: str             # "AI", "Offline planner", "Offline fallback"
    provider: str
    plan: dict = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    notices: List[str] = field(default_factory=list)
    raw_ai_output: str = ""

    @property
    def ok(self):
        return bool(self.plan)


# ============================================================
# TEXT HELPERS
# ============================================================

def _stem(word):
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def _words(text):
    return {
        _stem(word)
        for word in re.findall(r"[a-z][a-z&']+", str(text).lower())
        if word not in STOP_WORDS and len(word) > 1
    }


def _clean_text(value, limit=MAX_TEXT_LENGTH):
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text[:limit]


def _clean_list(value, limit=MAX_LIST_ITEMS):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        text = _clean_text(item)
        if text and text not in items:
            items.append(text)
    return items[:limit]


def _feature_title(request):
    text = _clean_text(request, 120).rstrip(".!?")
    text = re.sub(
        r"^(please\s+)?(add|implement|create|build|make|support|develop|let users|allow users to)\s+",
        "",
        text,
        flags=re.IGNORECASE,
    )
    if not text:
        return "New Feature"
    title = " ".join(
        word if word.isupper() else word.capitalize()
        for word in text.split()
    )
    return title[:80]


def _match_name(name, known):
    """
    Match an AI-provided name to a known name, ignoring case,
    the word 'Department', and punctuation.
    """

    def key(text):
        text = re.sub(r"\bdepartment\b", "", str(text).lower())
        return re.sub(r"[^a-z]", "", text)

    target = key(name)
    for candidate in known:
        if key(candidate) == target:
            return candidate
    return None


# ============================================================
# OFFLINE FEATURE PLANNER
# ============================================================

def _matched_components(request):
    text = " " + str(request).lower() + " "
    scores = []
    for name, info in COMPONENTS.items():
        hits = sum(1 for keyword in info["keywords"] if keyword in text)
        if hits:
            scores.append((hits, name))
    scores.sort(key=lambda pair: -pair[0])
    names = [name for _, name in scores[:6]]
    if not names:
        names = ["Interface & Styles", "Database (SQLite)"]
    return names


COMPONENT_ORDER = list(COMPONENTS)


def offline_feature_plan(request):
    feature = _feature_title(request)
    components = sorted(_matched_components(request), key=COMPONENT_ORDER.index)

    departments = []
    owners = []
    for name in components:
        owner = COMPONENTS[name]["owner"]
        if owner not in owners:
            owners.append(owner)

    uses_ai = "AI Services" in components
    uses_racket = any(
        COMPONENTS[name]["paradigm"] == "Functional (Racket)" for name in components
    )

    for owner in owners:
        role = {
            "General Software Development": "Builds and integrates the feature in the web application.",
            "Racket Development": "Updates the Racket code and DSLs involved.",
            "AI": "Builds the AI-assisted part behind the provider layer.",
        }.get(owner, "Contributes to the feature.")
        departments.append({"department": owner, "role": role})

    departments.append({
        "department": "Quality Assurance",
        "role": "Tests the feature, its edge cases, and how it works with connected parts.",
    })

    if uses_ai or uses_racket:
        departments.append({
            "department": "Paradigm Auditing",
            "role": "Reviews the functional / AI-assisted work and records the review.",
        })

    quoted = f"\u201c{feature}\u201d"
    steps = [COMPONENTS[name]["step"].format(feature=quoted) for name in components]
    steps.append("Demo the feature to the CEO / Software Architect for approval before merging.")

    testing = [COMPONENTS[name]["test"] for name in components]
    testing.append(ALWAYS_TEST)

    risks = []
    for name in components:
        risk = COMPONENTS[name]["risk"]
        if risk not in risks:
            risks.append(risk)

    paradigms = []
    for name in components:
        paradigm = COMPONENTS[name]["paradigm"]
        if paradigm not in paradigms:
            paradigms.append(paradigm)

    return {
        "feature": feature,
        "purpose": (
            f"Add {quoted} to Voyamesh as a connected part of the trip, "
            "following the Voyamesh flow: analyze, preview, approve, apply."
        ),
        "affected_components": components,
        "departments": departments,
        "implementation_steps": steps,
        "testing": testing,
        "risks": risks,
        "paradigms": [p for p in PARADIGMS if p in paradigms],
    }


# ============================================================
# OFFLINE ORGANIZATION PLANNER
# ============================================================

def offline_organization_plan(request):
    request_words = _words(request)

    # Light synonyms so short questions still match.
    synonyms = {
        "test": {"test", "bug", "qa", "quality"},
        "dsl": {"dsl", "racket", "language", "functional"},
        "ai": {"ai", "assistant", "agent", "builder", "model", "personalization"},
        "document": {"documentation", "doc", "document", "record", "report"},
        "market": {"marketing", "brand", "customer", "user", "feedback", "launch"},
        "research": {"research", "technology", "technologie", "api"},
        "schedule": {"schedule", "deadline", "meeting", "timeline"},
    }
    expanded = set(request_words)
    for group in synonyms.values():
        if request_words & group:
            expanded |= group

    scored = []
    for department, duties in DEPARTMENTS.items():
        duty_scores = []
        for duty in duties:
            duty_words = _words(duty)
            overlap = (
                2 * len(request_words & duty_words)
                + len((expanded - request_words) & duty_words)
            )
            if overlap:
                duty_scores.append((overlap, duty))
        name_bonus = 3 if _words(department) & expanded else 0
        duty_scores.sort(key=lambda pair: -pair[0])
        top = [score for score, _ in duty_scores[:3]]
        total = (2 * top[0] + sum(top) if top else 0) + name_bonus
        if total:
            scored.append((total, department, [duty for _, duty in duty_scores[:3]]))

    scored.sort(key=lambda item: -item[0])
    chosen = scored[:4]

    if not chosen:
        chosen = [(0, "Administrative", DEPARTMENTS["Administrative"][:3])]

    departments = []
    for _, name, duties in chosen:
        departments.append({
            "department": name,
            "responsibilities": duties or DEPARTMENTS[name][:2],
        })

    names = {entry["department"] for entry in departments}

    collaboration = [
        f"{a} ↔ {b}: {text}"
        for a, b, text in COLLABORATIONS
        if a in names and b in names
    ]

    agents = []
    if names & {"Racket Development", "Paradigm Auditing"} or "dsl" in str(request).lower():
        agents.append("DSL Racket Builder")
    if names & {"Administrative"} or {"plan", "planning", "organize", "structure"} & request_words:
        agents.append("Company Structuring Assistant")

    lead = departments[0]["department"]

    return {
        "topic": _clean_text(request, 120).rstrip("?.!") or "Company organization",
        "summary": (
            f"{lead} should lead this work"
            + (
                ", supported by " + ", ".join(d["department"] for d in departments[1:])
                if len(departments) > 1 else ""
            )
            + ". Assignments follow the Step 5 organizational structure."
        ),
        "departments": departments,
        "collaboration": collaboration,
        "ai_agents": agents,
        "human_review": (
            f"The {CEO} reviews these suggestions and makes the final "
            "organizational decision."
        ),
        "next_steps": [
            f"{lead} drafts a short plan with owners and a deadline.",
            "Administrative adds the deadline to the project schedule.",
            f"{CEO} approves or adjusts the assignment.",
        ],
    }


# ============================================================
# AI PROMPTS
# ============================================================

def _department_block():
    return "\n".join(
        f"- {name}: " + " ".join(duties[:4])
        for name, duties in DEPARTMENTS.items()
    )


def _component_block():
    return "\n".join(
        f"- {name} ({', '.join(info['files'])})"
        for name, info in COMPONENTS.items()
    )


def build_system_prompt(mode):
    shared = (
        "You are the Company Structuring Assistant for Voyamesh Systems, a "
        "travel-planning software company. Its product is a Streamlit web app "
        "with Python services, SQLite, a Racket recommendation engine, and two "
        "Racket DSLs (Trip Preference DSL, Itinerary Rules DSL). The core rule "
        "of the product: analyze -> preview -> user approves -> apply; "
        "protected plans are never changed automatically.\n\n"
        f"Departments (all report to the {CEO}):\n{_department_block()}\n\n"
        "Supporting AI agents: Company Structuring Assistant, DSL Racket Builder.\n"
        f"Programming paradigms: {', '.join(PARADIGMS)}.\n\n"
        "Respond with ONE JSON object only. No markdown fences, no prose. "
        "Use department and component names exactly as listed."
    )

    if mode == FEATURE_MODE:
        return shared + (
            f"\n\nApplication components:\n{_component_block()}\n\n"
            "JSON keys:\n"
            '{"feature": str, "purpose": str, '
            '"affected_components": [component names], '
            '"departments": [{"department": name, "role": str}], '
            '"implementation_steps": [str], "testing": [str], '
            '"risks": [str], "paradigms": [paradigm names]}\n'
            "Keep steps concrete and specific to the listed files."
        )

    return shared + (
        "\n\nJSON keys:\n"
        '{"topic": str, "summary": str, '
        '"departments": [{"department": name, "responsibilities": [str]}], '
        '"collaboration": [str], "ai_agents": [agent names], '
        '"human_review": str, "next_steps": [str]}'
    )


# ============================================================
# PARSE + VALIDATE AI OUTPUT
# ============================================================

class PlanFormatError(Exception):
    pass


def extract_json_object(text):
    text = strip_code_fences(text)

    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except (json.JSONDecodeError, TypeError):
        pass

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end <= start:
        raise PlanFormatError("The AI response did not contain a JSON object.")

    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as error:
        raise PlanFormatError(f"The AI response was not valid JSON ({error.msg}).") from error

    if not isinstance(data, dict):
        raise PlanFormatError("The AI response was not a JSON object.")

    return data


def validate_feature_plan(data):
    """
    Returns (plan, warnings). Raises PlanFormatError when the
    plan is unusable.
    """

    warnings = []

    feature = _clean_text(data.get("feature"), 100)
    purpose = _clean_text(data.get("purpose"))
    steps = _clean_list(data.get("implementation_steps"), 12)

    if not feature or not steps:
        raise PlanFormatError(
            "The AI plan was missing the feature name or implementation steps."
        )

    components = []
    for name in _clean_list(data.get("affected_components"), 12):
        match = _match_name(name, COMPONENTS)
        if match:
            if match not in components:
                components.append(match)
        else:
            warnings.append(f"Removed unknown component '{name}'.")

    departments = []
    raw_departments = data.get("departments") or []
    if not isinstance(raw_departments, list):
        raw_departments = []
    for entry in raw_departments[:MAX_LIST_ITEMS]:
        if isinstance(entry, dict):
            name, role = entry.get("department"), entry.get("role")
        else:
            name, role = entry, ""
        match = _match_name(name, DEPARTMENTS)
        if match:
            if all(d["department"] != match for d in departments):
                departments.append({"department": match, "role": _clean_text(role)})
        else:
            warnings.append(f"Removed unknown department '{_clean_text(name, 60)}'.")

    if all(d["department"] != "Quality Assurance" for d in departments):
        departments.append({
            "department": "Quality Assurance",
            "role": "Tests the feature before release.",
        })
        warnings.append("Added Quality Assurance — every feature needs testing.")

    paradigms = []
    for name in _clean_list(data.get("paradigms")):
        match = _match_name(name, PARADIGMS) or next(
            (p for p in PARADIGMS if p.split()[0].lower() in name.lower()), None
        )
        if match and match not in paradigms:
            paradigms.append(match)

    testing = _clean_list(data.get("testing"), 12)
    if not testing:
        testing = [ALWAYS_TEST]
        warnings.append("The AI gave no testing steps; added the regression suite.")

    return {
        "feature": feature,
        "purpose": purpose,
        "affected_components": components,
        "departments": departments,
        "implementation_steps": steps,
        "testing": testing,
        "risks": _clean_list(data.get("risks")),
        "paradigms": paradigms,
    }, warnings


def validate_organization_plan(data):
    warnings = []

    departments = []
    raw_departments = data.get("departments") or []
    if not isinstance(raw_departments, list):
        raw_departments = []
    for entry in raw_departments[:MAX_LIST_ITEMS]:
        if not isinstance(entry, dict):
            continue
        match = _match_name(entry.get("department"), DEPARTMENTS)
        if not match:
            warnings.append(
                f"Removed unknown department '{_clean_text(entry.get('department'), 60)}'."
            )
            continue
        responsibilities = _clean_list(entry.get("responsibilities"), 8)
        if all(d["department"] != match for d in departments):
            departments.append({"department": match, "responsibilities": responsibilities})

    if not departments:
        raise PlanFormatError("The AI answer did not assign any known department.")

    agents = []
    for name in _clean_list(data.get("ai_agents")):
        match = _match_name(name, AI_AGENTS)
        if match and match not in agents:
            agents.append(match)

    human_review = _clean_text(data.get("human_review"))
    if CEO.split(" /")[0].lower() not in human_review.lower():
        human_review = (
            (human_review + " " if human_review else "")
            + f"Final decision: {CEO}."
        )

    return {
        "topic": _clean_text(data.get("topic"), 120) or "Company organization",
        "summary": _clean_text(data.get("summary")),
        "departments": departments,
        "collaboration": _clean_list(data.get("collaboration")),
        "ai_agents": agents,
        "human_review": human_review,
        "next_steps": _clean_list(data.get("next_steps")),
    }, warnings


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def generate_structure(request, mode=FEATURE_MODE, provider=None):
    request = str(request or "").strip()
    mode = mode if mode in MODES else FEATURE_MODE

    if not request:
        return StructuringResult(
            mode, request, "None", "",
            notices=["Describe a feature or an organization question first."],
        )

    if len(request) > MAX_REQUEST_LENGTH:
        return StructuringResult(
            mode, request[:80], "None", "",
            notices=[f"Please keep requests under {MAX_REQUEST_LENGTH} characters."],
        )

    provider = provider or get_provider()
    offline = offline_feature_plan if mode == FEATURE_MODE else offline_organization_plan
    validate = validate_feature_plan if mode == FEATURE_MODE else validate_organization_plan

    if provider.is_live:

        raw = ""

        try:
            raw = provider.complete(
                build_system_prompt(mode),
                f"Request:\n{request}",
            )
            plan, warnings = validate(extract_json_object(raw))

            return StructuringResult(
                mode, request, "AI", provider.describe(),
                plan=plan, warnings=warnings, raw_ai_output=raw,
            )

        except AIProviderError as error:
            notice = (
                f"The AI service was unavailable ({error}). "
                "Showing the offline planner's draft instead."
            )

        except PlanFormatError as error:
            notice = f"{error} Showing the offline planner's draft instead."

        return StructuringResult(
            mode, request, "Offline fallback", provider.describe(),
            plan=offline(request), notices=[notice], raw_ai_output=raw,
        )

    return StructuringResult(
        mode, request, "Offline planner", provider.describe(),
        plan=offline(request),
    )


# ============================================================
# MARKDOWN EXPORT
# ============================================================

def plan_to_markdown(result):
    plan = result.plan
    lines = []

    def bullet_list(items):
        for item in items:
            lines.append(f"- {item}")
        lines.append("")

    if result.mode == FEATURE_MODE:

        lines += [f"# Feature Plan: {plan['feature']}", ""]
        if plan.get("purpose"):
            lines += ["## Purpose", plan["purpose"], ""]

        lines.append("## Affected Components")
        bullet_list(
            f"{name} — {', '.join(COMPONENTS[name]['files'])}"
            for name in plan["affected_components"]
        )

        lines.append("## Departments")
        bullet_list(
            f"**{d['department']}**" + (f": {d['role']}" if d["role"] else "")
            for d in plan["departments"]
        )

        lines.append("## Implementation")
        for number, step in enumerate(plan["implementation_steps"], 1):
            lines.append(f"{number}. {step}")
        lines.append("")

        lines.append("## Testing")
        bullet_list(plan["testing"])

        if plan.get("risks"):
            lines.append("## Risks")
            bullet_list(plan["risks"])

        if plan.get("paradigms"):
            lines.append("## Programming Paradigms")
            bullet_list(plan["paradigms"])

    else:

        lines += [f"# Organization: {plan['topic']}", ""]
        if plan.get("summary"):
            lines += [plan["summary"], ""]

        lines.append("## Responsible Departments")
        for entry in plan["departments"]:
            lines.append(f"### {entry['department']}")
            bullet_list(entry["responsibilities"] or ["(responsibilities to be defined)"])

        if plan.get("collaboration"):
            lines.append("## Collaboration")
            bullet_list(plan["collaboration"])

        if plan.get("ai_agents"):
            lines.append("## Supporting AI Agents")
            bullet_list(f"{name} — {AI_AGENTS[name]}" for name in plan["ai_agents"])

        lines += ["## Human Review", plan["human_review"], ""]

        if plan.get("next_steps"):
            lines.append("## Next Steps")
            bullet_list(plan["next_steps"])

    lines.append(
        f"_Generated by the Voyamesh Company Structuring Assistant "
        f"({result.source}). Suggestions require review by the {CEO}._"
    )

    return "\n".join(lines)
