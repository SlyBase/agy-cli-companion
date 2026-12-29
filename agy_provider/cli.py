"""Read model and quota data from the unmodified agy CLI."""

import json
import subprocess

WINDOWS = ("weekly", "5h")
GROUP_ORDER = ("gemini", "claude_gpt")
GROUP_NAMES = {"gemini": "Gemini", "claude_gpt": "Claude / GPT"}


def _group_id(name):
    lowered = name.lower()
    if "gemini" in lowered:
        return "gemini"
    if "claude" in lowered or "gpt" in lowered:
        return "claude_gpt"
    return "_".join(lowered.split())


def _window(bucket):
    if not isinstance(bucket, dict) or bucket.get("window") not in WINDOWS:
        return None
    remaining = bucket.get("remaining_fraction")
    if isinstance(remaining, bool) or not isinstance(remaining, (int, float)):
        return None
    reset = bucket.get("reset_time")
    unused = remaining >= 1 and (not isinstance(reset, str) or reset.startswith("1970-"))
    return {
        "id": bucket["window"],
        "used": round(min(1, max(0, 1 - remaining)) * 100, 1),
        "resets_at": None if unused or not isinstance(reset, str) or reset.startswith("1970-") else reset,
        "unused": unused,
    }


def parse_usage(raw):
    """Parse `agy usage --json`; raise ValueError when no usable window exists."""
    try:
        data = json.loads(raw)
        groups = data["command"]["data"]["groups"] if data.get("status") == "SUCCESS" else None
    except (ValueError, TypeError, KeyError, AttributeError):
        groups = None
    if not isinstance(groups, list):
        raise ValueError("agy usage returned no quota data")
    result = []
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("name"), str) or not isinstance(group.get("buckets"), list):
            continue
        found = {window["id"]: window for window in map(_window, group["buckets"]) if window}
        windows = [found[name] for name in WINDOWS if name in found]
        if windows:
            group_id = _group_id(group["name"])
            result.append({"id": group_id, "name": GROUP_NAMES.get(group_id, group["name"]), "windows": windows})
    if not result:
        raise ValueError("agy usage returned no quota data")
    result.sort(key=lambda group: GROUP_ORDER.index(group["id"]) if group["id"] in GROUP_ORDER else len(GROUP_ORDER))
    return {"groups": result}


def parse_models(raw):
    """Parse the tab-separated output of `agy models`."""
    return [tuple(line.split("\t", 1)) for line in raw.splitlines() if "\t" in line]


def fetch():
    """Read quota data once from the unmodified agy CLI."""
    done = subprocess.run(
        ["agy", "usage", "--json"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if done.returncode != 0:
        raise ValueError(f"agy usage failed (exit {done.returncode})")
    return parse_usage(done.stdout)


def fetch_models():
    """Read model ids and labels once from the unmodified agy CLI."""
    done = subprocess.run(
        ["agy", "models"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if done.returncode != 0:
        raise ValueError(f"agy models failed (exit {done.returncode})")
    return parse_models(done.stdout)
