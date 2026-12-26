# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import unittest
from unittest.mock import patch
import doctor


class DoctorTests(unittest.TestCase):
    def test_recovery_without_cache(self):
        with patch("doctor.shutil.which", return_value="/fake/tool"), patch(
                "doctor.probe", return_value=(True, "version")):
            self.assertTrue(all(c["status"] == "pass" for c in doctor.environment("pdflatex")))
        with patch("doctor.shutil.which", return_value=None):
            self.assertEqual(doctor.environment("pdflatex")[0]["status"], "error")
        with patch("doctor.shutil.which", return_value="/fake/tool"), patch(
                "doctor.probe", return_value=(True, "version")):
            self.assertEqual(doctor.environment("pdflatex")[0]["status"], "pass")

    def test_present_but_broken(self):
        with patch("doctor.shutil.which", return_value="/fake/tool"), patch(
                "doctor.probe", side_effect=[(True, "version"), (False, "broken"), (False, ""), (False, "")]):
            results = doctor.environment("pdflatex")
            self.assertEqual(results[1]["status"], "error")
            self.assertEqual(results[-1]["status"], "warning")

    def test_project_references(self):
        sources = {"main.tex": r"\documentclass{article}\usepackage{fontspec}\input{section}\includegraphics{figures/ok}\bibliography{refs}",
                   "section.tex": r"\includegraphics{figures/missing}"}
        checks = doctor.project_checks(sources, list(sources)+["figures/ok.png", "refs.bib"], "main.tex", "pdflatex")
        self.assertTrue(any(c["name"] == "Compiler suggestion" for c in checks))
        self.assertEqual([c["detail"].split()[0] for c in checks if c["name"] == "Referenced file"], ["figures/missing"])

    def test_root_hint(self):
        sources = {"main.tex": r"\documentclass{article}", "chapters/ch.tex": "% !TeX root = ../main.tex\n"}
        checks = doctor.project_checks(sources, list(sources), "chapters/ch.tex", "pdflatex")
        self.assertIn("main.tex; select", checks[0]["detail"])

    def test_hints(self):
        self.assertTrue(doctor.build_hints("I can't find the format file `pdflatex.fmt'!"))
        self.assertTrue(doctor.build_hints("! LaTeX Error: File `foo.sty' not found."))
        self.assertFalse(doctor.build_hints("Normal output"))

    def test_invalid_compiler(self):
        with self.assertRaises(ValueError):
            doctor.environment("invalid")
