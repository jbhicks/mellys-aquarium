# device_cruise_xcorr.py - FISH-MOVE-05 device channel: wave direction measured
# on brs-engine SIM frames - exactly the view the user reported - at TRUE
# CRUISE (the slot-C round voided its xcorr on a decelerating station visit).
# Law mirrors sheet_wave_direction.py: per-frame vertical silhouette centroid of
# peduncle band vs tail band in a fish-centred crop, travel normalised to +x;
# canonical wave => positive peduncle->tail lag. Ships a filmstrip montage per
# qualifying track for the human eye. Run device_motion_capture.py first, then:
#   .venv/bin/python tools/webgl/pilot/device_cruise_xcorr.py
import glob, os
import numpy as np
from PIL import Image
from scipy import ndimage

CAP = "/tmp/opencode/devcap"
HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(os.path.dirname(HERE), "shots")                   # tools/webgl/shots
os.makedirs(SHOTS, exist_ok=True)
W, H = 480, 270
TH = 42.0
MIN_PX = 200

files = sorted(glob.glob(os.path.join(CAP, "f*.jpg")))
print("frames:", len(files))
sub = np.stack([np.asarray(Image.open(f).resize((W, H)), np.float32).mean(-1)
                for f in files[::15]])
bg = np.median(sub, axis=0)
del sub
masks = []
for f in files:
    im = np.asarray(Image.open(f).resize((W, H)), np.float32).mean(-1)
    masks.append(np.abs(im - bg) > TH)

def blobs(m):
    m = ndimage.binary_opening(m, np.ones((2, 2)))
    lab, n = ndimage.label(m)
    out = []
    if not n:
        return out
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) < MIN_PX:
            continue
        out.append({"c": np.array([xs.mean(), ys.mean()]), "w": xs.max() - xs.min() + 1,
                    "h": ys.max() - ys.min() + 1, "n": len(xs)})
    return sorted(out, key=lambda b: -b["n"])[:4]

frame_blobs = [blobs(m) for m in masks]

tracks, active = [], []
for fi, bl in enumerate(frame_blobs):
    used = set()
    for t in active:
        best, bd = None, 30.0
        for bi, b in enumerate(bl):
            if bi in used:
                continue
            d = np.linalg.norm(b["c"] - t["last"]["c"])
            if d < bd:
                best, bd = (bi, b), d
        if best:
            bi, b = best
            used.add(bi); t["pts"].append((fi, b)); t["last"] = b; t["dead"] = 0
        else:
            t["dead"] += 1
    for bi, b in enumerate(bl):
        if bi not in used:
            active.append({"pts": [(fi, b)], "last": b, "dead": 0})
    keep = []
    for t in active:
        if t["dead"] >= 8:
            tracks.append(t)          # archive BEFORE dropping
        else:
            keep.append(t)
    active = keep
tracks += active
tracks = [t for t in tracks if len(t["pts"]) >= 24]
print("fish tracks >=24f:", len(tracks))

def xlag(x, y, n):
    x = x - x.mean(); y = y - y.mean()
    cc = [np.dot(np.roll(x, k), y) for k in range(n)]
    k = int(np.argmax(cc))
    return (k if k <= n // 2 else k - n), max(cc) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-9)

best = {}
for t in tracks:
    pts = t["pts"]
    xs = np.array([b["c"][0] for _, b in pts])
    v = np.diff(xs)
    mean_v = v.mean()
    tag = "f%d..%d n%d vx %+.2f sd %.2f" % (pts[0][0], pts[-1][0], len(pts), mean_v, np.std(v))
    if abs(mean_v) < 0.7 or np.std(v) > 0.5 * abs(mean_v) + 0.4:
        print(tag, " -> skip (not true cruise)"); continue
    heading = 1 if mean_v > 0 else -1
    bw = int(max(b["w"] for _, b in pts)) + 4
    bh = int(max(b["h"] for _, b in pts)) + 4
    ped, tail, crops = [], [], []
    for fi, b in pts:
        c = b["c"]
        x0 = int(min(max(c[0] - bw / 2, 0), W - bw)); y0 = int(min(max(c[1] - bh / 2, 0), H - bh))
        box = masks[fi][y0:y0 + bh, x0:x0 + bw]
        ys, xs2 = np.where(box)
        if len(xs2) < 60:
            ped.append(np.nan); tail.append(np.nan); continue
        u = (xs2 - (c[0] - x0)) * heading + bw / 2.0      # distance from tail end
        for lo, hi, out in ((0.18, 0.42, ped), (0.0, 0.16, tail)):
            sel = (u >= bw * lo) & (u <= bw * hi)
            out.append(ys[sel].mean() if sel.any() else np.nan)
        crops.append((Image.open(files[fi]).resize((W, H)).convert("RGB")
                      .crop((x0, y0, x0 + bw, y0 + bh)), heading))
    a, bb = np.array(ped, float), np.array(tail, float)
    if np.isnan(a).any() or np.isnan(bb).any():
        print(tag, " -> skip (empty band frames)"); continue
    lag, corr = xlag(a, bb, len(pts))
    verdict = ("head->tail OK" if lag >= 1 else
               "REVERSED in device view" if lag <= -3 else "noise band")
    print(tag, " dir %-5s ped->tail lag %+d (%.2f) %s" % ("RIGHT" if heading > 0 else "LEFT",
                                                          lag, corr, verdict))
    key = "R" if heading > 0 else "L"
    if key not in best or lag >= 1 and abs(lag) > abs(best[key][0]):
        best[key] = (lag, crops)

for key, (lag, crops) in sorted(best.items()):
    ims = [im if h > 0 else im.transpose(Image.FLIP_LEFT_RIGHT) for im, h in crops[::3]]
    w, h = ims[0].size
    tw = 120
    m = Image.new("RGB", (tw * len(ims), int(tw * h / w)))
    for i, im in enumerate(ims):
        m.paste(im.resize((tw, int(tw * h / w))), (i * tw, 0))
    m.save(os.path.join(SHOTS, "C-dev-cruise-%s-filmstrip.png" % key))
    print("filmstrip", key, m.size)
