# SPDX-License-Identifier: Apache-2.0
"""Compare changed-source refresh in a Node DOM stub, not a browser benchmark.

Run from the repository root:
    python benchmarks/editor_refresh.py web/app.js path/to/older/web/app.js
Each app.js requires its adjacent probe-guard.js. No project files are opened.
"""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_citation_empty_state import NODE_SCRIPT

SCRIPT = NODE_SCRIPT.split("const result = {};")[0] + r"""
(async()=>{
 await new Promise(setImmediate);
 document.createTextNode=s=>({textContent:s});
 const base=Array.from({length:10000},(_,i)=>i%100===0?"\\section{Section "+i+"}\n":"Some academic text \\textbf{bold} with $x$.\n").join("");
 function setSource(s){ctx.source=s;run("editor.value=source;editor.selectionStart=editor.value.length;")}
 setSource(base);run("refreshEditor()");
 const times=[];
 for(let i=0;i<7;i++){
  setSource(base+i);const t=process.hrtime.bigint();run("refreshEditor()");
  times.push(Number(process.hrtime.bigint()-t)/1e6);
 }
 times.sort((a,b)=>a-b);
 console.log(JSON.stringify({chars:base.length,median_ms:times[3],
  highlight_children:els.highlight.children.length,outline_children:els.outline.children.length}));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apps", nargs="+", type=Path)
    args = parser.parse_args()
    print("Node DOM-stub benchmark; excludes browser layout, paint and input latency.")
    for app in args.apps:
        result = subprocess.run(["node", "-e", SCRIPT, "--", str(app.resolve())],
                                check=True, capture_output=True, text=True, timeout=60)
        print(str(app), result.stdout.strip())

if __name__ == "__main__":
    main()
