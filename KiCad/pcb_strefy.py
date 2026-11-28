"""Rysunki PCB do pracy: render 3D z zaznaczonymi strefami + zbliżenia z widoku KiCad.
    python KiCad/pcb_strefy.py
Wejście:  Rysunki_PCB/render_top.png, kicad_widok.pdf, kicad_bottom.pdf
Wyjście:  Rysunki_PCB/strefy.png, Rysunki_PCB/zoom_*.png
Współrzędne stref i wycinków w mm (układ płytki KiCad, płytka 50..200 x 50..150 mm).
"""
import os
import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'Rysunki_PCB')
FONT = 'C:/Windows/Fonts/arial.ttf'
FONTB = 'C:/Windows/Fonts/arialbd.ttf'

# ---------------------------------------------------------------- strefy (mm)
CH = (40, 170, 90)
ZONES = [  # (nr, opis, kolor, kształt, punkt znacznika)
    (1, 'Tor analogowy CH1', CH, [(66, 50), (91, 50), (91, 107), (66, 107)], (68.5, 104.5)),
    (1, 'Tor analogowy CH2', CH, [(96, 50), (121.5, 50), (121.5, 107), (96, 107)], (98.5, 104.5)),
    (1, 'Tor analogowy CH3', CH, [(127, 50), (152, 50), (152, 107), (127, 107)], (129.5, 104.5)),
    (1, 'Tor analogowy CH4', CH, [(157.5, 50), (180, 50), (180, 107), (157.5, 107)], (160, 104.5)),
    (2, 'Bufor napięcia 1,625 V', (0, 150, 200), [(52, 84), (67, 84), (67, 104), (52, 104)], (54.5, 86.5)),
    (3, 'Zasilanie', (220, 40, 40), [(51, 108), (88, 108), (88, 131), (51, 131)], (53.5, 128.5)),
    (4, 'Moduł NUCLEO-G474RE (pod płytką)', (255, 255, 255), [(91.5, 68.5), (158.5, 68.5), (158.5, 118.5), (91.5, 118.5)], (155.5, 116)),
    (5, 'Rejestr przesuwny 74HC595', (245, 130, 20), [(120.5, 107.5), (129.5, 107.5), (129.5, 116.5), (120.5, 116.5)], (125, 119)),
    (6, 'Złącze wyświetlacza', (60, 110, 255), [(159.5, 106), (164.8, 106), (164.8, 131), (159.5, 131)], (162.1, 133.5)),
    (7, 'Panel obsługi (enkodery, przyciski)', (255, 200, 0),
     [(181, 51), (199, 51), (199, 149), (173.5, 149), (173.5, 137), (167, 137), (167, 107), (181, 107)], (196.5, 146.5)),
    (8, 'Wyjście kalibracyjne 1 kHz', (220, 60, 220), [(163.5, 144), (172.5, 144), (172.5, 149.5), (163.5, 149.5)], (168, 141)),
]


def render_map(img):
    """Mapowanie mm -> piksele renderu z położenia otworów H1 (55,55) i H2 (55,145)."""
    a = np.asarray(img.convert('L')).astype(int)
    cs = []
    for gx, gy in ((470, 320), (470, 1245)):
        win = a[gy - 30:gy + 30, gx - 30:gx + 30]
        ys, xs = np.nonzero(win < 40)
        cs.append((gx - 30 + xs.mean(), gy - 30 + ys.mean()))
    s = (cs[1][1] - cs[0][1]) / 90.0
    x0, y0 = cs[0][0] - 5 * s, cs[0][1] - 5 * s
    return lambda x, y: (x0 + (x - 50) * s, y0 + (y - 50) * s), s


def badge(d, xy, n, col, r, font):
    x, y = xy
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=(0, 0, 0), width=3)
    tc = (0, 0, 0) if sum(col) > 380 else (255, 255, 255)
    d.text((x, y + 1), str(n), font=font, fill=tc, anchor='mm')


def dashed(d, pts, col, w, dash=18, gap=12):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        L = ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5
        t = 0.0
        while t < L:
            t2 = min(t + dash, L)
            d.line([(xa + (xb - xa) * t / L, ya + (yb - ya) * t / L),
                    (xa + (xb - xa) * t2 / L, ya + (yb - ya) * t2 / L)], fill=col, width=w)
            t += dash + gap


