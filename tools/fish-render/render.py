#!/usr/bin/env python3
"""Render swim-cycle sprite frames (species rendered in parallel).
usage: .venv/bin/python render.py [species ...] [--frames 6] [--ss 4] [--out out] [--jobs 6]
"""
import argparse, os, time
from multiprocessing import Pool
from PIL import Image

def render_one(args):
    name, frames, ss, out = args
    from fishcore import FishRenderer
    from species import SPECIES
    t0 = time.time()
    sp = SPECIES[name]
    nfr = sp.get('frames', frames)
    r = FishRenderer(sp, ss=ss)
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    imgs = []
    for i in range(nfr):
        arr = r.frame(i / nfr)
        a_ = arr[..., 3]
        if max(a_[0].max(), a_[-1].max(), a_[:, 0].max(), a_[:, -1].max()) > 8:
            print(f'WARNING {name} frame {i}: sprite touches canvas edge (raise bounds/margin)')
        img = Image.fromarray(arr, 'RGBA')
        img.save(os.path.join(d, f'{name}_{i}.png'), optimize=True)
        imgs.append(img)
    sheet = Image.new('RGBA', (r.W * nfr, r.H), (0, 0, 0, 0))
    for i, f in enumerate(imgs):
        sheet.paste(f, (i * r.W, 0))
    sp_path = os.path.join(out, f'{name}_sheet.png')
    sheet.save(sp_path, optimize=True)
    return dict(name=name, w=r.W, h=r.H, frames=nfr, secs=time.time() - t0, png=os.path.getsize(sp_path))

def main():
    from species import SPECIES
    ap = argparse.ArgumentParser()
    ap.add_argument('species', nargs='*')
    ap.add_argument('--frames', type=int, default=6)
    ap.add_argument('--ss', type=int, default=4, help='supersampling factor')
    ap.add_argument('--out', default='out')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    names = a.species or list(SPECIES)
    t0 = time.time()
    with Pool(min(a.jobs, len(names))) as pool:
        res = pool.map(render_one, [(n, a.frames, a.ss, a.out) for n in names])
    tot = 0
    print(f"{'species':18s} {'frame px':>10s} {'frames':>6s} {'KiB/frame':>9s} {'MiB/sheet':>9s} {'PNG KB':>7s} {'secs':>5s}")
    for r in res:
        mem = r['w'] * r['h'] * 4
        tot += mem * r['frames']
        print(f"{r['name']:18s} {r['w']:>4d}x{r['h']:<5d} {r['frames']:>6d} {mem/1024:>9.0f} {mem*r['frames']/2**20:>9.2f} {r['png']/1000:>7.0f} {r['secs']:>5.1f}")
    print(f"TOTAL decoded: {tot/2**20:.2f} MiB   wall time {time.time()-t0:.1f}s")

if __name__ == '__main__':
    main()
