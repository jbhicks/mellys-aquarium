#!/usr/bin/env python3
"""repo_hygiene.py - Repository hygiene, deprecation, and secret-leak gate (REL-01).

Enforces three standing repository-cleanliness laws:
  1. Shipped channel trees (`source/`, `components/`, `images/`) contain ONLY
     allowed production file types (`.brs`, `.xml`, `.png`, `.json`) — zero stray
     backups (`.bak`, `.tmp`, `.orig`), OS junk (`.DS_Store`, `Thumbs.db`),
     bytecode (`.pyc`), or stray scripts.
  2. Active gates and packagers (`tools/check_all.py`, `tools/preflight.py`,
     `tools/package.py`, `tools/provenance_audit.py`, `tools/webgl/pilot/fish_gate.py`)
     never import or invoke deprecated/archived scripts (`bake_sheets`, `/archive/`).
  3. Zero hardcoded credentials, tokens, or private keys in tracked source/tool files.
  4. Every tracked Python file parses, so no file can hide from the guards that read code with
     `ast` (panel_font's legibility scan, the evidence-source guard, this file's own scans).

Usage:
  python tools/repo_hygiene.py             # audit repo
  python tools/repo_hygiene.py --selftest  # audit repo + 4 negative controls
"""
import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SHIPPED_ALLOWED_EXT = {
    "source": {".brs"},
    "components": {".xml", ".brs"},
    "images": {".png", ".json"},
}

ACTIVE_GATE_FILES = [
    "tools/check_all.py",
    "tools/preflight.py",
    "tools/package.py",
    "tools/provenance_audit.py",
    "tools/webgl/pilot/fish_gate.py",
]

DEPRECATED_REF_RE = re.compile(
    r"(?:^|\W)(?:import\s+bake_sheets|from\s+bake_sheets|tools/webgl/bake_sheets\.py|"
    r"tools/fish-photo/archive/|tools/webgl/pilot/archive/)"
)

# Secret patterns that must never appear in tracked files (excluding self-test lines).
SECRET_PATTERNS = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github-pat", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("giz-api-key", re.compile(r"\bgiz_sk_[A-Za-z0-9_]{16,}\b")),
    ("api-key-literal", re.compile(r"""(?:GIZ_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|BRAVE_API_KEY)\s*=\s*['"]?[A-Za-z0-9_-]{16,}['"]?""")),
    ("roku-password-literal", re.compile(r"""ROKU_DEV_PASSWORD\s*=\s*['"][^'"]{4,}['"]""")),
    ("morphosource-token-literal", re.compile(r"""MORPHOSOURCE_API_TOKEN\s*=\s*['"][^'"]{8,}['"]""")),
]

# Known safe placeholder / documentation patterns ignored by the secret scan.
SAFE_PLACEHOLDERS = ("...", "YOUR_", "REDACTED", "EXAMPLE", "<password>", "<token>")


