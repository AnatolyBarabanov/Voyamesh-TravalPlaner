"""
Voyamesh AI Provider
====================

This module is the ONLY place in Voyamesh that knows how to talk to an
external AI service. Every AI tool (Company Structuring Assistant, DSL
Racket Builder) asks this module for a provider and calls one method:

    provider.complete(system_prompt, user_prompt) -> str

That keeps the rest of the architecture independent of any single API.
Swapping providers is a configuration change, not a code change.

Configuration (environment variables):

    VOYAMESH_AI_PROVIDER   "anthropic", "openai", or "offline"
                           (optional - detected from the API keys below)
    ANTHROPIC_API_KEY      key for the Anthropic Messages API
    OPENAI_API_KEY         key for the OpenAI Chat Completions API
    VOYAMESH_AI_MODEL      optional model override

When no key is configured, Voyamesh uses the OfflineProvider. It never
calls the network; each AI tool supplies its own deterministic offline
logic, so the application, the demo, and the automated tests all work
without an API key.
"""

import os

try:
    import requests
except ImportError:  # pragma: no cover - requests ships with Streamlit
    requests = None


# ============================================================
# ERRORS
# ============================================================

class AIProviderError(Exception):
    """
    Raised when an AI provider cannot produce a response
    (missing key, network failure, bad HTTP status, empty reply).

    AI tools catch this and fall back to their offline logic, so a
    provider failure never crashes the application.
    """


# ============================================================
# DEFAULTS
# ============================================================

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"

REQUEST_TIMEOUT_SECONDS = 45
MAX_OUTPUT_TOKENS = 1800


# ============================================================
# BASE CLASS
# ============================================================

class AIProvider:
    """
    Common interface for every provider.

    Object-oriented design: the AI tools depend on this interface,
    never on a concrete provider class.
    """

    name = "base"
    model = None

    # True only for providers that reach a real language model.
    is_live = False

    def complete(self, system_prompt, user_prompt):
        raise NotImplementedError

    def describe(self):
        """
        Short label shown in the UI, e.g. "Anthropic · claude-sonnet-5-5".
        """

        if self.model:
            return f"{self.name} · {self.model}"

        return self.name


# ============================================================
# OFFLINE PROVIDER
# ============================================================

class OfflineProvider(AIProvider):
    """
    Used when no API key is configured.

    complete() intentionally raises: each AI tool checks
    provider.is_live and runs its own deterministic offline logic
    instead of asking for text.
    """

    name = "Offline mode"
    is_live = False

    def complete(self, system_prompt, user_prompt):
        raise AIProviderError(
            "No AI provider is configured. "
            "Voyamesh is running its offline logic."
        )


# ============================================================
# HTTP HELPER
# ============================================================

def _post_json(url, headers, payload):
    """
    POST a JSON payload and return the decoded JSON response.
    Every failure becomes an AIProviderError.
    """

    if requests is None:
        raise AIProviderError(
            "The 'requests' package is not installed."
        )

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

    except requests.RequestException as error:
        raise AIProviderError(
            f"Could not reach the AI service: {error}"
        ) from error

    if response.status_code != 200:

        # Never echo the API key; the body only contains the error.
        detail = response.text[:300]

        raise AIProviderError(
            f"AI service returned HTTP {response.status_code}: {detail}"
        )

    try:
        return response.json()

    except ValueError as error:
        raise AIProviderError(
            "AI service returned a response that was not JSON."
        ) from error


# ============================================================
# ANTHROPIC PROVIDER
# ============================================================

class AnthropicProvider(AIProvider):

    name = "Anthropic"
    is_live = True

    def __init__(self, api_key, model=None):

        if not api_key:
            raise AIProviderError("ANTHROPIC_API_KEY is empty.")

        self.api_key = api_key
        self.model = model or DEFAULT_ANTHROPIC_MODEL

    def complete(self, system_prompt, user_prompt):

        data = _post_json(
            ANTHROPIC_URL,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            payload={
                "model": self.model,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "system": system_prompt,
                "messages": [
                    {
                        "role": "user",
                        "content": user_prompt,
                    }
                ],
            },
        )

        parts = [
            block.get("text", "")
            for block in data.get("content", [])
            if isinstance(block, dict) and block.get("type") == "text"
        ]

        text = "".join(parts).strip()

        if not text:
            raise AIProviderError("The AI service returned an empty reply.")

        return text


# ============================================================
# OPENAI PROVIDER
# ============================================================

class OpenAIProvider(AIProvider):

    name = "OpenAI"
    is_live = True

    def __init__(self, api_key, model=None):

        if not api_key:
            raise AIProviderError("OPENAI_API_KEY is empty.")

        self.api_key = api_key
        self.model = model or DEFAULT_OPENAI_MODEL

    def complete(self, system_prompt, user_prompt):

        data = _post_json(
            OPENAI_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            payload={
                "model": self.model,
                "max_tokens": MAX_OUTPUT_TOKENS,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )

        try:
            text = data["choices"][0]["message"]["content"] or ""

        except (KeyError, IndexError, TypeError) as error:
            raise AIProviderError(
                "The AI service response had an unexpected format."
            ) from error

        text = text.strip()

        if not text:
            raise AIProviderError("The AI service returned an empty reply.")

        return text


# ============================================================
# FACTORY
# ============================================================

def get_provider(environment=None):
    """
    Return the configured provider.

    `environment` defaults to os.environ; tests pass a dictionary.
    A misconfigured live provider falls back to OfflineProvider so the
    application always starts.
    """

    env = os.environ if environment is None else environment

    choice = str(env.get("VOYAMESH_AI_PROVIDER", "")).strip().lower()
    model = str(env.get("VOYAMESH_AI_MODEL", "")).strip() or None

    anthropic_key = str(env.get("ANTHROPIC_API_KEY", "")).strip()
    openai_key = str(env.get("OPENAI_API_KEY", "")).strip()

    if choice in ("offline", "mock", "none"):
        return OfflineProvider()

    if not choice:
        if anthropic_key:
            choice = "anthropic"
        elif openai_key:
            choice = "openai"
        else:
            return OfflineProvider()

    try:
        if choice == "anthropic":
            return AnthropicProvider(anthropic_key, model)

        if choice == "openai":
            return OpenAIProvider(openai_key, model)

    except AIProviderError:
        return OfflineProvider()

    return OfflineProvider()


# ============================================================
# OUTPUT CLEANUP
# ============================================================

def strip_code_fences(text):
    """
    Remove ```json / ```racket fences that language models often add.
    """

    text = str(text or "").strip()

    if text.startswith("```"):

        lines = text.splitlines()

        # Drop the opening fence (with optional language tag).
        lines = lines[1:]

        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    return text
