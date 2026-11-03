"""Gray-Scott reaction-diffusion labyrinth (brain-coral meanders), cached."""
import os, numpy as np
from scipy import ndimage

def labyrinth(n=320, steps=9000, seed=0, f=0.029, k=0.057, cache_dir=os.path.join(os.path.dirname(__file__), 'cache')):
    os.makedirs(cache_dir, exist_ok=True)
    p = os.path.join(cache_dir, f'rd_{n}_{steps}_{seed}_{f}_{k}.npy')
    if os.path.exists(p):
        return np.load(p)
    R = np.random.default_rng(seed)
    U = np.ones((n, n), np.float32); V = np.zeros((n, n), np.float32)
    for _ in range(40):
        x, y = R.integers(0, n, 2); r = R.integers(3, 8)
        U[max(0, y - r):y + r, max(0, x - r):x + r] = 0.5
        V[max(0, y - r):y + r, max(0, x - r):x + r] = 0.25
    V += 0.02 * R.random((n, n)).astype(np.float32)
    Du, Dv = 0.16, 0.08
    for i in range(steps):
        Lu = np.roll(U, 1, 0) + np.roll(U, -1, 0) + np.roll(U, 1, 1) + np.roll(U, -1, 1) - 4 * U
        Lv = np.roll(V, 1, 0) + np.roll(V, -1, 0) + np.roll(V, 1, 1) + np.roll(V, -1, 1) - 4 * V
        uvv = U * V * V
        U += Du * Lu - uvv + f * (1 - U)
        V += Dv * Lv + uvv - (f + k) * V
    V = (V - V.min()) / (V.max() - V.min() + 1e-9)
    np.save(p, V)
    return V
if __name__ == '__main__':
    import time; t = time.time(); v = labyrinth(); print(time.time() - t, v.mean())
    from PIL import Image; Image.fromarray((v * 255).astype(np.uint8)).save('/tmp/rd.png')
