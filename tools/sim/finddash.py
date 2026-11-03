import sys, glob, numpy as np
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + '/f*.png')); hits = []
for i, f in enumerate(fs):
    a = np.array(Image.open(f).convert('RGB').crop((310, 10, 900, 38))).astype(int)
    if (a.min(axis=2) > 240).sum() > 60: hits.append(i)
print(len(fs), hits)
