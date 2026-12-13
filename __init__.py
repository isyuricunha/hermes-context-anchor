# ruff: noqa: N999 -- Hermes uses a hyphenated plugin directory.
"""Opt-in reminders for selected top-level Hermes chat turns."""

from typing import NamedTuple

MAX_CHARS = 1200
OPEN = "<context_anchor>"
CLOSE = "</context_anchor>"
PLATFORMS = frozenset(
    {
        "cli",
        "tui",
        "local",
        "telegram",
        "discord",
        "slack",
        "signal",
        "matrix",
        "mattermost",
        "whatsapp",
        "whatsapp_cloud",
        "bluebubbles",
        "email",
        "sms",
    }
)


class Policy(NamedTuple):
    context: str
    platforms: frozenset[str]
    cadence: str


def read_policy(ctx) -> Policy | str:
    """Return validated settings or a fixed diagnostic. Never echo input on errors."""
    try:
        raw = ctx.get_config("policy")
    except Exception:  # noqa: BLE001 -- never log profile data from config errors.
        return "Settings unavailable."
    if raw is None:
        return "Set settings.policy in the plugin entry."
    if not isinstance(raw, dict) or raw.keys() - {"text", "platforms", "cadence"}:
        return "Expected a policy with text, platforms and optional cadence."
    platforms = raw.get("platforms")
    if (
        not isinstance(platforms, list)
        or not platforms
        or not all(isinstance(p, str) and p in PLATFORMS for p in platforms)
    ):
        return "Choose a nonempty list of supported platforms."
    cadence = raw.get("cadence", "every")
    if cadence not in ("every", "first"):
        return "Cadence must be every or first."
    text = raw.get("text")
    if not isinstance(text, str) or not text.strip():
        return "Set a nonempty text string."
    if (
        OPEN in text
        or CLOSE in text
        or any(not ch.isprintable() and ch not in "\n\r\t" for ch in text)
    ):
        return "Use plain text without reserved tags or control characters."
    context = f"{OPEN}\n{text.strip()}\n{CLOSE}"
    if len(context) > MAX_CHARS:
        return f"Shorten the reminder to fit the {MAX_CHARS}-character limit including tags."
    return Policy(context, frozenset(platforms), cadence)


def register(ctx):
    """Register one stateless hook and a read-only diagnostic command."""

    def anchor(*, platform=None, parent_session_id=None, is_first_turn=None, **_):
        if parent_session_id not in (None, ""):
            return None
        if not isinstance(platform, str) or platform not in PLATFORMS:
            return None
        policy = read_policy(ctx)
        if isinstance(policy, str) or platform not in policy.platforms:
            return None
        if policy.cadence == "first" and is_first_turn is not True:
            return None
        return {"context": policy.context}

    def status(raw_args=""):
        if raw_args.strip().lower() not in ("", "status"):
            return (
                "/context-anchor status checks settings without showing reminder text."
            )
        policy = read_policy(ctx)
        if isinstance(policy, str):
            return f"Context Anchor inactive. {policy}"
        return (
            f"Context Anchor configured for {len(policy.platforms)} platform(s). "
            f"Cadence {policy.cadence}. {len(policy.context)}/{MAX_CHARS} characters."
        )

    ctx.register_hook("pre_llm_call", anchor)
    ctx.register_command(
        "context-anchor",
        handler=status,
        description="Check reminder configuration without displaying its text.",
        args_hint="[status]",
    )
