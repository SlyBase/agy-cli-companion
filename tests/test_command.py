"""Contract tests for the /agy slash command."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hermes_sdk.testing import FakeServices, FakeSession, TestHost

from test_headless_tool import _load
from test_provider import RAW_MODELS, RAW_USAGE


class PickingSession(FakeSession):
    def __init__(self, answer):
        super().__init__(session_id="session")
        self.answer = answer
        self.asked = []

    def _ask(self, question, choices):
        self.asked.append((question, tuple(choices)))
        return self.answer


class UsageCommandTest(unittest.TestCase):
    def test_usage_lists_gemini_before_claude_and_gpt(self):
        module = _load()
        payload = module.cli.parse_usage(RAW_USAGE)

        with patch.object(module.cli, "fetch", return_value=payload):
            with TestHost(module.plugin, services=FakeServices()) as host:
                result = host.run_command("agy", "usage")

        self.assertIsInstance(result, str)
        self.assertLess(result.index("Gemini"), result.index("Claude / GPT"))
        self.assertIn("weekly", result)
        self.assertIn("5h", result)
        self.assertIn("25.0%", result)
        self.assertIn("ChatGPT", result)
        self.assertLess(result.index("Gemini"), result.index("ChatGPT"))
        self.assertLess(result.index("ChatGPT"), result.index("Claude / GPT"))

    def test_models_lists_ids_and_labels(self):
        module = _load()
        models = module.cli.parse_models(RAW_MODELS)

        with patch.object(module.cli, "fetch_models", return_value=models):
            with TestHost(module.plugin, services=FakeServices()) as host:
                result = host.run_command("agy", "models")

        self.assertIn("gemini-helium-high", result)
        self.assertIn("Gemini Helium (High)", result)
        self.assertIn("claude-sonnet-5-5-high", result)

    def test_model_picker_stores_the_selected_model(self):
        module = _load()
        models = module.cli.parse_models(RAW_MODELS)
        session = PickingSession("gemini-helium-high")
        services = FakeServices(session=session)

        with patch.object(module.cli, "fetch_models", return_value=models):
            with TestHost(module.plugin, services=services) as host:
                result = host.run_command("agy", "model")
                stored_model = services.state.get("model")

        self.assertIn("gemini-helium-high", result)
        self.assertEqual(stored_model, "gemini-helium-high")
        self.assertEqual(len(session.asked), 1)
        _, choices = session.asked[0]
        self.assertEqual(
            [choice.value for choice in choices],
            ["gemini-helium-high", "claude-sonnet-5-5-high"],
        )
        self.assertEqual(choices[0].label, "Gemini Helium (High)")

    def test_model_command_accepts_a_listed_model_id(self):
        module = _load()
        models = module.cli.parse_models(RAW_MODELS)
        session = PickingSession(None)
        services = FakeServices(session=session)

        with patch.object(module.cli, "fetch_models", return_value=models):
            with TestHost(module.plugin, services=services) as host:
                result = host.run_command("agy", "model gemini-helium-high")
                stored_model = services.state.get("model")

        self.assertIn("gemini-helium-high", result)
        self.assertEqual(stored_model, "gemini-helium-high")
        self.assertEqual(session.asked, [])


if __name__ == "__main__":
    unittest.main()
