"""Schematy blokowe do pracy (draw.io): zasilanie, tor analogowy (1 kanał), całość płytki - nazwy funkcji, bez numerów układów.
Czarno-białe bloki ze strzałkami na białym tle. Generuje pliki .drawio (do ręcznej edycji w draw.io)
i eksportuje je przez draw.io CLI do PNG (skala 3) i PDF (wektorowo, przycięty).
Użycie (z KiCad/):  python schematy_blokowe_drawio.py   ->  Rysunki_schemat/blokowy_*.{drawio,png,pdf}
"""
import os, subprocess
from xml.sax.saxutils import quoteattr

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'Rysunki_schemat')
DRAWIO = r'C:\Program Files\draw.io\draw.io.exe'

BOX = ('rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;'
       'fontColor=#000000;fontSize=15;fontFamily=Helvetica;')
GROUP = ('rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#000000;strokeWidth=1;dashed=1;'
         'fontColor=#000000;fontSize=14;fontFamily=Helvetica;verticalAlign=top;align=left;spacingLeft=6;')
EDGE = ('edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;endSize=8;'
        'strokeColor=#000000;strokeWidth=1.5;fontColor=#000000;fontSize=13;fontFamily=Helvetica;'
        'labelBackgroundColor=#FFFFFF;')


class Diagram:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 0
        self.geo = {}

    def box(self, key, x, y, w, h, text, style=BOX):
        self.geo[key] = (x, y, w, h)
        self.cells.append('<mxCell id="%s" value=%s style="%s" vertex="1" parent="1">'
                          '<mxGeometry x="%g" y="%g" width="%g" height="%g" as="geometry"/></mxCell>'
                          % (key, quoteattr(text), style, x, y, w, h))

    def edge(self, a, b, label='', exit=None, entry=None, pts=(), both=False):
        """exit/entry: (fx, fy) jako ułamki boku bloku; pts: punkty załamania."""
        self.n += 1
        st = EDGE
        if both:
            st += 'startArrow=block;startFill=1;startSize=8;'
        if exit:
            st += 'exitX=%g;exitY=%g;exitDx=0;exitDy=0;' % exit
        if entry:
            st += 'entryX=%g;entryY=%g;entryDx=0;entryDy=0;' % entry
        p = ''.join('<mxPoint x="%g" y="%g"/>' % q for q in pts)
        self.cells.append('<mxCell id="e%d" value=%s style="%s" edge="1" parent="1" source="%s" target="%s">'
                          '<mxGeometry relative="1" as="geometry">%s</mxGeometry></mxCell>'
                          % (self.n, quoteattr(label), st, a, b, '<Array as="points">%s</Array>' % p if p else ''))

    def fy(self, key, y):
        """Ułamek wysokości bloku key odpowiadający współrzędnej y."""
        x0, y0, w, h = self.geo[key]
        return (y - y0) / h

    def fx(self, key, x):
        x0, y0, w, h = self.geo[key]
        return (x - x0) / w

    def save(self):
        xml = ('<mxfile host="drawio"><diagram name="%s" id="%s"><mxGraphModel dx="1000" dy="800" grid="1" '
               'gridSize="10" guides="1" page="0" background="#FFFFFF"><root><mxCell id="0"/>'
               '<mxCell id="1" parent="0"/>%s</root></mxGraphModel></diagram></mxfile>'
               % (self.name, self.name, ''.join(self.cells)))
        path = os.path.join(OUT, self.name + '.drawio')
        open(path, 'w', encoding='utf8').write(xml)
        for fmt, extra in (('png', ['-s', '3', '-b', '20']), ('pdf', ['--crop', '-b', '10'])):
            out = path[:-7] + '.' + fmt
            subprocess.run([DRAWIO, '-x', '-f', fmt, *extra, '-o', out, path], check=True, capture_output=True)
        print(path)


def analog():
    d = Diagram('blokowy_tor_analogowy')
    W, H = 170, 80
    X = [0, 230, 460, 690]
    R1, R2, R3, R4 = 120, 340, 540, 720
    d.box('vdda', X[2], 0, W, 55, 'Napięcie VDDA (3,25 V)')
    d.box('dcac', X[3], 0, W, 55, 'Sygnał wyboru AC/DC<br>z mikrokontrolera')
    d.box('bnc', X[0], R1, W, H, 'Złącze BNC')
    d.box('tvs', X[1], R1, W, H, 'Dioda TVS')
    d.box('div', X[2], R1, W, H, 'Dzielnik<br>skompensowany')
    d.box('acdc', X[3], R1, W, H, 'Sprzężenie AC/DC')
    d.box('pga', X[0], R2, W, H, 'Wzmacniacz PGA<br>G = 1, 2, 5, 10')
    d.box('bes', X[1], R2, W, H, 'Filtr Bessela<br>2. rzędu')
    d.box('rc', X[2], R2, W, H, 'Filtr RC')
    d.box('adc', X[3], R2, W, H, 'Przetwornik ADC<br>mikrokontrolera')
    d.box('tmux', X[0], R3, W, H, 'Multiplekser<br>(wybór wzmocnienia)')
    d.box('vmid', X[2], R3, W, H, 'Bufor napięcia<br>1,625 V')
    d.box('reg', X[0], R4, W, H, 'Rejestr przesuwny')
    d.box('spi', X[1], R4, W, H, 'Mikrokontroler<br>(SPI)')
    for a, b in (('bnc', 'tvs'), ('tvs', 'div'), ('div', 'acdc'), ('pga', 'bes'), ('bes', 'rc'), ('rc', 'adc')):
        d.edge(a, b)
    d.edge('vdda', 'div')
    d.edge('dcac', 'acdc')
    d.edge('acdc', 'pga', exit=(0.5, 1), entry=(0.5, 0), pts=((X[3] + W / 2, 280), (X[0] + W / 2, 280)))
    d.edge('tmux', 'pga', exit=(0.5, 0), entry=(0.5, 1))
    d.edge('reg', 'tmux', 'A0, A1', exit=(0.5, 0), entry=(0.5, 1))
    d.edge('spi', 'reg', exit=(0, 0.5), entry=(1, 0.5))
    d.edge('vmid', 'tmux', '1,625 V', exit=(0, 0.5), entry=(1, 0.5))
    d.edge('vmid', 'acdc', '1,625 V', exit=(1, 0.5), entry=(1, 0.5),
           pts=((X[3] + W + 50, R3 + H / 2), (X[3] + W + 50, R1 + H / 2)))
    d.save()


