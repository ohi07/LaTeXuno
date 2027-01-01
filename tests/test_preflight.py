# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import app
from test_citation_empty_state import NODE_SCRIPT, ROOT


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / "বাংলা workspace"
        self.project.mkdir()
        (self.project / "main.tex").write_text("hello", encoding="utf-8")
        self.preview = self.project / ".preview.pdf"
        self.preview.write_bytes(b"old PDF")

    def test_missing_entry_before_compiler(self):
        with patch("app.shutil.which") as which:
            with self.assertRaisesRegex(ValueError, "missing"):
                app.compile_project(self.project, "missing.tex")
            which.assert_not_called()

    def test_entrypoint_permission_error(self):
        with patch("app.Path.open", side_effect=PermissionError("private path")), patch("app.shutil.which") as which:
            with self.assertRaisesRegex(ValueError, "Cannot read") as err:
                app.compile_project(self.project)
            self.assertNotIn("private path", str(err.exception))
            which.assert_not_called()

    def test_output_preflight_blocks_compiler(self):
        with patch("app.tempfile.NamedTemporaryFile", side_effect=PermissionError("private path")), patch("app.builds.execute") as execute:
            with self.assertRaisesRegex(ValueError, "Cannot write the PDF") as err:
                app.compile_project(self.project)
            self.assertNotIn("private path", str(err.exception))
            execute.assert_not_called()
        self.assertEqual(self.preview.read_bytes(), b"old PDF")

    def test_success_replaces_preview_and_leaves_no_probe(self):
        def execute(args, work, env, cancel):
            (work / "latexuno-output.pdf").write_bytes(b"new PDF")
            return 0, b"", "finished"
        with patch("app.shutil.which", return_value="compiler"), patch("app.builds.execute", side_effect=execute):
            self.assertTrue(app.compile_project(self.project)["ok"])
        self.assertEqual(self.preview.read_bytes(), b"new PDF")
        self.assertEqual(list(self.project.glob(".latexuno-write-check-*")), [])

    def test_failed_build_preserves_preview(self):
        with patch("app.shutil.which", return_value="compiler"), patch("app.builds.execute", return_value=(1, b"error", "finished")):
            self.assertFalse(app.compile_project(self.project)["ok"])
        self.assertEqual(self.preview.read_bytes(), b"old PDF")

    def test_cancelled_build_preserves_preview(self):
        with patch("app.shutil.which", return_value="compiler"), patch("app.builds.execute", return_value=(1, b"", "cancelled")):
            result = app.compile_project(self.project)
            self.assertFalse(result["ok"])
            self.assertTrue(result["cancelled"])
        self.assertEqual(self.preview.read_bytes(), b"old PDF")

    def test_failed_publish_preserves_preview(self):
        def execute(args, work, env, cancel):
            (work / "latexuno-output.pdf").write_bytes(b"new PDF")
            return 0, b"", "finished"
        with patch("app.shutil.which", return_value="compiler"), patch("app.builds.execute", side_effect=execute), patch("app.atomic_write", side_effect=PermissionError):
            with self.assertRaisesRegex(ValueError, "Could not save the new PDF"):
                app.compile_project(self.project)
        self.assertEqual(self.preview.read_bytes(), b"old PDF")

    def test_location_advisory_is_private_and_specific(self):
        root = Path(self.temp.name)
        with patch("app.tempfile.gettempdir", return_value=str(root / "temp")), patch("app.Path.home", return_value=root):
            self.assertIn("temporary folder", app.build_location(root / "temp" / "paper"))
            self.assertIn("Downloads", app.build_location(root / "Downloads" / "paper"))
            self.assertEqual(app.build_location(root / "Downloads-other" / "paper"), "")
            self.assertNotIn(str(root), app.build_location(root / "Downloads" / "paper"))


