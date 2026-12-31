# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app
import research
import workspace_tools as wt
from test_citation_empty_state import NODE_SCRIPT, ROOT

class RootTests(unittest.TestCase):
    def test_unique_and_ambiguous_roots(self):
        sources={"main.tex":r"\documentclass{article}","chapter.tex":"% !TeX root = main.tex\nHello"}
        data=wt.root_options(list(sources),sources,{})
        self.assertEqual(data["suggested"],"main.tex")
        self.assertEqual(data["hints"],{"chapter.tex":"main.tex"})
        self.assertFalse(data["confirmed"])
        sources["other.tex"]=r"\documentclass[12pt]{report}"
        self.assertFalse(wt.root_options(list(sources),sources,{})["suggested"])
        chosen=wt.root_options(list(sources),sources,{"entry":"other.tex","compiler":"xelatex"})
        self.assertEqual(chosen["entry"],"other.tex")
        self.assertEqual(chosen["compiler"],"xelatex")

    def test_missing_and_outside_roots(self):
        sources={"main.tex":r"\documentclass{article}","ch.tex":"% !TeX root = ../escape.tex"}
        result=wt.root_options(list(sources),sources,{"entry":"gone.tex"})
        self.assertTrue(result["missing"])
        self.assertFalse(result["entry"])
        self.assertEqual(result["hints"],{})
        self.assertFalse(wt.root_options(["main.tex","unscanned.tex"],{"main.tex":sources["main.tex"]},{})["suggested"])

    def test_settings_roundtrip_and_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            self.assertEqual(wt.read_settings(p),{})
            app.atomic_write(wt.settings_path(p),b'{"entry":"paper.tex","compiler":"lualatex"}')
            self.assertEqual(wt.read_settings(p),{"entry":"paper.tex","compiler":"lualatex"})
            self.assertNotIn(wt.SETTINGS,app.files(p))
            wt.settings_path(p).write_text("not json")
            self.assertEqual(wt.read_settings(p),{})

