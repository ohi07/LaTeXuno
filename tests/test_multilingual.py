# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import unittest
from unittest.mock import patch
import multilingual as m


class MultilingualTests(unittest.TestCase):
    def test_detect_scripts_ignore_comments_and_ascii(self):
        found = m.samples({"main.tex": "\\textbf{বাংলা} العربية हिन्दी % বাংলা\n% হরফ\nPlain English"})
        self.assertEqual(set(found), {"Bangla", "Arabic", "Devanagari"})
        self.assertEqual(found["Bangla"], "বাংলা")
        self.assertEqual(m.samples({"main.tex": "Plain English"}), {})

    def test_advisory(self):
        texts = {"main.tex": "বাংলা"}
        self.assertIn("XeLaTeX", m.advisory(texts, "pdflatex")[0]["detail"])
        self.assertIn("shaping", m.advisory(texts, "xelatex")[0]["detail"])

    def test_glyph_log_patterns(self):
        self.assertTrue(m.glyph_problem("Missing character: There is no ব in font Latin Modern"))
        self.assertTrue(m.glyph_problem("! LaTeX Error: Unicode character ব (U+09AC)\n               not set up for use with LaTeX."))
        self.assertFalse(m.glyph_problem("Output written on sample.pdf"))
        self.assertIn("PDF", m.glyph_hint("Missing character: no glyph"))

    def test_font_injection_rejected(self):
        for font in ["X}\\input{bad}", "X[bad]", "X%bad"]:
            with self.assertRaises(ValueError):
                m.sample_probe({}, "xelatex", font)
        with self.assertRaises(ValueError):
            m.sample_probe({}, "pdflatex", "Noto Serif Bengali")

    def test_probe_generated_sample_and_success(self):
        def fake_execute(command, cwd, env, timeout):
            source = (cwd / "sample.tex").read_text(encoding="utf-8")
            self.assertIn("বাংলা", source)
            self.assertIn("\\setmainfont{Noto Serif Bengali}", source)
            self.assertNotIn("\\input", source)
            self.assertIn("-no-shell-escape", command)
            self.assertEqual(timeout, 20)
            (cwd / "sample.pdf").write_bytes(b"%PDF")
            return 0, b"Output written", "finished"
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", side_effect=fake_execute):
            result = m.sample_probe({"main.tex": r"\\input{secret} বাংলা"}, "xelatex", "Noto Serif Bengali")
            self.assertEqual(result["status"], "pass")
            self.assertIn("does not verify", result["detail"])

    def test_probe_glyph_warning_on_successful_exit(self):
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", return_value=(0, b"Missing character: no glyph", "finished")):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "warning")

    def test_probe_failure_is_not_pass(self):
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", return_value=(1, b"Class not found", "finished")):
            self.assertEqual(m.sample_probe({"main.tex": "বাংলা"}, "xelatex")["status"], "error")

    def test_no_probe_for_plain_ascii(self):
        with patch("multilingual.builds.execute") as execute:
            self.assertEqual(m.sample_probe({"main.tex": "hello"}, "xelatex")["status"], "warning")
            execute.assert_not_called()

    def test_probe_missing_glyph_message_is_actionable(self):
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", return_value=(0, b"Missing character: no glyph", "finished")):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "warning")
            self.assertIn("Bangla-capable font such as Noto Serif Bengali", result["detail"])
            self.assertIn("summary", result)
            self.assertIn("details", result)
            self.assertNotIn("font is absent", result["detail"].lower())
            self.assertIn("shaping", result["details"].lower())
            self.assertIn("direction", result["details"].lower())

    def test_probe_inconclusive_is_distinct(self):
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", return_value=(1, b"Class not found", "finished")):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "error")
            self.assertIn("couldn't confirm", result["summary"].lower())
            self.assertIn("try the check again", result["summary"].lower())
            self.assertIn("show details", result["summary"].lower())
            self.assertIn("copy report", result["summary"].lower())
            self.assertNotIn("after reviewing your tex setup", result["summary"].lower())
            self.assertNotIn("missing characters may not appear correctly", result["summary"].lower())

    def test_probe_pass_mentions_limitations(self):
        def fake_execute(command, cwd, env, timeout):
            (cwd / "sample.pdf").write_bytes(b"%PDF")
            return 0, b"Output written", "finished"
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", side_effect=fake_execute):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "pass")
            self.assertIn("No missing-glyph warning", result["summary"])
            self.assertIn("shaping", result["details"].lower())
            self.assertIn("direction", result["details"].lower())

    def test_missing_glyph_summary_says_the_sample_built(self):
        def fake_execute(command, cwd, env, timeout):
            (cwd / "sample.pdf").write_bytes(b"%PDF")
            return 0, b"Missing character: no glyph", "finished"
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", side_effect=fake_execute):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "warning")
            self.assertIn("built successfully", result["summary"])
            self.assertIn("check your own document", result["summary"])
            self.assertIn("may not appear correctly", result["summary"])
            self.assertNotIn("font is missing", result["summary"].lower())

    def test_pass_summary_reassures_before_details(self):
        def fake_execute(command, cwd, env, timeout):
            (cwd / "sample.pdf").write_bytes(b"%PDF")
            return 0, b"Output written", "finished"
        with patch("multilingual.shutil.which", return_value="/fake/xelatex"), patch(
                "multilingual.doctor.probe", return_value=(True, "XeTeX")), patch(
                "multilingual.builds.execute", side_effect=fake_execute):
            result = m.sample_probe({"main.tex": "বাংলা"}, "xelatex")
            self.assertEqual(result["status"], "pass")
            self.assertIn("built successfully", result["summary"])
            self.assertIn("does not guarantee", result["summary"])
            self.assertNotIn("shaping", result["summary"].lower())
            self.assertIn("shaping", result["details"].lower())
            self.assertIn("direction", result["details"].lower())

    def test_glyph_hint_actionable(self):
        hint = m.glyph_hint("Missing character: no glyph", found={"Bangla": "বাংলা"}, engine="pdflatex")
        self.assertIn("Bangla-capable font", hint)
        self.assertIn("XeLaTeX or LuaLaTeX", hint)
        self.assertEqual(m.glyph_hint("all good"), "")
