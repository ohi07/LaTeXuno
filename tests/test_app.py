# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import tempfile
import unittest
from pathlib import Path
import os
import shutil
import io
import zipfile
import app

class WorkspaceTests(unittest.TestCase):
    def test_compiler_detection_and_validation(self):
        self.assertEqual(set(app.compiler_status()["engines"]), {"pdflatex", "xelatex", "lualatex"})
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):
                app.compile_project(Path(t), compiler="unknown")

    def test_path(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            self.assertEqual(app.safe(p,"figures/test.png"),p/"figures/test.png")
            for name in ("../escape","/absolute","a/../../b","a\\b",".hidden"):
                with self.assertRaises(ValueError):
                    app.safe(p,name)

    def test_symlink_above_workspace_and_inside(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            actual = root / "actual"
            actual.mkdir()
            (actual / "workspace").mkdir()
            alias = root / "alias"
            try:
                alias.symlink_to(actual, target_is_directory=True)
                (actual / "workspace" / "link").symlink_to(actual, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks not available")
            base = alias / "workspace"
            self.assertEqual(app.safe(base, "main.tex"), base / "main.tex")
            with self.assertRaises(ValueError):
                app.safe(base, "link/main.tex")

    def test_files(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(app.START)
            (p/"secret.exe").touch()
            (p/".preview.pdf").touch()
            self.assertEqual(app.files(p),["main.tex"])

    def test_figure_collision_waits_for_confirmation(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            first = app.import_image(p, "flow_plot.png", b"original")
            self.assertEqual(first, {"file": "figures/flow_plot.png", "label": "fig:flow-plot"})
            (p / "figures/flow_plot-2.png").write_bytes(b"second")

            conflict = app.import_image(p, "flow_plot.png", b"new")
            self.assertEqual(conflict, {"suggestion": "flow_plot-3.png"})
            # Cancelling here sends no second request.
            self.assertEqual((p / first["file"]).read_bytes(), b"original")
            self.assertEqual(app.files(p), ["figures/flow_plot-2.png", "figures/flow_plot.png"])

            accepted = app.import_image(p, conflict["suggestion"], b"new")
            self.assertEqual(accepted["file"], "figures/flow_plot-3.png")
            self.assertEqual(accepted["label"], "fig:flow-plot-3")
            self.assertEqual((p / accepted["file"]).read_bytes(), b"new")
            self.assertEqual((p / first["file"]).read_bytes(), b"original")

    def test_figure_labels_include_nested_sources(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            (p / "sections").mkdir()
            (p / "sections/results.tex").write_text(
                r"\label{fig:plot}\label{fig:plot-2}", encoding="utf-8"
            )
            result = app.import_image(p, "plot.pdf", b"pdf")
            self.assertEqual(result, {"file": "figures/plot.pdf", "label": "fig:plot-3"})
            for name in ("plot.jpg", "scan.JPEG"):
                self.assertEqual(app.import_image(p, name, b"jpeg")["file"], "figures/" + name)

    def test_figure_labels_outside_the_diagnostics_preview(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            chapter = p / "sections"
            chapter.mkdir()
            (chapter / "long.tex").write_bytes(b"x" * 1_000_000 + rb"\label{fig:flow-plot}")
            (chapter / "appendix.ltx").write_bytes(rb"\label{fig:flow-plot-2}")
            (chapter / "chart.tikz").write_bytes(rb"\label{fig:flow-plot-3}")
            result = app.import_image(p, "flow_plot.png", b"png")
            self.assertEqual(result["label"], "fig:flow-plot-4")

    def test_figure_paths_stay_in_figures(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            for name in ("../plot.png", "other/plot.jpg", "plot.tex", "plot.svg"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    app.import_image(p, name, b"bad")
            self.assertEqual(app.files(p), [])

    def test_zip_import_and_traversal(self):
        with tempfile.TemporaryDirectory() as t:
            old = app.ROOT
            app.ROOT = Path(t)
            try:
                data = io.BytesIO()
                with zipfile.ZipFile(data, "w") as z:
                    z.writestr("paper.tex", app.START)
                    z.writestr("figures/test.png", b"test")
                    z.writestr("build.log", "ignored")
                result = app.import_zip("Imported", data.getvalue())
                self.assertEqual(result["skipped"], ["build.log"])
                self.assertEqual(app.files(app.ROOT/"Imported"), ["figures/test.png", "paper.tex"])
                evil = io.BytesIO()
                with zipfile.ZipFile(evil, "w") as z:
                    z.writestr("../escape.tex", "bad")
                with self.assertRaises(ValueError):
                    app.import_zip("Rejected", evil.getvalue())
                self.assertFalse((app.ROOT/"Rejected").exists())
            finally:
                app.ROOT = old

    def test_diagnostic_sources_bounds_and_skips_non_tex(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text("ok")
            (p/"notes.md").write_text("বাংলা", encoding="utf-8")
            (p/"huge.tex").write_text("x"*1_000_001)
            names,sources=app.diagnostic_sources(p)
            self.assertIn("main.tex",sources)
            self.assertNotIn("notes.md",sources)
            self.assertNotIn("huge.tex",sources)

    def test_compile_scans_sources_only_for_glyph_problems(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(app.START)
            (p/"chapter.tex").write_text("বাংলা", encoding="utf-8")
            (p/"notes.md").write_text("বাংলা", encoding="utf-8")
            with patch("app.shutil.which", return_value="/fake/latexmk"), patch(
                    "app.builds.execute", return_value=(0, b"Output written", "finished")), patch(
                    "app.diagnostic_sources", side_effect=AssertionError("scanned without a glyph problem")) as scan:
                result=app.compile_project(p)
                self.assertFalse(result["glyph_warning"])
                self.assertFalse(scan.called)
            with patch("app.shutil.which", return_value="/fake/latexmk"), patch(
                    "app.builds.execute", return_value=(0, b"Missing character: no glyph", "finished")), patch(
                    "app.diagnostic_sources", wraps=app.diagnostic_sources) as scan:
                result=app.compile_project(p)
                self.assertTrue(result["glyph_warning"])
                self.assertEqual(scan.call_count,1)
                # The scan reads the compiled snapshot, not the live project.
                scanned=Path(scan.call_args[0][0])
                self.assertNotEqual(scanned,p)
                self.assertFalse(scanned.is_relative_to(p))
                self.assertTrue(any("Bangla-capable font" in h for h in result["hints"]))

    def test_compile_keeps_the_generic_hint_when_the_scan_fails(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(app.START)
            (p/"chapter.tex").write_text("বাংলা", encoding="utf-8")
            with patch("app.shutil.which", return_value="/fake/latexmk"), patch(
                    "app.builds.execute", return_value=(0, b"Missing character: no glyph", "finished")), patch(
                    "app.diagnostic_sources", side_effect=OSError("unreadable")):
                result=app.compile_project(p)
                self.assertTrue(result["glyph_warning"])
                self.assertTrue(any("covers the detected scripts" in h for h in result["hints"]))

    def test_static_probe_guard_served(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer

        server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        port = server.server_port
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/probe-guard.js")
            with urllib.request.urlopen(req, timeout=5) as resp:
                body = resp.read()
                self.assertEqual(resp.status, 200)
                self.assertIn("javascript", resp.headers.get("Content-Type", ""))
                self.assertEqual(body, (app.WEB / "probe-guard.js").read_bytes())
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    @unittest.skipUnless(not os.environ.get("LATEXUNO_FAST_TESTS") and shutil.which("latexmk") and shutil.which("pdflatex"),"TeX tools not available")
    def test_custom_entrypoint(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"paper.tex").write_text(app.START)
            result=app.compile_project(p,"paper.tex")
            self.assertTrue(result["ok"],result["log"])
            self.assertTrue((p/".preview.pdf").exists())

    @unittest.skipUnless(not os.environ.get("LATEXUNO_FAST_TESTS") and shutil.which("latexmk") and shutil.which("pdflatex"),"TeX tools not available")
    def test_real_compile(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(app.START)
            result=app.compile_project(p)
            self.assertTrue(result["ok"],result["log"])
            self.assertTrue((p/".preview.pdf").read_bytes().startswith(b"%PDF"))
            (p/"main.tex").write_text(r"\invalidcommand")
            self.assertFalse(app.compile_project(p)["ok"])

if __name__=="__main__":
    unittest.main()
