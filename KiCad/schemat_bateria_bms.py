"""Schemat połączeń akumulatora 2S, modułu BMS, ładowarki i wyłącznika (wszystko przed bezpiecznikiem F1).
Czarno-biały, w stylu schematu ideowego, rysowany prymitywami draw.io (linie o dokładnych współrzędnych).
Użycie (z KiCad/):  python schemat_bateria_bms.py   ->  Rysunki_schemat/schemat_bateria_bms.{drawio,png,pdf}
Założenie: ładowarka (USB-C) podłączona do wyjść P+/P- modułu BMS (równolegle z J5).
"""
from schematy_blokowe_drawio import Diagram, BOX, quoteattr

LINE = 'endArrow=none;html=1;strokeColor=#000000;strokeWidth=1.5;'
TXT = 'text;html=1;align=%s;verticalAlign=middle;fontSize=%d;fontColor=#000000;fontFamily=Helvetica;'
DOT = 'ellipse;html=1;fillColor=#000000;strokeColor=#000000;'
GRP = ('rounded=0;html=1;fillColor=none;strokeColor=#000000;strokeWidth=1;dashed=1;fontColor=#000000;'
       'fontSize=14;fontFamily=Helvetica;verticalAlign=top;align=left;spacingLeft=6;')


class Sch(Diagram):
    def line(self, *pts, w=1.5, arrow=False, label=''):
        """Łamana przez punkty pts (x, y)."""
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            self.n += 1
            st = LINE.replace('strokeWidth=1.5', 'strokeWidth=%g' % w)
            if arrow and (x1, y1) == pts[-1]:
                st = st.replace('endArrow=none', 'endArrow=block;endFill=1;endSize=8')
            self.cells.append('<mxCell id="l%d" value=%s style="%s;fontSize=13;fontColor=#000000;labelBackgroundColor=#FFFFFF;" '
                              'edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                              '<mxPoint x="%g" y="%g" as="sourcePoint"/><mxPoint x="%g" y="%g" as="targetPoint"/>'
                              '</mxGeometry></mxCell>' % (self.n, quoteattr(label if (x1, y1) == pts[-1] else ''),
                                                          st, x0, y0, x1, y1))

    def text(self, x, y, s, size=14, align='center', w=160, h=24):
        self.n += 1
        xx = x - w / 2 if align == 'center' else (x if align == 'left' else x - w)
        self.box('t%d' % self.n, xx, y - h / 2, w, h, s, TXT % (align, size))

    def dot(self, x, y):
        self.n += 1
        self.box('d%d' % self.n, x - 4, y - 4, 8, 8, '', DOT)

    def cell(self, xn, y, label):
        """Ogniwo poziomo: płytka ujemna (krótka, gruba) w xn, dodatnia (długa) w xn+12."""
        self.line((xn, y - 10), (xn, y + 10), w=4)
        self.line((xn + 12, y - 20), (xn + 12, y + 20))
        self.text(xn + 24, y - 22, '+', 16, 'left', 20)
        self.text(xn + 6, y + 40, label, 14, 'center', 120, 40)

    def gnd(self, x, y):
        self.line((x - 14, y), (x + 14, y)); self.line((x - 9, y + 6), (x + 9, y + 6)); self.line((x - 4, y + 12), (x + 4, y + 12))

    def switch(self, x0, x1, y):
        """Wyłącznik: dwa styki (kółka) i dźwignia."""
        for x in (x0, x1):
            self.n += 1
            self.box('s%d' % self.n, x - 5, y - 5, 10, 10, '', 'ellipse;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;')
        self.line((x0 + 4, y - 3), (x1 - 4, y - 24))

    def fuse(self, x0, x1, y):
        self.n += 1
        self.box('f%d' % self.n, x0, y - 9, x1 - x0, 18, '', 'rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;')
        self.line((x0, y), (x1, y))

    def conn(self, x, ys, name, side='left'):
        """Złącze: prostokąt z wyprowadzeniami w punktach (x, y) dla y w ys (numer przy pinie)."""
        y0, y1 = min(ys) - 18, max(ys) + 18
        self.n += 1
        self.box('c%d' % self.n, x - 8, y0, 16, y1 - y0, '', 'rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;')
        self.text(x, y0 - 14, name, 14, 'center', 60)


