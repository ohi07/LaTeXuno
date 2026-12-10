# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Research utilities for LaTeXuno. No third-party Python dependencies."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

KEY = re.compile(r"[A-Za-z0-9_:.+/-]+")
ENTRY = re.compile(r"@([A-Za-z]+)\s*[({]\s*([^,\s]+)\s*,")
TEMPLATES = {
    "article": ("article", "Research Paper", ["Introduction", "Related Work", "Methodology", "Results", "Discussion", "Conclusion"]),
    "report": ("report", "Research Report", ["Introduction", "Background", "Methods", "Results", "Conclusion"]),
    "thesis": ("report", "Thesis", ["Introduction", "Literature Review", "Methodology", "Results", "Discussion", "Conclusion"]),
    "notes": ("article", "Lecture Notes", ["Overview", "Key Concepts", "Examples"]),
}

def template(name):
    if name not in TEMPLATES:
        raise ValueError("Unknown template")
    cls, title, sections = TEMPLATES[name]
    heading = "chapter" if cls == "report" else "section"
    return ("\\documentclass{"+cls+"}\n\\usepackage{graphicx,amsmath,booktabs}\n"
            "\\title{"+title+"}\n\\author{}\n\\begin{document}\n\\maketitle\n"+
            ("\\tableofcontents\n" if cls == "report" else "")+
            "".join("\\"+heading+"{"+s+"}\n\n" for s in sections)+
            "\\bibliographystyle{plain}\n\\bibliography{references}\n\\end{document}\n")

def entries(text):
    return [{"type":m[1].lower(),"key":m[2]} for m in ENTRY.finditer(text)
            if m[1].lower() not in {"comment","preamble","string"} and KEY.fullmatch(m[2])]

def tex_escape(text):
    mapping = {"\\":r"\textbackslash{}", "~":r"\textasciitilde{}", "^":r"\textasciicircum{}"}
    return "".join(mapping.get(c, "\\"+c if c in "{}%&#_$" else c) for c in str(text))

def doi_to_bib(doi, metadata):
    authors = metadata.get("author", [])
    names = [" ".join(filter(None,[a.get("family"),a.get("given")])) if not a.get("family") else a["family"]+(", "+a["given"] if a.get("given") else "") for a in authors]
    year = str(metadata.get("issued",{}).get("date-parts",[[None]])[0][0] or "")
    first = authors[0].get("family","ref") if authors else "ref"
    key = re.sub(r"[^A-Za-z0-9]","",first).lower()+year or "reference"
    kind = {"journal-article":"article","proceedings-article":"inproceedings","book":"book","book-chapter":"incollection"}.get(metadata.get("type"),"misc")
    container = (metadata.get("container-title") or [""])[0]
    fields = {"title":(metadata.get("title") or [""])[0], "author":" and ".join(names), "year":year,
              ("journal" if kind=="article" else "booktitle"):container, "volume":metadata.get("volume",""),
              "number":metadata.get("issue",""), "pages":metadata.get("page",""), "publisher":metadata.get("publisher",""), "doi":doi}
    return "@"+kind+"{"+key+",\n"+",\n".join("  "+k+" = {"+tex_escape(v)+"}" for k,v in fields.items() if v)+"\n}\n"

def lookup_doi(doi):
    doi = doi.strip()
    if not re.fullmatch(r"10\.\d{4,9}/[^\s]{1,500}",doi):
        raise ValueError("Enter a bare DOI such as 10.1234/example")
    request = Request("https://api.crossref.org/works/"+quote(doi,safe=""), headers={"User-Agent":"LaTeXuno/0.3 (local research editor)", "Accept":"application/json"})
    with urlopen(request, timeout=15) as response:
        data = json.loads(response.read(2_000_000))
    return doi_to_bib(doi,data["message"])

def git_run(repo, *args):
    if not shutil.which("git"):
        raise ValueError("Install Git to use local snapshots")
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    result = subprocess.run(["git","-C",str(repo),"-c","core.hooksPath="+os.devnull,*args],env=env, capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
    if result.returncode:
        raise ValueError(result.stderr.strip() or "Git operation failed")
    return result.stdout

def history_repo(project):
    repo = project/".latexuno-history"
    if repo.is_symlink():
        raise ValueError("Unsafe history directory")
    return repo

def snapshot(project, paths, message):
    repo = history_repo(project)
    repo.mkdir(exist_ok=True)
    if not (repo/".git").is_dir():
        git_run(repo,"init")
    # Separate internal repository: never modify the user's own Git config or history.
    tree = repo/"sources"
    if tree.exists():
        shutil.rmtree(tree)
    tree.mkdir()
    for name in paths:
        dst = tree/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(project/name,dst)
    git_run(repo,"add","-A","--","sources")
    if not git_run(repo,"status","--porcelain","--","sources").strip():
        return {"ok":True,"changed":False}
    git_run(repo,"-c","user.name=LaTeXuno","-c","user.email=latexuno@localhost","commit","-m",message[:200] or "Research snapshot")
    return {"ok":True,"changed":True}

def history(project):
    repo = history_repo(project)
    if not (repo/".git").is_dir():
        return []
    output=git_run(repo,"log","-30","--format=%h%x09%aI%x09%s") if git_run(repo,"branch","--list").strip() else ""
    return [dict(zip(("id","date","message"),line.split("\t",2))) for line in output.splitlines()]
