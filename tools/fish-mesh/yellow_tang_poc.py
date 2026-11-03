#!/usr/bin/env python3
"""Yellow tang mesh POC: real geometry, z-buffered software rendering, no Blender."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "dist", "fish-mesh")
W, H, SS = 110, 80, 3


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def ellipsoid(center, radii, nt=24, np_=40, color=None):
    verts = []
    normals = []
    for i in range(nt + 1):
        theta = np.pi * i / nt
        for j in range(np_):
            phi = 2 * np.pi * j / np_
            local = np.array([
                radii[0] * np.cos(theta),
                radii[1] * np.sin(theta) * np.cos(phi),
                radii[2] * np.sin(theta) * np.sin(phi),
            ])
            verts.append(local)
            normals.append(unit(local / np.asarray(radii) ** 2))
    verts = np.asarray(verts, dtype=np.float64) + np.asarray(center)
    normals = np.asarray(normals)
    faces = []
    for i in range(nt):
        for j in range(np_):
            a = i * np_ + j
            b = i * np_ + (j + 1) % np_
            faces.extend(((a, b, a + np_), (b, b + np_, a + np_)))
    faces = np.asarray(faces)
    if color is None:
        t = np.clip((verts[:, 1] / radii[1] + 1) / 2, 0, 1)[:, None]
        colors = np.array([0.92, 0.76, 0.035]) * (1 - t) + np.array([0.58, 0.36, 0.004]) * t
        colors *= (0.94 + 0.06 * np.sin(45 * verts[:, 0] + 12 * verts[:, 1]) * np.cos(35 * verts[:, 2]))[:, None]
    else:
        colors = np.broadcast_to(color, (len(verts), 3)).copy()
    return {"v": verts, "n": normals, "f": faces, "c": colors, "alpha": 1.0, "two_sided": False}


def part(vertices, faces, color, alpha=1.0):
    return {"v": np.asarray(vertices, dtype=float), "f": np.asarray(faces, dtype=int),
            "c": np.broadcast_to(color, (len(vertices), 3)).copy(), "alpha": alpha, "two_sided": True}


def model(phase):
    parts = []
    body = ellipsoid((0, 0, 0), (1.15, 0.72, 0.28))
    v = body["v"]
    v[:, 1] *= 1 - 0.18 * np.clip(v[:, 0] / 1.15, 0, 1)
    tail_t = np.clip((1.15 - v[:, 0]) / 2.3, 0, 1)
    v[:, 2] += 0.12 * tail_t ** 1.7 * np.sin(phase - 2.4 * (v[:, 0] + 1.15))
    v[:, 1] += 0.025 * np.sin(phase * 2) * tail_t
    parts.append(body)
    parts.append(ellipsoid((1.02, -0.06, 0), (0.25, 0.17, 0.15), color=(0.82, 0.61, 0.02)))
    parts.append(ellipsoid((-1.12, 0, 0), (0.28, 0.13, 0.11), color=(0.91, 0.72, 0.025)))
    parts.append(part([(-1.32, 0, 0), (-1.82, 0.52, 0), (-1.67, 0, 0), (-1.82, -0.52, 0)],
                      [(0, 1, 2), (0, 2, 3)], (0.94, 0.75, 0.035), 0.88))
    xs = np.linspace(-0.92, 0.82, 7)
    top = 0.66 * np.sqrt(np.clip(1 - (xs / 1.15) ** 2, 0, 1))
    for i in range(len(xs) - 1):
        parts.append(part([(xs[i], top[i], 0), (xs[i], top[i] + 0.34 * (1 - abs(xs[i])), 0.015),
                           (xs[i + 1], top[i + 1] + 0.34 * (1 - abs(xs[i + 1])), 0.015), (xs[i + 1], top[i + 1], 0)],
                          [(0, 1, 2), (0, 2, 3)], (0.90, 0.68, 0.025), 0.80))
        parts.append(part([(xs[i], -top[i], 0), (xs[i], -top[i] - 0.28 * (1 - abs(xs[i])), 0.015),
                           (xs[i + 1], -top[i + 1] - 0.28 * (1 - abs(xs[i + 1])), 0.015), (xs[i + 1], -top[i + 1], 0)],
                          [(0, 1, 2), (0, 2, 3)], (0.93, 0.73, 0.035), 0.80))
    flap = 0.13 * np.sin(phase * 2)
    parts.append(part([(0.55, 0.02, 0.27), (-0.02, -0.24, 0.42 + flap), (0.34, -0.46, 0.34 + flap)],
                      [(0, 1, 2)], (0.94, 0.76, 0.12), 0.58))
    parts.append(part([(-1.02, 0.03, 0.12), (-1.10, 0.10, 0.14), (-1.08, -0.08, 0.14)],
                      [(0, 1, 2)], (0.94, 0.96, 0.82), 1.0))
    for sign in (-1, 1):
        parts.append(ellipsoid((0.78, 0.24, sign * 0.225), (0.105, 0.105, 0.055), nt=8, np_=16,
                               color=(0.70, 0.48, 0.035)))
        parts.append(ellipsoid((0.79, 0.24, sign * 0.265), (0.065, 0.065, 0.035), nt=8, np_=16,
                               color=(0.012, 0.014, 0.018)))
        parts.append(ellipsoid((0.81, 0.27, sign * 0.292), (0.020, 0.020, 0.012), nt=6, np_=10,
                               color=(0.95, 0.98, 1.0)))
    return parts


def rotate(v, yaw):
    ca, sa = np.cos(yaw), np.sin(yaw)
    out = v.copy()
    out[:, 0] = ca * v[:, 0] + sa * v[:, 2]
    out[:, 2] = -sa * v[:, 0] + ca * v[:, 2]
    return out


def render(yaw, phase):
    cw, ch = W * SS, H * SS
    image = np.zeros((ch, cw, 4), dtype=np.float64)
    zbuf = np.full((ch, cw), -1e9)
    light = unit(np.array([-0.45, 0.72, 0.62]))
    for p in model(phase):
        v = rotate(p["v"], yaw)
        normals = rotate(p["n"], yaw) if "n" in p else None
        projected = v.copy()
        projected[:, 0] = cw * 0.5 + v[:, 0] * 90 * SS / 3
        projected[:, 1] = ch * 0.52 - v[:, 1] * 90 * SS / 3
        order = sorted(range(len(p["f"])), key=lambda i: float(v[p["f"][i], 2].mean()))
        for fi in order:
            ids = p["f"][fi]
            q = projected[ids]
            x0, x1 = max(0, int(np.floor(q[:, 0].min()))), min(cw - 1, int(np.ceil(q[:, 0].max())))
            y0, y1 = max(0, int(np.floor(q[:, 1].min()))), min(ch - 1, int(np.ceil(q[:, 1].max())))
            if x0 > x1 or y0 > y1:
                continue
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            a = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
            if abs(a) < 1e-9:
                continue
            w0 = ((q[1, 0] - xx) * (q[2, 1] - yy) - (q[2, 0] - xx) * (q[1, 1] - yy)) / a
            w1 = ((q[2, 0] - xx) * (q[0, 1] - yy) - (q[0, 0] - xx) * (q[2, 1] - yy)) / a
            w2 = 1 - w0 - w1
            if normals is not None:
                normal = unit(w0[..., None] * normals[ids[0]] + w1[..., None] * normals[ids[1]] + w2[..., None] * normals[ids[2]])
            else:
                normal = unit(np.cross(q[1] - q[0], q[2] - q[0]))
            normal = np.where((normal[..., 2] < 0)[..., None], -normal, normal)
            if not p["two_sided"] and np.all(normal[..., 2] <= 0):
                continue
            inside = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
            depth = w0 * q[0, 2] + w1 * q[1, 2] + w2 * q[2, 2]
            inside &= depth > zbuf[y0:y1 + 1, x0:x1 + 1]
            if not inside.any():
                continue
            color = (w0[..., None] * p["c"][ids[0]] + w1[..., None] * p["c"][ids[1]] + w2[..., None] * p["c"][ids[2]])
            diffuse = np.maximum(0.0, (normal * light).sum(axis=-1))
            intensity = 0.28 + 0.85 * diffuse
            color = color * intensity[..., None] + np.array([0.0, 0.018, 0.028]) * (1 - diffuse[..., None])
            spec = 0.08 * np.maximum(0.0, normal[..., 2]) ** 24
            color = np.clip(color + spec[..., None], 0, 1)
            alpha = p["alpha"]
            region = image[y0:y1 + 1, x0:x1 + 1]
            region[inside, :3] = color[inside] * alpha + region[inside, :3] * (1 - alpha)
            region[inside, 3] = alpha + region[inside, 3] * (1 - alpha)
            if alpha >= 0.999:
                zbuf[y0:y1 + 1, x0:x1 + 1][inside] = depth[inside]
    rgba = (np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA").resize((W, H), Image.Resampling.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    views = {"side": 0.0, "quarter": -np.pi / 4, "front": -np.pi / 2}
    rendered = {}
    for name, yaw in views.items():
        image = render(yaw, 0.35)
        image.save(os.path.join(OUT, name + ".png"))
        rendered[name] = image
    turn = []
    for i in range(8):
        frame = render(-np.pi / 2 * i / 7, 0.35 + i * 0.35)
        turn.append(frame)
    turn[0].save(os.path.join(OUT, "turn.gif"), save_all=True, append_images=turn[1:], duration=110, loop=0, disposal=2)
    comparison = Image.new("RGB", (W * 4 * 2, H * 2 + 60), (8, 43, 78))
    labels = ["current sprite", "mesh side", "mesh quarter", "mesh front"]
    images = [Image.open(os.path.join(ROOT, "images", "fish", "yellow_tang_r.png")).convert("RGBA").crop((0, 0, 110, 108)), *rendered.values()]
    draw = ImageDraw.Draw(comparison)
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    for i, (label, image) in enumerate(zip(labels, images)):
        cell = image.resize((W * 2, H * 2), Image.Resampling.LANCZOS)
        comparison.paste(cell, (i * W * 2, 32), cell)
        draw.text((i * W * 2 + 8, 8), label, font=font, fill=(235, 242, 248))
    comparison.save(os.path.join(ROOT, "docs", "devlog", "21-yellow-tang-mesh-poc.png"))
    print("Rendered side, quarter, front, and 8-frame turn")
    print("Each 110x80 view: 34 KiB decoded; four-frame view: 137 KiB")


if __name__ == "__main__":
    main()
