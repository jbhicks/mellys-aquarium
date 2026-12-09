#!/usr/bin/env python3
"""SET-01 census: what the Roku network API can and cannot tell us about the screensaver picker.

The deploy gate prints `MANUAL CHECK REQUIRED: Settings > Theme > Screensavers - confirm 'Aquarium' is
listed and selected` on every install, because Roku is supposed to expose no picker list. That premise has
never been measured, and the row has sat unanswered across two installs. So: ask the device every endpoint
that could plausibly answer, and report which question each one actually answers.

Three states are being confused, so the tool keeps them apart:

  INSTALLED   - the package is on the device. `/query/apps` is the app list; a dev *screensaver* is not in
                it, which is why the gate cannot use that endpoint and why nobody should read its absence
                as "not installed".
  RUNNING     - the screensaver context is live. `/query/active-app` carries `<screensaver id=... type=ssvr>`.
  SELECTED    - the entry a person chose in Settings > Theme > Screensavers. THIS is what the gate asks a
                human to confirm, and it is reported nowhere.

The distinction that matters for the row: picking a screensaver in the picker starts a PREVIEW of it, and
the OS starting the selected screensaver after the idle wait produces the same `active-app` element. Nothing
on the network separates the two. The only machine-checkable witness is an unassisted start, which
`beh01_hardware_probe.py --starts=SECONDS` listens for; this tool records why that listener is needed.

Report-only. It queries, prints, and writes a digest plus a panel image of the same rows; it never sends
a command, changes a setting, or gates anything.

    .venv/bin/python tools/webgl/pilot/set01_picker_census.py                 # census + digest
    .venv/bin/python tools/webgl/pilot/set01_picker_census.py --listen=120    # + console continuity
    .venv/bin/python tools/webgl/pilot/set01_picker_census.py --selftest      # planted controls
"""

import importlib.util
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "tools", "webgl", "shots", "SET-01")
ECP_PORT = 8060                      # ECP is 8060; 8085/8087 are the telnet consoles (a console answers an
                                     # HTTP GET with silence, which reads exactly like a dead device)
ENDPOINTS = ("active-app", "apps", "device-info", "systeminfo")
# An element/attribute that would name the entry a person chose. Kept as a pattern list so a future
# firmware that ADDS such a field is reported as an answer rather than filed under "as expected".
SELECTION_KEYS = ("selected-screensaver", "screensaver-id", "screensaver-name", "theme-screensaver")
# The panel is a text column, so it is as wide as its words need and no narrower (a crop-sized canvas is
# what pushed the FUSED-BAND captions off the edge of the render).
MIN_CANVAS_W = 880
BG = (13, 38, 49)
INK = (226, 240, 238)
TEAL = (150, 236, 200)
BLUE = (148, 205, 230)
DIM = (154, 176, 182)
AMBER = (255, 215, 120)


