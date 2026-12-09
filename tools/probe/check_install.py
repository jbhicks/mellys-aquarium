"""Install a channel zip on the Roku and print the installer's verdict."""
import os
import re
import subprocess
import sys

import keyring

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def install(zippath, ip):
    pwd = keyring.get_password("roku_dev", "api")
    r = subprocess.run(
        ["curl.exe", "-sS", "--max-time", "90", "--digest", "-u", "rokudev:" + pwd,
         "-F", "mysubmit=Install", "-F", "archive=@" + zippath,
         "http://%s/plugin_install" % ip],
        capture_output=True, text=True, encoding="utf8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"Install (Failure|Success)[^<]*", out)
    msgs = re.findall(r'"text":"([^"]{0,160})"', out)
    return (m.group(0).strip() if m else "no verdict"), msgs


if __name__ == "__main__":
    zippath = sys.argv[1]
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    import roku_config as _rcfg
    ip = sys.argv[2] if len(sys.argv) > 2 else _rcfg.die_if_missing_ip("check_install.py")
    verdict, msgs = install(os.path.abspath(zippath), ip)
    print("verdict:", verdict)
    for m in msgs[:5]:
        print("   ", m)
