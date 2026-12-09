#!/usr/bin/env python3
"""Tail the aquarium debug console (Roku dev TCP :8087) to a log file.

The v0.25.29 OOM-wall defect was only caught because this was running —
kept in the repo so a host reboot cannot eat it again.
Usage: python3 watch_console.py [outfile]   (default: next to script)
"""
import os
import socket
import sys
import time

_TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_REPO_ROOT = os.path.dirname(_TOOLS_DIR)
sys.path.insert(0, _TOOLS_DIR)
import roku_config as _rcfg  # noqa: E402

IP = _rcfg.die_if_missing_ip("watch_console.py")
PORT = 8087
_DEFAULT_OUT = os.path.join(_REPO_ROOT, "tmp", "logs", "aquarium_console.log")
OUT = sys.argv[1] if len(sys.argv) > 1 else _DEFAULT_OUT
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)

buf = b""
while True:
    try:
        s = socket.create_connection((IP, PORT), timeout=10)
        s.settimeout(60)
        print("connected", flush=True)
        while True:
            data = s.recv(4096)
            if not data:
                raise OSError("console closed")
            with open(OUT, "ab") as fh:
                fh.write(data)
    except Exception as e:
        print("reconnect:", e, flush=True)
        time.sleep(3)
