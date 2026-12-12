#!/usr/bin/env python3
"""Fake headless agent for the orchestrator tests. Reads the prompt on stdin.

Writer directives, one per line anywhere in the card text:
  FAKE-WRITER: commit | nocommit | limit | outside
  FAKE-FILE: <path>      file to create (default src/<card>.txt)
  FAKE-SLEEP: <seconds>  pause before finishing
  FAKE-STOP: yes         create the STOP file in the repository root
Reviewer directive:
  FAKE-REVIEW: PASS | CHANGES | BLOCKED | NONE   (default PASS)
Every start and end is appended to $ORCH_ROOT/.fake-events.
"""
import json
import os
import re
import subprocess
import sys
import time

prompt = sys.stdin.read()
role = os.environ.get("ORCH_ROLE", "")
card = os.environ.get("ORCH_CARD", "x")
root = os.environ.get("ORCH_ROOT", ".")


def directive(name, default=""):
    m = re.search(rf"^FAKE-{name}:\s*(\S+)", prompt, re.M)
    return m.group(1) if m else default


def event(kind):
    with open(os.path.join(root, ".fake-events"), "a") as f:
        f.write(f"{time.time():.3f} {card} {role} {kind}\n")


def out(text, cost=0.25, error=False):
    print(json.dumps({"result": text, "total_cost_usd": cost, "is_error": error}))


event("start")
try:
    if role == "writer":
        mode = directive("WRITER", "commit")
        if directive("STOP") == "yes":
            open(os.path.join(root, "STOP"), "w").close()
        time.sleep(float(directive("SLEEP", "0")))
        if mode == "limit":
            print("Claude usage limit reached. Your limit will reset at 5pm.")
            event("end")
            sys.exit(1)
        if mode in ("commit", "outside"):
            path = "elsewhere/oops.txt" if mode == "outside" else directive("FILE", f"src/{card}.txt")
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w") as f:
                f.write("work\n")
            subprocess.run(["git", "add", path], check=True)
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t.invalid",
                            "commit", "-q", "-m", f"work for {card}"], check=True)
        out(f"writer finished {card}; all tests pass")
    else:
        verdict = directive("REVIEW", "PASS")
        text = "Reviewed.\n" if verdict == "NONE" else f"Reviewed.\nVERDICT: {verdict}\n"
        if verdict == "CHANGES":
            text += "Findings:\n1. [blocking] src/x.txt:1 - wrong - fix it\n"
        out(text)
finally:
    event("end")
