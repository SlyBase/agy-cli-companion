"""Packaging contract: public names, public imports and portable source."""
import ast
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest

import hermes_sdk

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "package_agy",
        ROOT / "__init__.py",
        submodule_search_locations=[str(ROOT)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class PackageTest(unittest.TestCase):
    def test_source_has_no_machine_local_path(self):
        tree = ast.parse((ROOT / "__init__.py").read_text(encoding="utf-8"))
        literals = [
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        ]
        for value in literals:
            self.assertNotIn("/home/", value)
            self.assertNotIn("/Users/", value)
            self.assertFalse(value.startswith("/"))

    def test_manifest_and_package_use_the_public_name(self):
        manifest = (ROOT / "plugin.yaml").read_text(encoding="utf-8")
        package = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn("name: agy-cli-companion", manifest)
        self.assertIn('name = "hermes-agy-cli-companion"', package)

    def test_manifest_declares_the_standalone_tool(self):
        manifest = (ROOT / "plugin.yaml").read_text(encoding="utf-8")
        self.assertIn("kind: standalone", manifest)
        self.assertIn("provides_tools:\n  - agy_ask", manifest)
        self.assertNotIn("kind: model-provider", manifest)

    def test_plugin_imports_no_private_core_modules(self):
        tree = ast.parse((ROOT / "__init__.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                self.assertFalse(name.startswith(("agent", "providers", "hermes_cli")))

    def test_plugin_imports_as_an_isolated_package(self):
        hermes_root = Path(hermes_sdk.__file__).resolve().parents[1]
        env = dict(os.environ, PYTHONPATH=str(hermes_root))
        script = (
            "import importlib.util, sys; "
            "from pathlib import Path; "
            "root = Path(sys.argv[1]); "
            "spec = importlib.util.spec_from_file_location("
            "'isolated_agy', root / '__init__.py', "
            "submodule_search_locations=[str(root)]); "
            "module = importlib.util.module_from_spec(spec); "
            "sys.modules[spec.name] = module; "
            "spec.loader.exec_module(module); "
            "print(module.plugin is not None)"
        )

        result = subprocess.run(
            [sys.executable, "-P", "-c", script, str(ROOT)],
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
            cwd=ROOT,
        )

        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        self.assertIn("True", result.stdout)


if __name__ == "__main__":
    unittest.main()
