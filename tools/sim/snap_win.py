"""Windows snapshot helper for brs-node (snap.py needs a Unix pty).

Usage: python tools/sim/snap_win.py <zip> <out.png> <seconds> [log] [repeat]

Runs brs-node under a pywinpty pseudo-terminal with -s, waits `seconds`,
writes Ctrl+S (0x13) to save the current screen as a PNG. With `repeat`,
sends Ctrl+S every `repeat` seconds until the run window is over.
"""
import os
import sys
import shutil
import threading
import time

from winpty import PtyProcess

zipf, out, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
logf = sys.argv[4] if len(sys.argv) > 4 else "tools/sim/snap_win.log"
repeat = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0

os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
cmd = "npx brs-node %s -s %s -l %s -g warning" % (zipf, out, logf)
cwd = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
proc = PtyProcess.spawn(cmd, cwd=cwd, dimensions=(60, 160))

def pump():
    while True:
        try:
            proc.read(4096)
        except Exception:
            return

threading.Thread(target=pump, daemon=True).start()

t0 = time.time()
next_snap = secs
sends = 0
while proc.isalive() and time.time() - t0 < secs + 8:
    if time.time() - t0 >= next_snap:
        proc.write("\x13")
        sends += 1
        print("snapshot %d at t=%.1fs" % (sends, time.time() - t0), flush=True)
        # keep a numbered copy of every snapshot, so a run can be compared
        # frame by frame (e.g. to see the light shafts drift)
        time.sleep(0.6)
        if os.path.isfile(out):
            base = os.path.splitext(out)[0]
            shutil.copyfile(out, "%s_%02d.png" % (base, sends))
        next_snap += repeat if repeat else float("inf")
    time.sleep(0.2)

if proc.isalive():
    proc.terminate()
time.sleep(1)
print("snapshot exists:", os.path.isfile(out), "snapshots sent:", sends)
