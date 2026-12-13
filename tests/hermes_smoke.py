"""Exercise the real Hermes plugin registry and turn composer in a disposable profile."""

import json
import os
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace


def smoke():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="anchor-test-") as tmp:
        profile = Path(tmp) / ".hermes"
        os.environ.update(HOME=tmp, HERMES_HOME=str(profile))
        plugin = profile / "plugins" / "context-anchor"
        plugin.mkdir(parents=True)
        for name in ("__init__.py", "plugin.yaml"):
            shutil.copyfile(root / name, plugin / name)
        policy = {"text": "Check the result.", "platforms": ["telegram", "cli"]}
        settings = {"context-anchor": {"settings": {"policy": policy}}}
        config = {"plugins": {"enabled": ["context-anchor"], "entries": settings}}
        (profile / "config.yaml").write_text(json.dumps(config), encoding="utf-8")

        from agent.turn_context import (
            _collect_pre_llm_call_context,
            compose_multimodal_context_part,
            compose_user_api_content,
            substitute_api_content,
        )
        from hermes_cli import plugins
        from hermes_cli.plugins_state import save_plugin_setting

        def collect(platform, parent="", history=None):
            agent = SimpleNamespace(
                session_id="session",
                model="test",
                platform=platform,
                _parent_session_id=parent,
            )
            return _collect_pre_llm_call_context(
                agent,
                effective_task_id="task",
                turn_id="turn",
                original_user_message="Request",
                messages=history or [],
                conversation_history=history,
            )

        for reload in (False, True):
            plugins.discover_plugins(force=reload)
            command = plugins.get_plugin_command_handler("context-anchor")
            assert command and "configured" in command("status")
            assert policy["text"] not in command("")
            assert "/3200 characters" in command("status")
            context = collect("telegram")
            assert context.count("<context_anchor>") == 1
            assert context.count(policy["text"]) == 1
            history = [{"role": "user", "content": "Earlier"}]
            assert collect("cli", history=history).count("<context_anchor>") == 1
            for platform, parent in (
                ("discord", ""),
                ("telegram", "parent"),
                ("subagent", ""),
                ("subagent", "parent"),
                ("cron", ""),
            ):
                assert "<context_anchor>" not in collect(platform, parent)
            wire = compose_user_api_content("Request", "", context)
            assert wire == "Request\n\n" + context
            message = {"role": "user", "content": "Request", "api_content": wire}
            assert substitute_api_content(message) == wire
            assert message == {"role": "user", "content": wire}
            assert compose_multimodal_context_part("", context) == context
            assert compose_user_api_content([], "", context) is None
            print(
                "Passed registration, routing, command, text replay and media. Reload =",
                reload,
            )

        for limit, eligible in (
            (4096, True),
            (len(context) - 1, False),
            (len(context), True),
        ):
            save_plugin_setting("context-anchor", ("policy", "max_chars"), limit)
            result = collect("telegram")
            if eligible:
                assert result == context
                assert f"/{limit} characters" in command("status")
            else:
                assert "<context_anchor>" not in result
                assert "Shorten" in command("status")
            assert "<context_anchor>" not in collect("subagent", "parent")
        print("Passed native settings updates and rendered length checks.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization flags.")
    smoke()
