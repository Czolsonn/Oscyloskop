"""Podpisy na wykresach bufora VMID (warianty A/B/C) - pozycje z danych symulacji, ramki wykrywane na zrzucie.
Użycie (z Symulacje/): python runs/vmid_abc_opisy.py   ->  plot's/VMID_bufor/*_opisy.png
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from spicelib import RawRead

SIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(SIM, 'runs', 'vmid_abc')
OUT = os.path.join(SIM, "plot's", 'VMID_bufor')
F = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 21)
FS = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 18)
COL = {'A': (0, 0, 192), 'B': (220, 0, 0), 'C': (0, 128, 0)}
NAME = {'A': 'A - bez niczego', 'B': 'B - same pojemności (C19, C29)', 'C': 'C - R33 + C19, C29 (płytka)'}


def frames(im):
    a = np.asarray(im.convert('L')) < 90
    h, w = a.shape
    cols = [x for x in range(w) if a[:, x].sum() > 0.35 * h]
    rows = [y for y in range(h) if a[y, :].sum() > 0.6 * w]
    return cols, rows


def box(d, xy, txt, color='black', font=F, anchor=None):
    x, y = int(xy[0]), int(xy[1])
    tw, th = d.textbbox((0, 0), txt, font=font)[2:]
    d.rectangle([x - 3, y - 2, x + tw + 3, y + th + 4], fill='white')
    d.text((x, y), txt, fill=color, font=font)
    if anchor:
        ax, ay = int(anchor[0]), int(anchor[1])
        sx = x - 3 if ax < x else x + tw + 3
        d.line([(sx, y + th // 2 + 1), (ax, ay)], fill=color, width=2)
        d.ellipse([ax - 4, ay - 4, ax + 4, ay + 4], fill=color)
    return th


def loop():
    src = os.path.join(OUT, 'vmid_ABC_petla.png')
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    cols, rows = frames(im)
    xl, xr, yt, yb = min(cols), max(cols), min(rows), max(rows)
    X = lambda f: xl + (math.log10(f) - 1) / 8 * (xr - xl)             # 10 Hz ... 1 GHz
    Y = lambda db: yb - (db + 60) / 200 * (yb - yt)                      # -60 ... +140 dB
    r = RawRead(os.path.join(WORK, 'vmid_ABC_petla.raw'))
    res = {}
    for s, k in zip(r.get_steps(), 'ABC'):
        f = np.abs(r.get_trace('frequency').get_wave(s))
        T = -r.get_trace('V(out)').get_wave(s) / r.get_trace('V(inm)').get_wave(s)
        db = 20 * np.log10(np.abs(T)); ph = np.degrees(np.unwrap(np.angle(T)))
        i = np.where(db < 0)[0][0]
        fc = 10 ** np.interp(0, [db[i], db[i - 1]], [np.log10(f[i]), np.log10(f[i - 1])])
        pm = 180 + np.interp(np.log10(fc), np.log10(f), ph)
        res[k] = (fc, pm, f, db)
        d.ellipse([X(fc) - 6, Y(0) - 6, X(fc) + 6, Y(0) + 6], outline=COL[k], width=3)
    # podpisy krzywych modułu
    def on(k, fx):
        fc, pm, f, db = res[k]; return X(fx), Y(float(np.interp(math.log10(fx), np.log10(f), db)))
    box(d, (X(400), Y(127)), NAME['A'], COL['A'], anchor=on('A', 300))
    box(d, (X(3e6), Y(72)), NAME['C'], COL['C'], anchor=on('C', 1.0e6))
    box(d, (X(1.1e5), Y(-35)), NAME['B'], COL['B'], anchor=on('B', 3e5))
    # tabelka zapasów fazy
    def fmt_f(fc):
        return ('%.0f MHz' % (fc / 1e6)) if fc >= 1e7 else ('%.2f MHz' % (fc / 1e6)).replace('.', ',') if fc >= 1e6 \
            else ('%.0f kHz' % (fc / 1e3))
    y = Y(-14)
    th = box(d, (X(12), y), 'zapas fazy przy |T| = 0 dB:', 'black', FS)
    for k in 'ABC':
        fc, pm, *_ = res[k]
        y += th + 8
        box(d, (X(12), y), '%s:  f = %s,  PM = %s\u00b0' % (k, fmt_f(fc), ('%.1f' % pm).replace('.', ',')), COL[k], FS)
    box(d, (X(2.5e6), Y(128)), 'linia ciągła - moduł (oś lewa)', 'black', FS)
    box(d, (X(2.5e6), Y(118)), 'linia kropkowana - faza (oś prawa)', 'black', FS)
    out = src.replace('.png', '_opisy.png'); im.save(out, dpi=(300, 300))
    return out, {k: (v[0], v[1]) for k, v in res.items()}


def step():
    src = os.path.join(OUT, 'vmid_ABC_skok.png')
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    cols, rows = frames(im)
    xl, xr, yb = min(cols), max(cols), max(rows)
    yt = min(r for r in rows if r > im.height * 0.5)                     # dolne pole (napięcie)
    X = lambda t: xl + (t - 4e-6) / 8e-6 * (xr - xl)
    Y = lambda mv: yb - (mv + 3) / 6 * (yb - yt)
    r = RawRead(os.path.join(WORK, 'vmid_ABC_skok.raw'))
    w = {}
    for s, k in zip(r.get_steps(), 'ABC'):
        t = np.abs(r.get_trace('time').get_wave(s)); v = (r.get_trace('V(out)').get_wave(s) - 1.626015) * 1e3
        w[k] = (t, v)
    def on(k, tt):
        return X(tt), Y(float(np.interp(tt, *w[k])))
    tA, vA = w['A']
    lo = vA[(tA > 4.9e-6) & (tA < 6e-6)].min(); hi = vA[(tA > 9.9e-6) & (tA < 11e-6)].max()
    box(d, (X(5.25e-6), Y(2.35)), 'A: szpilki %s / +%s mV (poza skalą)' % (('%.0f' % lo).replace('-', '\u2212'), '%.0f' % hi),
        COL['A'], FS, anchor=(X(5.02e-6), Y(2.9)))
    tB, vB = w['B']
    amp = np.abs(vB[(tB > 6e-6) & (tB < 9.9e-6)]).max()
    box(d, (X(6.6e-6), Y(-1.6)), 'B: niegasnące oscylacje \u00b1%s mV' % ('%.2f' % amp).replace('.', ','), COL['B'], FS,
        anchor=on('B', 6.5e-6))
    tC, vC = w['C']
    dip = vC[(tC > 5e-6) & (tC < 6e-6)].min()
    box(d, (X(6.1e-6), Y(-2.45)), 'C: spadek %s mV, ustala się w ok. 1 \u00b5s' % ('%.1f' % dip).replace('.', ',').replace('-', '\u2212'),
        COL['C'], FS, anchor=on('C', 5.12e-6))
    out = src.replace('.png', '_opisy.png'); im.save(out, dpi=(300, 300))
    return out


if __name__ == '__main__':
    print(loop())
    print(step())
