# Hermes Context Anchor

[![CI and release](https://github.com/isyuricunha/hermes-context-anchor/actions/workflows/ci.yml/badge.svg)](https://github.com/isyuricunha/hermes-context-anchor/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/isyuricunha/hermes-context-anchor)](https://github.com/isyuricunha/hermes-context-anchor/releases/latest)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Keep a short reminder close to the current request in selected Hermes chats. Choose the platforms, write the reminder in your profile, and decide whether it should appear once or on each turn.

For example, a team can remind its main agent to check the working directory before editing and report the tests it actually ran. Delegated tasks can keep their own instructions. No default prompt ships with the plugin.

## Quick start

Requires [Hermes Agent](https://hermesagent.com/) 1.0.1 or later. The plugin uses only the Python standard library and the native plugin API.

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
          text: |-
            Check the working directory before edits.
            Report what you tested and any remaining uncertainty.
```

If another plugin already adds the same reminder, disable that one before enabling Context Anchor. Hermes combines contributions from different hooks.

```sh
hermes plugins enable context-anchor
```

Run `/context-anchor status` in a session. The command reports configuration readiness, platform count, cadence and character usage. It never prints the reminder. A configured policy does not prove a particular request reached a model.

## Choose the scope

| Setting | Behavior |
| --- | --- |
| `platforms` | Required nonempty list of exact, lowercase platform IDs. No wildcard. |
| `text` | Required plain text. The rendered block must fit in 1,200 Unicode code points, including both tags and two line breaks. |
| `cadence` | `every` by default. Choose `first` to add the block only when Hermes explicitly reports a first turn. |

Supported IDs are `cli`, `tui`, `local`, `telegram`, `discord`, `slack`, `signal`, `matrix`, `mattermost`, `whatsapp`, `whatsapp_cloud`, `bluebubbles`, `email` and `sms`. Use the ID reported by your adapter. A platform selection applies to **all chats on that platform** within the profile.

Any parent session ID excludes the turn. Subagents, cron, review jobs, webhooks, API server calls and unknown platform IDs are outside the allowlist. The filter uses hook metadata. It cannot identify an automated client that presents itself as an ordinary top-level chat.

Missing settings, unknown policy keys, unsupported values, reserved `<context_anchor>` tags, nonprintable characters other than tabs and line breaks, or excessive length leave the hook inactive. Shorten oversized reminders instead of relying on truncation. The character limit is independent of the model's tokenizer.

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

For the integration check, use a fresh Python process with the Hermes 1.0.1 modules and dependencies on its import path. Run `python tests/hermes_smoke.py` from this checkout. It creates a temporary profile, exercises discovery, forced reload, slash command registration, routing and text and media composition, and makes no model request. It uses internal helpers for testing only.

CI runs the unit suite on Linux with Python 3.11 through 3.14 and includes an ARM64 job. Conventional Commits on `main` drive [Semantic Release](https://github.com/semantic-release/semantic-release) through `@semantic-release/core`. The release job checks the manifest, tag, Git notes and published GitHub release. Node.js is only needed for release automation. Its dependencies live under `release/` so Hermes does not request a Node installation for the plugin.

## License

[MIT](LICENSE)
