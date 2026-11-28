"""Podpisy na rysunkach Fig10 (kompensacja dzielnika) i Fig11 (filtr Bessela).
Pozycje z danych symulacji (.raw), granice pola wykresu wykrywane na zrzucie z LTspice.
Wynik: *_opisy.png obok oryginałów. Użycie (z Symulacje/): python runs/annotate_figs2.py
"""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from spicelib import RawRead

SIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SIM, "plot's", 'AFE_v2', 'LTspice_figures')
FONT = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 22)
FONT_S = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 19)


def frames(im):
    """Prostokąty pól wykresu (ramki): długie ciemne linie poziome i pionowe."""
    a = np.asarray(im.convert('L')) < 90
    h, w = a.shape
    cols = [x for x in range(w) if a[:, x].sum() > 0.35 * h]
    rows = [y for y in range(h) if a[y, :].sum() > 0.6 * w]
    return cols, rows


def label(d, xy, txt, font=FONT, anchor_pt=None, color='black'):
    x, y = xy
    tw, th = d.textbbox((0, 0), txt, font=font)[2:]
    d.rectangle([x - 3, y - 2, x + tw + 3, y + th + 4], fill='white')
    d.text((x, y), txt, fill=color, font=font)
    if anchor_pt:                                    # linia odniesienia do punktu na krzywej
        ax, ay = anchor_pt
        sx = x - 3 if ax < x else x + tw + 3
        sy = y + th // 2 + 1
        d.line([(sx, sy), (ax, ay)], fill=color, width=2)
        d.ellipse([ax - 4, ay - 4, ax + 4, ay + 4], fill=color)


def fig10():
    src = os.path.join(OUT, 'Fig10_kompensacja_dzielnika.png')
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    cols, rows = frames(im)
    xl, xr = min(cols), max(cols)
    yb = max(rows)                                   # dolna krawędź dolnego pola (v_out)
    a = np.asarray(im.convert('L')) < 90
    # górna krawędź dolnego pola: pozioma ramka powyżej yb, najbliższa połowie obrazu od dołu
    yt = min(r for r in rows if r > im.height * 0.5)  # górna ramka dolnego pola
    t0, t1, v0, v1 = 95e-6, 125e-6, 2.2, 3.0
    X = lambda t: xl + (t - t0) / (t1 - t0) * (xr - xl)
    Y = lambda v: yb - (v - v0) / (v1 - v0) * (yb - yt)
    r = RawRead(os.path.join(SIM, 'Fig10_kompensacja_dzielnika.raw'))
    curves = []
    for s in r.get_steps():
        t = np.abs(r.get_trace('time').get_wave(s)); v = r.get_trace('V(v_out)').get_wave(s)
        curves.append((t, v))
    def pt(i, tt):
        return int(X(tt)), int(Y(np.interp(tt, *curves[i])))
    label(d, (X(104.0e-6), Y(2.985)), 'VC1 = 5,6 pF - za mała pojemność', anchor_pt=pt(0, 102.6e-6))
    label(d, (X(113.0e-6), Y(2.845)), 'VC1 = 15,6 pF - kompensacja prawidłowa', anchor_pt=pt(1, 107.0e-6))
    label(d, (X(104.5e-6), Y(2.47)), 'VC1 = 25,6 pF - za duża pojemność', anchor_pt=pt(2, 103.5e-6))
    out = src.replace('.png', '_opisy.png'); im.save(out, dpi=(300, 300)); return out


def fig11():
    src = os.path.join(OUT, 'Fig11_filtr_Bessela.png')
    im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
    cols, rows = frames(im)
    xl, xr, yt, yb = min(cols), max(cols), min(rows), max(rows)
    f0, f1, db0, db1 = 1e5, 1e8, -60.0, 10.0
    X = lambda f: xl + (math.log10(f) - math.log10(f0)) / (math.log10(f1) - math.log10(f0)) * (xr - xl)
    Y = lambda db: yb - (db - db0) / (db1 - db0) * (yb - yt)
    r = RawRead(os.path.join(SIM, 'Fig11_filtr_Bessela.raw'))
    f = np.abs(r.get_trace('frequency').get_wave())
    H = r.get_trace('V(out5)').get_wave() / r.get_trace('V(bufo)').get_wave()
    db = 20 * np.log10(np.abs(H))
    i = np.where(db < db[0] - 3)[0][0]
    f3 = 10 ** np.interp(db[0] - 3, [db[i], db[i - 1]], [np.log10(f[i]), np.log10(f[i - 1])])
    # linie fs/2 i fs (3,467 MSa/s)
    for fx, txt in ((3.4667e6 / 2, 'fs/2 = 1,73 MHz'), (3.4667e6, 'fs = 3,47 MHz')):
        x = int(X(fx))
        for y in range(yt + 2, yb - 2, 12):
            d.line([(x, y), (x, min(y + 6, yb))], fill=(110, 110, 110), width=2)
        lv = float(np.interp(math.log10(fx), np.log10(f), db))
        label(d, (x + 10, int(Y(-50)) if fx < 3e6 else int(Y(-43))), txt + ' (%s dB)' % ('%+.1f' % lv).replace('.', ',').replace('-', '−'), font=FONT_S)
    x3, y3 = int(X(f3)), int(Y(db[0] - 3))
    label(d, (int(X(1.6e5)), int(Y(-12))), 'f(−3 dB) = ' + ('%.2f' % (f3 / 1e6)).replace('.', ',') + ' MHz', anchor_pt=(x3, y3))
    label(d, (int(X(1.2e5)), int(Y(4))), 'moduł (oś lewa) - linia ciągła', font=FONT_S)
    label(d, (int(X(1.2e5)), int(Y(-26))), 'faza (oś prawa) - linia kropkowana', font=FONT_S)
    out = src.replace('.png', '_opisy.png'); im.save(out, dpi=(300, 300)); return out, f3


if __name__ == '__main__':
    print(fig10())
    print(fig11())
