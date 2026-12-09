"""Raw debug-console dump (no filtering) for whatever is running."""
import socket
import sys
import time

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = _rcfg.die_if_missing_ip("console_dump.py")
SECONDS = 25

buf = b""
t0 = time.time()
try:
    s = socket.create_connection((IP, 8085), timeout=12)
    s.settimeout(6)
    while time.time() - t0 < SECONDS:
        try:
            d = s.recv(65536)
        except socket.timeout:
            continue
        if not d:
            break
        buf += d
    s.close()
except Exception as e:
    print("console error:", str(e)[:120])

txt = buf.decode(errors="replace")
seen = set()
for ln in txt.splitlines():
    ln = ln.rstrip()
    if ln and ln not in seen:
        seen.add(ln)
        print(ln[:200])
