# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import json
import os
import shutil
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch
import academic
import app
import doctor
import research
import review

class AcademicTests(unittest.TestCase):
    def test_starters(self):
        for name, cls in {"course":"article", "ieee":"IEEEtran", "acm":"acmart", "springer":"llncs", "elsevier":"elsarticle", "dissertation":"report", "poster":"article", "slides":"beamer"}.items():
            with self.subTest(name=name):
                tex=research.template(name)
                self.assertIn("{"+cls+"}",tex)
                self.assertIn(r"\end{document}",tex)
        self.assertIn("aspectratio=43",research.template("slides",aspect="4:3"))
        self.assertIn("paperwidth=118.900cm,paperheight=84.100cm",research.template("poster"))
        self.assertIn("paperwidth=84.100cm,paperheight=118.900cm",research.template("poster",orientation="portrait"))
        self.assertIn("paperwidth=90.000cm,paperheight=50.625cm",research.template("poster",size="16:9"))
        self.assertIn("paperwidth=80.000cm,paperheight=60.000cm",research.template("poster",size="custom",width=80,height=60))
        for kwargs in ({"width":"NaN","height":80},{"width":151,"height":80},{"width":"80cm","height":80}):
            with self.assertRaises(ValueError):academic.poster_dimensions("custom",**kwargs)
        with self.assertRaises(ValueError):academic.poster_dimensions("invalid")
    def test_course_starter(self):
        tex=research.template("course")
        for heading in ("Objective","Method","Results","Discussion","Conclusion"):
            self.assertIn(r"\section{"+heading+"}",tex)
        self.assertIn("Student Name",tex)
        self.assertNotIn(r"\includegraphics",tex)
        self.assertFalse(any(line.startswith(r"\bibliography{") for line in tex.splitlines()))
    @unittest.skipUnless(not os.environ.get("LATEXUNO_FAST_TESTS") and shutil.which("latexmk") and shutil.which("pdflatex"), "TeX not installed")
    def test_course_starter_real_pdf(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"main.tex").write_text(research.template("course"),encoding="utf-8")
            (p/"references.bib").write_text("% Add references here\n",encoding="utf-8")
            result=app.compile_project(p)
            self.assertTrue(result["ok"],result["log"])
            self.assertTrue((p/".preview.pdf").read_bytes().startswith(b"%PDF"))
    def test_unfilled_research_starters_do_not_require_bibliography(self):
        for name in ("article", "report", "thesis", "notes", "course", "ieee", "acm", "springer", "elsevier", "dissertation"):
            with self.subTest(name=name):
                tex=research.template(name)
                self.assertFalse(any(line.startswith((r"\bibliography{", r"\bibliographystyle{")) for line in tex.splitlines()))
        self.assertIn(r"\begin{abstract}", research.template("article"))
        self.assertIn("Student ID", research.template("course"))

    def test_missing_package_hint(self):
        self.assertIn("foo.sty",doctor.build_hints("! LaTeX Error: File `foo.sty' not found.")[0])
    def test_ris_import(self):
        sample="TY  - JOUR\nAU  - Example, A\nTI  - A & B\nPY  - 2025/01\nDO  - 10.1234/abc\nER  -\n"
        result=research.ris_to_bib(sample*2, {"example2025"})
        self.assertEqual([e["key"] for e in research.entries(result)],["example20252","example20253"])
        self.assertIn(r"A \& B",result)
        self.assertIn("10.1234/abc",result)
        with self.assertRaises(ValueError):research.ris_to_bib("TY  - JOUR\nTI  - Incomplete")
    def test_review_anchors_and_limits(self):
        state={"comments":[],"baselines":{"main.tex":"First\nSecond\n"}}
        review.add_comment(state,"main.tex","First\nSecond\n",2,"Check wording","Reviewer")
        result=review.compare(state,"main.tex","First\nChanged\n")
        self.assertTrue(result["comments"][0]["stale"])
        self.assertTrue(result["changed"])
        self.assertIn("+Changed\n",result["diff"])
        with self.assertRaises(ValueError):review.require_revision("changed",review.revision("original"))
        self.assertTrue(review.compare({"comments":[],"baselines":{"main.tex":"a\n"*3001}},"main.tex","b")["truncated"])

class ReviewHTTPTests(unittest.TestCase):
    def test_review_and_ris_roundtrip(self):
        with tempfile.TemporaryDirectory() as d, patch.object(app,"ROOT",Path(d)):
            p=Path(d)/"paper";p.mkdir()
            source=p/"main.tex";source.write_text("First\nSecond\n",encoding="utf-8")
            server=ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f"http://127.0.0.1:{server.server_port}"
            def request(route, data=None):
                req=Request(base+route, data=json.dumps(data).encode() if data is not None else None,
                            headers={"Content-Type":"application/json","X-LaTeXuno-Token":app.TOKEN})
                with urlopen(req,timeout=5) as response:return json.load(response)
            def get():return request("/api/review?project=paper&file=main.tex&token="+app.TOKEN)
            def action(kind,rev,**kw):return request("/api/review",{"project":"paper","file":"main.tex","action":kind,"revision":rev,**kw})
            try:
                initial=get(); tracked=action("track",initial["revision"])
                self.assertTrue(tracked["tracked"])
                noted=action("comment",tracked["revision"],line=2,body="Review",author="Student")
                self.assertEqual(len(noted["comments"]),1)
                source.write_text("New\n",encoding="utf-8")
                with self.assertRaises(HTTPError):action("accept",noted["revision"])
                latest=get();self.assertTrue(latest["changed"])
                self.assertTrue(latest["comments"][0]["stale"])
                action("restore-copy",latest["revision"],target="main-baseline.tex")
                self.assertEqual((p/"main-baseline.tex").read_text(),"First\nSecond\n")
                self.assertEqual(source.read_text(),"New\n")
                with self.assertRaises(HTTPError):action("restore-copy",latest["revision"],target="main.tex")
                with self.assertRaises(HTTPError):action("restore-copy",latest["revision"],target="../escape.tex")
                accepted=action("accept",latest["revision"])
                self.assertFalse(accepted["changed"])
                resolved=action("resolve",accepted["revision"],id=noted["comments"][0]["id"],resolved=True)
                self.assertTrue(resolved["comments"][0]["resolved"])
                self.assertNotIn(review.META,app.files(p))
                imported=request("/api/ris-import",{"project":"paper","name":"library.bib","text":"TY  - JOUR\nTI  - Sample\nER  -\n"})
                self.assertEqual(imported["count"],1)
                with self.assertRaises(HTTPError):request("/api/ris-import",{"project":"paper","name":"library.bib","text":"TY  - JOUR\nTI  - Sample\nER  -\n"})
            finally:
                server.shutdown();server.server_close();thread.join(5)