def main():
    d = Sch('schemat_bateria_bms')
    YP, YM = 210, 260                      # linie P+ i P-
    # --- ogniwa i BMS
    d.cell(114, 420, 'Ogniwo 1<br>Li-ion')
    d.cell(234, 420, 'Ogniwo 2<br>Li-ion')
    d.line((60, 420), (114, 420)); d.line((126, 420), (234, 420)); d.line((246, 420), (300, 420))
    d.line((60, 420), (60, 320)); d.line((180, 420), (180, 320)); d.line((300, 420), (300, 320))
    d.dot(180, 420)
    d.box('bms', 40, 160, 280, 160, '<b>Moduł BMS 2S</b>', BOX + 'verticalAlign=top;spacingTop=6;')
    for x, s in ((60, 'B−'), (180, 'BM'), (300, 'B+')):
        d.text(x, 305, s, 13, 'center', 40)
    d.text(306, YP, 'P+', 13, 'right', 40); d.text(306, YM, 'P−', 13, 'right', 40)
    # --- linie wyjściowe P+ / P- do złącza J5
    d.line((320, YP), (700, YP)); d.line((320, YM), (700, YM))
    d.text(620, YP - 14, '6,0–8,4 V', 13, 'center', 90)
    # --- ładowarka pod liniami, wyjścia do P- (lewe) i P+ (prawe, krzyżuje P- bez połączenia)
    d.box('chg', 400, 340, 200, 90, '<b>Moduł ładowania</b><br>(wejście USB-C 5 V)', BOX + 'verticalAlign=bottom;spacingBottom=10;')
    d.text(440, 354, 'OUT−', 12, 'center', 50); d.text(560, 354, 'OUT+', 12, 'center', 50)
    d.line((440, 340), (440, YM)); d.dot(440, YM)
    d.line((560, 340), (560, YP)); d.dot(560, YP)
    # --- płytka PCB: J5, J6, masa, F1
    d.box('pcb', 670, 130, 520, 220, 'Płytka PCB', GRP)
    d.conn(708, (YP, YM), 'J5')
    d.text(722, YP - 10, '2', 12, 'left', 20); d.text(722, YM - 10, '1', 12, 'left', 20)
    d.line((716, YM), (780, YM), (780, 290)); d.gnd(780, 290); d.text(780, 320, 'GND', 13, 'center', 60)
    d.line((716, YP), (830, YP), (830, 190))
    # J6 poziomo przy górnej krawędzi, wyprowadzenia do góry (wyłącznik poza płytką)
    d.n += 1
    d.box('j6', 815, 172, 110, 18, '', 'rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#000000;strokeWidth=1.5;')
    d.text(932, 160, 'J6', 14, 'left', 40)
    d.text(840, 200, '2', 12, 'left', 20); d.text(900, 200, '1', 12, 'left', 20)
    d.line((830, 172), (830, 80)); d.line((910, 172), (910, 80))
    d.line((830, 80), (845, 80)); d.line((895, 80), (910, 80))
    d.switch(850, 890, 80)
    d.text(870, 40, 'Wyłącznik suwakowy', 14, 'center', 180)
    d.line((910, 190), (910, YP), (1000, YP))
    d.fuse(1000, 1050, YP); d.text(1025, YP - 24, 'F1', 14, 'center', 40)
    d.line((1050, YP), (1170, YP), arrow=True)
    d.text(1110, YP - 16, 'VCC', 13, 'center', 60)
    d.text(1110, YP + 22, 'do stabilizatora 5 V', 12, 'center', 130)
    d.save()


if __name__ == '__main__':
    main()
