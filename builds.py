# Copyright 2026 Abdur Rahman Ohi
# SPDX-License-Identifier: Apache-2.0
"""Cancelable compiler subprocesses and local diagnostic extraction."""
import os
import re
import signal
import subprocess
import threading
import time

_guard = threading.Lock()
_active = {}

def reserve(project):
    with _guard:
        if project in _active:
            raise ValueError("A build is already running for this project")
        event = threading.Event()
        _active[project] = event
        return event

def release(project):
    with _guard:
        _active.pop(project,None)

def cancel(project):
    with _guard:
        event = _active.get(project)
        if event:
            event.set()
        return event is not None

def terminate(proc):
    if os.name == "nt":
        subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],capture_output=True,timeout=10)
        if proc.poll() is None:
            proc.kill()
    else:
        try:
            os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass

def execute(command,cwd,env,cancel_event=None,timeout=120):
    event = cancel_event or threading.Event()
    if event.is_set():
        return -1,b"", "cancelled"
    options = {"creationflags":subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=="nt" else {"start_new_session":True}
    proc=subprocess.Popen(command,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,**options)
    deadline=time.monotonic()+timeout
    try:
        while True:
            if event.is_set() or time.monotonic() >= deadline:
                reason="cancelled" if event.is_set() else "timeout"
                terminate(proc)
                output,_=proc.communicate()
                return proc.returncode,output,reason
            try:
                output,_=proc.communicate(timeout=0.2)
                return proc.returncode,output,"finished"
            except subprocess.TimeoutExpired:
                continue
    finally:
        if proc.poll() is None:
            terminate(proc)
            proc.communicate()

def diagnostics(log):
    result=[]
    for line in log.splitlines():
        m=re.match(r"^(.+?\.tex):(\d+):\s*(.+)",line)
        if m:
            result.append({"file":m[1].removeprefix("./"),"line":int(m[2]),"message":m[3]})
    return result[:100]