def _tracked_files(root):
    try:
        r = subprocess.run(
            ["git", "ls-files"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        return [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    except Exception:
        out = []
        for top in ("source", "components", "images", "tools", "docs"):
            p = os.path.join(root, top)
            if not os.path.isdir(p):
                continue
            for dp, _, names in os.walk(p):
                for n in names:
                    out.append(os.path.relpath(os.path.join(dp, n), root).replace(os.sep, "/"))
        return sorted(out)


def check_shipped_dirs(root=ROOT, extra_files=None):
    errs = []
    for rel_dir, allowed in SHIPPED_ALLOWED_EXT.items():
        base = os.path.join(root, rel_dir)
        if not os.path.isdir(base):
            continue
        for dp, dnames, names in os.walk(base):
            if "__pycache__" in dnames:
                rel = os.path.relpath(os.path.join(dp, "__pycache__"), root).replace(os.sep, "/")
                errs.append("disallowed directory in shipped tree: %s" % rel)
            for name in sorted(names):
                rel = os.path.relpath(os.path.join(dp, name), root).replace(os.sep, "/")
                _, ext = os.path.splitext(name.lower())
                if ext not in allowed or name.startswith(".") or name in ("Thumbs.db", "desktop.ini"):
                    errs.append("stray/disallowed file in shipped tree: %s" % rel)
    for rel in extra_files or []:
        parts = rel.replace("\\", "/").split("/")
        if parts and parts[0] in SHIPPED_ALLOWED_EXT:
            _, ext = os.path.splitext(parts[-1].lower())
            if ext not in SHIPPED_ALLOWED_EXT[parts[0]] or parts[-1].startswith("."):
                errs.append("stray/disallowed file in shipped tree: %s" % rel)
    return errs


def check_active_gates(root=ROOT, overrides=None):
    errs = []
    overrides = overrides or {}
    for rel in ACTIVE_GATE_FILES:
        if rel in overrides:
            txt = overrides[rel]
        else:
            full = os.path.join(root, rel)
            if not os.path.isfile(full):
                continue
            txt = open(full, "r", encoding="utf-8", errors="replace").read()
        for lineno, line in enumerate(txt.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            m = DEPRECATED_REF_RE.search(line)
            if m:
                errs.append("deprecated/archived reference in active gate %s:%d (%s)"
                            % (rel, lineno, m.group(0).strip()))
    return errs


def check_secrets(root=ROOT, extra_blobs=None):
    errs = []
    self_rel = "tools/repo_hygiene.py"
    candidates = []
    for rel in _tracked_files(root):
        if rel == self_rel:
            continue
        _, ext = os.path.splitext(rel.lower())
        if ext in (".png", ".jpg", ".jpeg", ".gif", ".glb", ".bin", ".zip", ".webp", ".pdf"):
            continue
        full = os.path.join(root, rel)
        if os.path.isfile(full):
            candidates.append((rel, None))
    for rel, content in (extra_blobs or {}).items():
        candidates.append((rel, content))

    for rel, content in candidates:
        txt = content if content is not None else open(
            os.path.join(root, rel), "r", encoding="utf-8", errors="replace"
        ).read()
        for lineno, line in enumerate(txt.splitlines(), 1):
            for label, pat in SECRET_PATTERNS:
                m = pat.search(line)
                if m:
                    hit = m.group(0)
                    if any(ph in hit for ph in SAFE_PLACEHOLDERS):
                        continue
                    errs.append("potential %s leak in %s:%d" % (label, rel, lineno))
    return errs


def check_python_parses(root=ROOT, extra_blobs=None):
    """Law 4: every tracked Python file must parse.

    WHY THIS IS A HYGIENE LAW AND NOT A LINT. Three guards in this repo read *code* rather than
    output: `panel_font.guard()` scans tracked tools for silent font fallbacks, `evidence_source_guard`
    scans them for untracked default inputs, and both do it with the `ast` module because a text search
    convicts docstrings. Both skip a file they cannot parse: a truncated file is therefore invisible to
    every AST guard in the suite while still sitting in `git ls-files` looking like covered code.
    Measured 2026-12-03: 1 of 405 tracked .py files failed to parse (`tools/fish-3d/inventory.py`,
    committed already-broken in `7a401d5`, referenced by nothing). Naming it is the whole point.
    """
    import ast
    errs = []
    candidates = [(rel, None) for rel in _tracked_files(root) if rel.endswith(".py")]
    candidates += sorted((extra_blobs or {}).items())
    for rel, content in candidates:
        if content is None:
            full = os.path.join(root, rel)
            if not os.path.isfile(full):
                continue                          # tracked but absent: a sparse/other-slot tree
            raw = open(full, "rb").read()
        else:
            raw = content.encode("utf-8")
        try:
            ast.parse(raw, filename=rel)
        except SyntaxError as exc:
            errs.append("unparsable tracked Python %s:%s (%s) - it escapes every AST-based guard"
                        % (rel, exc.lineno, exc.msg))
        except (ValueError, UnicodeDecodeError) as exc:
            errs.append("unparsable tracked Python %s (%s) - it escapes every AST-based guard"
                        % (rel, str(exc)[:60]))
    return errs


def audit_repo(root=ROOT):
    errs = []
    errs.extend(check_shipped_dirs(root))
    errs.extend(check_active_gates(root))
    errs.extend(check_secrets(root))
    errs.extend(check_python_parses(root))
    return errs


def run_selftest():
    print("repo_hygiene --selftest:")
    errs = audit_repo(ROOT)
    if errs:
        print("  [FAIL] positive control failed:")
        for e in errs:
            print("    -", e)
        return 1
    print("  [PASS] positive control: shipped dirs clean, active gates clean, 0 secret leaks, "
          "every tracked .py parses")

    # Neg 1: stray file in source/
    e1 = check_shipped_dirs(ROOT, extra_files=["source/scratch_backup.brs.bak"])
    if not any("stray/disallowed file" in e for e in e1):
        print("  [FAIL] neg-1 (stray file in source/) was NOT caught!")
        return 1
    print("  [PASS] neg-1: stray file in source/ convicted")

    # Neg 2: deprecated script imported by active gate
    e2 = check_active_gates(ROOT, overrides={"tools/check_all.py": "import bake_sheets\n"})
    if not any("deprecated/archived reference" in e for e in e2):
        print("  [FAIL] neg-2 (deprecated import in active gate) was NOT caught!")
        return 1
    print("  [PASS] neg-2: deprecated import in active gate convicted")

    # Neg 3: hardcoded credential in tracked file
    e3 = check_secrets(ROOT, extra_blobs={"tools/fake_leak.py": 'ROKU_DEV_PASSWORD = "hunter2secret"\n'})
    if not any("roku-password-literal" in e for e in e3):
        print("  [FAIL] neg-3 (hardcoded credential) was NOT caught!")
        return 1
    print("  [PASS] neg-3: hardcoded credential leak convicted")

    # Neg 3b: leaked API key in markdown/journal file (2026-12-23 incident class)
    e3b = check_secrets(ROOT, extra_blobs={"tools/fake_journal.md": "Found `GIZ_API_KEY=giz_sk_0123456789abcdef0123456789`\n"})
    if not any("giz-api-key" in e for e in e3b):
        print("  [FAIL] neg-3b (leaked giz_sk API key) was NOT caught!")
        return 1
    print("  [PASS] neg-3b: leaked API key in journal convicted")

    # Neg 4: tracked Python that does not parse - the shape that escapes the AST guards. Planted in the
    # exact form of the real crime (a truncated conditional), so the control proves the shape, not just
    # the presence of garbage.
    e4 = check_python_parses(ROOT, extra_blobs={"tools/fake_truncated.py":
                                                 'x = ("has" if y)[:1]\n' + "print(\n"})
    if not any("unparsable tracked Python" in e for e in e4):
        print("  [FAIL] neg-4 (unparsable tracked Python) was NOT caught!")
        return 1
    print("  [PASS] neg-4: unparsable tracked Python convicted (%s)"
          % [e for e in e4 if "unparsable" in e][0].split(" - ")[0])

    print("REPO HYGIENE SELFTEST: ALL CONTROLS PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description="REL-01 repository hygiene & secret-leak gate")
    ap.add_argument("--selftest", action="store_true", help="run audit + 4 negative controls")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()
    errs = audit_repo(ROOT)
    if errs:
        print("REPO HYGIENE FAIL (%d errors):" % len(errs))
        for e in errs:
            print("  -", e)
        return 1
    print("REPO HYGIENE PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
