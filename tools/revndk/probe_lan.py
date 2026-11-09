"""Who is on the LAN answering as a Roku? ARP the .158 MAC + friendly names
and serials - distinguishes Melly's physical stick (serial X037004ADC79,
3830R) from any Roku Simulator instance that grabbed an address.
"""
import re
import socket
import subprocess
import urllib.request

CAND = ["192.168.1.%d" % i for i in (158,)]


def probe(ip):
    try:
        with urllib.request.urlopen("http://%s:8060/query/device-info" % ip,
                                    timeout=1.5) as r:
            t = r.read().decode("utf-8", "replace")
    except Exception:
        t = ""
    d = dict(re.findall(r"<([a-z-]+)>(.*?)</\1>", t)) if t else None
    return d


def mac_of(ip):
    out = subprocess.run(["arp", "-a", ip], capture_output=True, text=True).stdout
    m = re.search(r"([0-9a-f-]{12,17})", out, re.I)
    return m.group(1) if m else "?"


for ip in CAND:
    d = probe(ip)
    print(ip, "MAC", mac_of(ip))
    if d:
        for k in ("model-name", "model-number", "serial-number", "udn",
                  "friendly-name", "software-version", "platform", "has-ethernet"):
            if k in d:
                print("   %-16s %s" % (k, d[k]))
    else:
        print("   no ECP")
