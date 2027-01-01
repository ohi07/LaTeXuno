# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import json
import shutil
import subprocess
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import app


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / "workspace"
        self.root.mkdir()
        self.dest = base / "synced folder"
        self.dest.mkdir()
        self.p = self.root / "course"
        self.p.mkdir()
        (self.p / "main.tex").write_text(app.START, encoding="utf-8")
        (self.p / "figures").mkdir()
        (self.p / "figures" / "test.png").write_bytes(b"picture")
        (self.p / "references.bib").write_text("% references", encoding="utf-8")
        (self.p / ".preview.pdf").write_bytes(b"preview")
        (self.p / ".private.json").write_text("private", encoding="utf-8")
        (self.p / "credentials.exe").write_bytes(b"not a source")
        for name, value in (("ROOT", self.root), ("BACKUP_DIR", self.dest)):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_unique_copies_and_restore(self):
        first = self.dest / app.backup_project(self.p)["file"]
        original = first.read_bytes()
        (self.p / "main.tex").write_text("edited", encoding="utf-8")
        second = self.dest / app.backup_project(self.p)["file"]
        self.assertNotEqual(first, second)
        self.assertEqual(first.read_bytes(), original)
        with zipfile.ZipFile(second) as z:
            self.assertEqual(set(z.namelist()), {"main.tex", "references.bib", "figures/test.png"})
            self.assertEqual(z.read("main.tex"), b"edited")
        app.import_zip("restored", original)
        self.assertEqual((self.root / "restored" / "main.tex").read_text(encoding="utf-8"), app.START)
        self.assertEqual((self.root / "restored" / "figures" / "test.png").read_bytes(), b"picture")
        self.assertEqual((self.p / "main.tex").read_text(encoding="utf-8"), "edited")

    def test_missing_or_overlapping_destination(self):
        for dest in (None, self.dest / "missing", self.root, self.p, self.root.parent):
            with self.subTest(dest=dest), patch.object(app, "BACKUP_DIR", dest):
                with self.assertRaises(ValueError):
                    app.backup_project(self.p)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_failed_write_leaves_previous_snapshot(self):
        first = self.dest / app.backup_project(self.p)["file"]
        original = first.read_bytes()
        with patch.object(app, "atomic_write", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(ValueError, "Could not write"):
                app.backup_project(self.p)
        self.assertEqual(list(self.dest.iterdir()), [first.parent])
        self.assertEqual(first.read_bytes(), original)

    def test_limits_before_publishing(self):
        for constant, limit in (("BACKUP_MAX_FILES", 1), ("BACKUP_MAX_EXPANDED", 3), ("BACKUP_MAX_ZIP", 3)):
            with self.subTest(constant=constant), patch.object(app, constant, limit):
                with self.assertRaises(ValueError):
                    app.backup_project(self.p)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_no_supported_root(self):
        (self.p / "main.tex").unlink()
        with self.assertRaisesRegex(ValueError, "tex source"):
            app.backup_project(self.p)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_duplicate_case_paths_are_rejected(self):
        (self.p / "MAIN.tex").write_text("another", encoding="utf-8")
        if len([name for name in app.files(self.p) if name.lower() == "main.tex"]) < 2:
            self.skipTest("Case-insensitive filesystem")
        with self.assertRaisesRegex(ValueError, "conflicting filename"):
            app.backup_project(self.p)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_http_token_and_fixed_destination(self):
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}"
        body = json.dumps({"project":"course","folder":str(self.root)}).encode()
        with self.assertRaises(HTTPError) as exc:
            urlopen(Request(url+"/api/backup", data=body), timeout=5)
        self.assertEqual(exc.exception.code, 403)
        with self.assertRaises(HTTPError) as exc:
            urlopen(url+"/api/backup-info", timeout=5)
        self.assertEqual(exc.exception.code, 403)
        with urlopen(url+"/api/backup-info?token="+app.TOKEN, timeout=5) as res:
            self.assertTrue(json.load(res)["configured"])
        with urlopen(Request(url+"/api/backup", data=body, headers={"X-LaTeXuno-Token":app.TOKEN}), timeout=5) as res:
            result = json.load(res)
        self.assertTrue((self.dest / result["file"]).is_file())
        self.assertEqual(list(self.root.iterdir()), [self.p])
        self.assertEqual(result["files"], 3)


