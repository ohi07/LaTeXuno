# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Conservative Unicode coverage checks and an opt-in isolated sample build."""
import os
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path

import builds
import doctor

SCRIPTS = {
    "Bangla": ((0x0980, 0x09FF),),
    "Arabic": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x0870, 0x089F), (0x08A0, 0x08FF)),
    "Devanagari": ((0x0900, 0x097F), (0xA8E0, 0xA8FF)),
}


def script_of(char):
    if unicodedata.category(char)[0] not in "LMN":
        return None
    return next((name for name, ranges in SCRIPTS.items()
                 if any(lo <= ord(char) <= hi for lo, hi in ranges)), None)


def samples(sources):
    """Bounded, script-only text runs; no TeX commands, comments or raw preambles."""
    result = {}
    for text in sources.values():
        clean = re.sub(r"(?<!\\)%[^\n]*", "", text)
        for name, ranges in SCRIPTS.items():
            # Preserve short words/combining marks for a representative sample.
            pattern = "[" + "".join(chr(lo) + "-" + chr(hi) for lo, hi in ranges) + "]+"
            words = result.setdefault(name, [])
            total = sum(map(len, words))
            if total >= 160:
                continue
            for match in re.finditer(pattern, clean):
                word = "".join(c for c in match.group() if script_of(c) == name)[:40]
                if word and word not in words:
                    words.append(word)
                    total += len(word)
                if total >= 160:
                    break
    return {name: " ".join(words) for name, words in result.items() if words}


def advisory(sources, engine):
    found = samples(sources)
    if not found:
        return []
    detail = "Detected " + ", ".join(found) + " text in project sources. "
    if engine == "pdflatex":
        detail += "Consider XeLaTeX or LuaLaTeX with suitable fonts; pdfLaTeX may require script-specific packages."
    else:
        detail += "Choose fonts covering these scripts and configure shaping/direction as needed."
    return [doctor.row("Multilingual text", "warning", detail + " Run the optional glyph probe or inspect the real PDF.")]


def glyph_problem(log):
    return bool(re.search(r"Missing character\s*:|Unicode character[^\n]*(?:\n[^\n]*){0,2}not set up for use with LaTeX", log, re.I))


def glyph_hint(log):
    return ("Some characters could not be rendered or are unsupported. Check the output PDF, "
            "choose a font covering the document's scripts, and consider XeLaTeX or LuaLaTeX."
            if glyph_problem(log) else "")


def sample_probe(sources, engine, font=""):
    if engine not in doctor.ENGINES:
        raise ValueError("Unsupported compiler")
    if not isinstance(font, str) or len(font) > 100 or (font and not re.fullmatch(r"[\w .-]+", font)):
        raise ValueError("Enter a font family name using letters, numbers, spaces, dots or hyphens")
    if font and engine == "pdflatex":
        raise ValueError("Named system fonts require XeLaTeX or LuaLaTeX for this probe")
    found = samples(sources)
    if not found:
        return doctor.row("Glyph probe", "warning", "No supported script text found in scanned sources.")
    path = shutil.which(engine)
    if not path:
        return doctor.row("Glyph probe", "error", "Selected engine is not installed.")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        ok, version = doctor.probe(path, ["--version"], work)
        if not ok:
            return doctor.row("Glyph probe", "error", "Cannot run selected compiler; check TeX setup.")
        # This is a generated fixed document, not an execution of the user's source.
        header = "\\documentclass{article}\n"
        if font:
            header += "\\usepackage{fontspec}\n\\setmainfont{" + font + "}\n"
        source = header + "\\tracinglostchars=2\n\\begin{document}\n" + "\n\n".join(found.values()) + "\n\\end{document}\n"
        (work / "sample.tex").write_text(source, encoding="utf-8")
        command = [path]
        if "miktex" in version.lower():
            command.append("--disable-installer")
        command += ["-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
                    "-file-line-error", "sample.tex"]
        env = dict(os.environ, openin_any="p", openout_any="p")
        try:
            code, output, reason = builds.execute(command, work, env, timeout=20)
        except OSError:
            return doctor.row("Glyph probe", "error", "Could not start compiler; check TeX setup.")
        log = output.decode(errors="replace")
        if (work / "sample.log").is_file():
            log += (work / "sample.log").read_text(encoding="utf-8", errors="replace")
        label = ", ".join(found) + " · " + engine + " · " + (font or "default font")
        if glyph_problem(log):
            return doctor.row("Glyph probe", "warning", label + ": " + glyph_hint(log))
        if reason != "finished" or code != 0 or not (work / "sample.pdf").is_file():
            return doctor.row("Glyph probe", "error", label + ": sample build did not complete. Check TeX setup and font availability.")
        return doctor.row("Glyph probe", "pass", label + ": no missing-glyph warning detected in this sample. "
                          "This does not verify the project's own font settings, shaping, direction or complete coverage.")
