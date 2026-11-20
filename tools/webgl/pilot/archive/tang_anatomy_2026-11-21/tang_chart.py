from PIL import Image, ImageDraw, ImageFont
import json
D = {r['name']: r for r in json.load(open('/tmp/opencode/tang_sil.json'))}
ORDER = ['specimen', 'yellow', 'convict', 'achilles']
STYLE = {'specimen': ((20, 20, 20), 5), 'yellow': ((210, 160, 20), 3),
         'convict': ((80, 100, 165), 3), 'achilles': ((35, 125, 65), 3)}
LBL = {'specimen': 'REAL specimen A.triostegus', 'yellow': 'yellow_tang (ours)',
       'convict': 'convict_tang (ours)', 'achilles': 'achilles_tang (ours)'}
XHI = 0.42
W, H, ML, MR, MT, MB = 1180, 720, 90, 340, 70, 70
def X(fx): return int(ML + fx / XHI * (W - ML - MR))
def Y(v): return int(MT + (1 - v) * (H - MT - MB))   # v = 0.5 midline .. 1 top
img = Image.new('RGB', (W, H), (250, 248, 240))
d = ImageDraw.Draw(img)
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 21)
except Exception: font = ImageFont.load_default()
sf = font
d.text((ML, 18), 'Snout + head profile: body half-height vs distance from snout (dorsal up, midline=0.5)', fill=(40, 35, 30), font=font)
d.text((ML, 44), 'Dashed = body-centre line. Real fish blunts to full depth by ~8% L; ours stay low wedges to 20%.', fill=(110, 105, 95), font=sf)
# grid
for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
    d.line([(ML, Y(v)), (W - MR, Y(v))], fill=(225, 220, 210), width=1)
for fx in (0.0, 0.1, 0.2, 0.3, 0.4):
    d.line([(X(fx), MT), (X(fx), H - MB)], fill=(225, 220, 210), width=1)
    d.text((X(fx) - 12, H - MB + 8), '%.1f L' % fx, fill=(120, 115, 105), font=sf)
d.line([(ML, Y(0.5)), (W - MR, Y(0.5))], fill=(170, 165, 155), width=2)
bins = D['specimen']['bins']
def top(n, i): return D[n]['top'][i]
def bot(n, i): return D[n]['bot'][i]
# markers first (behind lines)
for fx, col, txt in ((0.10, (200, 40, 40), 'eye ~0.10'), (0.14, (20, 20, 20), 'specimen dorsal-fin origin 0.14')):
    d.line([(X(fx), MT), (X(fx), H - MB)], fill=col, width=2)
    d.text((X(fx) + 4, H - MB - 24), txt, fill=col, font=sf)
for n in reversed(ORDER):
    col, wd = STYLE[n]
    for key, sgn in (('top', 1), ('bot', -1)):
        pts = []
        for i in range(bins):
            fx = (i + .5) / bins
            v = D[n][key][i]
            if v != v or fx > XHI: continue
            pts.append((X(fx), Y(v)))
        if len(pts) > 1:
            d.line(pts, fill=col, width=wd)
# legend
ly = MT + 8
for n in ORDER:
    col, wd = STYLE[n]
    d.line([(W - MR + 20, ly + 10), (W - MR + 70, ly + 10)], fill=col, width=wd + 1)
    d.text((W - MR + 80, ly), LBL[n], fill=col, font=sf)
    ly += 34
img.save('/home/josh/mellys-aquarium/tools/webgl/pilot/archive/tang_snout_profile_2026-11-21.png')
print('saved')