def power():
    d = Diagram('blokowy_zasilanie')
    W, H = 220, 70
    X = [0, 300, 600]
    d.box('usb', X[0], 0, W, H, 'Złącze USB-C (5 V)')
    d.box('chg', X[0], 120, W, H, 'Moduł ładowania')
    d.box('bat', X[0], 240, W, H, 'Akumulator 2S Li-ion<br>z układem BMS')
    d.box('sw', X[0], 360, W, H, 'Wyłącznik<br>i bezpiecznik polimerowy')
    d.box('ldo', X[0], 480, W, H, 'Stabilizator LDO 5 V')
    d.box('l5', X[0], 615, W, 80, 'Odbiorniki 5 V:<br>wzmacniacze operacyjne,<br>multipleksery')
    d.box('div', X[1], 360, W, H, 'Dzielnik napięcia')
    d.box('nuc', X[1], 475, W, 80, 'Moduł mikrokontrolera<br>(stabilizator 3,3 V)')
    d.box('vmid', X[1], 615, W, 80, 'Bufor napięcia<br>odniesienia 1,625 V')
    d.box('adc', X[2], 360, W, H, 'ADC mikrokontrolera –<br>pomiar napięcia akumulatora')
    d.box('l33', X[2], 475, W, 80, 'Odbiorniki 3,3 V:<br>filtry, rejestr przesuwny,<br>wyświetlacz, enkodery')
    d.box('tory', X[2], 615, W, 80, 'Tory analogowe<br>CH1–CH4')
    d.edge('usb', 'chg', '5 V')
    d.edge('chg', 'bat')
    d.edge('bat', 'sw', '6,0–8,4 V')
    d.edge('sw', 'ldo', 'VCC')
    d.edge('sw', 'div', 'VCC')
    d.edge('div', 'adc', 'V<sub>BAT</sub>')
    d.edge('ldo', 'nuc', '+5 V', exit=(1, 0.5), entry=(0, 0.5))
    d.edge('ldo', 'l5', '+5 V')
    d.edge('nuc', 'l33', '+3,3 V', exit=(1, 0.5), entry=(0, 0.5))
    d.edge('nuc', 'vmid', 'VDDA (3,25 V)')
    d.edge('vmid', 'tory', '1,625 V', exit=(1, 0.5), entry=(0, 0.5))
    d.save()


def overall():
    d = Diagram('blokowy_calosc')
    d.box('grp', 160, 10, 220, 410, 'Tory analogowe', GROUP)
    d.box('pwr', 160, -110, 540, 60, 'Blok zasilania<br>(akumulator 2S, 5 V, 3,3 V, 1,625 V)')
    d.box('nuc', 470, 40, 230, 380, '<b>Moduł mikrokontrolera</b><br>NUCLEO-G474RE<br><br>przetworniki ADC,<br>SPI, timery, GPIO, UART')
    ys = [60, 150, 240, 330]
    for i, y in enumerate(ys, 1):
        d.box('bnc%d' % i, 0, y + 5, 110, 50, 'Wejście<br>BNC CH%d' % i)
        d.box('tor%d' % i, 180, y, 180, 60, 'Tor analogowy CH%d' % i)
        d.edge('bnc%d' % i, 'tor%d' % i)
        d.edge('tor%d' % i, 'nuc', exit=(1, 0.5), entry=(0, d.fy('nuc', y + 30)))
    d.edge('nuc', 'grp', 'AC/DC', exit=(0, d.fy('nuc', 400)), entry=(1, d.fy('grp', 400)))
    d.edge('pwr', 'grp', exit=(d.fx('pwr', 270), 1), entry=(d.fx('grp', 270), 0))
    d.edge('pwr', 'nuc', exit=(d.fx('pwr', 585), 1), entry=(0.5, 0))
    d.box('reg', 160, 480, 220, 60, 'Rejestr przesuwny')
    d.edge('nuc', 'reg', 'SPI', exit=(0.5, 1), entry=(1, 0.5), pts=((585, 510),))
    d.edge('reg', 'grp', 'wzmocnienie', exit=(0.5, 0), entry=(0.5, 1))
    right = [('lcd', 'Wyświetlacz TFT', 'SPI', 'out'),
             ('enc', 'Enkodery ×3', '', 'in'),
             ('btn', 'Przyciski ×6', '', 'in'),
             ('pc', 'Komputer PC<br>(USB)', 'UART', 'both'),
             ('cal', 'Wyjście kalibracyjne<br>1 kHz', 'PWM', 'out')]
    for i, (k, t, lab, dirn) in enumerate(right):
        y = 45 + 85 * i
        d.box(k, 800, y, 220, 55, t)
        fy = d.fy('nuc', y + 27.5)
        if dirn == 'in':
            d.edge(k, 'nuc', lab, exit=(0, 0.5), entry=(1, fy))
        else:
            d.edge('nuc', k, lab, exit=(1, fy), entry=(0, 0.5), both=(dirn == 'both'))
    d.save()


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    power(); analog(); overall()
