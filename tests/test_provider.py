"""Contract tests for the agy CLI helpers."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from agy_provider import cli
from agy_provider.cli import parse_usage


RAW_USAGE = json.dumps({
    "status": "SUCCESS",
    "command": {
        "data": {
            "groups": [
                {
                    "name": "Gemini Models",
                    "buckets": [
                        {
                            "window": "weekly",
                            "remaining_fraction": 0.75,
                            "reset_time": "2027-01-04T10:13:05Z",
                        },
                        {
                            "window": "5h",
                            "remaining_fraction": 0.5,
                            "reset_time": "2026-12-29T09:28:14Z",
                        },
                    ],
                },
                {
                    "name": "Claude and GPT models",
                    "buckets": [
                        {"window": "weekly", "remaining_fraction": 1},
                        {"window": "5h", "remaining_fraction": 1},
                    ],
                },
            ]
        }
    },
})


class UsageParserTest(unittest.TestCase):
    def test_parses_quota_windows_in_display_order(self):
        result = parse_usage(RAW_USAGE)

        self.assertEqual([group["id"] for group in result["groups"]], ["gemini", "claude_gpt"])
        gemini = result["groups"][0]
        self.assertEqual([window["id"] for window in gemini["windows"]], ["weekly", "5h"])
        self.assertEqual(gemini["windows"][0]["used"], 25.0)
        self.assertEqual(gemini["windows"][0]["resets_at"], "2027-01-04T10:13:05Z")
        other = result["groups"][1]
        self.assertEqual(other["name"], "Claude / GPT")
        self.assertEqual([window["used"] for window in other["windows"]], [0.0, 0.0])
        self.assertEqual([window["resets_at"] for window in other["windows"]], [None, None])


RAW_MODELS = (
    "gemini-helium-high\tGemini Helium (High)\n"
    "claude-sonnet-5-5-high\tClaude Sonnet 5.5 (High)\n"
)


class ModelParserTest(unittest.TestCase):
    def test_parses_model_ids_and_labels(self):
        self.assertEqual(
            cli.parse_models(RAW_MODELS),
            [
                ("gemini-helium-high", "Gemini Helium (High)"),
                ("claude-sonnet-5-5-high", "Claude Sonnet 5.5 (High)"),
            ],
        )


class UsageFetchTest(unittest.TestCase):
    def test_fetch_calls_the_unmodified_cli_without_a_shell(self):
        completed = SimpleNamespace(returncode=0, stdout=RAW_USAGE, stderr="")

        with patch("subprocess.run", return_value=completed) as run:
            result = cli.fetch()

        run.assert_called_once_with(
            ["agy", "usage", "--json"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(
            [group["id"] for group in result["groups"]],
            ["gemini", "claude_gpt"],
        )


if __name__ == "__main__":
    unittest.main()
