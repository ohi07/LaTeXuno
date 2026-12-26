# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Opt-in, read-only TeX diagnostics. No package installation or project execution."""
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import PurePosixPath

ENGINES = ("pdflatex", "xelatex", "lualatex")


def row(name, status, detail):
    return dict(name=name, status=status, detail=detail)


def probe(path, args, cwd):
    try:
        result = subprocess.run([path, *args], cwd=cwd, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                timeout=3, check=False)
        return result.returncode == 0, result.stdout.decode(errors="replace").strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, type(exc).__name__


def environment(engine):
    if engine not in ENGINES:
        raise ValueError("Unsupported compiler")
    system = platform.system()
    guide = {"Windows": "Install or repair MiKTeX or TeX Live; latexmk needs Perl.",
             "Darwin": "Install MacTeX and ensure /Library/TeX/texbin is on PATH.",
             "Linux": "Install TeX Live, latexmk and the required distribution packages."}.get(
                 system, "Install a complete TeX distribution and latexmk.")
    checks = []
    with tempfile.TemporaryDirectory() as cwd:
        for name, args in ((engine, ["--version"]), ("latexmk", ["-v"])):
            path = shutil.which(name)
            if not path:
                checks.append(row(name, "error", guide))
                continue
            ok, output = probe(path, args, cwd)
            checks.append(row(name, "pass" if ok else "error",
                              (output.splitlines() or ["No version output"])[0][:240]
                              if ok else "Found but could not run. " + guide))
        if system == "Windows":
            checks.append(row("Perl on PATH", "pass" if shutil.which("perl") else "warning",
                              "Perl is visible." if shutil.which("perl") else
                              "If latexmk cannot run, install Perl or repair its configuration."))
        kpse = shutil.which("kpsewhich")
        for filename in ("article.cls", engine + ".fmt"):
            if not kpse:
                checks.append(row(filename, "warning", "kpsewhich unavailable; cannot verify this file."))
                continue
            args = ["-progname=" + engine]
            if filename.endswith(".fmt"):
                args += ["-engine=" + {"pdflatex":"pdftex", "xelatex":"xetex", "lualatex":"luahbtex"}[engine]]
            ok, output = probe(kpse, args + [filename], cwd)
            checks.append(row(filename, "pass" if ok and output else "warning",
                              "Found by kpsewhich." if ok and output else
                              "Not located by kpsewhich. Repair TeX or check its search paths; some formats are generated on demand."))
    return checks


def project_checks(sources, names, entry, engine):
    """Heuristic literal-only checks; do not interpret arbitrary TeX macros."""
    checks = []
    clean = {name: re.sub(r"(?<!\\)%[^\n]*", "", text) for name, text in sources.items()}
    candidates = [name for name, text in clean.items() if re.search(r"\\documentclass(?:\s*\[[^]]*\])?\s*\{", text)]
    if entry not in sources:
        checks.append(row("Root document", "warning", "Select a TeX entrypoint."))
        return checks
    root = re.search(r"(?mi)^\s*%\s*!TeX\s+root\s*=\s*(.+?)\s*$", sources[entry])
    if root:
        import posixpath
        target = posixpath.normpath(str(PurePosixPath(entry).parent / root.group(1)))
        checks.append(row("Root hint", "warning", "Root directive suggests " + target +
                          ("; select it explicitly." if target in sources else "; file not found in this project.")))
    if entry not in candidates:
        checks.append(row("Root document", "warning", "Selected file has no literal documentclass. Candidates: " + (", ".join(candidates[:10]) or "none found")))
    elif len(candidates) > 1:
        checks.append(row("Root document", "warning", "Multiple document roots: " + ", ".join(candidates[:10]) + ". Confirm your selection."))
    else:
        checks.append(row("Root document", "pass", "Selected file contains a documentclass."))
    known = set(names)
    missing = set()
    # Only inspect selected root and its literal local includes; skip dynamic paths.
    seen = set()
    pending = [entry]
    bibliography = set()
    fontspec = False
    while pending and len(seen) < 100:
        name = pending.pop()
        if name in seen or name not in clean:
            continue
        seen.add(name)
        text = clean[name]
        fontspec |= bool(re.search(r"\\usepackage(?:\s*\[[^]]*\])?\s*\{[^}]*\bfontspec\b", text))
        if re.search(r"\\(?:bibliography|bibliographystyle)\s*\{", text):
            bibliography.add("bibtex")
        if re.search(r"\\addbibresource\b|\\usepackage(?:\s*\[[^]]*\])?\s*\{biblatex\}", text):
            bibliography.add("biber")
        for cmd, value in re.findall(r"\\(input|include|includegraphics|addbibresource|bibliography)\s*(?:\[[^]]*\])?\s*\{([^{}]+)\}", text):
            for raw in value.split(",") if cmd == "bibliography" else [value]:
                raw = raw.strip()
                if not re.fullmatch(r"[A-Za-z0-9_./ -]+", raw) or raw.startswith("/") or ".." in raw.split("/"):
                    continue
                suffixes = {"input":["", ".tex"], "include":["", ".tex"], "includegraphics":["", ".png", ".jpg", ".jpeg", ".pdf"], "addbibresource":["", ".bib"], "bibliography":["", ".bib"]}[cmd]
                targets = [raw + ext for ext in suffixes]
                matches = [t for t in targets if t in known]
                if matches:
                    if cmd in ("input", "include"):
                        pending.extend(matches)
                else:
                    missing.add(raw)
    if engine == "pdflatex" and fontspec:
        checks.append(row("Compiler suggestion", "warning", "fontspec generally requires XeLaTeX or LuaLaTeX. Confirm the engine."))
    for raw in sorted(missing)[:20]:
        checks.append(row("Referenced file", "warning", raw + " not found relative to project root; check paths (custom TeX search paths may resolve it)."))
    for tool in sorted(bibliography):
        checks.append(row(tool, "pass" if shutil.which(tool) else "warning",
                          "Detected on PATH." if shutil.which(tool) else "Not on PATH; check your bibliography backend."))
    return checks


def build_hints(log):
    hints = []
    if re.search(r"can't find|cannot find|I can't find", log, re.I) and ".fmt" in log:
        hints.append("TeX format missing. Run Check TeX setup and repair your TeX distribution.")
    if re.search(r"File .*?\.(?:sty|cls).*? not found", log, re.I):
        hints.append("A LaTeX package or class is missing. Install it using your TeX distribution, or check local files.")
    if re.search(r"fontspec.*(?:XeTeX|LuaTeX)|requires either XeTeX or LuaTeX", log, re.I):
        hints.append("Select XeLaTeX or LuaLaTeX if your document uses fontspec.")
    if "Undefined control sequence" in log:
        hints.append("Check command spelling and required packages at the reported source line.")
    return hints
