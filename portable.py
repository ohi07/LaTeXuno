# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Standalone browser-mode launcher, including a headless smoke test."""
import sys
from pathlib import Path
import app
from package_smoke import run

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--self-test":
        run()
        Path(sys.argv[2]).write_text("PASS",encoding="utf-8")
    else:
        app.main()
