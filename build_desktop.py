# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Build the app on the target OS."""
import argparse
import subprocess
import sys
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--browser",action="store_true",help="Portable browser-mode bundle, no webview dependency")
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    command=[sys.executable,"-m","PyInstaller","--noconfirm","--onedir","--name","LaTeXuno","--add-data","web:web","--add-data","LICENSE:.","--add-data","NOTICE:."]
    if args.browser:
        command+=["portable.py"]
    else:
        command+=["--windowed","--collect-all","webview","desktop.py"]
    subprocess.run(command,cwd=root,check=True)

if __name__=="__main__":
    main()
