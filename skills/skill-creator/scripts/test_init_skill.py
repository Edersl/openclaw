#!/usr/bin/env python3
"""
Regression tests for skill initialization.
"""

import ast
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import TestCase, main

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import init_skill


class TestInitSkill(TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp(prefix="test_init_skill_"))

    def tearDown(self):
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)

    def _init(self, name, resources=None, examples=False):
        with redirect_stdout(StringIO()):
            return init_skill.init_skill(name, self.temp_dir, resources or [], examples)

    # ---- SKILL.md frontmatter -------------------------------------------

    def test_generated_description_placeholder_is_yaml_string(self):
        skill_dir = self._init("yaml-description-skill")

        self.assertIsNotNone(skill_dir)
        content = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
        frontmatter = content.split("---", 2)[1]

        self.assertIn("description: '[TODO:", frontmatter)

        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")

        parsed = yaml.safe_load(frontmatter)

        self.assertIsInstance(parsed["description"], str)
        self.assertTrue(parsed["description"].startswith("[TODO: Complete"))

    # ---- name normalisation --------------------------------------------

    def test_normalize_skill_name_lowercases(self):
        self.assertEqual(init_skill.normalize_skill_name("MySkill"), "myskill")

    def test_normalize_skill_name_replaces_spaces_with_hyphens(self):
        self.assertEqual(init_skill.normalize_skill_name("my skill"), "my-skill")

    def test_normalize_skill_name_collapses_multiple_separators(self):
        self.assertEqual(init_skill.normalize_skill_name("my  --  skill"), "my-skill")

    def test_normalize_skill_name_strips_leading_trailing_hyphens(self):
        self.assertEqual(init_skill.normalize_skill_name("-foo-"), "foo")

    def test_title_case_skill_name(self):
        self.assertEqual(init_skill.title_case_skill_name("my-skill"), "My Skill")

    # ---- error cases ---------------------------------------------------

    def test_existing_directory_returns_none(self):
        self._init("existing-skill")
        result = self._init("existing-skill")
        self.assertIsNone(result)

    # ---- resource directory creation -----------------------------------

    def test_creates_scripts_directory_without_examples(self):
        skill_dir = self._init("scripts-skill", resources=["scripts"])
        self.assertIsNotNone(skill_dir)
        self.assertTrue((skill_dir / "scripts").is_dir())
        self.assertFalse((skill_dir / "scripts" / "example.py").exists())

    def test_creates_references_directory_without_examples(self):
        skill_dir = self._init("refs-skill", resources=["references"])
        self.assertIsNotNone(skill_dir)
        self.assertTrue((skill_dir / "references").is_dir())
        self.assertFalse((skill_dir / "references" / "api_reference.md").exists())

    def test_creates_assets_directory_without_examples(self):
        skill_dir = self._init("assets-skill", resources=["assets"])
        self.assertIsNotNone(skill_dir)
        self.assertTrue((skill_dir / "assets").is_dir())

    # ---- example script generation -------------------------------------

    def test_example_script_is_created_with_examples_flag(self):
        skill_dir = self._init("example-skill", resources=["scripts"], examples=True)
        self.assertIsNotNone(skill_dir)
        script = skill_dir / "scripts" / "example.py"
        self.assertTrue(script.exists())

    def test_example_script_is_executable(self):
        skill_dir = self._init("exec-skill", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        self.assertTrue(script.stat().st_mode & 0o111, "example.py should be executable")

    def test_example_script_is_valid_python(self):
        skill_dir = self._init("valid-py-skill", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        source = script.read_text(encoding="utf-8")
        # Raises SyntaxError if the generated script is not valid Python.
        ast.parse(source)

    def test_example_script_contains_skill_name(self):
        skill_dir = self._init("my-tool", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        source = script.read_text(encoding="utf-8")
        self.assertIn("my-tool", source)

    def test_example_script_has_main_guard(self):
        skill_dir = self._init("guard-skill", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        source = script.read_text(encoding="utf-8")
        self.assertIn('if __name__ == "__main__"', source)

    def test_example_script_has_argparse(self):
        skill_dir = self._init("argparse-skill", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        source = script.read_text(encoding="utf-8")
        self.assertIn("argparse", source)

    def test_example_script_has_no_remaining_todo(self):
        skill_dir = self._init("no-todo-skill", resources=["scripts"], examples=True)
        script = skill_dir / "scripts" / "example.py"
        source = script.read_text(encoding="utf-8")
        self.assertNotIn("# TODO:", source)


if __name__ == "__main__":
    main()
