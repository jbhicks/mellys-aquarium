#!/usr/bin/env python3
"""ROKU-03 long-soak recorder (dev-only tool; never packaged, never deploys).

Promoted from the 2026-11-29 session artifact; pair with roku03_soak_digest.py.

Passively records the installed dev screensaver's debug console (<ROKU_DEV_IP>:8087,
screensaver context) to a log with gap bookkeeping. Laws respected:
  * backlog replay lies (measured 2026-11-13, see verify_deploy.py): freshness
    is proven only by an ADVANCING `t=` counter; this script tracks the max t
    ever seen and labels each stats line live/replayed accordingly.
  * if the screensaver exits, the console goes silent: the script reconnects
    every 60 s and logs GAP lines — a night of gaps is itself ROKU-03 evidence.
  * a soak verdict needs IDENTITY as well as an advancing t=, so the log opens with a
    `SOAK IDENTITY` line read from the device over ECP, and the default filename is
    derived from it (a hardcoded v0.25.43 name once swallowed build-47 lines).
Usage:
    .venv/bin/python tools/sim/roku03_soak_recorder.py [LOGPATH | --log LOGPATH | --out LOGPATH]
    .venv/bin/python tools/sim/roku03_soak_recorder.py --print-path   # name only, record nothing
    .venv/bin/python tools/sim/roku03_soak_recorder.py --help
Dev-only; read-only network I/O. Ctrl-C or kill to stop; summary appended on exit.

CLI hygiene (measured 2026-12-08, device `.158` DOWN): RELEASE-RUNBOOK quoted
`--out` while this tool only accepted `--log`/bare PATH. An unknown flag such as
`--help` or a mistyped `--out` used to fall through into the connect loop and
hang against a dead TV. Unknown flags now refuse; `--out` is an alias for `--log`.
"""
import os
import re
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import roku_config as _rcfg  # noqa: E402

# IP is resolved lazily for live modes so --help and offline imports/checks do not require ROKU_IP.
IP, PORT = _rcfg.default_roku_ip() or None, 8087


def _require_ip():
    global IP
    if not IP:
        IP = _rcfg.die_if_missing_ip("roku03_soak_recorder.py")
    return IP
# repo tmp: /tmp/opencode is VOLATILE (wiped 2026-11-29 13:47, mid-session)
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "tmp", "logs")
# There is no hardcoded default log any more, and that is deliberate: this file's name said
# v0.25.43 while the device ran 0.25.47, so a plain run appended a fresh build's stats to a
# four-builds-old evidence file (measured 2026-12-04, 13 lines). With no --log the name is now
# derived from the device's own ECP identity, so a soak log attests the build it watched.
LOG = None
os.makedirs(LOG_DIR, exist_ok=True)
# ONE lock for the console, not one per log: the device serves a single telnet client,
# so two recorders writing two different logs recreate the 2026-11-29 incident (the
# newcomer's backlog replay drops the live session). A per-log lock allowed exactly that.
LOCK_PATH = os.path.join(LOG_DIR, "roku03-soak.lock")
STATS = re.compile(r"\[aquarium\] stats t=(\d+)s")
_LOCK = None
KNOWN_FLAGS = {"--log", "--out", "--print-path", "--help", "-h"}


def _usage():
    return (
        "usage: roku03_soak_recorder.py [LOGPATH | --log PATH | --out PATH] [--print-path]\n"
        "  --log / --out PATH   soak log (alias; RELEASE-RUNBOOK uses --out)\n"
        "  --print-path         print resolved log path + ECP identity; do not record\n"
        "  bare LOGPATH         same as --log LOGPATH\n"
        "Dev-only. Never deploys. Refuse unknown flags (do not connect)."
    )


def resolve_log_path(args, identity_fn=None):
    """Resolve the soak log path from argv tokens without connecting.

    Returns (path, needs_device_identity). When needs_device_identity is True the
    caller must supply identity_fn (or default _device_identity) to name the file.
    Unknown flags raise ValueError — never fall into the connect loop.
    """
    path = None
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--help", "-h"):
            print(_usage())
            raise SystemExit(0)
        if a in ("--log", "--out"):
            if i + 1 >= len(args) or args[i + 1].startswith("-"):
                raise ValueError("%s needs a path" % a)
            path = args[i + 1]
            i += 2
            continue
        if a == "--print-path":
            i += 1
            continue
        if a.startswith("-"):
            raise ValueError("unknown flag %r (refusing to connect)\n%s" % (a, _usage()))
        if path is None:
            path = a
            i += 1
            continue
        raise ValueError("unexpected argument %r\n%s" % (a, _usage()))
    if path:
        resolved = path if os.path.isabs(path) else os.path.join(os.getcwd(), path)
        return resolved, False
    id_fn = identity_fn or _device_identity
    ver = re.search(r"(\d+\.\d+\.\d+)", id_fn())
    resolved = os.path.join(LOG_DIR, "roku03-soak-v%s-%s.log"
                            % (ver.group(1) if ver else "unknown-build",
                               time.strftime("%Y%m%d")))
    return resolved, True