@unittest.skipUnless(shutil.which("node"), "node is required for the web UI test")
class BuildUITests(unittest.TestCase):
    def test_save_failure_and_recovery(self):
        script = NODE_SCRIPT.split("const result = {};")[0] + r"""
(async()=>{
 await new Promise(setImmediate);
 document.createTextNode = s=>s;
 const calls=[];
 let failSave=true, failBuild=false;
 ctx.fetch=async(path, options)=>{
   calls.push(path);
   if(path==="/api/save" && failSave)return {ok:false,status:400,json:async()=>({error:"permission"})};
   return {ok:true,status:200,json:async()=>path==="/api/compile"?{ok:!failBuild,log:"",diagnostics:[]}:{}};
 };
 run("project='paper';file='main.tex';dirty=true;$('entry').value='main.tex';$('pdf').hidden=false;$('pdf').src='previous';");
 await run("$('compile').onclick()");
 const failed={calls:[...calls],dirty:run("dirty"),status:els.status.textContent,preview:els.pdf.src,note:els.previewStatus.textContent};
 failSave=false;failBuild=true;calls.length=0;
 await run("$('compile').onclick()");
 const buildFailed={calls:[...calls],preview:els.pdf.src,note:els.previewStatus.textContent};
 failBuild=false;calls.length=0;
 await run("$('compile').onclick()");
 const recovered={calls:[...calls],preview:els.pdf.src,note:els.previewStatus.textContent};
 process.stdout.write(JSON.stringify({failed,buildFailed,recovered}));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        proc = subprocess.run(["node", "-e", script, "--", str(ROOT / "web" / "app.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["failed"]["calls"], ["/api/save"])
        self.assertTrue(data["failed"]["dirty"])
        self.assertIn("Build was not started", data["failed"]["status"])
        self.assertEqual(data["failed"]["preview"], "previous")
        self.assertIn("last successful", data["failed"]["note"])
        self.assertEqual(data["buildFailed"]["calls"], ["/api/save", "/api/compile"])
        self.assertEqual(data["buildFailed"]["preview"], "previous")
        self.assertIn("last successful", data["buildFailed"]["note"])
        self.assertEqual(data["recovered"]["calls"], ["/api/compile"])
        self.assertIn("/api/pdf?", data["recovered"]["preview"])
        self.assertEqual(data["recovered"]["note"], "")

    def test_editor_avoids_rebuilding_unchanged_source(self):
        script = NODE_SCRIPT.split("const result = {};")[0] + r"""
(async()=>{
 await new Promise(setImmediate);
 document.createTextNode = s=>({textContent:s});
 run("editor.value='\\\\section{First}\\nTwo words';editor.selectionStart=0;refreshEditor();");
 const first=els.highlight.children, outline=els.outline.children;
 run("editor.selectionStart=3;refreshEditor();position();");
 const cached=first===els.highlight.children && outline===els.outline.children;
 const position=els.position.textContent;
 run("editor.value='\\\\section{Second}\\nMore test words';refreshEditor();");
 process.stdout.write(JSON.stringify({cached,position,updated:els.highlight.children!==first,outline:els.outline.children[0].textContent,words:els.position.textContent}));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        proc = subprocess.run(["node", "-e", script, "--", str(ROOT / "web" / "app.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["cached"])
        self.assertIn("Col 4", data["position"])
        self.assertIn("3 words", data["position"])
        self.assertTrue(data["updated"])
        self.assertEqual(data["outline"], "Second")
        self.assertIn("4 words", data["words"])

    def test_large_document_plain_mode_and_pane_navigation(self):
        script = NODE_SCRIPT.split("const result = {};")[0] + r"""
(async()=>{
 await new Promise(setImmediate);
 document.createTextNode = s=>({textContent:s});
 run("editor.value=('\\\\section{Heading}\\n').repeat(5000);editor.selectionStart=editor.value.length;refreshEditor();");
 const large={plain:run("plainSource"),highlight:els.highlight.children.length,outline:els.outline.children.length,position:els.position.textContent};
 run("selectPane('files');");
 const files=els.workspaceLayout.dataset.pane;
 run("selectPane('pdf');");
 const pdf=els.workspaceLayout.dataset.pane;
 run("editor.value='short';editor.selectionStart=5;refreshEditor();");
 const small={plain:run("plainSource"),highlight:els.highlight.children.length,position:els.position.textContent};
 process.stdout.write(JSON.stringify({large,small,files,pdf}));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
        proc = subprocess.run(["node", "-e", script, "--", str(ROOT / "web" / "app.js")], capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["large"]["plain"])
        self.assertEqual(data["large"]["highlight"], 0)
        self.assertEqual(data["large"]["outline"], 201)
        self.assertIn("Ln 5001, Col 1", data["large"]["position"])
        self.assertFalse(data["small"]["plain"])
        self.assertGreater(data["small"]["highlight"], 0)
        self.assertEqual(data["files"], "files")
        self.assertEqual(data["pdf"], "pdf")
