"""Run the unmodified Antigravity agy CLI as a Hermes tool."""

import shlex

from hermes_sdk import Choice, CommandContext, Plugin, ToolCall, ToolError

from .agy_provider import cli


def agy_ask(ctx: ToolCall, prompt: str) -> object:
    """Run one prompt with the unmodified agy CLI in headless mode.

    Each call starts a new agy conversation. The caller's Hermes approvals
    still apply to the terminal command.
    """
    argv = ["agy", "-p", prompt, "--output-format", "text"]
    model = ctx.services.state.get("model")
    if model:
        argv.extend(["--model", model])
    command = shlex.join(argv)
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


def _usage_text(payload: dict) -> str:
    lines = []
    groups = payload["groups"]
    has_combined_group = any(group["id"] == "claude_gpt" for group in groups)
    for group in groups:
        lines.append(group["name"])
        for window in group["windows"]:
            line = f"  {window['id']}: {window['used']:.1f}% used"
            if window["resets_at"]:
                line += f" (resets {window['resets_at']})"
            elif window["unused"]:
                line += " (not used)"
            lines.append(line)
        if group["id"] == "gemini" and has_combined_group:
            lines.append(
                "ChatGPT 5h/weekly: no separate windows; "
                "agy includes ChatGPT in the combined group below."
            )
    return "\n".join(lines)


plugin = Plugin()
plugin.tool(agy_ask)


@plugin.command("agy", description="Show quota from the unmodified agy CLI")
def agy_command(ctx: CommandContext, raw_args: str) -> str:
    """Show agy quota or models without changing the Hermes model provider."""
    args = raw_args.strip()
    if args in ("", "usage"):
        try:
            return _usage_text(cli.fetch())
        except (OSError, ValueError) as exc:
            return f"agy usage unavailable: {exc}"
    if args == "models":
        try:
            models = cli.fetch_models()
        except (OSError, ValueError) as exc:
            return f"agy models unavailable: {exc}"
        return "\n".join(f"{model_id}\t{label}" for model_id, label in models)
    if args == "model" or args.startswith("model "):
        try:
            models = cli.fetch_models()
        except (OSError, ValueError) as exc:
            return f"agy models unavailable: {exc}"
        requested = args.removeprefix("model").strip()
        if requested and requested not in dict(models):
            return f"Unknown agy model: {requested}. Use /agy models to list valid ids."
        selected = requested or ctx.ask_choice(
            "Select model for agy_ask",
            [Choice(value=model_id, label=label) for model_id, label in models],
        )
        if selected is None:
            return "No model selected. Use /agy model <model-id> to choose one."
        ctx.services.state.set("model", selected)
        return f"agy_ask model set to {selected}"
    return "Usage: /agy usage | /agy models | /agy model [model-id]"