NODE_SCRIPT = r"""
const fs = require("fs");
const vm = require("vm");
const [appPath] = process.argv.slice(1);
process.on("unhandledRejection", () => {});
const els = {};
function makeEl(id) {
  return {
    id, textContent: "", value: "", children: [], className: "", attrs: {}, dataset: {},
    style: { setProperty() {}, getPropertyValue() { return ""; } },
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    files: [], options: [],
    replaceChildren(...c) { this.children = c; },
    append(...c) { this.children.push(...c); },
    setAttribute(k, v) { this.attrs[k] = v; },
    addEventListener() {}, click() {}, showModal() {}, close() {},
    getBoundingClientRect() { return {}; }, setPointerCapture() {}, hasPointerCapture() { return false; },
  };
}
const document = {
  getElementById(id) { if (!els[id]) els[id] = makeEl(id); return els[id]; },
  querySelector() { return { content: "tok", getBoundingClientRect() { return {}; }, style: { setProperty() {} } }; },
  querySelectorAll() { return []; },
  createElement() { return makeEl(""); },
  addEventListener() {},
};
const ctx = vm.createContext({
  document, fetch: () => Promise.reject(new Error("offline")),
  localStorage: { getItem() { return null; }, setItem() {} },
  URLSearchParams, console, setTimeout, clearTimeout, prompt() { return null; },
  window: { addEventListener() {} }, navigator: {}, location: {}, confirm: () => false,
});
const guardPath = require("path").join(require("path").dirname(appPath), "probe-guard.js");
vm.runInContext(fs.readFileSync(guardPath, "utf8"), ctx, { filename: "probe-guard.js" });
vm.runInContext(fs.readFileSync(appPath, "utf8"), ctx, { filename: "app.js" });
const run = (code) => vm.runInContext(code, ctx);

(async () => {
 await new Promise(resolve => setImmediate(resolve));
 const results = [];
 for (const mode of ["unconfigured", "cancel", "save-fails", "ok"]) {
   ctx.mode = mode;
   ctx.events = [];
   run(`project="course";busy=false;
     api=async (path)=>{events.push(path);if(path==="/api/backup-info")return {configured:mode!=="unconfigured",folder:"sync folder"};return {file:"course-123/source.zip"};};
     save=async()=>{events.push("save");if(mode==="save-fails")throw Error("save failed");};
     confirm=()=>{events.push("confirm");return mode!=="cancel";};`);
   await run('$("backup").onclick()');
   results.push({mode,events:ctx.events,status:els.status.textContent});
 }
 process.stdout.write(JSON.stringify(results));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""

@unittest.skipUnless(shutil.which("node"), "node is required for the web UI test")
class BackupUITests(unittest.TestCase):
    def test_confirm_save_then_backup(self):
        root = Path(__file__).resolve().parent.parent
        self.assertIn('id="backup"', (root / "web/index.html").read_text(encoding="utf-8"))
        proc = subprocess.run(
            ["node", "-e", NODE_SCRIPT, "--", str(root / "web/app.js")],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = {item["mode"]:item for item in json.loads(proc.stdout)}
        self.assertEqual(results["unconfigured"]["events"], ["/api/backup-info"])
        self.assertEqual(results["cancel"]["events"], ["/api/backup-info", "confirm"])
        self.assertEqual(results["save-fails"]["events"], ["/api/backup-info", "confirm", "save"])
        self.assertEqual(results["ok"]["events"], ["/api/backup-info", "confirm", "save", "/api/backup"])
        self.assertIn("Check your sync client", results["ok"]["status"])


if __name__ == "__main__":
    unittest.main()
