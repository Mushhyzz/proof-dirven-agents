#!/usr/bin/env bash
# PreToolUse guard for Claude Code.
#
# Reads the hook input (JSON) on stdin and refuses, with exit code 2 and a
# message on stderr, the actions that permission rules alone do not reliably
# stop:
#   - destructive git: push --force, reset --hard, clean -f, checkout/restore of
#     the whole tree, branch -D
#   - rm -r/-f on a path outside the project (or on the project root itself)
#   - piping a download into a shell (curl ... | sh, wget ... | bash)
#   - reading secret files (.env*, secrets/, ~/.ssh, private keys)
#   - writing outside the project, or outside .claude/scope.txt when it exists
#
# Exit 0 = allow, exit 2 = block (Claude Code shows stderr to the agent).
# Requires python3. Tested by tests/test_guard.sh.
set -euo pipefail

input="$(cat)"
# The Python program below is single-quoted on purpose: nothing in it is expanded by bash.
# shellcheck disable=SC2016
GUARD_INPUT="$input" exec python3 -I -c '
import fnmatch, json, os, re, shlex, sys

def block(reason):
    sys.stderr.write("BLOCKED by .claude/hooks/guard.sh: " + reason + "\n"
                     "If this is really needed, ask the human to do it.\n")
    sys.exit(2)

try:
    data = json.loads(os.environ.get("GUARD_INPUT") or "{}")
except ValueError:
    block("hook input is not valid JSON")

tool = data.get("tool_name", "")
args = data.get("tool_input") or {}
project = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd())
cwd = data.get("cwd") or project
home = os.path.expanduser("~")

def resolve(path):
    path = os.path.expanduser(path)
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    return os.path.realpath(path)

def inside_project(real):
    return real == project or real.startswith(project + os.sep)

SAFE_ENV = re.compile(r"\.env\.(example|sample|template|dist)$")

def is_secret(path):
    p = path.replace("\\", "/")
    name = p.rsplit("/", 1)[-1]
    if (name == ".env" or name.startswith(".env.")) and not SAFE_ENV.search(name):
        return True
    if re.search(r"(^|/)secrets(/|$)", p) or re.search(r"(^|/)\.ssh(/|$)", p):
        return True
    if re.search(r"(^|/)id_(rsa|ecdsa|ed25519|dsa)$", p) or re.search(r"\.(pem|key|p12|pfx)$", name):
        return True
    return False

def load_scope():
    f = os.path.join(project, ".claude", "scope.txt")
    if not os.path.isfile(f):
        return None
    pats = []
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                pats.append(line)
    return pats

def in_scope(rel, pats):
    for pat in pats:
        if pat.endswith("/"):
            if rel.startswith(pat):
                return True
        elif fnmatch.fnmatchcase(rel, pat):
            return True
    return False

def check_write(path):
    real = resolve(path)
    if real in ("/dev/null", "/dev/stdout", "/dev/stderr"):
        return
    if is_secret(real):
        block("writing a secret file is not allowed: " + path)
    if not inside_project(real):
        block("writing outside the project is not allowed: " + path)
    pats = load_scope()
    if pats is not None:
        rel = os.path.relpath(real, project).replace(os.sep, "/")
        if not in_scope(rel, pats):
            block("\"" + rel + "\" is outside the scope listed in .claude/scope.txt")

def check_bash(cmd):
    flat = " ".join(cmd.split())
    git_rules = [
        (r"\bgit\s+push\b[^;&|]*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)", "git push --force rewrites shared history"),
        (r"\bgit\s+reset\b[^;&|]*\s--hard\b", "git reset --hard discards work"),
        (r"\bgit\s+clean\b[^;&|]*\s-[a-zA-Z]*f", "git clean -f deletes untracked files"),
        (r"\bgit\s+checkout\b[^;&|]*\s--\s+\.(\s|$)", "git checkout -- . discards every local change"),
        (r"\bgit\s+checkout\s+\.(\s|$)", "git checkout . discards every local change"),
        (r"\bgit\s+restore\b[^;&|]*\s\.(\s|$)", "git restore . discards every local change"),
        (r"\bgit\s+branch\b[^;&|]*\s-D\b", "git branch -D deletes an unmerged branch"),
        (r"\bgit\s+(filter-branch|filter-repo)\b", "history rewriting is a human decision"),
    ]
    for pat, why in git_rules:
        if re.search(pat, flat):
            block(why)
    if re.search(r"\b(curl|wget)\b[^;&]*\|\s*(sudo\s+)?(env\s+)?(ba|z|da|k)?sh\b", flat):
        block("piping a download into a shell runs unreviewed code")
    if re.search(r"\b(ba|z)?sh\s+(-c\s+)?[\"\x27]?\$\(\s*(curl|wget)\b", flat) or re.search(r"\bsh\s+<\(\s*(curl|wget)\b", flat):
        block("running a downloaded script runs unreviewed code")

    try:
        tokens = shlex.split(cmd, comments=False, posix=True)
    except ValueError:
        tokens = cmd.split()

    for i, tok in enumerate(tokens):
        if tok.startswith("-"):
            continue
        t = tok.split("=", 1)[1] if ("=" in tok and not tok.startswith("/")) else tok
        if t and is_secret(os.path.expanduser(t)):
            block("commands touching secret files are not allowed: " + tok)

    # rm with -r or -f: every target must be inside the project, and not the root itself
    segments = re.split(r"\s*(?:&&|\|\||;|\|)\s*", cmd)
    for seg in segments:
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        while words and (words[0] in ("sudo", "command", "env", "xargs") or "=" in words[0]):
            words = words[1:]
        if not words or os.path.basename(words[0]) != "rm":
            continue
        flags = "".join(w[1:] for w in words[1:] if w.startswith("-") and not w.startswith("--"))
        long_flags = [w for w in words[1:] if w.startswith("--")]
        recursive = "r" in flags or "R" in flags or "--recursive" in long_flags
        force = "f" in flags or "--force" in long_flags
        if not (recursive or force):
            continue
        targets = [w for w in words[1:] if not w.startswith("-")]
        if not targets:
            continue
        for t in targets:
            if any(ch in t for ch in "$`"):
                block("rm -r/-f on a computed path cannot be checked: " + t)
            real = resolve(t)
            if real == project or not inside_project(real):
                block("rm -r/-f outside the project (or on its root) is not allowed: " + t)

    # redirections and tee: same rules as file writes
    for m in re.finditer(r"(?:^|[^0-9&<>=\-])>{1,2}\s*([^\s;&|<>]+)", cmd):
        check_write(m.group(1).strip("\"\x27"))
    for m in re.finditer(r"\btee\s+((?:-\S+\s+)*)([^\s;&|<>]+)", cmd):
        check_write(m.group(2).strip("\"\x27"))

if tool == "Bash":
    check_bash(args.get("command", ""))
elif tool in ("Read", "Grep", "Glob"):
    target = args.get("file_path") or args.get("path") or ""
    if target and is_secret(resolve(target)):
        block("reading secret files is not allowed: " + target)
elif tool in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
    target = args.get("file_path") or args.get("notebook_path") or ""
    if target:
        check_write(target)
sys.exit(0)
'
