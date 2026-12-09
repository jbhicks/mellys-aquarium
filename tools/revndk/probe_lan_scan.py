"""Scan a /24 for ECP devices; fingerprint each (serial/UDN/model/server).

Requires ROKU_SUBNET or ROKU_IP (fail closed — public-readiness lock 2a).
"""
import re
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roku_config as _rcfg  # noqa: E402


def info(ip):
    try:
        with urllib.request.urlopen("http://%s:8060/query/device-info" % ip,
                                    timeout=0.8) as r:
            t = r.read().decode("utf-8", "replace")
            srv = dict(r.headers).get("Server", "")
    except Exception:
        return None
    d = dict(re.findall(r"<([a-z-]+)>(.*?)</\1>", t))
    d["_server"] = srv
    return d


def launch_404(ip):
    r = subprocess.run(["curl", "-sS", "--max-time", "3", "-o", "/dev/null",
                        "-w", "%{http_code}", "http://%s:8060/launch/123095" % ip],
                       capture_output=True, text=True)
    return r.stdout.strip()


def run():
    prefix = _rcfg.require_roku_subnet()
    print("prefix:", prefix)
    socks = []
    for i in range(1, 255):
        ip = "%s.%d" % (prefix, i)
        s = socket.socket()
        s.settimeout(0.4)
        if s.connect_ex((ip, 8060)) == 0:
            socks.append((ip, s))
        else:
            s.close()
    for ip, s in socks:
        s.close()
    print("open :8060 ->", [ip for ip, _ in socks])
    for ip, _ in socks:
        d = info(ip)
        print(ip, d)
        if d:
            print("  launch_404=", launch_404(ip))


if __name__ == "__main__":
    try:
        run()
    except _rcfg.ConfigError as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(2)
