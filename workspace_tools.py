# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Bounded, local-only workspace discovery and research helpers."""
import json
import posixpath
import re
from pathlib import PurePosixPath
import research

SETTINGS = ".latexuno-settings.json"
ROOT_RE = re.compile(r"(?mi)^\s*%\s*!TeX\s+root\s*=\s*(.+?)\s*$")
CLASS_RE = re.compile(r"\\documentclass(?:\s*\[[^]]*\])?\s*\{")
CITE_RE = re.compile(r"\\(?:cite|citep|citet|parencite|textcite|autocite|nocite)\*?(?:\s*\[[^\]\n]*\]){0,2}\s*\{([^{}\n]+)\}")

def strip_comments(text):
    return re.sub(r"(?<!\\)%[^\n]*", "", text)

def settings_path(project):
    path = project / SETTINGS
    if path.is_symlink():
        raise ValueError("Unsafe project settings file")
    return path

def read_settings(project):
    path = settings_path(project)
    try:
        with path.open("rb") as stream:
            raw = stream.read(8193)
            if len(raw) > 8192:
                return {}
            data = json.loads(raw)
        if isinstance(data, dict):
            return {k:v for k,v in data.items() if k in ("entry", "compiler") and isinstance(v, str)}
    except (OSError, ValueError):
        pass
    return {}

def root_options(names, sources, settings):
    tex = [name for name in names if name.lower().endswith(".tex")]
    candidates = [name for name in tex if CLASS_RE.search(strip_comments(sources.get(name, "")))]
    hints = {}
    for name, text in sources.items():
        match = ROOT_RE.search(text)
        if match:
            target = posixpath.normpath(str(PurePosixPath(name).parent / match.group(1)))
            if target in tex and target != name:
                hints[name] = target
    saved = settings.get("entry", "")
    missing = bool(saved and saved not in tex)
    # Missing or ambiguous roots always require a fresh choice.
    suggested = candidates[0] if len(candidates) == 1 and len(sources) == len(tex) else ""
    return {"entry": saved if saved in tex else "", "missing": missing,
            "confirmed": "entry" in settings, "suggested": suggested,
            "candidates": candidates, "hints": hints, "compiler": settings.get("compiler", "")}

def bounded_text(project, names, safe, suffixes):
    """Read at most 1 MB per file, 20 MB/2000 files total; report incomplete scans."""
    data = {}
    budget = 20_000_000
    omitted = 0
    attempted = 0
    for name in names:
        if PurePosixPath(name).suffix.lower() not in suffixes:
            continue
        if not budget or attempted >= 2000:
            omitted += 1
            continue
        attempted += 1
        try:
            path = safe(project, name)
            if path.stat().st_size > min(budget, 1_000_000):
                omitted += 1
                continue
            with path.open("rb") as stream:
                raw = stream.read(min(budget, 1_000_000)+1)
            oversized = len(raw) > min(budget, 1_000_000)
            budget = max(0, budget-len(raw))
            if oversized:
                omitted += 1
                continue
            data[name] = raw.decode("utf-8", errors="replace")
        except (OSError, ValueError):
            omitted += 1
    return data, omitted

def search_text(sources, query, limit=200):
    if not isinstance(query, str) or not query.strip() or len(query) > 200 or "\n" in query or "\r" in query:
        raise ValueError("Enter a single-line search term of 1–200 characters.")
    needle = query.casefold()
    results = []
    for name, source in sources.items():
        for index, line in enumerate(source.splitlines(), 1):
            if needle in line.casefold():
                if len(results) == limit:
                    return results, True
                # Keep result snippets bounded and avoid exposing absolute paths.
                results.append({"file":name,"line":index,"excerpt":line[:240]})
    return results, False

def citation_report(sources, limit=200):
    keys = {}
    findings = []
    truncated = False
    def add(item):
        nonlocal truncated
        if len(findings) < limit:
            findings.append(item)
        else:
            truncated = True
    for name, text in sources.items():
        if name.lower().endswith(".bib"):
            for entry in research.entries(strip_comments(text)):
                key = entry["key"]
                if key in keys:
                    add({"kind":"duplicate","key":key,"file":name,"other":keys[key]})
                else:
                    keys[key] = name
    for name, text in sources.items():
        if not name.lower().endswith(".tex"):
            continue
        clean = strip_comments(text)
        line, previous = 1, 0
        for match in CITE_RE.finditer(clean):
            line += clean.count("\n", previous, match.start())
            previous = match.start()
            for key in match[1].split(","):
                key = key.strip()
                if research.KEY.fullmatch(key) and key not in keys:
                    add({"kind":"missing","key":key,"file":name,"line":line})
    return {"keys":len(keys),"findings":findings,"truncated":truncated}
