#!/usr/bin/env python3
"""Tail the aquarium debug console (Roku dev TCP :8087) to a log file.

The v0.25.29 OOM-wall defect was only caught because this was running —
kept in the repo so a host reboot cannot eat it again.
Usage: python3 watch_console.py [outfile]   (default: next to script)
"""
import socket
import sys
import time

IP = "192.168.1.158"
PORT = 8087
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/opencode/aquarium_console.log"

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
