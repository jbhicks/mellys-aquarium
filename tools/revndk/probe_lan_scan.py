"""Scan LAN:8060 for every ECP device; fingerprint each (serial/UDN/model/
server header/launch behavior). Detects a simulator impersonating .158's role.
"""
import re
import socket
import subprocess
import urllib.request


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
    r = subprocess.run(["curl.exe", "-sS", "--max-time", "3", "-o", "NUL",
                        "-w", "%{http_code}", "http://%s:8060/launch/123095" % ip],
                       capture_output=True, text=True)
    return r.stdout.strip()


def run():
    host = socket.gethostbyname_ex(socket.gethostname())[2]
    prefix = ".".join((host[0] if host else "192.168.1.2").split(".")[:3])
    print("host ips:", host, "prefix:", prefix)
    if prefix != "192.168.1":
        prefix = "192.168.1"
    socks = []
    found = {}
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
        if d:
            print("%-15s %-22s serial=%-16s server=%s launch123095=%s" %
                  (ip, d.get("model-number", "?"), d.get("serial-number", "?"),
                   d.get("_server", "?")[:28], launch_404(ip)))


run()
