"""Podpisy trybów na Fig05 (tętnienia 24 V + 1 V, 10 kHz): krok k=0 - DC, G=1 (niebieski), k=1 - AC, G=10 (czerwony).
Użycie (z Symulacje/): python runs/annotate_fig05.py  ->  Fig05_ripple_DC_G1_vs_AC_G10_opisy.png
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from spicelib import RawRead
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from annotate_figs2 import frames, label, OUT, SIM

F = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 22)
BLUE, RED = (0, 0, 192), (220, 0, 0)

src = os.path.join(OUT, 'Fig05_ripple_DC_G1_vs_AC_G10.png')
im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
cols, rows = frames(im)
cols = [c for c in cols if c > 0.05 * im.width]                # bez kolumny etykiet osi Y
xl, xr, yb = min(cols), max(cols), max(rows)
yt = min(r for r in rows if r > im.height * 0.5)          # górna ramka dolnego pola (v_out)
X = lambda t: xl + t / 300e-6 * (xr - xl)
Y = lambda v: yb - (v + 0.5) / 4.0 * (yb - yt)
r = RawRead(os.path.join(SIM, 'Fig05_ripple_DC_G1_vs_AC_G10.raw'))
w = [(np.abs(r.get_trace('time').get_wave(s)), r.get_trace('V(v_out)').get_wave(s)) for s in r.get_steps()]
pt = lambda i, t: (int(X(t)), int(Y(np.interp(t, *w[i]))))
label(d, (int(X(150e-6)), int(Y(2.55))), 'tryb DC, G = 1', F, pt(0, 135e-6), BLUE)
label(d, (int(X(150e-6)), int(Y(0.75))), 'tryb AC, G = 10', F, pt(1, 135e-6), RED)
out = src.replace('.png', '_opisy.png'); im.save(out, dpi=(300, 300)); print(out)
