"""identity.py - capture provenance helper (story ROKU-04 acceptance: every
capture names its checkout/build). Import from servers in this tree."""
import hashlib
import os
import subprocess


def git_identity(cwd):
    """'branch@sha' of the checkout serving, or '?' (detached shows HEAD sha)."""
    try:
        sha = subprocess.run(["git", "-C", cwd, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=3).stdout.strip()
        br = subprocess.run(["git", "-C", cwd, "rev-parse", "--abbrev-ref", "HEAD"],
                            capture_output=True, text=True, timeout=3).stdout.strip()
        return "%s@%s" % (br or "?", sha or "?")
    except Exception:
        return "?"


def dirty_note(cwd):
    """' (dirty)' when tracked files are modified - a stale/edited tree shouts."""
    try:
        out = subprocess.run(["git", "-C", cwd, "status", "--porcelain", "--untracked-files=no"],
                             capture_output=True, text=True, timeout=5).stdout.strip()
        return " (dirty: %d tracked edits)" % len(out.splitlines()) if out else ""
    except Exception:
        return ""


def file_sha8(path):
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for c in iter(lambda: f.read(1 << 16), b''):
                h.update(c)
        return h.hexdigest()[:8]
    except OSError:
        return "missing"


def root_of(this_file):
    here = os.path.dirname(os.path.abspath(this_file))
    return os.path.abspath(os.path.join(here, '..', '..', '..'))
