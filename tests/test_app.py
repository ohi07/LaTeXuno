# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import tempfile
import unittest
from pathlib import Path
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

    @unittest.skipUnless(shutil.which("latexmk") and shutil.which("pdflatex"),"TeX tools not available")
    def test_custom_entrypoint(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"paper.tex").write_text(app.START)
            result=app.compile_project(p,"paper.tex")
            self.assertTrue(result["ok"],result["log"])
            self.assertTrue((p/".preview.pdf").exists())

    @unittest.skipUnless(shutil.which("latexmk") and shutil.which("pdflatex"),"TeX tools not available")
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
