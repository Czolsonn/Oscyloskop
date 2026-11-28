"""Schemat pętli głównej programu app_poll() (draw.io, styl jak KiCad/schematy_blokowe_drawio.py).
Kolejność kroków jak w Core/Src/app.c, app_poll(). Przerwania i transmisje DMA jako krótkie strzałki
zewnętrzne z opisem nad strzałką (wejście do programu / wyjście z programu).
Użycie:  python Dokumentacja/petla_glowna_drawio.py  ->  Dokumentacja/Rysunki_oprogramowanie/petla_glowna.{drawio,png,pdf}
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'KiCad'))
import schematy_blokowe_drawio as sb   # noqa: E402

sb.OUT = os.path.join(HERE, 'Rysunki_oprogramowanie')
os.makedirs(sb.OUT, exist_ok=True)

DIAMOND = sb.BOX.replace('rounded=0;', 'rhombus;')
TERM = sb.BOX.replace('rounded=0;', 'rounded=1;arcSize=40;')
SOLID = sb.EDGE
ABOVE = sb.EDGE + 'verticalAlign=bottom;labelBackgroundColor=none;'   # opis nad strzałką
TXT = 'text;html=1;align=center;verticalAlign=middle;fontColor=#000000;fontSize=13;fontFamily=Helvetica;'
POINT = 'text;html=1;strokeColor=none;fillColor=none;'
EXT = 250                             # długość strzałek zewnętrznych


def edge(d, a, b, label='', style=SOLID, **kw):
    sb.EDGE = style
    d.edge(a, b, label, **kw)
    sb.EDGE = SOLID


STRAIGHT = ('edgeStyle=none;rounded=0;html=1;endArrow=block;endFill=1;endSize=8;strokeColor=#000000;'
            'strokeWidth=1.5;fontColor=#000000;fontSize=13;fontFamily=Helvetica;'
            'verticalAlign=bottom;labelBackgroundColor=none;')


def _ext(d, cell, fy, label, inward, length=EXT):
    """Krótka pozioma strzałka po prawej stronie bloku: inward=True wchodzi do bloku, False wychodzi."""
    x, y, w, h = d.geo[cell]
    if x + w < 500:                     # kolumna główna: wszystkie strzałki kończą się na x = 720
        length = 720 - (x + w)
    yy = y + h * fy
    far = '<mxPoint x="%g" y="%g" as="%s"/>' % (x + w + length, yy, 'sourcePoint' if inward else 'targetPoint')
    d.n += 1
    end = 'target="%s"' % cell if inward else 'source="%s"' % cell
    st = STRAIGHT + ('entryX=1;entryY=%g;entryDx=0;entryDy=0;' if inward else 'exitX=1;exitY=%g;exitDx=0;exitDy=0;') % fy
    d.cells.append('<mxCell id="x%d" value=%s style="%s" edge="1" parent="1" %s>'
                   '<mxGeometry relative="1" as="geometry">%s</mxGeometry></mxCell>'
                   % (d.n, sb.quoteattr(label), st, end, far))


def ext_in(d, target, fy, label):
    _ext(d, target, fy, label, True)


def ext_out(d, source, fy, label, length=EXT):
    _ext(d, source, fy, label, False, length)


# wersja do pracy: czcionka 20 px, większe bloki, mniejsze odstępy (23.11.2026, po ręcznych zmianach w draw.io:
# bez strzałek zewnętrznych, napisy „Odczyt panelu użytkownika”, „Obróbka bloku”, „Pomiar akumulatora …”)
BOX20 = sb.BOX.replace('fontSize=15', 'fontSize=20')
DIAMOND20 = BOX20.replace('rounded=0;', 'rhombus;')
TERM20 = BOX20.replace('rounded=0;', 'rounded=1;arcSize=40;')
GROUP18 = sb.GROUP.replace('fontSize=14', 'fontSize=18')
EDGE17 = SOLID.replace('fontSize=13', 'fontSize=17')
TXT17 = TXT.replace('fontSize=13', 'fontSize=17')


def petla():
    d = sb.Diagram('petla_glowna')
    BX, BW, BH = 100, 400, 66            # bloki, środek x = 300
    DX, DW, DH = 140, 320, 96            # romby
    d.box('g_loop', 20, -8, 810, 1354, 'Pętla główna – <i>app_poll()</i>', GROUP18)
    d.box('init', BX, -70, BW, 50, 'Inicjalizacja – <i>app_init()</i>', TERM20)
    d.box('da', DX, 40, DW, DH, 'Pasek obrazu<br>wysłany?', DIAMOND20)
    d.box('aa', BX, 166, BW, BH, 'Wysłanie paska przez DMA,<br>rysowanie następnego paska', BOX20)
    d.box('db', DX, 262, DW, DH, 'Blok próbek<br>zebrany?', DIAMOND20)
    d.box('ab', BX, 388, BW, BH, 'Zatrzymanie DMA,<br>rozdzielenie próbek na 4 kanały', BOX20)
    d.box('sc', BX, 484, BW, BH, 'Odczyt panelu użytkownika,<br>zmiana nastaw', BOX20)
    d.box('d1', DX, 580, DW, DH, 'Nowy blok<br>do obróbki?', DIAMOND20)
    d.box('sp', BX, 706, BW, 56, 'Obróbka bloku', BOX20)
    d.box('dx', DX, 792, DW, DH, 'ADC lub SPI<br>zajęte?', DIAMOND20)
    d.box('sa', BX, 918, BW, BH, 'Wysłanie wzmocnienia<br>(po zmianie nastaw)', BOX20)
    d.box('sb', BX, 1014, BW, BH, 'Pomiar akumulatora,<br>pasek stanu naładowania (co 1 sekundę)', BOX20)
    d.box('dy', DX, 1110, DW, DH, 'Obraz gotowy<br>do wysłania?', DIAMOND20)
    d.box('sf', 520, 1125, 290, BH, 'Start wysyłania obrazu', BOX20)
    d.box('sr', BX, 1236, BW, BH, 'Start zbierania bloku', BOX20)

    E = lambda *a, **k: edge(d, *a, style=EDGE17, **k)
    for a, b in (('init', 'da'), ('da', 'aa'), ('aa', 'db'), ('db', 'ab'), ('ab', 'sc'), ('sc', 'd1'),
                 ('d1', 'sp'), ('sp', 'dx'), ('dx', 'sa'), ('sa', 'sb'), ('sb', 'dy'), ('dy', 'sr')):
        E(a, b)
    E('dy', 'sf', exit=(1, 0.5), entry=(0, 0.5))
    E('da', 'db', exit=(0, 0.5), entry=(0.25, 0.25), pts=((70, 88), (70, 286)))
    E('db', 'sc', exit=(0, 0.5), entry=(0, 0.5), pts=((70, 310), (70, 517)))
    E('d1', 'dx', exit=(1, 0.5), entry=(1, 0.5), pts=((540, 628), (540, 840)))
    for src, y in (('dx', 840), ('sr', 1269)):
        E(src, 'da', exit=(0, 0.5), entry=(0.5, 0), pts=((40, y), (40, 26), (300, 26)))
    E('sf', 'da', exit=(0.9, 1), entry=(0.5, 0), pts=((781, 1330), (40, 1330), (40, 26), (300, 26)))
    # podpisy Tak/Nie obok strzałek (nie zasłaniają grotów)
    for k, (x, y, s) in enumerate(((105, 70, 'Nie'), (105, 332, 'Nie'), (500, 610, 'Nie'), (105, 822, 'Tak'),
                                   (330, 151, 'Tak'), (330, 373, 'Tak'), (330, 691, 'Tak'), (330, 903, 'Nie'),
                                   (330, 1221, 'Nie'), (490, 1144, 'Tak'))):
        d.box('t%d' % k, x - 22, y - 12, 44, 24, s, TXT17)
    d.save()


if __name__ == '__main__':
    if os.path.exists(os.path.join(sb.OUT, 'petla_glowna.drawio')) and '--force' not in sys.argv:
        sys.exit('petla_glowna.drawio został poprawiony ręcznie w draw.io (23.11.2026) - skrypt by go nadpisał. '
                 'Eksportuj z draw.io albo uruchom z --force.')
    petla()
