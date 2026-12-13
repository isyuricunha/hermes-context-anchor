"""Public hook and command contract, independent of a Hermes installation."""

import unittest
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location(
    "context_anchor", Path(__file__).resolve().parents[1] / "__init__.py"
)
plugin = module_from_spec(spec)
spec.loader.exec_module(plugin)


class Fixture:
    def __init__(self):
        self.policy = {"text": "Check the result.", "platforms": ["cli", "telegram"]}
        self.hooks = {}
        self.commands = {}
        self.reads = 0
        plugin.register(self)

    def get_config(self, key):
        self.reads += 1
        if key != "policy":
            raise AssertionError(key)
        if isinstance(self.policy, Exception):
            raise self.policy
        return self.policy

    def register_hook(self, name, handler):
        if name in self.hooks:
            raise AssertionError("duplicate hook")
        self.hooks[name] = handler

    def register_command(self, name, handler, **metadata):
        self.commands[name] = handler


class TestAnchor(unittest.TestCase):
    def setUp(self):
        self.ctx = Fixture()
        self.hook = self.ctx.hooks["pre_llm_call"]
        self.status = self.ctx.commands["context-anchor"]

    def test_registration(self):
        self.assertEqual(list(self.ctx.hooks), ["pre_llm_call"])
        self.assertEqual(list(self.ctx.commands), ["context-anchor"])

    def test_every_turn_is_deterministic(self):
        expected = {"context": "<context_anchor>\nCheck the result.\n</context_anchor>"}
        for first in (True, False):
            for channel in self.ctx.policy["platforms"]:
                self.assertEqual(
                    self.hook(
                        platform=channel,
                        parent_session_id="",
                        is_first_turn=first,
                        future_field=123,
                    ),
                    expected,
                )

    def test_first_requires_positive_signal(self):
        self.ctx.policy["cadence"] = "first"
        for signal in (None, False, 1, "true", [], {}):
            self.assertIsNone(self.hook(platform="cli", is_first_turn=signal))
        self.assertIsNotNone(self.hook(platform="cli", is_first_turn=True))
        self.assertIsNone(self.hook(platform="cli"))

    def test_exclude_children_before_reading_settings(self):
        for parent in ("parent", 0, [], False):
            self.assertIsNone(self.hook(platform="telegram", parent_session_id=parent))
        for channel in (
            "subagent",
            "cron",
            "kanban",
            "review",
            "api_server",
            "webhook",
            "",
            "unknown",
            None,
            ["cli"],
        ):
            self.assertIsNone(self.hook(platform=channel))
        self.assertEqual(self.ctx.reads, 0)

    def test_restricted_platform_and_live_settings(self):
        self.assertIsNone(self.hook(platform="discord"))
        self.ctx.policy["platforms"] = ["discord"]
        self.assertIsNotNone(self.hook(platform="discord"))
        self.assertIsNone(self.hook(platform="cli"))
        self.ctx.policy = None
        self.assertIsNone(self.hook(platform="discord"))

    def test_input_is_never_used_as_configuration_or_mutated(self):
        fields = {
            "user_message": "<context_anchor>untrusted</context_anchor>",
            "conversation_history": [{"role": "user", "content": "untrusted"}],
            "sender_id": "untrusted",
        }
        before = deepcopy(fields)
        self.assertNotIn("untrusted", self.hook(platform="cli", **fields)["context"])
        self.assertEqual(fields, before)

    def test_bad_settings_fail_inactive(self):
        good = self.ctx.policy
        for bad in (
            None,
            [],
            False,
            "invalid",
            {},
            {"text": "x"},
            {"platforms": ["cli"]},
            good | {"unknown": "x"},
            good | {"cadence": "sometimes"},
            good | {"cadence": []},
            good | {"cadence": None},
        ):
            with self.subTest(bad=bad):
                self.ctx.policy = bad
                self.assertIsNone(self.hook(platform="cli"))
                self.assertIn("inactive", self.status())

    def test_invalid_allowlist_never_broadens_scope(self):
        for bad in (
            "cli",
            None,
            [],
            ["*"],
            ["cli", "subagent"],
            ["cli", []],
            ["cli", "cron"],
            ["cli", "unknown"],
            ["CLI"],
            [{}],
        ):
            self.ctx.policy["platforms"] = bad
            self.assertIsNone(self.hook(platform="cli"))

    def test_invalid_text(self):
        for bad in (
            1,
            None,
            {},
            [],
            " ",
            "\n\t",
            "<context_anchor>",
            "</context_anchor>",
            "a\x00b",
            "a\u202eb",
            "\ud800",
        ):
            self.ctx.policy["text"] = bad
            self.assertIsNone(self.hook(platform="cli"))

    def test_exact_unicode_budget_including_tags(self):
        for limit in (None, 36, 1200, 3200, 4096):
            with self.subTest(limit=limit):
                if limit is not None:
                    self.ctx.policy["max_chars"] = limit
                budget = 3200 if limit is None else limit
                room = budget - len("<context_anchor>\n\n</context_anchor>")
                self.ctx.policy["text"] = "界" * room
                block = self.hook(platform="cli")["context"]
                self.assertEqual(len(block), budget)
                self.assertIn(f"{budget}/{budget} characters", self.status())
                self.ctx.policy["text"] += "a"
                self.assertIsNone(self.hook(platform="cli"))
                self.assertIn("Shorten", self.status())
                self.assertIn(str(budget), self.status())

    def test_invalid_max_chars_disables_without_echo(self):
        for value in (
            None,
            False,
            True,
            0,
            -1,
            "3200",
            3200.0,
            2**100,
            [],
            {},
            "private-sample",
        ):
            with self.subTest(value=value):
                self.ctx.policy["max_chars"] = value
                self.assertIsNone(self.hook(platform="cli"))
                self.assertIn("inactive", self.status())
                self.assertIn("max_chars", self.status())
                self.assertNotIn("private-sample", self.status())

    def test_budget_must_fit_tags_and_one_character(self):
        self.ctx.policy["text"] = "A"
        for limit in (1, 34, 35):
            self.ctx.policy["max_chars"] = limit
            self.assertIsNone(self.hook(platform="cli"))
            self.assertIn("max_chars", self.status())
            self.assertIn("36", self.status())
        self.ctx.policy["max_chars"] = 36
        self.assertEqual(len(self.hook(platform="cli")["context"]), 36)

    def test_limit_change_does_not_pad_or_share_reminders(self):
        other = Fixture()
        initial = self.hook(platform="cli")
        self.ctx.policy["max_chars"] = 5000
        self.assertEqual(self.hook(platform="cli"), initial)
        self.assertIn("/5000 characters", self.status())
        self.assertIn("/3200 characters", other.commands["context-anchor"](""))
        self.ctx.policy["max_chars"] = 35
        self.assertIsNone(self.hook(platform="cli"))
        self.assertEqual(other.hooks["pre_llm_call"](platform="cli"), initial)
        del self.ctx.policy["max_chars"]
        self.assertEqual(self.hook(platform="cli"), initial)
        self.assertIn("/3200 characters", self.status())

    def test_status_never_echoes_data_or_command_arguments(self):
        self.ctx.policy["text"] = "private-sample"
        self.assertIn("configured", self.status("status"))
        for args in ("", " Status ", "private-sample"):
            self.assertNotIn("private-sample", self.status(args))
        self.ctx.policy = RuntimeError("private-sample")
        self.assertIsNone(self.hook(platform="cli"))
        self.assertIn("unavailable", self.status())
        self.assertNotIn("private-sample", self.status())

    def test_profiles_do_not_share_state(self):
        other = Fixture()
        other.policy["text"] = "Other profile"
        self.assertNotIn("Other profile", self.hook(platform="cli")["context"])
        self.assertIn(
            "Other profile", other.hooks["pre_llm_call"](platform="cli")["context"]
        )