def _apply_args():
    """`--log` / `--out` PATH (or a bare PATH) selects the soak log."""
    global LOG
    args = sys.argv[1:]
    try:
        LOG, _ = resolve_log_path(args)
    except ValueError as e:
        sys.exit(str(e))
    os.makedirs(os.path.dirname(LOG) or ".", exist_ok=True)


def _device_identity():
    """Ask ECP which Aquarium build is installed, so the log attests its own subject.

    The freshness law says a soak verdict needs identity PLUS an advancing t=; before this
    the identity lived only in the filename, which was wrong (it named build 43).
    """
    import urllib.request
    ip = _require_ip()
    try:
        raw = urllib.request.urlopen("http://%s:8060/query/active-app" % ip, timeout=5).read().decode("utf-8", "replace")
    except Exception as e:                                   # noqa: BLE001 - a witness must not die on a probe
        return "unknown (ECP unreachable: %s)" % e
    import re as _re
    m = _re.search(r"<screensaver[^>]*version=\"([^\"]+)\"[^>]*>([^<]*)<", raw)
    if not m:
        return "unknown (no dev screensaver in active-app; foreground app only)"
    return "%s build %s" % (m.group(2).strip(), m.group(1))


def _single_instance():
    """Refuse to start a second recorder (2026-11-29 incident: an accidental
    extra launch - the device console serves ONE client, so the newcomer's
    backlog replay kicked the live session's connection and muddled the log).
    flock on a sidecar; the handle lives for the process lifetime.
    Windows has no fcntl — use msvcrt.locking on one byte of the same sidecar."""
    global _LOCK
    if os.name == "nt":
        import msvcrt
        _LOCK = open(LOCK_PATH, "a+b")
        if _LOCK.tell() == 0:
            _LOCK.write(b"\0")
            _LOCK.flush()
        _LOCK.seek(0)
        try:
            msvcrt.locking(_LOCK.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            sys.exit("another soak recorder holds %s; not starting a second one" % LOCK_PATH)
        return
    import fcntl
    _LOCK = open(LOCK_PATH, "w")
    try:
        fcntl.flock(_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another soak recorder holds %s; not starting a second one" % LOCK_PATH)

def stamp():
    return time.strftime("%F %T")


def _peer_close_reason(peer_text):
    """Name the disconnect for the soak log (measured 2026-12-08 on `.158`).

    Empty recv used to log only `closed by device`, which hid the peer's
    `Console connection is already in use.` payload — the same close the
    recorder saw while home was foreground and Aquarium was merely selected.
    """
    text = (peer_text or "").strip()
    if not text:
        return "closed by device"
    compact = " ".join(text.split())
    if "already in use" in compact.lower():
        return "closed by device (peer: Console connection is already in use)"
    if len(compact) > 120:
        compact = compact[:117] + "..."
    return "closed by device (peer: %s)" % compact


def _ecp_foreground_hint():
    """One-line ECP note for DISCONNECT lines (never raises; never deploys)."""
    import urllib.request
    ip = _require_ip()
    try:
        raw = urllib.request.urlopen(
            "http://%s:8060/query/active-app" % ip, timeout=3
        ).read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 - disconnect path must stay alive
        return "ECP foreground=unreachable (%s)" % e
    home = "ui-location=\"home\"" in raw or "Roku Dynamic Menu" in raw
    ss = re.search(
        r"<screensaver[^>]*id=\"([^\"]+)\"[^>]*version=\"([^\"]+)\"[^>]*>([^<]*)<",
        raw,
    )
    if home and ss:
        return ("ECP foreground=home menu; screensaver selected id=%s %s %s "
                "(not a live :8087 stats source until it is running)"
                % (ss.group(1), ss.group(3).strip(), ss.group(2)))
    if ss:
        return "ECP screensaver element id=%s %s %s" % (
            ss.group(1), ss.group(3).strip(), ss.group(2))
    return "ECP active-app has no screensaver element"


def _dedupe_and_seed():
    """Bookkeeping at start (we hold the flock, so we are the only writer):
    drop duplicate `stats t=` lines (keep first), and return the max t= already
    in the log so the freshness law seeds from history - without this a restart
    labels the device's backlog replay as LIVE (measured 2026-11-29: sessions
    re-sent up to 6 samples each). Rewrites IN PLACE (same inode, no fd
    orphaning).

    Returns (max_t, dropped): a rewrite changes the line count of a file that is
    quoted in `docs/stories/roku-runtime.md`, so the count is written to the log
    (measured 2026-12-04: a start removed 10 replay duplicates from the build-43
    log and nothing recorded it, so a later reader had only the digest to argue with).
    """
    try:
        lines = open(LOG).readlines()
    except OSError:
        return -1, 0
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
    return max_t, dropped

def main():
    _apply_args()
    _require_ip()
    if "--print-path" in sys.argv[1:]:
        print("%s  (%s)" % (LOG, _device_identity()))
        return 0
    _single_instance()
    max_t, dedupe_dropped = _dedupe_and_seed()
    lines_seen, stats_seen = 0, 0
    last_stats_wall = 0.0
    last_rx_wall = time.time()
    with open(LOG, "a") as f:
        ident = _device_identity()
        f.write("%s SOAK START pid=%d target=%s:%d\n" % (stamp(), __import__("os").getpid(), IP, PORT))
        f.write("%s SOAK IDENTITY %s\n" % (stamp(), ident))
        if dedupe_dropped:
            f.write("%s DEDUPE removed %d replayed duplicate-t stats line(s) from this log at start, in place, "
                    "keep-first; quoted line totals predate this run\n" % (stamp(), dedupe_dropped))
        named = re.search(r"v0\.25\.(\d+)", os.path.basename(LOG))
        if named and "build 0.25.%s" % named.group(1) not in ident:
            # the bug this line exists to catch: a build-43 filename once swallowed build-47 lines
            f.write("%s WARN log filename says 0.25.%s but the device reports %s\n"
                    % (stamp(), named.group(1), ident))
        f.flush()
        buf = b""
        sock = None
        last_peer_text = ""
        while True:
            try:
                if sock is None:
                    sock = socket.create_connection((IP, PORT), timeout=5)
                    f.write("%s CONNECTED (backlog will replay)\n" % stamp()); f.flush()
                    buf = b""
                    last_peer_text = ""
                sock.settimeout(75)
                d = sock.recv(4096)
                last_rx_wall = time.time()
                if not d:
                    raise ConnectionError(_peer_close_reason(last_peer_text))
                last_peer_text = d.decode(errors="replace")
                buf += d
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    text = line.decode(errors="replace").strip()
                    if not text:
                        continue
                    lines_seen += 1
                    if "already in use" in text.lower():
                        f.write("%s PEER  %s\n" % (stamp(), text)); f.flush()
                    m = STATS.search(text)
                    if m:
                        stats_seen += 1
                        t_s = int(m.group(1))
                        # A lower t after a long silence is a NEW session on the
                        # device (the app restarted), not backlog replay - name it
                        # and re-seed the clock, so a revived soak reads LIVE again
                        # instead of mislabelling every future line REPLAY.
                        if t_s < max_t - 300 and time.time() - last_stats_wall > 1800:
                            f.write("%s RESTART device t reset %ds -> %ds; re-seeding\n"
                                    % (stamp(), max_t, t_s))
                            max_t = 0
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
                # 2026-12-07 soak-blindness fix: the Roku console socket can go
                # permanently silent while still open (it died with the app around
                # the Dec 5 23:30 stats dropout, then served GAP lines for 34 h -
                # including through a screensaver restart at 08:08 it never saw).
                # After 15 min with zero BYTES, drop the socket and reconnect; the
                # backlog replay + LIVE/REPLAY bookkeeping below absorb the overlap.
                if time.time() - last_rx_wall > 900:
                    f.write("%s FORCE RECONNECT after %ds of total byte silence\n"
                            % (stamp(), int(time.time() - last_rx_wall)))
                    f.flush()
                    try:
                        sock.close()
                    except OSError:
                        pass
                    sock = None
            except OSError as e:
                f.write("%s DISCONNECT %s; retry in 60s\n" % (stamp(), e)); f.flush()
                f.write("%s DISCONNECT HINT %s\n" % (stamp(), _ecp_foreground_hint()))
                f.flush()
                try:
                    sock.close()
                except OSError:
                    pass
                sock = None
                last_peer_text = ""
                time.sleep(60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
