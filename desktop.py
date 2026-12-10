# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Optional native window; browser mode remains available via app.py."""
import argparse
import threading
from pathlib import Path
import app

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace",type=Path,default=app.ROOT)
    args = parser.parse_args()
    try:
        import webview
    except ImportError:
        parser.error("Install optional desktop dependencies: python -m pip install -r requirements-desktop.txt")
    app.ROOT = args.workspace.resolve()
    app.ROOT.mkdir(parents=True,exist_ok=True)
    server = app.ThreadingHTTPServer(("127.0.0.1",0),app.Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        webview.create_window("LaTeXuno",f"http://127.0.0.1:{server.server_port}/",width=1440,height=900,min_size=(800,600))
        webview.start()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

if __name__ == "__main__":
    main()
