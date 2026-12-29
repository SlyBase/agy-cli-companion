"""Run the unmodified Antigravity agy CLI as a Hermes tool."""

import shlex

from hermes_sdk import Plugin, ToolCall, ToolError


def agy_ask(ctx: ToolCall, prompt: str) -> object:
    """Run one prompt with the unmodified agy CLI in headless mode.

    Each call starts a new agy conversation. The caller's Hermes approvals
    still apply to the terminal command.
    """
    command = shlex.join(["agy", "-p", prompt, "--output-format", "text"])
    result = ctx.services.tools.call(
        "terminal", {"command": command, "timeout": 600}
    )
    if not isinstance(result, dict):
        return str(result)
    if result.get("approval_pending"):
        return result

    error = result.get("error")
    exit_code = result.get("exit_code")
    if error or exit_code:
        message = str(
            error or result.get("output") or f"agy exited with code {exit_code}"
        )
        details = {} if exit_code is None else {"exit_code": str(exit_code)}
        return ToolError(message, details)
    return str(result.get("output") or "")


plugin = Plugin()
plugin.tool(agy_ask)