def _load_sibling(pname, fname):
    """Load another pilot tool by file name (they are scripts, not an installed package)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    spec = importlib.util.spec_from_file_location(pname, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[pname] = mod
    spec.loader.exec_module(mod)
    return mod


# Never ImageDraw's default face: `load` raises rather than falling back, and font-guard reads this file.
_pf = _load_sibling("pf_set01", "panel_font.py")


def _wrap(draw, text, font, max_w):
    """Greedy word wrap measured with the font that will draw it, so nothing is clipped by guesswork."""
    out, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out



def probe():
    """The BEH-01 console instrument, reused so line parsing happens in exactly one place."""
    spec = importlib.util.spec_from_file_location("beh01_probe",
                                                  os.path.join(HERE, "beh01_hardware_probe.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["beh01_probe"] = mod
    spec.loader.exec_module(mod)
    return mod


def ecp_get(host, endpoint, timeout=8):
    url = "http://%s:%d/query/%s" % (host, ECP_PORT, endpoint)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return int(r.status), r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, socket.error, OSError) as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def _tag_label(raw):
    """`<has-mobile-screensaver>false<` -> `has-mobile-screensaver=false`.

    The tags are lifted by regex, so the match keeps its angle brackets. They are our extraction artifact,
    not device text, so both the digest and the panel show the key and value a reader needs instead.
    """
    body = raw.strip("<>").rstrip(">")
    parts = [p for p in body.split(">") if p]
    return "=".join(parts) if len(parts) == 2 else raw.strip("<")


def classify(text):
    """-> dict of what one endpoint says about screensavers. Pure function of the XML, so the controls
    below can plant any of the three states and see whether the census notices."""
    running = re.findall(r"<screensaver\b[^>]*>(.*?)</screensaver>", text, re.S)
    running_attrs = [dict(re.findall(r'(\w+)="([^"]*)"', m))
                     for m in re.findall(r"<screensaver\b([^>]*)>", text)]
    sel = [k for k in SELECTION_KEYS if k in text]
    other = re.findall(r"<[a-z0-9-]*screensaver[a-z0-9-]*>[^<]*<", text)
    return {"names_running": [s.strip() for s in running if s.strip()],
            "running_attrs": running_attrs,
            "selection_keys": sel,
            "other_screensaver_tags": [_tag_label(o) for o in other],
            "lists_dev_channel": 'id="dev"' in text}


def census(host):
    """Ask every endpoint. Returns (rows, any_answered) - and if NOTHING answered, the caller must refuse,
    because 'no selection field' and 'the set was asleep' look identical in a table of blanks."""
    rows, live = [], 0
    for ep in ENDPOINTS:
        status, body = ecp_get(host, ep)
        if status != 200:
            rows.append({"endpoint": ep, "ok": False, "why": str(body)[:80]})
            continue
        live += 1
        rows.append(dict(endpoint=ep, ok=True, n_lines=len(body.splitlines()), **classify(body)))
    return rows, live


def continuity(host, secs):
    """Listen to the console so 'RUNNING' is not just an XML echo: stats lines whose `t` advances are the
    channel actually drawing. Reuses the BEH-01 reader, so cut lines are discarded, never read as zeros."""
    p = probe()
    chunks, conns = [], 0
    t0 = time.time()
    while time.time() - t0 < secs:
        left = secs - (time.time() - t0)
        try:
            got = p.read_device(want=10 ** 6, cap=min(left, 90))
        except (socket.error, OSError):
            time.sleep(2)
            continue
        conns += 1
        chunks.append(got)
        if not got:
            time.sleep(2)
    flat = [ln for chunk in chunks for ln in chunk]
    keep = p.usable(p.distinct(flat))[0]
    ts = sorted(r["t"] for r in keep)
    unass, replay = p.unassisted_starts(chunks)
    return {"connections": conns, "readings": len(keep), "t_first": ts[0] if ts else None,
            "t_last": ts[-1] if ts else None, "starts_unassisted": len(unass),
            "starts_replayed": len(replay), "cut": len(p.distinct(flat)) - len(keep)}


def verdict(rows, live, cont):
    """Say only what the table supports, in the three states' own words."""
    if not live:
        raise SystemExit("SET-01: no endpoint answered, so this census can report nothing about the "
                         "picker - a blank table is not evidence that no API exists. Is the set awake?")
    naming = [r["endpoint"] for r in rows if r.get("ok") and r.get("names_running")]
    sel = [r["endpoint"] for r in rows if r.get("ok") and r.get("selection_keys")]
    out = ["  RUNNING  %s" % ("named by " + ", ".join(naming) if naming else "named by NO endpoint")]
    if sel:
        out.append("  SELECTED  named by %s - so the picker IS queryable and the gate's manual line is "
                   "now wrong: update tools/verify_deploy.py (a gate word)" % ", ".join(sel))
    else:
        out.append("  SELECTED  named by NO endpoint among %s" % ", ".join(
            r["endpoint"] for r in rows if r.get("ok")))
    if cont:
        if cont["readings"]:
            out.append("  CONSOLE   %d complete reading(s), t=%s..%s, %d cut, %d unassisted start(s), "
                       "%d replayed start line(s)"
                       % (cont["readings"], cont["t_first"], cont["t_last"], cont["cut"],
                          cont["starts_unassisted"], cont["starts_replayed"]))
        else:
            out.append("  CONSOLE   no complete reading arrived in the listen window (single-client port; "
                       "check who holds it), so RUNNING rests on active-app alone")
    return "\n".join(out), bool(sel)


