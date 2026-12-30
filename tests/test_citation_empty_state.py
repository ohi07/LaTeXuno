# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Loads the real web/app.js in a VM with a minimal DOM stub and drives showCitations().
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
  window: { addEventListener() {} }, navigator: {}, location: {},
});
const guardPath = require("path").join(require("path").dirname(appPath), "probe-guard.js");
vm.runInContext(fs.readFileSync(guardPath, "utf8"), ctx, { filename: "probe-guard.js" });
vm.runInContext(fs.readFileSync(appPath, "utf8"), ctx, { filename: "app.js" });
const run = (code) => vm.runInContext(code, ctx);
const result = {};
// Empty library: no citations at all.
run("citations=[];$('citationSearch').value='';showCitations();");
result.emptyLibrary = { msg: els.citationEmpty ? els.citationEmpty.textContent : null,
                        buttons: els.citationList.children.length };
// Search with no matches.
run("citations=[{key:'smith2020',file:'refs.bib'}];$('citationSearch').value='missing';showCitations();");
result.noMatch = { msg: els.citationEmpty ? els.citationEmpty.textContent : null,
                   buttons: els.citationList.children.length };
// Clearing the search shows the match again and removes the message.
run("$('citationSearch').value='smi';showCitations();");
result.match = { msg: els.citationEmpty ? els.citationEmpty.textContent : null,
                 buttons: els.citationList.children.length,
                 label: els.citationList.children[0] ? els.citationList.children[0].textContent : null };
process.stdout.write(JSON.stringify(result));
"""


@unittest.skipUnless(shutil.which("node"), "node is required for the web UI test")
class CitationEmptyStateTests(unittest.TestCase):
    def run_ui(self):
        proc = subprocess.run(
            ["node", "-e", NODE_SCRIPT, "--", str(ROOT / "web" / "app.js")],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_empty_state_messages(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertTrue('id="citationEmpty"' in html, "index.html has no #citationEmpty live region")
        result = self.run_ui()
        empty = result["emptyLibrary"]
        self.assertTrue(empty["msg"], f"empty library: no message shown (got {empty['msg']!r})")
        self.assertIn("No references yet", empty["msg"])
        no_match = result["noMatch"]
        self.assertEqual(no_match["buttons"], 0)
        self.assertIn('No citation keys match "missing".', no_match["msg"] or "",
                      f"no-match search: expected a message, got {no_match['msg']!r}")
        match = result["match"]
        self.assertEqual(match["msg"], "", f"matching search: message not cleared ({match['msg']!r})")
        self.assertEqual(match["buttons"], 1)
        self.assertIn("smith2020", match["label"])


if __name__ == "__main__":
    unittest.main()
