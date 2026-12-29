# Security and disclosure

- The plugin starts the unmodified `agy -p <prompt> --output-format text` command through Hermes' `terminal` tool.
- Hermes approvals and terminal guards apply to that command. The plugin does not bypass them and never passes `--dangerously-skip-permissions`.
- A pending terminal approval is returned unchanged. It is not reported as an `agy` failure.
- `agy` sends the supplied prompt to Google. Calls count against the signed-in Antigravity account.
- The plugin reads no Antigravity credentials, OAuth tokens, `.env`, or `auth.json` files.
- The plugin has no self-updater, no core overrides, no desktop code, and no background process of its own.
