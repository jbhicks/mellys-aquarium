# device_motion_capture.py - FISH-MOVE-05 device channel: capture real-time
# brs-engine frames of the shipped v1 fleet so the left-facing gait can be
# probed and viewed exactly as the Roku draws it (the user-reported view).
# Screenshots go through the compositor because the engine's WebGL canvas
# invalidates its drawing buffer after present (toDataURL reads black).
# Usage: python3 tools/webgl/pilot/device_motion_capture.py [n_frames]
import os, sys, time
from playwright.sync_api import sync_playwright
import sys
import os
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from browser_args import strip_live_reload  # noqa: E402

URL = "https://127.0.0.1:8666/"
OUT = "/tmp/opencode/devcap"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 96
os.makedirs(OUT, exist_ok=True)

args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
        "--ignore-certificate-errors"]
logs = []
with sync_playwright() as p:
    try:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", headless=True, args=args)
    except Exception:
        b = p.chromium.launch(headless=True, args=args)
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.on("console", lambda m: logs.append(m.text))
    strip_live_reload(pg, URL)
    pg.goto(URL, wait_until="load", timeout=120_000)
    pg.wait_for_timeout(25_000)   # boot: zip fetch + fish spawn + day phase paint
    open(f"{OUT}/times.txt", "w").close()
    t0 = time.time()
    for i in range(N):
        pg.screenshot(path=f"{OUT}/f{i:04d}.jpg", type="jpeg", quality=92)
        open(f"{OUT}/times.txt", "a").write(f"{i} {(time.time()-t0)*1000:.1f}\n")
        if i % 30 == 29:
            print("captured", i + 1, "at", round(time.time() - t0, 1), "s", flush=True)
    b.close()
errs = [l for l in logs if any(k in l.lower() for k in ("crash", "error", "exception", "break"))]
print("console:", len(logs), "lines, suspicious:", len(errs))
for l in errs[:5]:
    print("  !", l[:160])
print("frames ->", OUT)
