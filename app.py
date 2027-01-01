# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""LaTeXuno local development server. Only compile projects you trust."""
import argparse
import base64
import io
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import stat
import shutil
import subprocess
import tempfile
import threading
from datetime import datetime, timezone
import webbrowser
import zipfile
import research
import builds
import doctor
import multilingual
import workspace_tools
import review
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs

ROOT = Path.home() / "LaTeXuno"
BACKUP_DIR = None
WEB = Path(__file__).parent / "web"
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.RLock()
TEXT = {".tex", ".bib", ".sty", ".cls", ".txt", ".md", ".csv", ".bst", ".def", ".cfg", ".dat", ".tikz", ".ltx", ".bbl", ".bbx", ".cbx", ".lbx", ".pgf", ".ist", ".clo"}
IMAGES = {".png", ".jpg", ".jpeg", ".pdf"}
START = r"""\documentclass{article}
\usepackage{graphicx}
\usepackage{amsmath}
\title{My Research Paper}
\author{}
\begin{document}
\maketitle
\section{Introduction}
Start writing here.
\end{document}
"""

def safe(base, name):
    if not isinstance(name, str) or not name or any(not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]*", p) for p in name.split("/")):
        raise ValueError("Invalid path")
    p = base / name
    if not p.resolve().is_relative_to(base.resolve()) or any(x.is_symlink() for x in [p, *p.parents] if x != base and x.is_relative_to(base)):
        raise ValueError("Unsafe path")
    return p

def project(name):
    p = safe(ROOT, name)
    if "/" in name or not p.is_dir():
        raise ValueError("Unknown project")
    return p

def files(p):
    return sorted(x.relative_to(p).as_posix() for x in p.rglob("*") if x.is_file() and not x.is_symlink() and x.suffix.lower() in TEXT | IMAGES and not any(part.startswith(".") or part == "build" for part in x.relative_to(p).parts))

def atomic_write(path, data):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(data)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)

def import_zip(name, data):
    dest = safe(ROOT, name)
    if "/" in name or dest.exists():
        raise ValueError("Choose a new, single project name")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries = z.infolist()
        if len(entries) > 2000 or sum(x.file_size for x in entries) > 100_000_000:
            raise ValueError("Archive exceeds import safety limits")
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            staging = Path(temp) / "project"
            staging.mkdir()
            seen = set()
            skipped = []
            for entry in entries:
                path = safe(staging, entry.filename.rstrip("/"))
                if stat.S_ISLNK(entry.external_attr >> 16):
                    raise ValueError("Symbolic links are not supported")
                if entry.is_dir():
                    continue
                if path.suffix.lower() not in TEXT | IMAGES:
                    skipped.append(entry.filename)
                    continue
                key = entry.filename.casefold()
                if key in seen:
                    raise ValueError("Duplicate archive path")
                seen.add(key)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(z.read(entry))
            if not any(x.endswith(".tex") for x in files(staging)):
                raise ValueError("Archive contains no supported TeX files")
            staging.rename(dest)
    return {"ok": True, "skipped": skipped}

BACKUP_MAX_FILES = 2000
BACKUP_MAX_EXPANDED = 100_000_000
BACKUP_MAX_ZIP = 21_000_000

def backup_destination():
    """Only the operator's launch-time folder is allowed; never an API path."""
    if BACKUP_DIR is None:
        raise ValueError("No backup folder configured. Start LaTeXuno with --backup-dir PATH.")
    try:
        dest = BACKUP_DIR.resolve(strict=True)
        workspace = ROOT.resolve()
        if not dest.is_dir():
            raise OSError("Not a directory")
    except (OSError, RuntimeError):
        raise ValueError("Backup folder is unavailable. Check the folder and sync client, then retry.") from None
    if dest.is_relative_to(workspace) or workspace.is_relative_to(dest):
        raise ValueError("Choose a backup folder separate from your project workspace.")
    return dest

