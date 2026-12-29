"""Contract tests for the headless agy tool."""
import importlib.util
from pathlib import Path
import shlex
import sys
import unittest

from hermes_sdk import ToolError
from hermes_sdk.testing import FakeServices, TestHost

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "headless_agy",
        ROOT / "__init__.py",
        submodule_search_locations=[str(ROOT)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeTools:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def call(self, name, args):
        self.calls.append((name, args))
        return self.result


class HeadlessToolTest(unittest.TestCase):
    def test_plugin_declares_only_the_headless_tool(self):
        module = _load()
        self.assertEqual(module.plugin.model_factories, ())
        self.assertEqual([tool.name for tool in module.plugin.tools], ["agy_ask"])

    def test_tool_runs_agy_print_through_hermes_terminal(self):
        module = _load()
        tools = FakeTools({"output": "pong\n", "exit_code": 0})
        with TestHost(module.plugin, services=FakeServices(tools=tools)) as host:
            result = host.call_tool("agy_ask", {"prompt": "Reply pong"})

        self.assertEqual(result, "pong\n")
        self.assertEqual(len(tools.calls), 1)
        name, args = tools.calls[0]
        self.assertEqual(name, "terminal")
        argv = shlex.split(args["command"])
        self.assertEqual(argv[:3], ["agy", "-p", "Reply pong"])
        self.assertIn("--output-format", argv)
        self.assertEqual(args["timeout"], 600)

    def test_tool_uses_the_saved_model(self):
        module = _load()
        tools = FakeTools({"output": "pong\n", "exit_code": 0})
        services = FakeServices(tools=tools, state={"model": "gemini-helium-high"})
        with TestHost(module.plugin, services=services) as host:
            host.call_tool("agy_ask", {"prompt": "Reply pong"})

        _, args = tools.calls[0]
        argv = shlex.split(args["command"])
        model_index = argv.index("--model")
        self.assertEqual(argv[model_index + 1], "gemini-helium-high")

    def test_tool_reports_a_failed_cli_run(self):
        module = _load()
        tools = FakeTools({"output": "", "exit_code": 1, "error": "boom"})
        with TestHost(module.plugin, services=FakeServices(tools=tools)) as host:
            result = host.call_tool("agy_ask", {"prompt": "Reply pong"})

        self.assertIsInstance(result, ToolError)
        self.assertEqual(result.message, "boom")
        self.assertEqual(result.details["exit_code"], "1")

    def test_tool_passes_through_a_non_dict_result(self):
        module = _load()
        tools = FakeTools("pong")
        with TestHost(module.plugin, services=FakeServices(tools=tools)) as host:
            result = host.call_tool("agy_ask", {"prompt": "Reply pong"})

        self.assertEqual(result, "pong")

    def test_tool_reports_an_error_without_an_exit_code(self):
        module = _load()
        tools = FakeTools({"output": "", "exit_code": None, "error": "boom"})
        with TestHost(module.plugin, services=FakeServices(tools=tools)) as host:
            result = host.call_tool("agy_ask", {"prompt": "Reply pong"})

        self.assertIsInstance(result, ToolError)
        self.assertEqual(result.message, "boom")
        self.assertEqual(result.details, {})

    def test_tool_preserves_a_pending_terminal_approval(self):
        module = _load()
        pending = {
            "output": "",
            "exit_code": -1,
            "error": "",
            "status": "pending_approval",
            "approval_pending": True,
            "command": "agy -p 'Reply pong' --output-format text",
            "description": "command flagged",
        }
        tools = FakeTools(pending)
        with TestHost(module.plugin, services=FakeServices(tools=tools)) as host:
            result = host.call_tool("agy_ask", {"prompt": "Reply pong"})

        self.assertEqual(result, pending)


if __name__ == "__main__":
    unittest.main()
