# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Build an OS-native one-folder package on the target OS."""
import os
import subprocess
import sys
from pathlib import Path

def main():
    root=Path(__file__).resolve().parent
    subprocess.run([sys.executable,"-m","PyInstaller","--noconfirm","--onedir","--windowed","--name","LaTeXuno","--add-data",f"web{os.pathsep}web","--add-data",f"LICENSE{os.pathsep}.","--add-data",f"NOTICE{os.pathsep}.","--collect-all","webview","desktop.py"],cwd=root,check=True)

if __name__=="__main__":
    main()
