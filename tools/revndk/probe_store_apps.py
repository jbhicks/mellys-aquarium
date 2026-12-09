"""Look for store/system apps (esp. Aquatic Life, id 123095) via the dev
installer and find its package URL - the §18y payoff target: a REAL NDK
app binary sitting in firmware, whose ELF would show what the partner NDK
really looks like.

The installer page embeds a JSON package list; /query/apps is ECP-limited
but the installer is not. This script: GETs /plugin_install, dumps every
app row + its buttons/endpoints, and probes candidate package-download
URLs. Read-only.

Usage: python tools/revndk/probe_store_apps.py
"""
import json
import re
import subprocess
import sys

import keyring

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = sys.argv[1] if len(sys.argv) > 1 else _rcfg.die_if_missing_ip("probe_store_apps.py")
pwd = keyring.get_password("roku_dev", "api")


def curl(args, timeout=20):
    r = subprocess.run(["curl.exe", "-sS", "--max-time", str(timeout),
                        "--digest", "-u", "rokudev:" + pwd] + args,
                       capture_output=True, text=True, timeout=timeout + 10,
                       encoding="utf8", errors="replace")
    return (r.stdout or "") + (("ERR " + r.stderr) if r.returncode else "")


h = curl(["http://%s/plugin_install" % IP])
m = re.search(r"JSON\.parse\('(.*?)'\)", h, re.S)
if m:
    blob = m.group(1).encode().decode("unicode_escape")
    j = json.loads(blob)
    print("installer JSON packages:", len(j.get("packages", [])))
    for p in j["packages"]:
        print("  ", p)
# rows are rendered client-side from a separate list call in newer builds:
for api in ("/install/list_installed", "/install/list", "/plugin_list"):
    r = curl(["http://%s%s" % (IP, api)])
    print("\n%s -> %s" % (api, r[:600]))