def backup_project(p):
    """Create a restorable, versioned source ZIP; never overwrite an older copy.

    Called while LOCK is held. The operator-selected folder must already exist.
    No cloud credentials, network calls, generated preview or private review metadata.
    """
    dest = backup_destination()
    names = files(p)
    if not any(name.endswith(".tex") for name in names):
        raise ValueError("A backup needs at least one supported .tex source file.")
    if len(names) > BACKUP_MAX_FILES:
        raise ValueError("Project exceeds the 2,000-file ZIP import limit. Back up the project folder manually.")
    seen = set()
    total = 0
    # A disk-backed temporary file bounds memory; read at most the import budget,
    # including if an externally edited file grows while being copied.
    try:
        with tempfile.TemporaryFile() as archive:
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                for name in names:
                    key = name.casefold()
                    if key in seen:
                        raise ValueError("Project has conflicting filename cases. Rename the duplicates before backing up.")
                    seen.add(key)
                    source = safe(p, name)
                    with source.open("rb") as f, z.open(name, "w") as out:
                        while True:
                            chunk = f.read(64 * 1024)
                            if not chunk:
                                break
                            total += len(chunk)
                            if total > BACKUP_MAX_EXPANDED:
                                raise ValueError("Project exceeds the 100 MB ZIP import limit. Back up the project folder manually.")
                            out.write(chunk)
            if archive.tell() > BACKUP_MAX_ZIP:
                raise ValueError("Backup exceeds the 21 MB ZIP import limit. Back up the project folder manually.")
            archive.seek(0)
            # Reserve a new folder exclusively, so even backups created at the
            # same instant on different processes do not replace earlier ones.
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            for _ in range(5):
                # Truncate the display portion to keep paths manageable.
                label = f"{p.name[:60]}-{stamp}-{secrets.token_hex(6)}"
                snapshot = dest / label
                try:
                    snapshot.mkdir()
                    break
                except FileExistsError:
                    continue
            else:
                raise ValueError("Could not reserve a unique backup name. Try again.")
            try:
                atomic_write(snapshot / "source.zip", archive.read())
            except BaseException:
                # Only remove our own empty reservation; never remove prior backups.
                try:
                    snapshot.rmdir()
                except OSError:
                    pass
                raise
            return {"ok": True, "file": label + "/source.zip", "files": len(names)}
    except OSError:
        raise ValueError("Could not write the backup. Check folder access, available space and the sync client; your project is unchanged.") from None

ENGINES = {"pdflatex": ("-pdf", "-pdflatex"), "xelatex": ("-xelatex", "-xelatex"), "lualatex": ("-lualatex", "-lualatex")}

def diagnostic_sources(p):
    names = files(p)
    sources = {}
    budget = 20_000_000
    for n in names:
        if not n.lower().endswith(".tex"):
            continue
        path = safe(p,n)
        size = path.stat().st_size
        if size > min(budget, 1_000_000) or len(sources) >= 2000:
            continue
        sources[n] = path.read_text(encoding="utf-8", errors="replace")
        budget -= size
    return names, sources

def import_image(p, name, data):
    target = safe(p, "figures/" + name)
    if "/" in name or target.suffix.lower() not in IMAGES:
        raise ValueError("Use PNG, JPEG or PDF")

    # Different filenames can yield the same label. The diagnostics preview skips long chapters.
    used = set()
    for source in files(p):
        if source.lower().endswith((".tex", ".ltx", ".tikz")):
            text = safe(p, source).read_text(encoding="utf-8", errors="replace")
            used.update(re.findall(r"\\label\s*\{(fig:[^{}]+)\}", text))
    stem = "fig:" + re.sub(r"[^A-Za-z0-9-]", "-", target.stem)
    label = stem
    index = 2
    while label in used:
        label = f"{stem}-{index}"
        index += 1

    target.parent.mkdir(exist_ok=True)
    try:
        with target.open("xb") as out:
            out.write(data)
    except FileExistsError:
        # A suggestion does not reserve a file. Check again on confirmation.
        index = 2
        while True:
            suggestion = f"{target.stem}-{index}{target.suffix}"
            if not target.with_name(suggestion).exists():
                return {"suggestion": suggestion}
            index += 1
    return {"file": target.relative_to(p).as_posix(), "label": label}

