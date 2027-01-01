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
    parser.add_argument("--backup-dir",type=Path,help="Existing separate local or synced folder for optional source ZIP backups")
    parser.add_argument("--self-test",type=Path,help="Run headless package smoke test and write result")
    args = parser.parse_args()
    if args.self_test:
        from package_smoke import run
        run()
        args.self_test.write_text("PASS",encoding="utf-8")
        return
    try:
        import webview
    except ImportError:
        parser.error("Install optional desktop dependencies: python -m pip install -r requirements-desktop.txt")
    app.ROOT = args.workspace.resolve()
    app.BACKUP_DIR = args.backup_dir.expanduser().absolute() if args.backup_dir else None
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
