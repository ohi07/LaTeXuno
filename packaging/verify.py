# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Report local prerequisites without installing anything."""
import importlib.util
import platform
import shutil
print("OS:", platform.platform())
for command in ("latexmk","pdflatex","xelatex","lualatex","git"):
    print(command, shutil.which(command) or "not found")
for module in ("webview","PyInstaller"):
    print(module, "available" if importlib.util.find_spec(module) else "not installed")
