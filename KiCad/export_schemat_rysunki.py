"""Rysunki schematu ideowego do pracy: kolorowe (motyw KiCada), białe tło, bez ramki arkusza,
każdy blok wycięty do granic swoich elementów.
Użycie (z KiCad/):  python export_schemat_rysunki.py   ->  Rysunki_schemat/*.png
Regiony podane w przybliżeniu; do rysunku trafiają tylko ścieżki PDF, których środek leży w regionie
(tekst KiCada to też ścieżki), przerysowane na czystą stronę - sąsiednie bloki nie wchodzą w kadr.
"""
import os, subprocess, pymupdf
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'Rysunki_schemat')
CLI = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
DPI, PAD = 400, 8                       # rozdzielczość PNG, margines w pt
P = 1.2                                 # przelicznik z podglądu 60 dpi na pt

# nazwa: (strona PDF, [prostokąty x0,y0,x1,y1 w pikselach podglądu 60 dpi])
#   albo (strona, [[grupa1...], [grupa2...]]) - grupy renderowane osobno i składane obok siebie
CROPS = {
    'schemat_blokowy':        (0, [(45, 35, 410, 305)]),
    'tor_CH1_calosc':         (1, [(20, 25, 690, 285)]),
    'tor_CH1_wejscie':        (1, [(20, 25, 375, 185)]),
    'tor_CH1_PGA_filtr':      (1, [(375, 25, 690, 285)]),
    'zasilanie':              (5, [(40, 40, 430, 240)]),
    'bufor_vmid':             (5, [(230, 250, 440, 345)]),
    'blok_cyfrowy_calosc':    (6, [(0, 0, 702, 497)]),
    'nucleo':                 (6, [(80, 25, 702, 195)]),
    'rejestr_74HC595':        (6, [(250, 200, 360, 335)]),
    'enkodery':               (6, [[(30, 262, 175, 360)], [(30, 360, 175, 470)], [(175, 360, 300, 470)]]),
    'przyciski':              (6, [[(320, 345, 400, 497)], [(440, 205, 620, 322)]]),
    'wyswietlacz_zlacze':     (6, [(585, 323, 660, 385)]),
}


def redraw(dst, paths):
    """Przerysowanie wektorowych ścieżek (z page.get_drawings()) na stronę dst."""
    sh = dst.new_shape()
    for p in paths:
        for it in p['items']:
            if it[0] == 'l':
                sh.draw_line(it[1], it[2])
            elif it[0] == 're':
                sh.draw_rect(it[1])
            elif it[0] == 'qu':
                sh.draw_quad(it[1])
            elif it[0] == 'c':
                sh.draw_bezier(it[1], it[2], it[3], it[4])
        sh.finish(fill=p.get('fill'), color=p.get('color'), dashes=p.get('dashes'),
                  even_odd=p.get('even_odd', True), closePath=p.get('closePath', False),
                  lineJoin=p.get('lineJoin') or 0, lineCap=max(p.get('lineCap') or (0,)),
                  width=p.get('width') or 1, stroke_opacity=p.get('stroke_opacity', 1) or 1,
                  fill_opacity=p.get('fill_opacity', 1) or 1)
    sh.commit()


def main():
    os.makedirs(OUT, exist_ok=True)
    pdf = os.path.join(OUT, 'schemat_kolor.pdf')
    subprocess.run([CLI, 'sch', 'export', 'pdf', '-e', '-n', '--exclude-pdf-property-popups',
                    '--exclude-pdf-hierarchical-links', '-o', pdf,
                    os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_sch')], check=True, capture_output=True)
    doc = pymupdf.open(pdf)
    cache = {}

    def render(pg, rects):
        page = doc[pg]
        if pg not in cache:
            cache[pg] = page.get_drawings()
        regs = [pymupdf.Rect(*(v * P for v in r)) for r in rects]
        sel, box = [], pymupdf.Rect()
        for d in cache[pg]:
            r = d['rect']
            if r.width > 0.9 * page.rect.width:
                continue
            c = pymupdf.Point((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2)
            if any(c in g for g in regs):
                sel.append(d); box |= r
        box = (box + (-PAD, -PAD, PAD, PAD)) & page.rect
        tmp = pymupdf.open(); dst = tmp.new_page(width=page.rect.width, height=page.rect.height)
        redraw(dst, sel)
        pix = dst.get_pixmap(dpi=DPI, clip=box, alpha=False)
        return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)

    for name, (pg, rects) in CROPS.items():
        if isinstance(rects[0], list):                     # grupy obok siebie, wyrównane do środka
            parts = [render(pg, g) for g in rects]
            gap = int(DPI * 0.25)
            w = sum(p.width for p in parts) + gap * (len(parts) - 1); h = max(p.height for p in parts)
            im = Image.new('RGB', (w, h), 'white'); x = 0
            for p in parts:
                im.paste(p, (x, (h - p.height) // 2)); x += p.width + gap
        else:
            im = render(pg, rects)
        png = os.path.join(OUT, name + '.png'); im.save(png, dpi=(DPI, DPI))
        print('%-22s %5d x %-5d px' % (name, im.width, im.height))

if __name__ == '__main__':
    main()
