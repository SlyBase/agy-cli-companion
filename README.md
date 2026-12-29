# agy-cli-companion

Hermes plugin that runs the unmodified Antigravity `agy` CLI as one tool: `agy_ask`.

## Why this route

Google's [Terms, section 6](https://antigravity.google/terms/) and [FAQ](https://antigravity.google/docs/faq/#can-i-use-antigravity-cli-headless-mode-from-another-harness-or-share-accounts) allow the unmodified harness through supported interfaces. This explicitly includes `agy -p` called as a tool from another harness.

They forbid direct use of Antigravity OAuth tokens in third-party software, runtime changes, a raw model proxy for an external agent loop, and quota sharing. This plugin therefore has **no model provider**. It runs `agy -p <prompt> --output-format text` through Hermes' `terminal` tool.

## Requirements

- Hermes Agent `>=1.1.1`.
- `agy` on `PATH`, signed in once with an interactive `agy` session.
- No GPU is required. An optional local compression model can use a GPU.

## Install

```bash
hermes plugins install SlyBase/agy-cli-companion
hermes plugins enable agy-cli-companion
```

This adds a tool. It does not change your model provider.

## Use

Hermes can call `agy_ask` with one `prompt` string. Each call starts a new agy conversation and returns agy's text answer.

## Limits and workarounds

- **No resume:** every call is a new session. The plugin does not use `--continue`, `--conversation`, or forks.
- **Cold context:** only the supplied prompt is sent. Hermes history and Hermes tool schemas are not replayed. If you put a very large context into `prompt`, `agy` may clip or reject it; the exact limit depends on the `agy` version.
- **Workaround:** compress the context with another model first, or start a new session with a smaller prompt. For Hermes compression, set `auxiliary.compression.provider` and `auxiliary.compression.model` to another provider and model. This can be a local GPU model.
- **Permissions:** headless `agy` follows your `agy` permission rules and sandbox settings. Review them before use. Hermes approvals for the terminal command still apply. The plugin never passes `--dangerously-skip-permissions`.
- **Timeout:** the Hermes terminal call has a 600 s timeout.
- **Quota:** calls count against the signed-in Antigravity account.

Headless behavior: https://antigravity.google/docs/cli/headless/

## Disclosure

The plugin spawns `agy -p` through Hermes' terminal tool. Prompt text goes to Google through `agy` and counts against your subscription. Hermes approvals for the terminal command still apply.

The plugin reads no credential files, `.env`, or `auth.json`. It has no self-updater, no core overrides, and no desktop code.

## Tests

```bash
PYTHONPATH=/path/to/hermes \
  /path/to/hermes/.venv/bin/python -m unittest discover -s tests -v
hermes plugins validate . --require-sdk
```

The suite does not launch `agy`.

## License

MIT. The original upstream copyright notice is retained in `LICENSE`.
