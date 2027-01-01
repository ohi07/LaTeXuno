# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Exercise packaged server without opening a GUI or touching user data."""
import io
import json
import zipfile
import tempfile
import threading
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import app

def run():
    old=app.ROOT
    with tempfile.TemporaryDirectory() as tmp:
        app.ROOT=Path(tmp).resolve()
        server=app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        url=f"http://127.0.0.1:{server.server_port}"
        try:
            with urlopen(url,timeout=5) as r:
                assert b"LaTeXuno" in r.read()
            for path in ("/style.css","/app.js","/probe-guard.js"):
                with urlopen(url+path,timeout=5) as r:
                    assert r.read()
            req=Request(url+"/api/create",json.dumps({"project":"Smoke","template":"course"}).encode(),{"Content-Type":"application/json","X-LaTeXuno-Token":app.TOKEN})
            with urlopen(req,timeout=5) as r:
                assert json.load(r)["ok"]
            assert (app.ROOT/"Smoke"/"main.tex").is_file()
            assert (app.ROOT/"Smoke"/"references.bib").is_file()
            replacement="\\documentclass{article}\n\\begin{document}Smoke edit\\end{document}\n"
            request=Request(url+"/api/save",json.dumps({"project":"Smoke","file":"main.tex","text":replacement}).encode(),{"Content-Type":"application/json","X-LaTeXuno-Token":app.TOKEN})
            with urlopen(request,timeout=5) as r:
                assert json.load(r)["ok"]
            query=urlencode({"project":"Smoke","token":app.TOKEN})
            with urlopen(url+"/api/export?"+query,timeout=5) as r:
                with zipfile.ZipFile(io.BytesIO(r.read())) as archive:
                    member=next(n for n in archive.namelist() if n.endswith("main.tex"))
                    assert archive.read(member).decode("utf-8")==replacement
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
            app.ROOT=old
