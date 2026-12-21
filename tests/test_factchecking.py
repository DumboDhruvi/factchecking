"""Offline unit and smoke tests for factchecking."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

import image_to_text
import prompt
import user_input


class TestFactChecking(unittest.TestCase):
    def test_version_exported(self):
        self.assertEqual(prompt.__version__, "1.0.0")

    def test_empty_claim_raises(self):
        with self.assertRaises(ValueError):
            prompt.fact_check_detailed("   ")

    def test_offline_heuristic_known_and_sensational(self):
        accurate = prompt.fact_check_detailed(
            "Water boils at 100 degrees Celsius at standard atmospheric pressure.",
            api_key="",
        )
        self.assertEqual(accurate.verdict, "Likely Accurate")
        self.assertTrue(accurate.demo_mode)

        misleading = prompt.fact_check_detailed(
            "SHOCKING SECRET: Drinking bleach cures every virus guaranteed 100%!",
            api_key="",
        )
        self.assertEqual(misleading.verdict, "Likely Misleading")

        clickbait = prompt.fact_check_detailed(
            "SHOCKING miracle secret hoax they don't want you to know ALWAYS!!!",
            api_key="",
        )
        self.assertEqual(clickbait.verdict, "Likely Misleading")

        neutral = prompt.fact_check_detailed(
            "A local bakery opened on Tuesday morning.",
            api_key="",
        )
        self.assertEqual(neutral.verdict, "Needs Verification")

        formatted = prompt.fact_check("Water boils at 100 degrees Celsius.", api_key="")
        self.assertIn("Verdict: Likely Accurate", formatted)

    def test_openai_client_integration_mocked(self):
        fake_client = MagicMock()
        fake_client.chat.completions.create.return_value = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Likely Accurate. Multiple peer-reviewed sources confirm this."
                    )
                )
            ]
        )
        res = prompt.fact_check_detailed(
            "Peer-reviewed claim.",
            model="gpt-4o-mini",
            client=fake_client,
        )
        self.assertFalse(res.demo_mode)
        self.assertEqual(res.verdict, "Likely Accurate")
        self.assertEqual(res.provider, "openai:gpt-4o-mini")
        fake_client.chat.completions.create.assert_called_once()

    def test_image_to_text_guards_and_mocked_reader(self):
        with self.assertRaises(FileNotFoundError):
            image_to_text.image_to_text("does_not_exist.png")

        with tempfile.NamedTemporaryFile(suffix=".png") as tmp:
            fake_reader = MagicMock()
            fake_reader.readtext.return_value = [
                (None, "Hello", 0.99),
                (None, "World", 0.98),
            ]
            text = image_to_text.image_to_text(tmp.name, reader=fake_reader)
            self.assertEqual(text, "Hello World")

    def test_user_input_retry_returns_value(self):
        with patch("builtins.input", side_effect=["abc", "9", "2", "Sample claim"]), patch("builtins.print"):
            result = user_input.input_func()
        self.assertEqual(result, "Sample claim")

    @unittest.skipUnless(importlib.util.find_spec("streamlit") is not None, "streamlit not installed")
    def test_streamlit_dashboard_smoke(self):
        from streamlit.testing.v1 import AppTest

        app_path = Path(__file__).resolve().parent.parent / "app.py"
        at = AppTest.from_file(str(app_path)).run(timeout=15)
        self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