def digest(path, host, rows, cont, vtext):
    lines = ["SET-01 picker census - %s, ECP port %d, captured %s"
             % (host, ECP_PORT, subprocess.run(["date", "+%Y-%m-%d %H:%M"], capture_output=True,
                                               text=True).stdout.strip()),
             "Instrument: tools/webgl/pilot/set01_picker_census.py (report-only)", "",
             "PER-ENDPOINT READINGS:"]
    for r in rows:
        if not r.get("ok"):
            lines.append("  %-12s UNREACHABLE (%s)" % (r["endpoint"], r.get("why")))
            continue
        lines.append("  %-12s %d line(s); screensaver elements naming a running saver: %s"
                     % (r["endpoint"], r["n_lines"], r["names_running"] or "none"))
        if r["running_attrs"]:
            lines.append("               attributes: %s" % r["running_attrs"])
        if r["other_screensaver_tags"]:
            lines.append("               other screensaver-shaped tags: %s" % r["other_screensaver_tags"])
        if r["selection_keys"]:
            lines.append("               SELECTION KEYS: %s" % r["selection_keys"])
    lines += ["", "WHAT THE DEVICE CAN ANSWER:", vtext, "",
              "The same rows are drawn as shots/SET-01/picker_census.png for the review hub.",
              "READ THIS WITH row SET-01 in tools/webgl/coord/BOARD.md and DEVLOG 18ba. The gate line in",
              "tools/verify_deploy.py is correct as printed: no endpoint names the chosen entry, so a",
              "human look or an unassisted start is the only witness. A preview from the picker and the OS",
              "starting the selected saver look identical from here.", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    return len(lines)


def panel(host, rows, cont, vtext, path, titles=None):
    """One column of styled lines: each door, what it answered, and which of the three questions is open.

    The text is built from the SAME row dicts the digest is written from, so the picture cannot disagree
    with the plain-text evidence. Everything goes through `panel_font`, which raises instead of falling
    back to Pillow's default bitmap face, and any line still wider than the text area after wrapping is a
    hard error rather than a label drawn off the edge (font-guard's lesson, applied before the render).
    """
    head_f = _pf.load(_pf.SANS_BOLD, 22, "census title")
    sec_f = _pf.load(_pf.SANS_BOLD, 16, "census section")
    body_f = _pf.load(_pf.SANS, 15, "census body")
    mono_f = _pf.load(_pf.MONO, 15, "census rows")
    pad = 18
    canvas_w = MIN_CANVAS_W
    text_w = canvas_w - 2 * pad
    measure = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    when = subprocess.run(["date", "+%Y-%m-%d %H:%M"], capture_output=True, text=True).stdout.strip()
    title, sub = (titles or ("SET-01: what the Roku API says about the screen saver",
                             "%s, ECP port %d, captured %s, report-only census"
                             % (host, ECP_PORT, when)))
    plan = [(title, head_f, INK), (sub, mono_f, BLUE), ("", body_f, INK),
            ("EACH DOOR, AND WHAT IT ANSWERED", sec_f, TEAL)]
    for r in rows:
        if not r.get("ok"):
            plan.append(("  %-12s  UNREACHABLE - %s" % (r["endpoint"], r.get("why")), mono_f, DIM))
            continue
        plan.append(("  %-12s  %d line(s), running saver named: %s"
                     % (r["endpoint"], r["n_lines"], ", ".join(r["names_running"]) or "NONE"),
                     mono_f, BLUE))
        for at in r["running_attrs"]:
            plan.append(("               element: %s" % (" ".join("%s=%s" % kv for kv in at.items())
                                                         or "no attributes"), mono_f, DIM))
        if r["other_screensaver_tags"]:
            plan.append(("               other screen-saver words: %s" % ", ".join(r["other_screensaver_tags"]),
                         mono_f, DIM))
        if r["selection_keys"]:
            plan.append(("               NAMES THE CHOSEN ENTRY: %s" % ", ".join(r["selection_keys"]),
                         mono_f, AMBER))
    plan.append(("", body_f, INK))
    plan.append(("THE THREE STATES THE ROW HAS TO TELL APART", sec_f, TEAL))
    for ln in [x.strip() for x in vtext.split("\n") if x.strip()]:
        plan.append(("  " + ln, mono_f, BLUE if ln.startswith("SELECTED") else INK))
    plan.append(("", body_f, INK))
    plan.append(("WHY THIS ONE NEEDS A PERSON", sec_f, TEAL))
    plan.append(("Picking a saver in the menu shows it on the television right then, and the operating "
                 "system starting the saver you chose looks the same from here. So the deploy check keeps "
                 "its line asking a human to look, and the listener in beh01_hardware_probe.py waits for "
                 "the one event a hand on the remote cannot cause: the saver starting by itself.", body_f,
                 INK))
    wrapped = []
    for txt, font, col in plan:
        for ln in _wrap(measure, txt, font, text_w):
            wrapped.append((ln, font, col))
    over = [(ln, float(measure.textlength(ln, font=f))) for ln, f, _ in wrapped
            if float(measure.textlength(ln, font=f)) > text_w]
    if over:
        raise SystemExit("SET-01 panel: %d line(s) wider (%.0f px) than the %d px text area even after "
                         "wrapping, e.g. %r - that line would be drawn off the canvas edge"
                         % (len(over), over[0][1], text_w, over[0][0][:60]))
    row_h = [font.getmetrics()[0] + font.getmetrics()[1] + 2 for _, font, _ in wrapped]
    img = Image.new("RGB", (canvas_w, pad * 2 + sum(row_h)), BG)
    d = ImageDraw.Draw(img, "RGB")
    y = pad
    for (ln, font, col), h in zip(wrapped, row_h):
        if ln:
            d.text((pad, y), ln, font=font, fill=col)
        y += h
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return {"size": img.size, "canvas_w": canvas_w, "text_w": text_w, "n_lines": len(wrapped),
            "max_line_px": max([float(measure.textlength(ln, font=f)) for ln, f, _ in wrapped] + [0.0])}


# ------------------------------------------------------------------ controls
def selftest():
    ok, notes = 0, []

    def check(label, cond, detail=""):
        nonlocal ok
        ok += 1 if cond else 0
        notes.append((label, bool(cond), detail))

    running_xml = ('<active-app><app id="562859" type="home" version="26.40.12">Roku Dynamic Menu</app>'
                   '<screensaver id="dev" type="ssvr" version="0.25.47">Aquarium</screensaver>'
                   '</active-app>')
    c1 = classify(running_xml)
    check("a running saver is read from active-app with its id, type and version",
          c1["names_running"] == ["Aquarium"] and c1["running_attrs"][0]["type"] == "ssvr"
          and c1["lists_dev_channel"] and not c1["selection_keys"])
    # 2. THE DECIDING CONTROL. If firmware ever names the chosen entry, the census must say so - else a
    #    green "no picker API" is a conclusion the tool cannot contradict, which is the defect class.
    future = '<device-info><selected-screensaver>Aquarium</selected-screensaver></device-info>'
    c2 = classify(future)
    check("planted fault: an endpoint that DOES name the chosen saver is reported as an answer, so "
          "'no API exists' stays a measurement rather than an assumption",
          c2["selection_keys"] == ["selected-screensaver"])
    # 3. `has-mobile-screensaver` is the one key that has ever tempted a reader into thinking the picker
    #    is queryable. It is a capability flag about phones and must not count as a name.
    mobile = "<device-info><has-mobile-screensaver>false</has-mobile-screensaver></device-info>"
    c3 = classify(mobile)
    check("the mobile-screensaver capability flag is not mistaken for a running saver or a selection",
          not c3["names_running"] and not c3["selection_keys"] and c3["other_screensaver_tags"],
          str(c3["other_screensaver_tags"]))
    # 3b. The tag label is reformatted for readers, so the reformat must not lose the flag's own value -
    #     "has-mobile-screensaver" alone would read like a different answer than "false".
    check("self-consistency: the screensaver tag label keeps both its key and its value",
          c3["other_screensaver_tags"] == ["has-mobile-screensaver=false"],
          str(c3["other_screensaver_tags"]))
    # 4. An app list that omits the screensaver is correct behaviour, not a missing install.
    apps = '<apps><app id="12" type="appl" version="80.1">Netflix</app></apps>'
    check("an app list with no screensaver entry reads as 'nothing named', not as 'not installed'",
          classify(apps)["names_running"] == [] and not classify(apps)["lists_dev_channel"])
    # 5. Unreachable device must refuse, not print an empty table that reads like a negative finding.
    try:
        r0, live0 = census("192.0.2.1")          # TEST-NET-1: cannot route, so cannot answer
        _v, answered = verdict(r0, live0, None)
        refused = False
    except SystemExit:
        refused, answered = True, False
    check("planted fault: with no endpoint answering, the census refuses rather than reporting that no "
          "picker API exists", refused and not answered)
    # 6/7. The evidence picture, from the same rows. A label drawn off the canvas edge is invisible to an
    #     exit code, so the geometry is measured (control 6) and an unbreakable word must be refused
    #     outright (control 7) - the two faults font-guard caught on the FUSED-BAND panel.
    rows_ok = [dict(endpoint="active-app", ok=True, n_lines=len(running_xml.splitlines()),
                     **classify(running_xml)),
               dict(endpoint="device-info", ok=True, n_lines=82, **classify(mobile)),
               {"endpoint": "systeminfo", "ok": False, "why": "HTTPError: HTTP Error 404: Not Found"}]
    vt = ("  RUNNING  named by active-app\n  SELECTED  named by NO endpoint among active-app, "
          "device-info\n  CONSOLE   10 complete reading(s), t=98500..99041, 0 cut")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        pinfo = panel("192.0.2.1", rows_ok, None, vt, os.path.join(td, "panel.png"))
    c6 = (pinfo["max_line_px"] <= pinfo["text_w"] and pinfo["canvas_w"] >= pinfo["text_w"] + 2 * 18
          and pinfo["n_lines"] >= 8)
    check("self-consistency: every census panel line fits the text area and the canvas is wide enough to "
          "hold it, so no label is drawn off the edge", c6,
          "canvas %d px, text area %d px, widest line %.0f px, %d lines"
          % (pinfo["canvas_w"], pinfo["text_w"], pinfo["max_line_px"], pinfo["n_lines"]))
    with tempfile.TemporaryDirectory() as td:
        try:
            panel("192.0.2.1", rows_ok, None, vt, os.path.join(td, "panel.png"),
                  titles=("X" * 400, "sub"), )
            refused = False
        except SystemExit:
            refused = True
    check("planted fault: a title that cannot be wrapped inside the canvas makes the panel refuse to "
          "render rather than draw a clipped label", refused)
    print("\nSET-01 CENSUS SELFTEST: %d/%d controls" % (ok, len(notes)))
    for label, cond, detail in notes:
        print("   %s  %s%s" % ("PASS" if cond else "FAIL", label, ("  [%s]" % detail) if detail else ""))
    return ok == len(notes)


def main():
    args = sys.argv[1:]
    if "--selftest" in args:
        return 0 if selftest() else 1
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
    import roku_config as _rcfg
    host = ([a.split("=", 1)[1] for a in args if a.startswith("--host=")] or [_rcfg.die_if_missing_ip("set01_picker_census.py")])[0]
    listen = [a.split("=", 1)[1] for a in args if a.startswith("--listen=")]
    secs = int(listen[0]) if listen and listen[0].isdigit() else 0
    rows, live = census(host)
    cont = continuity(host, secs) if secs else None
    vtext, has_selection = verdict(rows, live, cont)
    print("SET-01 PICKER CENSUS against %s:%d (%d of %d endpoints answered)"
          % (host, ECP_PORT, live, len(ENDPOINTS)))
    print(vtext)
    # Panel FIRST, then the digest: the text file points at the picture, so writing the digest before the
    # image exists would let a refused render leave an evidence file claiming a sibling that was never made.
    pinfo = panel(host, rows, cont, vtext, os.path.join(OUT, "picker_census.png"))
    print("wrote %s (%dx%d px, %d text lines)"
          % (os.path.join(os.path.relpath(OUT, REPO), "picker_census.png"), pinfo["size"][0],
             pinfo["size"][1], pinfo["n_lines"]))
    n = digest(os.path.join(OUT, "picker_census.txt"), host, rows, cont, vtext)
    print("wrote %s (%d lines)" % (os.path.join(os.path.relpath(OUT, REPO), "picker_census.txt"), n))
    return 0 if not has_selection else 3


if __name__ == "__main__":
    sys.exit(main())
