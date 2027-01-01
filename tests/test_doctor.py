# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import os
import shutil
import tempfile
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

    def test_format_lookup_uses_engine_and_program_name(self):
        for engine, binary in (("pdflatex", "pdftex"), ("xelatex", "xetex"), ("lualatex", "luahbtex")):
            with self.subTest(engine=engine), patch("doctor.shutil.which", return_value="/fake/tool"), patch(
                    "doctor.probe", return_value=(True, "found")) as probe:
                doctor.environment(engine)
                self.assertIn(["-progname="+engine, "-engine="+binary, engine+".fmt"],
                              [call.args[1] for call in probe.call_args_list])
    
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


class TestPdfTests(unittest.TestCase):
    def test_rejects_unknown_engine_before_lookup(self):
        with patch("doctor.shutil.which") as which, self.assertRaises(ValueError):
            doctor.smoke_build("custom")
        which.assert_not_called()

    def test_fresh_build_after_missing_compiler(self):
        folders = []

        def compile_sample(command, cwd, env, timeout):
            folders.append(cwd)
            self.assertEqual(list(cwd.iterdir()), [cwd / "sample.tex"])
            self.assertEqual((cwd / "sample.tex").read_text(encoding="ascii"),
                             "\\documentclass{article}\n\\begin{document}\nHello, LaTeXuno!\n\\end{document}\n")
            self.assertEqual(command[0], "/tools/pdflatex")
            self.assertIn("-no-shell-escape", command)
            self.assertEqual(timeout, 20)
            (cwd / "sample.pdf").write_bytes(b"%PDF-1.5\n")
            return 0, b"", "finished"

        with patch("doctor.shutil.which", side_effect=["/tools/pdflatex", None, "/tools/pdflatex"]), patch(
                "doctor.probe", return_value=(True, "TeX Live")), patch(
                "doctor.builds.execute", side_effect=compile_sample):
            results = [doctor.smoke_build("pdflatex") for _ in range(3)]
        self.assertEqual([r["status"] for r in results], ["pass", "error", "pass"])
        self.assertIn("PATH", results[1]["detail"])
        self.assertEqual(len(set(folders)), 2)
        self.assertFalse(any(p.exists() for p in folders))

    def test_miktex_disables_installer_and_shell_escape(self):
        command = doctor.sample_command("xelatex", "MiKTeX-XeTeX")
        self.assertIn("--disable-installer", command)
        self.assertIn("--disable-write18", command)

    def test_broken_version_check_never_builds(self):
        with patch("doctor.shutil.which", return_value="pdflatex"), patch(
                "doctor.probe", return_value=(False, "broken")), patch("doctor.builds.execute") as run:
            self.assertEqual(doctor.smoke_build("pdflatex")["status"], "error")
            run.assert_not_called()

    def test_timeout_missing_class_and_missing_output(self):
        with patch("doctor.shutil.which", return_value="pdflatex"), patch(
                "doctor.probe", return_value=(True, "TeX Live")), patch("doctor.builds.execute") as run:
            for response, message in [
                ((-1, b"", "timeout"), "timed out"),
                ((1, b"File 'article.cls' not found", "finished"), "class is missing"),
                ((0, b"Output written", "finished"), "without a PDF"),
            ]:
                with self.subTest(message=message):
                    run.return_value = response
                    result = doctor.smoke_build("pdflatex")
                    self.assertEqual(result["status"], "error")
                    self.assertIn(message, result["detail"])

    @unittest.skipUnless(not os.environ.get("LATEXUNO_FAST_TESTS") and shutil.which("pdflatex"), "pdflatex unavailable")
    def test_real_pdf_recovers_when_path_is_restored(self):
        def check(expected):
            result = doctor.smoke_build("pdflatex")
            self.assertEqual(result["status"], expected, result["detail"])

        check("pass")
        with tempfile.TemporaryDirectory() as empty, patch.dict(os.environ, PATH=empty):
            check("error")
        check("pass")
