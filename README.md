# Hermes Context Anchor

[![CI and release](https://github.com/isyuricunha/hermes-context-anchor/actions/workflows/ci.yml/badge.svg)](https://github.com/isyuricunha/hermes-context-anchor/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/isyuricunha/hermes-context-anchor)](https://github.com/isyuricunha/hermes-context-anchor/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Keep a short reminder close to the current request in selected Hermes chats. Choose the platforms, write the reminder in your profile, and decide whether it should appear once or on each turn.

For example, a team can remind its main agent to check the working directory before editing and report the tests it actually ran. Delegated tasks can keep their own instructions. No default prompt ships with the plugin.

## Quick start

Requires [Hermes Agent](https://hermesagent.com/) 1.0.1 or a compatible later 1.x release. The plugin uses only the Python standard library and the native plugin API.

```sh
hermes plugins install isyuricunha/hermes-context-anchor --no-enable
hermes plugins doctor context-anchor --ci
```

Merge this entry into the active profile's `config.yaml`. Keep your other plugin entries and any existing `enabled` and `disabled` lists.

```yaml
plugins:
  entries:
    context-anchor:
      settings:
        policy:
          platforms: [cli, telegram]
          cadence: every
          max_chars: 3200
          text: |-
            Check the working directory before edits.
            Report what you tested and any remaining uncertainty.
```

If another plugin already adds the same reminder, disable that one before enabling Context Anchor. Hermes combines contributions from different hooks.

```sh
hermes plugins enable context-anchor
```

Run `/context-anchor status` in a session. The command reports configuration readiness, platform count, cadence and character usage against the effective limit. It never prints the reminder. A configured policy does not prove a particular request reached a model.

## Choose the scope

| Setting | Behavior |
| --- | --- |
| `platforms` | Required nonempty list of exact, lowercase platform IDs. No wildcard. |
| `text` | Required plain text. Outer whitespace is trimmed. |
| `max_chars` | Optional integer of at least 36. Defaults to 3,200 Unicode code points for the entire rendered block, including both tags and two line breaks. |
| `cadence` | `every` by default. Choose `first` to add the block only when Hermes explicitly reports a first turn. |

Supported IDs are `cli`, `tui`, `local`, `telegram`, `discord`, `slack`, `signal`, `matrix`, `mattermost`, `whatsapp`, `whatsapp_cloud`, `bluebubbles`, `email` and `sms`. Use the ID reported by your adapter. A platform selection applies to **all chats on that platform** within the profile.

Any parent session ID excludes the turn. Subagents, cron, review jobs, webhooks, API server calls and unknown platform IDs are outside the allowlist. The filter uses hook metadata. It cannot identify an automated client that presents itself as an ordinary top-level chat.

Missing settings, unknown policy keys, unsupported values, reserved `<context_anchor>` tags, nonprintable characters other than tabs and line breaks, or excessive length leave the hook inactive. Shorten oversized reminders instead of relying on truncation. The character limit is independent of the model's tokenizer.

## Set the reminder budget

Set `plugins.entries.context-anchor.settings.policy.max_chars` in each profile or omit it to use 3,200. Enter a plain YAML integer such as `4096`. A higher limit does not pad the reminder. The two tags and line breaks take 35 characters, leaving up to 3,165 characters for the trimmed text at the default setting.

If the block exceeds the limit, the hook skips it in full. Invalid limits, including quoted numbers, booleans, values below 36 and integers beyond Python's platform size limit, also leave the policy inactive. Check `/context-anchor status` for a diagnostic.

Hermes can independently replace oversized hook output with a preview and save the full text to disk. Check `hooks.output_spill.max_chars` before using a large budget. This plugin does not change that setting.

## Upgrading from 1.0

Version 1.0 used a fixed 1,200-character limit. Previously skipped reminders between 1,201 and 3,200 characters can become active after the update. Review the text first. To retain the old cutoff, set `max_chars: 1200` under `policy` before upgrading. Version 1.0 treats the new key as unknown and pauses injection until the update. Remove that key if rolling back to 1.0.

## What reaches the model

Hermes 1.0.1 skips this hook for turns with persistence disabled. Its configuration API can fall back to a legacy `config.policy` entry when `settings.policy` is absent. Check both locations when migrating. Disable the plugin to stop new reminders.

The [native pre_llm_call hook](https://hermesagent.com/docs/developer-guide/plugins) reads `settings.policy` through `ctx.get_config`. On an eligible invocation it contributes one deterministic block to the user turn. It leaves the system prompt and the message supplied to the hook unchanged. The plugin has no tools, network client, conversation store, template expansion or per-session counter.

Hermes may persist and replay the text in API-bound history, including multimodal turns. Earlier copies can remain after disabling the plugin. A child given copied history could still see earlier reminders. Use a fresh session when checking removal or changing sensitive scope. Never put secrets in the text.

Keep stable identity in your profile and detailed procedures in skills. Use a few short cues here. Choose `first` to reduce repeated context in long chats. A reminder can influence behavior but cannot enforce permissions or replace approval controls.

## Maintenance

```sh
hermes plugins update context-anchor
hermes plugins doctor context-anchor --ci
hermes plugins disable context-anchor
```

The last command is for rollback. It stops new contributions once the running client has reloaded its plugins. Re-enable your previous reminder provider separately if needed.

| Symptom | Check |
| --- | --- |
| Command unavailable | Verify the active profile, enablement and plugin registration. Open a fresh client if the current one has stale registrations. |
| Inactive status | Check indentation under `settings.policy`, exact platform IDs and the rendered length. |
| No reminder on a later turn | Check the platform, parent session and `first` cadence. |
| Repeated text | Check previous history and other enabled reminder plugins. Test in a new session. |

## Development

Run the fast tests from the checkout root with Python 3.11 or newer.

```sh
python -m unittest discover -s tests -v
hermes plugins doctor . --ci
```

For the integration check, use a fresh Python process with the target Hermes 1.x modules and dependencies on its import path (minimum 1.0.1). Run `python tests/hermes_smoke.py` from this checkout. It creates a temporary profile, exercises discovery, forced reload, slash command registration, routing and text and media composition, and makes no model request. It uses internal helpers for testing only.

CI runs the unit suite on Linux with Python 3.11 through 3.14 and includes an ARM64 job. Conventional Commits on `main` drive [Semantic Release](https://github.com/semantic-release/semantic-release) through `@semantic-release/core`. The release job checks the manifest, tag, Git notes and published GitHub release. Node.js is only needed for release automation. Its dependencies live under `release/` so Hermes does not request a Node installation for the plugin.

## License

[MIT](LICENSE)
