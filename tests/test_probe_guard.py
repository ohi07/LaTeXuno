# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import shutil
import subprocess
import unittest
from pathlib import Path

NODE = shutil.which("node")
ROOT = Path(__file__).resolve().parent.parent

# A delayed response for font A must not replace the result after the inputs
# changed to font B, and a later request must still render.
SCRIPT = """
const { createProbeGuard } = require("./web/probe-guard.js");
(async () => {
    const guard = createProbeGuard();
    let shown = null;
    const probe = async (font, delay, fail) => {
        const token = guard.next();
        await new Promise(resolve => setTimeout(resolve, delay));
        if (!guard.isCurrent(token)) return;
        shown = fail ? "error for " + font : "result for " + font;
    };
    const slow = probe("A", 60, false);
    guard.invalidate();
    await slow;
    if (shown !== null) { console.error("stale result rendered: " + shown); process.exit(1); }
    await probe("B", 0, false);
    if (shown !== "result for B") { console.error("fresh result missing: " + shown); process.exit(1); }
    const slowError = probe("C", 60, true);
    guard.invalidate();
    await slowError;
    if (shown !== "result for B") { console.error("stale error rendered: " + shown); process.exit(1); }
    console.log("ok");
})();
"""


@unittest.skipUnless(NODE, "node is not installed")
class ProbeGuardTests(unittest.TestCase):
    def test_app_uses_the_guard_before_rendering(self):
        source = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
        # Both the success and the error path have to drop a stale response.
        self.assertGreaterEqual(source.count("probeGuard.isCurrent(token)"), 2)
        self.assertIn("probeGuard.invalidate()", source)
        self.assertIn("/probe-guard.js", (ROOT / "web" / "index.html").read_text(encoding="utf-8"))

    def test_stale_response_is_discarded(self):
        result = subprocess.run([NODE, "-e", SCRIPT], cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok", result.stdout)


if __name__ == "__main__":
    unittest.main()
