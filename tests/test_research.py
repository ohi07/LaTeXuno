# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import tempfile
import unittest
import os
import shutil
from pathlib import Path
import research
import app

class ResearchTests(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(research.entries("@article{smith2025, title={Test}}\n@string{x={x}}"), [{"type":"article","key":"smith2025"}])

    def test_doi_metadata(self):
        bib=research.doi_to_bib("10.1234/example", {"type":"journal-article","author":[{"family":"Smith","given":"A"}],"issued":{"date-parts":[[2025]]},"title":["A & B"],"container-title":["Journal"]})
        self.assertIn(r"A \& B",bib)
        self.assertEqual(research.entries(bib)[0]["key"],"smith2025")

    def test_invalid_doi(self):
        with self.assertRaises(ValueError):
            research.lookup_doi("https://example.com")

    @unittest.skipUnless(shutil.which("git"),"Git unavailable")
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text("first")
            self.assertTrue(research.snapshot(p,["main.tex"],"first")["changed"])
            self.assertFalse(research.snapshot(p,["main.tex"],"same")["changed"])
            (p/"main.tex").write_text("second")
            self.assertTrue(research.snapshot(p,["main.tex"],"second")["changed"])
            self.assertEqual([h["message"] for h in research.history(p)],["second","first"])
            self.assertEqual((p/"main.tex").read_text(),"second")

    @unittest.skipUnless(not os.environ.get("LATEXUNO_FAST_TESTS") and shutil.which("latexmk") and shutil.which("pdflatex"),"TeX unavailable")
    def test_template(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(research.template("article").replace(r"\section{Introduction}",r"\section{Introduction}"+"\n"+r"See \cite{key}.").replace(r"% \bibliography",r"\bibliography"))
            (p/"references.bib").write_text("@article{key, title={Example}, author={Smith, A}, journal={Journal}, year={2025}}")
            result=app.compile_project(p)
            self.assertTrue(result["ok"],result["log"])
            self.assertNotIn("undefined citations",result["log"].lower())

if __name__=="__main__":
    unittest.main()
