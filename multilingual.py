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


def _font_suggestion(found, engine, font=""):
    names = list(found)
    if "Bangla" in names:
        font_hint = "a Bangla-capable font such as Noto Serif Bengali"
    elif "Arabic" in names:
        font_hint = "an Arabic-capable font such as Noto Naskh Arabic"
    elif "Devanagari" in names:
        font_hint = "a Devanagari-capable font such as Noto Serif Devanagari"
    else:
        font_hint = "a font that covers the detected scripts"
    if engine == "pdflatex":
        engine_hint = " If needed, switch to XeLaTeX or LuaLaTeX and select a suitable font."
    else:
        engine_hint = " Then run the check again."
    if font:
        return ("Check that the selected font includes the missing characters, or try " + font_hint + "." + engine_hint)
    return "Check that your document uses " + font_hint + "." + engine_hint


def glyph_hint(log, found=None, engine="pdflatex", font=""):
    if not glyph_problem(log):
        return ""
    found = found or {}
    action = _font_suggestion(found, engine, font)
    return ("Some characters may not appear correctly in the PDF. " + action +
            " Missing glyphs do not always mean the build failed; verify the real PDF output.")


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
        command = doctor.sample_command(path, version)
        env = dict(os.environ, openin_any="p", openout_any="p")
        try:
            code, output, reason = builds.execute(command, work, env, timeout=20)
        except OSError:
            return doctor.row("Glyph probe", "error", "Could not start compiler; check TeX setup.")
        log = output.decode(errors="replace")
        if (work / "sample.log").is_file():
            log += (work / "sample.log").read_text(encoding="utf-8", errors="replace")
        label = ", ".join(found) + " · " + engine + " · " + (font or "default font")
        pdf_ok = reason == "finished" and code == 0 and (work / "sample.pdf").is_file()
        if glyph_problem(log):
            action = _font_suggestion(found, engine, font)
            built = ("The test PDF built successfully, but please check your own document before submitting it."
                     if pdf_ok else
                     "The test sample did not build, so this is about how characters may appear, not a confirmed build failure.")
            summary = "Some characters may not appear correctly in your PDF. " + built + " " + action
            details = (("Some characters were reported as missing in the sample output. " if pdf_ok else
                        "The sample build did not complete and characters were reported as missing in its output. ")
                       + "This does not prove that a specific font is missing from your system; it means the selected font/compiler combination could not render those characters. "
                       "Check the real PDF before submitting. "
                       "Sample: " + label + ". "
                       "Limitations: this probe uses bounded text samples only and does not verify shaping, direction, or complete project font coverage.")
            row = doctor.row("Glyph probe", "warning", summary + "\n\nDetails: " + details)
            row.update({"summary": summary, "details": details, "kind": "glyph-missing"})
            return row
        if not pdf_ok:
            summary = ("We couldn't confirm whether your characters will appear correctly. Try the check again. "
                       "If it still cannot be checked, open Show details, use Copy report, and review or remove any "
                       "personal information before sharing it with someone who can help.")
            details = ("The sample build did not complete, so missing characters could not be confirmed or ruled out. "
                       "No font is claimed to be missing: the check could not run. "
                       "Check the selected compiler, TeX setup and font name, then retry. "
                       "Sample: " + label + ".")
            row = doctor.row("Glyph probe", "error", summary + "\n\nDetails: " + details)
            row.update({"summary": summary, "details": details, "kind": "glyph-inconclusive"})
            return row
        summary = ("No missing-glyph warning was detected: the test sample built successfully. "
                   "This does not guarantee how your own document renders.")
        details = ("The sample compiled and no missing-character warning was detected for the scanned script sample. "
                   "This does not verify the project's own font settings, shaping, direction, or complete coverage. "
                   "Check the real PDF before submitting. "
                   "Sample: " + label + ".")
        row = doctor.row("Glyph probe", "pass", summary + "\n\nDetails: " + details)
        row.update({"summary": summary, "details": details, "kind": "glyph-pass"})
        return row