def restore_snapshot(p, snapshot_id, name):
    if not isinstance(snapshot_id, str) or not re.fullmatch(r"[a-f0-9]{4,40}", snapshot_id):
        raise ValueError("Choose a listed snapshot")
    if snapshot_id not in {item["id"] for item in research.history(p)}:
        raise ValueError("Snapshot not found in recent history")
    dest = safe(ROOT, name)
    if "/" in name or dest.exists():
        raise ValueError("Choose a new, unused project name")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "snapshot.zip"
        research.git_run(research.history_repo(p), "archive", "--format=zip",
                         "--output="+str(archive), snapshot_id+":sources")
        if archive.stat().st_size > 21_000_000:
            raise ValueError("Snapshot exceeds the 21 MB restore limit")
        return import_zip(name, archive.read_bytes())

def compiler_status():
    return {"latexmk": bool(shutil.which("latexmk")), "engines": {name: bool(shutil.which(name)) for name in ENGINES}}

def build_location(p):
    """Advisory only; do not return private absolute paths."""
    location = p.resolve()
    if location.is_relative_to(Path(tempfile.gettempdir()).resolve()):
        return "This project is in a temporary folder. Consider a permanent workspace before relying on saved files."
    if location.is_relative_to((Path.home() / "Downloads").resolve()):
        return "This project is in Downloads. Consider a dedicated workspace to keep your files easy to find."
    return ""

def validate_entrypoint(p, entry):
    if not entry:
        raise ValueError("Choose or create a TeX entrypoint before building.")
    try:
        source = safe(p, entry)
        if source.suffix.lower() != ".tex" or not stat.S_ISREG(source.stat().st_mode):
            raise ValueError("Select an existing TeX entrypoint")
        with source.open("rb"):
            pass
    except FileNotFoundError:
        raise ValueError("The selected TeX file is missing. Select an existing entrypoint.") from None
    except OSError:
        raise ValueError("Cannot read the selected TeX file. Check its permissions and retry.") from None

def check_output_writable(p):
    try:
        with tempfile.NamedTemporaryFile(dir=p, prefix=".latexuno-write-check-"):
            pass
    except OSError:
        raise ValueError("Cannot write the PDF in this project. Check workspace permissions or free space and retry.") from None

def compile_project(p, entry="main.tex", compiler="pdflatex", cancel_event=None):
    if compiler not in ENGINES:
        raise ValueError("Unsupported compiler")
    validate_entrypoint(p, entry)
    check_output_writable(p)
    if not shutil.which(compiler):
        raise ValueError("Selected compiler is not installed: "+compiler)
    mode, option = ENGINES[compiler]
    engine = shutil.which("latexmk")
    if not engine:
        raise ValueError("Install TeX Live or MiKTeX with latexmk and Perl; restart LaTeXuno.")
    # Build in a temporary copy; this is NOT a security sandbox.
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            with LOCK:
                for name in files(p):
                    dst = safe(work, name)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(safe(p, name), dst)
        except FileNotFoundError:
            raise ValueError("A project file disappeared before building. Refresh the project and retry.") from None
        except OSError:
            raise ValueError("Cannot prepare project files for building. Check file permissions or free space and retry.") from None
        env = dict(os.environ, openin_any="p", openout_any="p")
        code, output, reason = builds.execute([engine, "-norc", mode, option+"="+compiler+" -no-shell-escape %O %S", "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", "-jobname=latexuno-output", "./"+entry], work, env, cancel_event)
        full_log = output.decode(errors="replace")
        log = full_log[-24000:]
        glyph = multilingual.glyph_hint(full_log)
        if glyph:
            # Only when the log reports missing characters: the scan is bounded
            # (TeX sources, 1 MB per file, 20 MB and 2000 files in total) and it
            # is not worth paying for on every build. It reads the compiled
            # snapshot, not the live project, and a read failure keeps the
            # generic hint instead of turning a successful build into an error.
            try:
                _, sources = diagnostic_sources(work)
                glyph = multilingual.glyph_hint(full_log, found=multilingual.samples(sources), engine=compiler)
            except OSError:
                pass
        result = {"ok":False,"log":log,"diagnostics":builds.diagnostics(log),"hints":doctor.build_hints(full_log) + ([glyph] if glyph else []), "glyph_warning":bool(glyph),"cancelled":reason=="cancelled"}
        if reason != "finished":
            result["log"] += "\nBuild cancelled." if reason=="cancelled" else "\nBuild exceeded 120-second safety timeout."
        elif code == 0 and (work / "latexuno-output.pdf").is_file():
            try:
                atomic_write(p / ".preview.pdf", (work / "latexuno-output.pdf").read_bytes())
            except OSError:
                raise ValueError("Could not save the new PDF. Check workspace permissions or free space and retry.") from None
            result["ok"] = True
        return result

