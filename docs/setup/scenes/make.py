"""Draws the background pictures of the app, so they belong to nobody else. python3 make.py ../../../app/assets/scenes"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

W, H = 1000, 1800
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.default_rng(7)
hexa = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def sky(*stops):
    """Colours from top to bottom: (height from 0 to 1, colour)."""
    at = np.linspace(0, 1, H)
    line = np.stack([np.interp(at, [s[0] for s in stops], [hexa(s[1])[i] for s in stops]) for i in range(3)], 1)
    return np.repeat(line[:, None, :], W, 1).astype(np.float32)


def noise(cells_x, cells_y, seed, octaves=5):
    """Soft random hills, used for clouds and mist."""
    r, out = np.random.default_rng(seed), np.zeros((H, W), np.float32)
    for o in range(octaves):
        small = Image.fromarray(r.random((cells_y * 2 ** o + 1, cells_x * 2 ** o + 1)).astype(np.float32))
        out += np.asarray(small.resize((W, H), Image.BICUBIC)) / 2 ** o
    return (out - out.min()) / (out.max() - out.min())


def ridge(base, height, seed, rough=0.55, first=2):
    """The upper edge of a mountain, one height for each column."""
    r, x, y, size = np.random.default_rng(seed), np.arange(W), np.zeros(W), 1.0
    for o in range(first, first + 8):
        n = 2 ** o
        y += size * np.interp(x, np.linspace(0, W, n + 1), r.random(n + 1) - 0.5)
        size *= rough
    return base * H - y / np.abs(y).max() * height * H


def fill(img, edge, top, bottom, depth=0.25):
    """Everything under the edge gets a colour that fades into mist below."""
    inside = np.clip(Y - edge[None, :] + 0.5, 0, 1)[..., None]
    t = np.clip((Y - edge[None, :]) / (depth * H), 0, 1)[..., None]
    return img * (1 - inside) + (hexa(top) * (1 - t) + hexa(bottom) * t) * inside


def glow(img, x, y, radius, colour, strength=1.0):
    d = np.hypot(X - x * W, Y - y * H) / (radius * W)
    return img + hexa(colour) * (np.exp(-d * d * 2.2) * strength)[..., None]


def stars(img, below, count=900):
    for _ in range(count):
        x, y, s = rng.integers(2, W - 2), int(rng.random() ** 1.3 * below * H) + 2, rng.random() ** 3
        img[y, x] += 60 + 195 * s
        if s > 0.6:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                img[y + dy, x + dx] += 90 * s
    return img


def pines(img, base, height, seed, colour, count):
    r = np.random.default_rng(seed)
    edge = ridge(base, 0.02, seed + 1)
    img = fill(img, edge, colour, colour)
    for x0 in np.sort(r.random(count) * W):
        h = height * H * (0.55 + 0.6 * r.random())
        foot = edge[int(min(x0, W - 1))] + 12
        t = (Y - (foot - h)) / h  # 0 at the tip, 1 at the foot
        x1, x2 = int(max(0, x0 - h * .25)), int(min(W, x0 + h * .25))
        y1, y2 = int(max(0, foot - h)), int(min(H, foot))
        if x2 <= x1 or y2 <= y1:
            continue
        tt, dx = t[y1:y2, x1:x2], np.abs(X[y1:y2, x1:x2] - x0)
        width = h * 0.19 * (tt * 0.75 + 0.42 * ((tt * 9) % 1) * tt + 0.012)
        inside = np.clip(width - dx + 0.5, 0, 1)[..., None]
        img[y1:y2, x1:x2] = img[y1:y2, x1:x2] * (1 - inside) + hexa(colour) * inside
    return img


def water(img, line, tint, strength=0.35):
    """Mirrors what is above the line, with waves."""
    y0 = int(line * H)
    d = np.arange(H - y0)
    out = img.copy()
    for i in d:
        wave = 9 * np.sin(i / (3 + i * 0.018) + 0.6 * np.sin(X[0] / 190 + i / 23)) * (0.4 + i / 260)
        src = np.clip(y0 - i * 0.8 - wave, 0, y0 - 1).astype(int)
        out[y0 + i] = img[src, np.arange(W)] * (1 - strength) + hexa(tint) * strength
    return out


def dawn():
    img = sky((0, "#3b4a7a"), (.25, "#8a7fae"), (.45, "#f0a993"), (.58, "#ffd9a8"), (1, "#ffe9cc"))
    img = glow(img, .68, .47, .55, "#ffb27a", .55)
    for i, (c, m) in enumerate([("#c59aa8", "#f2c5ad"), ("#9a7d9d", "#dba9a5"), ("#6d6189", "#b58ba0"), ("#46476d", "#7f6b8e"), ("#272d4a", "#3f4468")]):
        img = fill(img, ridge(.5 + i * .085, .075 - i * .006, 11 + i), c, m)
    return img


def mist():
    img = sky((0, "#7d98a1"), (.4, "#b9cbc9"), (.7, "#dbe4dd"), (1, "#c9d6ce"))
    img = glow(img, .3, .2, .7, "#fff6dc", .22)
    for i, c in enumerate(["#9fb5b2", "#7c9a96", "#557872", "#32544f", "#173430"]):
        img = pines(img, .47 + i * .115, .12 + i * .035, 30 + i * 5, c, 46 - i * 6)
        img = img * (1 - .30 * (4 - i) / 4 * noise(3, 5, 60 + i)[..., None]) + hexa("#dbe4dd") * (.30 * (4 - i) / 4 * noise(3, 5, 60 + i)[..., None])
    return img


def aurora():
    img = stars(sky((0, "#050b1f"), (.5, "#0b2338"), (.75, "#14424a"), (1, "#0a1c28")), .7)
    for k, (c, mid, s) in enumerate([("#35f2a0", .42, 1.0), ("#29c7c9", .34, .7), ("#9a5cf0", .24, .6)]):
        curve = mid * H + 130 * np.sin(X[0] / 170 + k * 1.7) + 60 * np.sin(X[0] / 67 + k)
        up = (curve[None, :] - Y) / (420 + 120 * k)
        rays = .55 + .45 * np.interp(X[0] + 25 * np.sin(X[0] / 50), np.arange(0, W + 1, 9), np.random.default_rng(k).random(W // 9 + 1))
        light = np.where(up > 0, np.exp(-up * 3.1), np.exp(up * 26)) * rays[None, :]
        img += hexa(c) * (light * s * .75)[..., None]
    img = fill(img, ridge(.70, .06, 91), "#0c2430", "#0a1a24")
    return water(fill(img, ridge(.75, .03, 95), "#06131c", "#06131c"), .78, "#061420", .3)


def sea():
    img = sky((0, "#22305e"), (.2, "#5a4b86"), (.38, "#d9727b"), (.5, "#ffb765"), (.55, "#ffe0a0"), (1, "#ffe0a0"))
    c = noise(3, 14, 5)
    img += (hexa("#ff8a6b") * .33) * (smooth(.52, .8, c) * smooth(.02, .3, Y / H))[..., None]
    img = glow(img, .5, .53, .45, "#ffb060", .16)
    img = np.minimum(img, [255, 232, 196])
    disc = np.clip(70 - np.hypot(X - .5 * W, Y - .505 * H), 0, 1)[..., None]
    img = img * (1 - disc) + hexa("#fffdf0") * disc
    return water(img * .93, .55, "#4a2f63", .32)


def dunes():
    img = sky((0, "#14264a"), (.3, "#35537a"), (.5, "#c58f7c"), (.62, "#f3c79b"), (1, "#f3c79b"))
    img = stars(img, .28, 260)
    for i, (lit, dark) in enumerate([("#e0a27c", "#b8755d"), ("#d18a62", "#99583f"), ("#bb6f49", "#713a2c"), ("#8f4c33", "#3f1f1d")]):
        phase = 1.1 + i * 1.9
        edge = (.56 + i * .11) * H + 80 * np.sin(X[0] / (330 - 30 * i) + phase) + 22 * np.sin(X[0] / 121 + 2 * phase)
        slope = np.gradient(edge)[None, :]
        inside = np.clip(Y - edge[None, :] + .5, 0, 1)[..., None]
        shade = np.clip(.5 + slope * 1.1 + (Y - edge[None, :]) / 520 + .05 * np.sin((Y - edge[None, :]) / 5 + X / 60), 0, 1)[..., None]
        img = img * (1 - inside) + (hexa(lit) * (1 - shade) + hexa(dark) * shade) * inside
    return img


def night():
    img = stars(sky((0, "#070b1d"), (.45, "#1b2450"), (.62, "#5b4a86"), (1, "#5b4a86")), .55, 1200)
    band = np.exp(-((X * .55 + Y - .42 * H) / 190) ** 2) * (.35 + .65 * noise(6, 10, 3))
    img += hexa("#a99be6") * (band * .42)[..., None]
    for i, (c, m) in enumerate([("#4a4480", "#6a5c98"), ("#2b2c5c", "#43427a"), ("#12163a", "#1c2150")]):
        img = fill(img, ridge(.6 + i * .07, .085 - i * .015, 41 + i), c, m)
    return water(img, .76, "#0a0f2a", .35)


def bloom():
    """No place, only soft light."""
    img = sky((0, "#f7c6d9"), (.5, "#fbe3cf"), (1, "#cfe3f7"))
    for x, y, r, c in [(.15, .15, .5, "#f59ac0"), (.9, .25, .55, "#ffc38a"), (.25, .55, .6, "#c9a9f5"), (.85, .7, .6, "#8fc6f7"), (.2, .95, .55, "#9be8c9")]:
        a = (np.exp(-(np.hypot(X - x * W, Y - y * H) / (r * W)) ** 2 * 1.7) * .8)[..., None]
        img = img * (1 - a) + hexa(c) * a
    return img


def waves():
    img = sky((0, "#062a35"), (1, "#0b5a5f"))
    for i, c in enumerate(["#0d4f5c", "#11697a", "#18898c", "#36aa9b", "#7accaf", "#cfeccb"]):
        edge = (.22 + i * .135) * H + 70 * np.sin(X[0] / 175 + i * 1.3) + 34 * np.sin(X[0] / 83 + i * 2.1)
        shadow = np.exp(-np.clip(edge[None, :] - Y, 0, None) / 26) * (Y < edge[None, :])
        img *= (1 - .34 * shadow)[..., None]
        img = fill(img, edge, c, c)
    return img


if __name__ == "__main__":
    to = Path(sys.argv[1])
    for draw in (dawn, mist, aurora, sea, dunes, night, bloom, waves):
        img = draw() + rng.normal(0, 1.6, (H, W, 1))  # a little grain, or the soft skies show stripes
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(to / f"{draw.__name__}.jpg", quality=86, optimize=True, progressive=True)
