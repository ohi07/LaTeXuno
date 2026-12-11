# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Exercise packaged server without opening a GUI or touching user data."""
import json
import tempfile
import threading
from pathlib import Path
from urllib.request import Request, urlopen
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
            for path in ("/style.css","/app.js"):
                with urlopen(url+path,timeout=5) as r:
                    assert r.read()
            req=Request(url+"/api/create",json.dumps({"project":"Smoke"}).encode(),{"Content-Type":"application/json","X-LaTeXuno-Token":app.TOKEN})
            with urlopen(req,timeout=5) as r:
                assert json.load(r)["ok"]
            assert (app.ROOT/"Smoke"/"main.tex").is_file()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()
            app.ROOT=old
