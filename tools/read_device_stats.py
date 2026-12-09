"""Reads the aquarium debug console (<ROKU_DEV_IP>:8085) until two
[aquarium] stats lines arrive; reconnects while the channel boots."""
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import roku_config as _rcfg  # noqa: E402

IP = sys.argv[1] if len(sys.argv) > 1 else _rcfg.die_if_missing_ip("read_device_stats.py")
t0 = time.time()
buf = b""
while time.time() - t0 < 150:
    try:
        s = socket.create_connection((IP, 8085), timeout=10)
    except Exception:
        time.sleep(4)
        continue
    s.settimeout(10)
    try:
        while True:
            d = s.recv(65536)
            if not d:
                break
            buf += d
            if buf.count(b"[aquarium] stats") >= 2:
                break
        s.close()
    except Exception:
        pass
    if buf.count(b"[aquarium] stats") >= 2:
        break
    time.sleep(4)

txt = buf.decode(errors="replace")
keep = [l.strip() for l in txt.splitlines()
        if l.startswith("[aquarium]") and ("start" in l or "stats" in l)]
for l in keep[:5]:
    print(l[:130])
if not keep:
    print("no stats captured; bytes:", len(txt))
