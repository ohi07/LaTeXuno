# SPDX-License-Identifier: Apache-2.0
"""Opt-in real-TeX acceptance tests. Missing tools fail, never silently pass."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import app
import doctor
import research

@unittest.skipUnless(os.environ.get("LATEXUNO_REAL_TEX") == "1", "Dedicated real-TeX integration job")
class RealTemplates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for tool in ("pdflatex", "latexmk", "kpsewhich"):
            if not shutil.which(tool):
                raise AssertionError("Required TeX tool missing: " + tool)
        result = doctor.smoke_build("pdflatex")
        if result["status"] != "pass":
            raise AssertionError(result["detail"])

    def build(self, name, **kwargs):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            (project / "main.tex").write_text(research.template(name, **kwargs), encoding="utf-8")
            (project / "references.bib").write_text("% Add references here\n", encoding="utf-8")
            result = app.compile_project(project)
            self.assertTrue(result["ok"], result["log"])
            self.assertTrue((project / ".preview.pdf").read_bytes().startswith(b"%PDF-"))

    def test_core_starters(self):
        for name in ("course", "article", "report", "thesis", "notes", "dissertation", "slides"):
            with self.subTest(template=name):
                self.build(name)

    def test_posters_and_slide_sizes(self):
        for size, orientation in (("a0", "landscape"), ("a3", "portrait"), ("16:9", "landscape")):
            with self.subTest(size=size, orientation=orientation):
                self.build("poster", size=size, orientation=orientation)
        self.build("slides", aspect="4:3")

    def test_publisher_starters(self):
        for name, klass in (("ieee", "IEEEtran.cls"), ("acm", "acmart.cls"), ("springer", "llncs.cls"), ("elsevier", "elsarticle.cls")):
            with self.subTest(template=name):
                lookup = subprocess.run(["kpsewhich", "-progname=pdflatex", klass], capture_output=True, timeout=10)
                if lookup.returncode or not lookup.stdout.strip():
                    self.skipTest("Optional publisher class unavailable: "+klass)
                self.build(name)
