"""Package the channel into dist/aquarium.zip with manifest at the zip root."""
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(DIST, "aquarium.zip")

INCLUDE = ["manifest", "source", "components", "images"]

SIM_ENTRY_SRC = os.path.join(ROOT, "tools", "sim", "web", "sim_entry.brs")
SIM_ENTRY_ZIP = "source/sim_entry.brs"


def main():
    sim_mode = "--sim" in sys.argv
    bad, _ = preflight.check(ROOT, [("screensaver_private", "0")])
    bad += preflight.check_catalog(ROOT, preflight.DEFAULT_CATALOG,
                                   preflight.DEFAULT_FORBID, [])
    if bad:
        print("PREFLIGHT FAIL — refusing to package:")
        for e in bad:
            print("  -", e)
        raise SystemExit(1)
    os.makedirs(DIST, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for entry in INCLUDE:
            path = os.path.join(ROOT, entry)
            if os.path.isfile(path):
                z.write(path, entry)
            elif os.path.isdir(path):
                for dirpath, _, files in os.walk(path):
                    for name in files:
                        full = os.path.join(dirpath, name)
                        z.write(full, os.path.relpath(full, ROOT))
        if sim_mode and os.path.isfile(SIM_ENTRY_SRC):
            z.write(SIM_ENTRY_SRC, SIM_ENTRY_ZIP)
            print("added sim entry point", SIM_ENTRY_ZIP)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    # Keep the local browser sim on the same build. It serves its own copy,
    # and a stale copy looks exactly like a regression (v0.21.2).
    # Only sync when --sim: a production build must not clobber the sim entry
    # point (source/sim_entry.brs is added only in sim mode).
    if sim_mode:
        web = os.path.join(ROOT, "tools", "sim", "web")
        if os.path.isdir(web):
            import shutil
            shutil.copyfile(OUT, os.path.join(web, "aquarium.zip"))
            print("synced tools/sim/web/aquarium.zip")
    with zipfile.ZipFile(OUT) as z:
        for n in z.namelist():
            print("  ", n)


if __name__ == "__main__":
    main()