def strefy():
    img = Image.open(os.path.join(D, 'render_top.png')).convert('RGB')
    m, s = render_map(img)
    # wycinek: płytka + złącza BNC wystające u góry
    L, T = m(47, 50)
    R, B = m(203, 153)
    T = T - 22 * s
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for n, _, col, poly, _ in ZONES:
        p = [m(*q) for q in poly]
        if n == 4:
            continue
        d.polygon(p, fill=col + (55,))
    img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FONTB, 30)
    for n, _, col, poly, _ in ZONES:
        p = [m(*q) for q in poly]
        if n == 4:
            dashed(d, p, col, 5)
        else:
            d.line(p + p[:1], fill=col, width=5, joint='curve')
    for n, _, col, _, b in ZONES:
        badge(d, m(*b), n, col, 22, fb)
    img = img.crop((int(L), int(T), int(R), int(B)))
    # czarne tło renderu poza płytką -> białe (rogi płytki zaokrąglone, więc tylko poza prostokątem płytki
    # i w pasie nad nią, gdzie wystają złącza BNC)
    a = np.asarray(img).copy()
    bx0, by0 = (v - o for v, o in zip(m(50, 50), (L, T)))
    bx1, by1 = (v - o for v, o in zip(m(200, 150), (L, T)))
    dark = a.max(axis=2) < 30
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    outside = (yy < by0 - 2) | (yy > by1 + 2) | (xx < bx0 - 2) | (xx > bx1 + 2)
    a[dark & outside] = 255
    img = Image.fromarray(a)

    # legenda pod rysunkiem (białe tło, dwie kolumny)
    leg = [z for i, z in enumerate(ZONES) if z[0] != 1 or i == 0]
    leg[0] = (1, 'Tory analogowe CH1–CH4', CH, None, None)
    f = ImageFont.truetype(FONT, 34)
    W = img.width
    rows = (len(leg) + 1) // 2
    H = img.height + 30 + rows * 58 + 10
    out = Image.new('RGB', (W, H), 'white')
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for i, (n, txt, col, _, _) in enumerate(leg):
        cx = 60 + (i // rows) * (W // 2)
        cy = img.height + 30 + (i % rows) * 58 + 24
        badge(d, (cx, cy), n, col if n != 4 else (230, 230, 230), 22, fb)
        d.text((cx + 40, cy), txt, font=f, fill='black', anchor='lm')
    out.save(os.path.join(D, 'strefy.png'))
    print('strefy.png', out.size)


# ---------------------------------------------------------------- zbliżenia (mm)
K = 72 / 25.4
ZOOMS = {  # nazwa: (plik pdf, x0, y0, x1, y1)
    'zoom_wejscie_CH1': ('kicad_widok.pdf', 64, 50, 92, 82),
    'zoom_tory_CH1_CH2': ('kicad_widok.pdf', 63, 50, 124, 109),
    'zoom_zasilanie': ('kicad_widok.pdf', 50, 106, 90, 133),
    'zoom_bufor': ('kicad_widok.pdf', 50, 83, 70, 106),
    'zoom_PGA_CH1': ('kicad_widok.pdf', 68, 84, 92, 106),
    'zoom_rejestr_SPI': ('kicad_widok.pdf', 108, 98, 160, 132),
    'zoom_panel': ('kicad_widok.pdf', 165, 50, 200, 150),
    'zoom_masa_bottom': ('kicad_bottom.pdf', 50, 50, 200, 150),
}


def zooms():
    for name, (pdf, x0, y0, x1, y1) in ZOOMS.items():
        p = pymupdf.open(os.path.join(D, pdf))[0]
        pix = p.get_pixmap(clip=pymupdf.Rect(x0 * K, y0 * K, x1 * K, y1 * K), dpi=900 if x1 - x0 < 45 else 450)
        pix.save(os.path.join(D, name + '.png'))
        print(name, pix.width, pix.height)


# ---------------------------------------------------------------- zbliżenia „jak w edytorze PCB”
# Płytka bez wypełnień stref (widać pady i ścieżki), z warstwą F.Fab (obrysy elementów, numery padów);
# wypełnienie stref masy dodane z eksportu kicad_widok.pdf z przyciemnieniem, jak w edytorze.
CLI = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
BG = (0, 16, 35)
ZONE_ALPHA = 0.30
EDYTOR = {  # nazwa: (x0, y0, x1, y1) mm
    'edytor_wejscie_CH1': (64, 50, 92, 86),
    'edytor_tory_CH1_CH2': (63, 50, 124, 109),
    'edytor_zasilanie': (50, 106, 90, 133),
    'edytor_bufor': (50, 83, 70, 106),
    'edytor_PGA_CH1': (68, 84, 92, 106),
    'edytor_rejestr_SPI': (108, 98, 160, 132),
    'edytor_panel': (165, 50, 200, 150),
}


def _drop_blocks(t, start, keep=lambda b: False):
    """Usuwa s-wyrażenia zaczynające się od `start` (np. '(filled_polygon'), chyba że keep(blok)."""
    out, i = [], 0
    while True:
        j = t.find(start, i)
        if j < 0:
            out.append(t[i:])
            return ''.join(out)
        d, k = 0, j
        while True:
            if t[k] == '(':
                d += 1
            elif t[k] == ')':
                d -= 1
                if d == 0:
                    break
            k += 1
        out.append(t[i:j])
        if keep(t[j:k + 1]):
            out.append(t[j:k + 1])
        i = k + 1


def nofill_pdf(tmp):
    import subprocess
    t = open(os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb'), encoding='utf-8').read()
    t = _drop_blocks(t, '(filled_polygon')
    # obrys modułu Nucleo na F.Fab przecina całą płytkę - pomijamy
    i = t.find('(property "Reference" "U8"')
    s, e = t.rfind('\n\t(footprint ', 0, i), t.find('\n\t(footprint ', i)
    t = t[:s] + _drop_blocks(t[s:e], '(fp_line', keep=lambda b: '"F.Fab"' not in b) + t[e:]
    # pomocniczy prostokąt na F.Fab (obrys wyświetlacza) też przecina zbliżenia
    t = _drop_blocks(t, '(gr_rect', keep=lambda b: '"F.Fab"' not in b)
    pcb, pdf = os.path.join(tmp, 'nofill.kicad_pcb'), os.path.join(tmp, 'nofill.pdf')
    open(pcb, 'w', encoding='utf-8').write(t)
    subprocess.run([CLI, 'pcb', 'export', 'pdf', '--mode-single', '-l', 'B.Cu,F.Cu,F.Fab,F.Silkscreen,Edge.Cuts',
                    '--sp', '--bg-color', '#001023', '-o', pdf, pcb], check=True, capture_output=True)
    return pdf


def edytor(items=None):
    import tempfile
    tmp = tempfile.mkdtemp()
    pa = pymupdf.open(os.path.join(D, 'kicad_widok.pdf'))[0]   # ze strefami
    pb = pymupdf.open(nofill_pdf(tmp))[0]                       # bez stref, z F.Fab
    bg = np.array(BG)
    for name, (x0, y0, x1, y1) in (items or EDYTOR).items():
        clip = pymupdf.Rect(x0 * K, y0 * K, x1 * K, y1 * K)
        dpi = 900 if x1 - x0 < 45 else 450
        A = np.frombuffer(pa.get_pixmap(clip=clip, dpi=dpi).samples, np.uint8)
        pix = pb.get_pixmap(clip=clip, dpi=dpi)
        B = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3).astype(float)
        A = A.reshape(B.shape).astype(float)
        bA = np.abs(A - bg).sum(axis=2) < 30
        bB = np.abs(B - bg).sum(axis=2) < 30
        zone = bB & ~bA
        B[zone] = bg * (1 - ZONE_ALPHA) + A[zone] * ZONE_ALPHA
        Image.fromarray(B.astype(np.uint8)).save(os.path.join(D, name + '.png'))
        print(name, pix.width, pix.height)


SPI_NETS = [  # (sieć, opis w legendzie, kolor)
    ('/Nucleo STM32/SPI_SCK', 'SPI_SCK – zegar magistrali SPI', (255, 220, 0)),
    ('/Nucleo STM32/SPI_MOSI', 'SPI_MOSI – dane do rejestru i wyświetlacza', (0, 235, 120)),
    ('/Nucleo STM32/SPI_MISO', 'SPI_MISO – dane z wyświetlacza', (0, 220, 255)),
    ('/Nucleo STM32/CS_REG', 'CS_REG – zatrzask rejestru (RCLK)', (255, 120, 0)),
    ('/Nucleo STM32/CS_DISP', 'CS_DISP – wybór wyświetlacza', (255, 80, 255)),
]


def edytor_spi(x0=108, y0=98, x1=166, y1=132, dpi=450):
    """Zbliżenie rejestru 74HC595 z podświetlonymi liniami SPI i legendą."""
    import re
    t = open(os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb'), encoding='utf-8').read()
    edytor({'edytor__spi': (x0, y0, x1, y1)})   # obraz bazowy
    base = os.path.join(D, 'edytor__spi.png')
    img = Image.open(base).convert('RGB')
    os.remove(base)
    s = img.width / (x1 - x0)
    P = lambda x, y: ((x - x0) * s, (y - y0) * s)
    d = ImageDraw.Draw(img)
    for net, _, col in SPI_NETS:
        for m in re.finditer(r'\(segment\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)\s+'
                             r'\(width ([\d.]+)\)\s+\(layer "([^"]+)"\)\s+\(net "' + re.escape(net) + r'"\)', t):
            xa, ya, xb, yb, w = map(float, m.groups()[:5])
            lw = max(int(w * s * 1.3), 7)
            d.line([P(xa, ya), P(xb, yb)], fill=col, width=lw)
            for x, y in ((xa, ya), (xb, yb)):                     # zaokrąglone końce
                cx, cy = P(x, y)
                d.ellipse([cx - lw / 2, cy - lw / 2, cx + lw / 2, cy + lw / 2], fill=col)
        for m in re.finditer(r'\(via\s+\(at ([-\d.]+) ([-\d.]+)\)\s+\(size ([\d.]+)\)[^()]*\([^)]*\)\s+'
                             r'\(layers [^)]*\)\s+\(net "' + re.escape(net) + r'"\)', t):
            x, y, sz = map(float, m.groups())
            cx, cy = P(x, y)
            r = sz * s / 2 + 3
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=(0, 0, 0), width=2)
    # opisy elementów na obrazie
    fl = ImageFont.truetype(FONTB, 26)
    for (x, y), txt in (((125, 116.8), 'U7 – rejestr 74HC595'),
                        ((155.6, 99.4), 'złącze modułu Nucleo'),
                        ((117, 125.3), '← SPI z mikrokontrolera'),
                        ((161.9, 130.6), 'J8 – wyświetlacz')):
        cx, cy = P(x, y)
        bb = d.textbbox((cx, cy), txt, font=fl, anchor='mm')
        bb = (bb[0] - 8, bb[1] - 5, bb[2] + 8, bb[3] + 5)
        dx = max(0, -bb[0] + 4) - max(0, bb[2] - img.width + 4)
        d.rectangle((bb[0] + dx, bb[1], bb[2] + dx, bb[3]), fill=(255, 255, 255), outline=(0, 0, 0), width=2)
        d.text((cx + dx, cy), txt, font=fl, fill='black', anchor='mm')
    # legenda pod obrazem
    f = ImageFont.truetype(FONT, 28)
    rows = len(SPI_NETS)
    out = Image.new('RGB', (img.width, img.height + 24 + rows * 44), 'white')
    out.paste(img, (0, 0))
    d = ImageDraw.Draw(out)
    for i, (_, txt, col) in enumerate(SPI_NETS):
        y = img.height + 24 + i * 44 + 16
        d.line([(30, y), (100, y)], fill=col, width=12)
        d.line([(30, y - 7), (100, y - 7)], fill=(0, 0, 0), width=1)
        d.line([(30, y + 7), (100, y + 7)], fill=(0, 0, 0), width=1)
        d.text((120, y), txt, font=f, fill='black', anchor='lm')
    out.save(os.path.join(D, 'edytor_rejestr_SPI_opis.png'))
    print('edytor_rejestr_SPI_opis.png', out.size)


if __name__ == '__main__':
    strefy()
    zooms()
    edytor()