class ResearchWorkflowTests(unittest.TestCase):
    def test_bounded_scan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"main.tex").write_text("Bangla বাংলা\nALPHA",encoding="utf-8")
            (p/"large.tex").write_bytes(b"x"*1_000_001)
            (p/"image.png").write_bytes(b"alpha")
            sources,omitted=wt.bounded_text(p,app.files(p),app.safe,app.TEXT)
            self.assertEqual(omitted,1)
            self.assertEqual(list(sources),["main.tex"])
            self.assertEqual(wt.search_text(sources,"alpha")[0][0]["line"],2)
            self.assertEqual(wt.search_text(sources,"বাংলা")[0][0]["file"],"main.tex")

    def test_search_limit_and_validation(self):
        results,truncated=wt.search_text({"a.tex":"match\nmatch\nmatch"},"match",limit=2)
        self.assertEqual(len(results),2)
        self.assertTrue(truncated)
        for q in ("", "a\nb", "x"*201):
            with self.assertRaises(ValueError):wt.search_text({},q)

    def test_citation_report(self):
        sources={"a.bib":"@article{used, title={A}}","b.bib":"@book{used, title={B}}",
                 "main.tex":r"% ignored \cite{nope}"+"\n"+r"\citep[see][p. 2]{used,missing} \nocite{*}"}
        result=wt.citation_report(sources)
        self.assertEqual(result["keys"],1)
        self.assertEqual([x["kind"] for x in result["findings"]],["duplicate","missing"])
        self.assertEqual(result["findings"][1]["line"],2)
        self.assertEqual(result["findings"][1]["key"],"missing")
        self.assertTrue(wt.citation_report(sources,limit=1)["truncated"])

    @unittest.skipUnless(shutil.which("git"),"Git is required for snapshots")
    def test_restore_as_new_project_preserves_original(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            p=root/"original";p.mkdir()
            (p/"main.tex").write_text("old")
            (p/"figures").mkdir()
            (p/"figures"/"asset.png").write_bytes(b"image")
            research.snapshot(p,app.files(p),"Original")
            snapshot=research.history(p)[0]["id"]
            (p/"main.tex").write_text("new")
            with patch.object(app,"ROOT",root):
                app.restore_snapshot(p,snapshot,"restored")
                self.assertEqual((root/"restored"/"main.tex").read_text(),"old")
                self.assertEqual((root/"restored"/"figures"/"asset.png").read_bytes(),b"image")
                self.assertEqual((p/"main.tex").read_text(),"new")
                for name in ("original","restored","../escape"):
                    with self.assertRaises(ValueError):app.restore_snapshot(p,snapshot,name)
                with self.assertRaises(ValueError):app.restore_snapshot(p,"HEAD","other")

@unittest.skipUnless(shutil.which("node"),"Node required for UI regression")
class UITests(unittest.TestCase):
    def test_labels_assets_root_options_and_table(self):
        html=(ROOT/"web"/"index.html").read_text(encoding="utf-8")
        for name in ("citationSearch","snapshotMessage","assetSelect","searchQuery"):
            self.assertIn('for="'+name+'"',html)
        script=NODE_SCRIPT.split("const result = {};")[0]+r"""
(async()=>{
 await new Promise(setImmediate);
 ctx.Option=function(text,value){return {textContent:text,value};};
 ctx.fetch=async()=>({ok:true,status:200,json:async()=>["main.tex","paper.tex","figures/a.png"]});
 run("rootInfo={confirmed:true,entry:'paper.tex',candidates:['main.tex','paper.tex']};project='p';");
 await run("list(true)");
 const remembered=els.entry.value;
 run("rootInfo={missing:true,confirmed:true,candidates:['main.tex','paper.tex']}");
 await run("list(true)");
 const missing=els.entry.value, message=els.rootHint.textContent;
 const assets=run("assetPaths(['figures/a.png','sections/b.pdf','../unsafe.png','main.tex','bad%name.png'])");
 const table=run("tableMarkup('Name\\tScore\\nA & B\\t0.5','c',true)");
 process.stdout.write(JSON.stringify({remembered,missing,message,assets,table}));
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        result=subprocess.run(["node","-e",script,"--",str(ROOT/"web"/"app.js")],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(result.stdout)
        self.assertEqual(data["remembered"],"paper.tex")
        self.assertEqual(data["missing"],"")
        self.assertIn("missing",data["message"])
        self.assertEqual(data["assets"],["figures/a.png","sections/b.pdf"])
        self.assertIn(r"\begin{tabular}{cc}",data["table"])
        self.assertIn(r"A \& B",data["table"])
        self.assertIn(r"\hline",data["table"])

class EndpointTests(unittest.TestCase):
    def test_settings_search_citation_routes(self):
        import threading
        from urllib.request import Request, urlopen
        from urllib.parse import urlencode
        from urllib.error import HTTPError
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as d, patch.object(app,"ROOT",Path(d)):
            p=Path(d)/"paper";p.mkdir()
            (p/"main.tex").write_text(r"\documentclass{article}"+"\n"+r"\cite{missing}",encoding="utf-8")
            server=ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                def get(path,**params):
                    with urlopen(base+path+"?"+urlencode(dict(project="paper",token=app.TOKEN,**params)),timeout=5) as r:
                        return json.load(r)
                def post(path,**body):
                    request=Request(base+path,data=json.dumps(dict(project="paper",**body)).encode(),
                                    headers={"X-LaTeXuno-Token":app.TOKEN,"Content-Type":"application/json"})
                    with urlopen(request,timeout=5) as r:return json.load(r)
                self.assertEqual(get("/api/settings")["suggested"],"main.tex")
                self.assertTrue(post("/api/settings",entry="main.tex",compiler="xelatex")["ok"])
                self.assertEqual(get("/api/settings")["compiler"],"xelatex")
                with self.assertRaises(HTTPError):post("/api/settings",entry="../outside.tex",compiler="pdflatex")
                self.assertEqual(post("/api/search",query="cite")["results"][0]["line"],2)
                self.assertEqual(get("/api/citation-check")["findings"][0]["key"],"missing")
                with self.assertRaises(HTTPError) as err:urlopen(base+"/api/settings?project=paper",timeout=5)
                self.assertEqual(err.exception.code,403)
            finally:
                server.shutdown();server.server_close();thread.join(timeout=5)
