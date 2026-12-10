import tempfile
import unittest
from pathlib import Path
import shutil
import app

class WorkspaceTests(unittest.TestCase):
    def test_path(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            self.assertEqual(app.safe(p,"figures/test.png"),p/"figures/test.png")
            for name in ("../escape","/absolute","a/../../b","a\\b",".hidden"):
                with self.assertRaises(ValueError):
                    app.safe(p,name)

    def test_files(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/"main.tex").write_text(app.START)
            (p/"secret.exe").touch()
            (p/".preview.pdf").touch()
            self.assertEqual(app.files(p),["main.tex"])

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
