# Copyright 2027 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Local comments and bounded, whole-file revision review."""
import difflib
import hashlib
import json
import secrets
from datetime import datetime, timezone

MAX_METADATA = 8_000_000
MAX_SOURCE = 250_000
MAX_COMMENTS = 500
META = ".latexuno-review.json"

def metadata_path(project):
    p = project / META
    if p.is_symlink():
        raise ValueError("Unsafe review metadata.")
    return p

def read(project):
    p = metadata_path(project)
    try:
        with p.open("rb") as stream:
            data = stream.read(MAX_METADATA + 1)
    except FileNotFoundError:
        return {"comments": [], "baselines": {}}
    if len(data) > MAX_METADATA:
        raise ValueError("Review metadata exceeds the local limit.")
    try:
        state = json.loads(data)
        if not isinstance(state["comments"], list) or not isinstance(state["baselines"], dict):
            raise ValueError
        return state
    except (ValueError, KeyError, TypeError):
        raise ValueError("Review metadata is invalid; preserve it before repairing the project.") from None

def write(project, state, atomic_write):
    data = json.dumps(state, ensure_ascii=False).encode("utf-8")
    if len(data) > MAX_METADATA:
        raise ValueError("Review storage is full; accept existing revisions or stop tracking unused files.")
    atomic_write(metadata_path(project), data)

def source(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_SOURCE+1)
    if len(data) > MAX_SOURCE:
        raise ValueError("Review currently supports source files up to 250 KB.")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Review requires UTF-8 source text.") from None

def revision(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def line_text(text, line):
    lines = text.split("\n")
    if type(line) is not int or not 1 <= line <= len(lines):
        raise ValueError("Choose an existing source line.")
    return lines[line-1]

def add_comment(state, name, text, line, body, author):
    if not isinstance(body, str) or not body.strip() or len(body) > 1000:
        raise ValueError("Enter a comment of 1–1000 characters.")
    if not isinstance(author, str) or len(author) > 80:
        raise ValueError("Reviewer name may contain up to 80 characters.")
    if len(state["comments"]) >= MAX_COMMENTS:
        raise ValueError("Project review has reached its 500-comment limit.")
    item = {"id":secrets.token_hex(12),"file":name,"line":line,
            "anchor":revision(line_text(text,line)), "body":body.strip(),"author":author.strip() or "Local reviewer",
            "resolved":False,"created":datetime.now(timezone.utc).isoformat(timespec="seconds")}
    state["comments"].append(item)
    return item

def resolve_comment(state, name, comment_id, resolved):
    if type(resolved) is not bool:
        raise ValueError("Invalid review status.")
    for item in state["comments"]:
        if item["id"] == comment_id and item["file"] == name:
            item["resolved"] = resolved
            return
    raise ValueError("Comment not found in this file.")

def compare(state, name, text):
    baseline = state["baselines"].get(name)
    result = {"tracked":baseline is not None,"changed":baseline is not None and baseline != text,
              "revision":revision(text),"diff":[],"truncated":False,"comments":[]}
    for item in state["comments"]:
        if item["file"] != name:
            continue
        try:
            stale = revision(line_text(text,item["line"])) != item["anchor"]
        except ValueError:
            stale = True
        result["comments"].append({**item,"stale":stale})
    if not result["changed"]:
        return result
    before, after = baseline.splitlines(keepends=True), text.splitlines(keepends=True)
    if len(before) > 3000 or len(after) > 3000:
        result["truncated"] = True
        return result
    # Bound displayed output by characters as well as lines.
    chars = 0
    for row in difflib.unified_diff(before,after,fromfile="Baseline",tofile="Current",n=3):
        if len(result["diff"]) >= 500 or chars+len(row) > 100_000:
            result["truncated"] = True
            break
        result["diff"].append(row)
        chars += len(row)
    # unified_diff omits a newline marker when only final-newline status changes.
    return result

def require_revision(text, expected):
    if expected != revision(text):
        raise ValueError("Source changed since this review was opened. Refresh before continuing.")
