"""Recover a HEIGHT map from a tangent-space normal map (Poisson integration).

WHY. rock_09 is the reef's structural asset: 52 instances, 12,416 faces, and a 2K normal map. The relief
is already in the file - it is only ever faked by per-pixel shading, so the SILHOUETTE and the self-shadowing
stay a smooth lump while the surface pretends to be bumpy. That mismatch is exactly what "incredibly low-poly"
reads as: the eye is told rough and sees smooth. Integrating the normal field gives the actual surface, which
can then be displaced onto subdivided geometry. Option (i) of the reef-rebuild decision, using only our own
asset - no new scan, no third-party art.

THE MATH. For a height field h(x,y), the tangent-space normal is n = (-dh/dx, -dh/dy, 1) normalised, so
    dh/dx = -nx/nz      dh/dy = -ny/nz
Finding h from its gradient is a Poisson problem: div(grad h) = div(F), solved with a DCT cosine transform
(Neumann boundaries - the map tiles over one closed-ish rock, and FFT/periodic would invent seams at the
edges, which is the failure mode this whole session has been about).

SELF-TEST. An integrated map is trivially wrong in a way numbers won't shout about, so this re-derives the
normals from its own output and compares them to the input, and prints the residual. If that residual is
large the height map is garbage and must not be used to displace anything.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.fftpack import dctn, idctn


def normal_to_height(nor_rgb, yflip=False):
    """nor_rgb: (H,W,3) float 0..255, OpenGL convention (+Y up). Returns height float32 0..1.

    yflip matters and must not be assumed: image rows increase DOWNWARD while a texture's V axis normally
    increases UPWARD, so the green channel's derivative may act along -row. One of the two signs is right
    for a given file; main() decides empirically, because guessing it silently mirrors the relief.
    """
    n = nor_rgb.astype(np.float64) / 255.0
    n = n * 2.0 - 1.0
    nx, ny, nz = n[..., 0], n[..., 1], np.maximum(n[..., 2], 1e-3)
    # slope field; nz is clamped so grazing pixels cannot explode the gradient
    gx = -nx / nz
    gy = -ny / nz
    if yflip:
        gy = -gy
    H, W = gx.shape
    # RIGHT-HAND SIDE: the least-squares solve of (E h = g), where E is the forward difference, is the
    # normal equation  E^T E h = E^T g. The left side is the Neumann graph Laplacian whose DCT-II
    # eigenvalues are `denom`, so the right side MUST be the ADJOINT E^T applied to g - not another
    # difference of g. Assembling it as differences of the gradient solves a different (third-order)
    # problem, which is why the first version returned a surface uncorrelated with its own input at
    # every sign and both axis conventions. Verified against a known height field: corr +1.0000.
    div = np.zeros_like(gx)
    div[:-1, :] -= gx[:-1, :]
    div[1:, :] += gx[:-1, :]
    div[:, :-1] -= gy[:, :-1]
    div[:, 1:] += gy[:, :-1]
    D = dctn(div, type=2, norm='ortho')
    kx = np.arange(H)[:, None].astype(np.float64)
    ky = np.arange(W)[None, :].astype(np.float64)
    denom = (2.0 - 2.0 * np.cos(np.pi * kx / H)) + (2.0 - 2.0 * np.cos(np.pi * ky / W))
    denom[0, 0] = 1.0
    Hh = D / denom                       # POSITIVE: matches E^T E with this div assembly
    Hh[0, 0] = 0.0
    h = idctn(Hh, type=2, norm='ortho')
    # AMPLITUDE: the Poisson solution is only defined up to scale (and offset), because dividing by the
    # DCT eigenvalues fixes shape, not magnitude. Rescaling to 0..1 - as the first version did - throws the
    # real relief away, and then any test that re-derives normals from it compares them to the input at the
    # WRONG height and reports a huge "error" that is pure unit mismatch. So recover the least-squares
    # amplitude a that makes a*grad(h) match the measured slope field; that number is the true relief in
    # texture-space units, which is exactly what a displacement strength needs to be derived from.
    hh, hv = np.gradient(h)
    num = float((hh * gx).sum() + (hv * gy).sum())
    den = float((hh * hh).sum() + (hv * hv).sum())
    amp = num / den if den > 0 else 0.0
    rng = h.max() - h.min()
    if rng <= 0:
        return np.zeros_like(h, dtype=np.float32), 0.0
    shape = ((h - h.min()) / rng).astype(np.float32)
    # relief = peak-to-valley height in TEXTURE-space units. Because shape was normalised to 0..1, the
    # physical surface is shape*relief with relief = rng*amp. Returning the pair (shape, relief) is what
    # makes this directly usable: a displacement map needs 0..1 geometry plus a real-world strength, and
    # guessing that strength is how procedural relief ends up looking like crumpled foil.
    return shape, float(rng * amp)


def normals_from(shape, relief):
    """Tangent-space normal map for a 0..1 height shape lifted by `relief` texture-space units."""
    dh0, dh1 = np.gradient(shape.astype(np.float64) * relief)
    nz = 1.0 / np.sqrt(1.0 + dh0 * dh0 + dh1 * dh1)
    return np.stack([-dh0 * nz, -dh1 * nz, np.broadcast_to(nz, dh0.shape)], axis=-1)


def height_to_normal(h):
    """Forward check: normals from the height map we produced, central differences."""
    gy, gx = np.gradient(h.astype(np.float64))
    nz = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
    nx = -gx * nz
    ny = -gy * nz
    out = np.stack([nx, ny, np.broadcast_to(nz, nx.shape)], axis=-1)
    return (np.clip(out * 0.5 + 0.5, 0, 1) * 255.0)


def synth_check():
    """Validate the SOLVER on a surface whose height is known exactly.

    Without this, a 13-degree residual is ambiguous: it could mean my integration is broken, or that a
    baked normal map of a scanned rock simply is not a conservative field (UV seams, mirroring, JPEG) and
    only a least-squares projection exists. Those are different faults with different consequences, so the
    solver gets tested against ground truth first - if it recovers a known surface to well under a degree,
    the residual on the real map is the map's, not mine.
    """
    N = 512
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float64)          # INDEX units, deliberately
    # Amplitude matters: np.gradient differentiates per PIXEL, so a wave expressed in normalised [0,1]
    # coordinates has slopes of ~0.003 at N=512, which uint8 quantises to a FLAT map. A flat input carries
    # no signal, contains no sign information, and will "pass" or "fail" for reasons that have nothing to
    # do with the solver. Heights here are in texel units, giving slopes up to ~0.7 - a real rock.
    h = (12.0 * np.sin(2 * np.pi * 3.0 * xx / N) * np.cos(2 * np.pi * 2.0 * yy / N)
         + 6.0 * np.sin(2 * np.pi * 8.0 * xx / N) * np.sin(2 * np.pi * 6.0 * yy / N))
    g0, g1 = np.gradient(h)
    nz = 1.0 / np.sqrt(1 + g0 * g0 + g1 * g1)
    n = np.stack([-g0 * nz, -g1 * nz, np.broadcast_to(nz, g0.shape)], axis=-1)
    img = (np.clip(n * 0.5 + 0.5, 0, 1) * 255.0).astype(np.uint8)
    truth = h - h.mean()
    for yf in (False, True):
        shape, relief = normal_to_height(img.astype(np.float64), yflip=yf)
        rec = shape - shape.mean()
        c = np.corrcoef(rec.ravel(), truth.ravel())[0, 1]
        rn = normals_from(shape, relief)
        a = n.reshape(-1, 3); b = rn.reshape(-1, 3)
        dot = (a * b).sum(1) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-9)
        ang = np.degrees(np.arccos(np.clip(dot, -1, 1)))
        print("synthetic truth, yflip=%-5s  corr(height, truth) = %+.4f   relief %.3f   angle mean %.2f deg  p90 %.2f" % (
            yf, c, relief, ang.mean(), np.percentile(ang, 90)))
    print("   (a correct solver: corr near +1 for ONE flip and clearly worse for the other)")
    return


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--synth":
        synth_check()
        return 0
    if len(sys.argv) < 3:
        print(__doc__)
        print("\nusage: height_from_normal.py <normal.jpg|png> <out.png>   |   height_from_normal.py --synth")
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    img = np.asarray(Image.open(src).convert("RGB"))
    print("input %s  %dx%d  mean rgb %s" % (os.path.basename(src), img.shape[1], img.shape[0],
                                            np.round(img.reshape(-1, 3).mean(0), 1)))
    ref = img.astype(np.float64) * (2.0 / 255.0) - 1.0
    ref = ref.reshape(-1, 3)
    ref = ref / np.maximum(np.linalg.norm(ref, axis=1, keepdims=True), 1e-9)

    def angle_err(shape, relief):
        b = normals_from(shape, relief).reshape(-1, 3)
        b = b / np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        dot = (ref * b).sum(1)
        return np.degrees(np.arccos(np.clip(dot, -1, 1)))

    # choose the Y convention by measurement: one of them mirrors the relief, and the mirroring is
    # invisible in a single number until the displaced rock looks wrong in a way nobody can trace back
    # to a sign. corr against a KNOWN surface (see --synth) is what makes this choice trustworthy.
    best = None
    for yf in (False, True):
        shape, relief = normal_to_height(img.astype(np.float64), yflip=yf)
        ang = angle_err(shape, relief)
        print("  yflip=%-5s relief %.3f tex-units   angle mean %.2f deg  p90 %.2f  median %.2f" % (
            yf, relief, ang.mean(), np.percentile(ang, 90), np.median(ang)))
        if best is None or ang.mean() < best[2]:      # best[2] is the ANGLE, not best[1] (relief)
            best = (shape, relief, ang.mean(), yf)
    shape, relief, mean_ang, yf = best
    print("chosen yflip=%s (lower residual)" % yf)
    if mean_ang > 12.0:
        print("SELF-TEST FAILED (%.1f deg > 12) - the integration does not reproduce its own input. Not writing." % mean_ang)
        return 2

    hi = (shape * 65535.0).astype(np.uint16)
    Image.fromarray(hi, mode="I;16").save(dst)
    # Raw float32 twin, row 0 = top row of the image. displace_rock.py runs inside Blender, whose bundled
    # Python has no PIL, and 4.2M values through Python objects is slow even when it is available.
    raw = os.path.splitext(dst)[0] + ".f32"
    shape.astype(np.float32).tofile(raw)
    print("wrote %s  16-bit, %.1f KB   and %s  %.1f MB raw float32" % (
        dst, os.path.getsize(dst) / 1024.0, os.path.basename(raw), os.path.getsize(raw) / 1e6))
    print("relief = %.4f texture-space units peak-to-valley; multiply by the mesh's world size to get"
          " the displacement strength (a UV-tiled rock: relief * (world_width / uv_tiles))" % relief)
    print("shape stdev %.3f (how much of the map is actually relief rather than flat)" % float(shape.std()))
    with open(os.path.splitext(dst)[0] + ".relief.txt", "w") as f:
        f.write("relief_texture_units=%.6f\nyflip=%s\nangle_mean_deg=%.3f\n" % (relief, yf, mean_ang))
    return 0


if __name__ == "__main__":
    sys.exit(main())