class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind="application/json", status=200, download=None):
        if kind == "application/json":
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        try:
            if not self.allowed():
                return self.send({"error":"Invalid host"}, status=403)
            u = urlsplit(self.path)
            q = {k:v[0] for k,v in parse_qs(u.query).items()}
            if u.path == "/":
                return self.send((WEB/"index.html").read_text(encoding="utf-8").replace("__TOKEN__", TOKEN).encode(), "text/html; charset=utf-8")
            if u.path in ("/style.css", "/app.js", "/probe-guard.js"):
                return self.send((WEB/u.path[1:]).read_bytes(), mimetypes.guess_type(u.path)[0])
            if q.get("token") != TOKEN:
                return self.send({"error":"Invalid token"}, status=403)
            if u.path == "/api/doctor":
                engine = q.get("compiler", "pdflatex")
                checks = doctor.environment(engine)
                if q.get("project"):
                    with LOCK:
                        p = project(q["project"])
                        names, sources = diagnostic_sources(p)
                    checks.extend(doctor.project_checks(sources, names, q.get("entry", ""), engine))
                    checks.extend(multilingual.advisory(sources, engine))
                return self.send({"checks":checks, "compilers":compiler_status()})
            with LOCK:
                if u.path == "/api/compilers":
                    return self.send(compiler_status())
                if u.path == "/api/backup-info":
                    return self.send({"configured": BACKUP_DIR is not None, "folder": str(BACKUP_DIR) if BACKUP_DIR is not None else ""})
                if u.path == "/api/projects":
                    return self.send(sorted(x.name for x in ROOT.iterdir() if x.is_dir() and not x.is_symlink()))
                p = project(q["project"])
                if u.path == "/api/review":
                    name = q["file"]
                    path = safe(p,name)
                    if path.suffix.lower() not in TEXT or name not in files(p):
                        raise ValueError("Choose an existing source file.")
                    return self.send(review.compare(review.read(p),name,review.source(path)))
                if u.path == "/api/settings":
                    names, sources = diagnostic_sources(p)
                    result = workspace_tools.root_options(names, sources, workspace_tools.read_settings(p))
                    if result["compiler"] not in ENGINES:
                        result["compiler"] = ""
                    return self.send(result)
                if u.path == "/api/citation-check":
                    sources, omitted = workspace_tools.bounded_text(p, files(p), safe, {".tex",".bib"})
                    return self.send(dict(workspace_tools.citation_report(sources), omitted=omitted))
                if u.path == "/api/build-location":
                    return self.send({"warning":build_location(p)})
                if u.path == "/api/citations":
                    result = []
                    for name in files(p):
                        if name.lower().endswith(".bib"):
                            result.extend(dict(entry, file=name) for entry in research.entries(safe(p,name).read_text(encoding="utf-8")))
                    return self.send(result)
                if u.path == "/api/history":
                    return self.send(research.history(p))
                if u.path == "/api/files":
                    return self.send(files(p))
                if u.path == "/api/file":
                    f = safe(p,q["file"])
                    if f.suffix.lower() in TEXT:
                        return self.send({"text":f.read_text(encoding="utf-8")})
                    if f.suffix.lower() in IMAGES:
                        return self.send(f.read_bytes(), mimetypes.guess_type(f)[0])
                if u.path == "/api/pdf":
                    return self.send((p/".preview.pdf").read_bytes(),"application/pdf")
                if u.path == "/api/export":
                    buf = io.BytesIO()
                    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
                        for name in files(p):
                            z.write(safe(p,name),name)
                    return self.send(buf.getvalue(),"application/zip",download=p.name+".zip")
            raise ValueError("Unknown endpoint")
        except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as e:
            self.send({"error":str(e)},status=400)

    def do_POST(self):
        try:
            if not self.allowed() or self.headers.get("X-LaTeXuno-Token") != TOKEN:
                return self.send({"error":"Forbidden"},status=403)
            size = int(self.headers.get("Content-Length",0))
            if not 0 < size <= 30_000_000:
                raise ValueError("Request too large or empty")
            b = json.loads(self.rfile.read(size))
            if self.path == "/api/test-pdf":
                return self.send(doctor.smoke_build(b.get("compiler", "pdflatex")))
            if self.path == "/api/glyph-probe":
                with LOCK:
                    _, sources = diagnostic_sources(project(b["project"]))
                return self.send(multilingual.sample_probe(sources, b.get("compiler", "pdflatex"), b.get("font", "")))
            if self.path == "/api/cancel":
                return self.send({"ok":builds.cancel(project(b["project"]))})
            if self.path == "/api/compile":
                p = project(b["project"])
                event = builds.reserve(p)
                try:
                    return self.send(compile_project(p,b.get("entry","main.tex"),b.get("compiler","pdflatex"),event))
                finally:
                    builds.release(p)
            with LOCK:
                if self.path == "/api/create":
                    name = b["project"]
                    if "/" in name:
                        raise ValueError("Use a single project name")
                    p = safe(ROOT,name)
                    source = research.template(b["template"], size=b.get("poster_size","a0"), orientation=b.get("orientation","landscape"), width=b.get("width"), height=b.get("height"), aspect=b.get("aspect","16:9")) if b.get("template") else START
                    p.mkdir()
                    (p/"main.tex").write_text(source,encoding="utf-8")
                    if b.get("template"):
                        (p/"references.bib").write_text("% Add references here\n",encoding="utf-8")
                    (p/"figures").mkdir()
                    return self.send({"ok":True})
                if self.path == "/api/import":
                    return self.send(import_zip(b["project"], base64.b64decode(b["data"], validate=True)))
                p = project(b["project"])
                if self.path == "/api/backup":
                    return self.send(backup_project(p))
                if self.path == "/api/review":
                    name = b["file"]
                    path = safe(p,name)
                    if path.suffix.lower() not in TEXT or name not in files(p):
                        raise ValueError("Choose an existing source file.")
                    text = review.source(path)
                    review.require_revision(text,b.get("revision"))
                    state = review.read(p)
                    action = b.get("action")
                    if action == "comment":
                        review.add_comment(state,name,text,b.get("line"),b.get("body"),b.get("author",""))
                    elif action == "resolve":
                        review.resolve_comment(state,name,b.get("id"),b.get("resolved"))
                    elif action == "track":
                        if name in state["baselines"]:
                            raise ValueError("This source already has a review baseline.")
                        state["baselines"][name] = text
                    elif action == "accept":
                        if name not in state["baselines"]:
                            raise ValueError("Start tracking first.")
                        state["baselines"][name] = text
                    elif action == "stop":
                        if name not in state["baselines"]:
                            raise ValueError("Start tracking first.")
                        del state["baselines"][name]
                    elif action == "restore-copy":
                        if name not in state["baselines"]:
                            raise ValueError("Start tracking first.")
                        target = safe(p,b["target"])
                        if target.parent != path.parent or target.suffix.lower() != path.suffix.lower() or target.relative_to(p).as_posix() != b["target"] or any(part=="build" for part in target.relative_to(p).parts):
                            raise ValueError("Choose a new filename beside this source, with the same extension.")
                        try:
                            with target.open("xb") as out:
                                out.write(state["baselines"][name].encode("utf-8"))
                        except FileExistsError:
                            raise ValueError("Choose a new filename that does not exist.") from None
                        return self.send({"file":target.relative_to(p).as_posix()})
                    else:
                        raise ValueError("Unknown review action.")
                    review.write(p,state,atomic_write)
                    return self.send(review.compare(state,name,text))
                if self.path == "/api/search":
                    query = b.get("query", "")
                    workspace_tools.search_text({}, query)  # validate before reading any source
                    sources, omitted = workspace_tools.bounded_text(p, files(p), safe, TEXT)
                    results, truncated = workspace_tools.search_text(sources, query)
                    return self.send({"results":results,"omitted":omitted,"truncated":truncated})
                if self.path == "/api/settings":
                    entry, compiler = b.get("entry", ""), b.get("compiler", "")
                    if compiler not in ENGINES:
                        raise ValueError("Unsupported compiler")
                    if entry:
                        validate_entrypoint(p, entry)
                        if entry not in files(p):
                            raise ValueError("Choose a project TeX file")
                    elif not isinstance(entry, str):
                        raise ValueError("Invalid entrypoint")
                    atomic_write(workspace_tools.settings_path(p), json.dumps({"entry":entry,"compiler":compiler}).encode("utf-8"))
                    return self.send({"ok":True})
                if self.path == "/api/doi":
                    return self.send({"bib":research.lookup_doi(b["doi"])})
                if self.path == "/api/ris-import":
                    name = b["name"]
                    f = safe(p,name)
                    if "/" in name or f.parent.resolve() != p.resolve() or f.suffix.lower() != ".bib" or f.exists() or f.is_symlink():
                        raise ValueError("Choose a new .bib filename")
                    sources, omitted = workspace_tools.bounded_text(p, files(p), safe, {".bib"})
                    if omitted:
                        raise ValueError("Some references could not be scanned safely; import BibTeX manually.")
                    existing = {e["key"] for value in sources.values() for e in research.entries(value)}
                    content = research.ris_to_bib(b["text"], existing)
                    with f.open("xb") as stream:
                        stream.write(content.encode("utf-8"))
                    return self.send({"file":name,"count":len(research.entries(content))})
                if self.path == "/api/bib-import":
                    name = b["name"]
                    f = safe(p,name)
                    if "/" in name or f.suffix.lower() != ".bib" or f.exists():
                        raise ValueError("Choose a new .bib filename")
                    content = b["text"]
                    if not research.entries(content):
                        raise ValueError("No supported citation entries found")
                    atomic_write(f,content.encode("utf-8"))
                    return self.send({"ok":True})
                if self.path == "/api/reference":
                    content = b["bib"]
                    new = research.entries(content)
                    if len(new) != 1:
                        raise ValueError("Enter exactly one BibTeX entry")
                    existing = set()
                    for name in files(p):
                        if name.lower().endswith(".bib"):
                            existing.update(e["key"] for e in research.entries(safe(p,name).read_text(encoding="utf-8")))
                    if new[0]["key"] in existing:
                        raise ValueError("Citation key already exists; edit the key")
                    f = safe(p,"references.bib")
                    old = f.read_text(encoding="utf-8") if f.exists() else ""
                    atomic_write(f,(old.rstrip()+"\n\n"+content.strip()+"\n").encode("utf-8"))
                    return self.send(new[0])
                if self.path == "/api/restore-snapshot":
                    return self.send(restore_snapshot(p, b["snapshot"], b["name"]))
                if self.path == "/api/snapshot":
                    return self.send(research.snapshot(p,files(p),b.get("message","")))
                if self.path == "/api/save":
                    f = safe(p,b["file"])
                    if f.suffix.lower() not in TEXT or any(x=="build" for x in f.relative_to(p).parts):
                        raise ValueError("Unsupported text file")
                    try:
                        f.parent.mkdir(parents=True,exist_ok=True)
                        atomic_write(f, b["text"].encode("utf-8"))
                    except OSError:
                        raise ValueError("Cannot save this file. Check workspace permissions or free space and retry.") from None
                    return self.send({"ok":True})
                if self.path == "/api/image":
                    data = base64.b64decode(b["data"],validate=True)
                    result = import_image(p, b["name"], data)
                    return self.send(result, status=409 if "suggestion" in result else 200)
            raise ValueError("Unknown endpoint")
        except (ValueError, KeyError, OSError, TypeError, zipfile.BadZipFile, RuntimeError, subprocess.TimeoutExpired) as e:
            self.send({"error":str(e)},status=400)

def main():
    global ROOT, BACKUP_DIR
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace",type=Path,default=ROOT)
    parser.add_argument("--backup-dir", type=Path, help="Existing separate local or synced folder for optional source ZIP backups")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--no-browser",action="store_true")
    args = parser.parse_args()
    ROOT = args.workspace.resolve()
    BACKUP_DIR = args.backup_dir.expanduser().absolute() if args.backup_dir else None
    ROOT.mkdir(parents=True,exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1",args.port),Handler)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"LaTeXuno: {url} | Projects: {ROOT}",flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()

