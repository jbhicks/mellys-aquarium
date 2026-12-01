#!/usr/bin/env python3
"""ROKU-03 long-soak recorder (dev-only tool; never packaged, never deploys).

Promoted from the 2026-11-29 session artifact; pair with roku03_soak_digest.py.

Passively records the v0.25.43 screensaver's debug console (192.168.1.158:8087,
screensaver context) to a log with gap bookkeeping. Laws respected:
  * backlog replay lies (measured 2026-11-13, see verify_deploy.py): freshness
    is proven only by an ADVANCING `t=` counter; this script tracks the max t
    ever seen and labels each stats line live/replayed accordingly.
  * if the screensaver exits, the console goes silent: the script reconnects
    every 60 s and logs GAP lines — a night of gaps is itself ROKU-03 evidence.
Dev-only; read-only network I/O. Ctrl-C or kill to stop; summary appended on exit.
"""
import os
import re
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import roku_config as _rcfg  # noqa: E402

IP, PORT = _rcfg.default_roku_ip(), 8087
# repo tmp: /tmp/opencode is VOLATILE (wiped 2026-11-29 13:47, mid-session)
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "tmp", "logs",
    "roku03-soak-v0.25.43-20261129b.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
STATS = re.compile(r"\[aquarium\] stats t=(\d+)s")
_LOCK = None

def _single_instance():
    """Refuse to start a second recorder (2026-11-29 incident: an accidental
    extra launch - the device console serves ONE client, so the newcomer's
    backlog replay kicked the live session's connection and muddled the log).
    flock on a sidecar; the handle lives for the process lifetime."""
    global _LOCK
    import fcntl
    _LOCK = open(LOG + ".lock", "w")
    try:
        fcntl.flock(_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another soak recorder holds the lock; not starting a second one")

def stamp():
    return time.strftime("%F %T")

def _dedupe_and_seed():
    """Bookkeeping at start (we hold the flock, so we are the only writer):
    drop duplicate `stats t=` lines (keep first), and return the max t= already
    in the log so the freshness law seeds from history - without this a restart
    labels the device's backlog replay as LIVE (measured 2026-11-29: sessions
    re-sent up to 6 samples each). Rewrites IN PLACE (same inode, no fd
    orphaning)."""
    try:
        lines = open(LOG).readlines()
    except OSError:
        return -1
    seen, kept, max_t, dropped = set(), [], -1, 0
    for l in lines:
        m = STATS.search(l)
        if m:
            t = int(m.group(1))
            max_t = max(max_t, t)
            if t in seen:
                dropped += 1
                continue
            seen.add(t)
        kept.append(l)
    if dropped:
        with open(LOG, "r+") as f:
            f.writelines(kept)
            f.truncate()
    return max_t

def main():
    _single_instance()
    max_t, lines_seen, stats_seen = _dedupe_and_seed(), 0, 0
    last_stats_wall = 0.0
    with open(LOG, "a") as f:
        f.write("%s SOAK START pid=%d target=%s:%d\n" % (stamp(), __import__("os").getpid(), IP, PORT))
        f.flush()
        buf = b""
        sock = None
        while True:
            try:
                if sock is None:
                    sock = socket.create_connection((IP, PORT), timeout=5)
                    f.write("%s CONNECTED (backlog will replay)\n" % stamp()); f.flush()
                    buf = b""
                sock.settimeout(75)
                d = sock.recv(4096)
                if not d:
                    raise ConnectionError("closed by device")
                buf += d
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    text = line.decode(errors="replace").strip()
                    if not text:
                        continue
                    lines_seen += 1
                    m = STATS.search(text)
                    if m:
                        stats_seen += 1
                        t_s = int(m.group(1))
                        tag = "LIVE " if t_s > max_t else "REPLAY"
                        if t_s > max_t:
                            max_t = t_s
                            last_stats_wall = time.time()
                        f.write("%s STATS[%s] t=%ds %s\n" % (stamp(), tag, t_s, text))
                    elif "[aquarium]" in text or "v0." in text:
                        f.write("%s BOOT  %s\n" % (stamp(), text))
                    f.flush()
            except (socket.timeout,):
                # silence window: note it but keep the socket (it may be a quiet minute)
                if time.time() - last_stats_wall > 240:
                    f.write("%s GAP no advancing stats for %ds (socket still open)\n"
                            % (stamp(), int(time.time() - last_stats_wall)))
                    f.flush()
            except OSError as e:
                f.write("%s DISCONNECT %s; retry in 60s\n" % (stamp(), e)); f.flush()
                try:
                    sock.close()
                except OSError:
                    pass
                sock = None
                time.sleep(60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
