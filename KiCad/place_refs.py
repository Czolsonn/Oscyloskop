"""Places every reference designator on F.Silkscreen where it touches no pad, no silk line and no other
reference (KiCad 10, pcbnew API). Clears the silk_over_copper / silk_overlap / text_height warnings.

Run with KiCad's own Python and with the PCB editor CLOSED:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/place_refs.py [in.kicad_pcb] [out.kicad_pcb]

For each footprint the candidates are positions around its courtyard (above, below, left, right, corners,
growing distance), text 1.0 mm high, then 0.8 mm, rotation 0 deg, then 90 deg. Preferred: a spot outside the
bodies of other parts (silk under a part is hidden after assembly). If nothing fits, the reference is
hidden and listed - those parts are in the dense analog area and can be found on the assembly drawing (F.Fab).
"""
import sys, os, math, shutil, time
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb')
DST = sys.argv[2] if len(sys.argv) > 2 else SRC
PAD_CLR = 0.15          # silk to exposed copper
SILK_CLR = 0.1          # silk to silk
SIZES = [(1.0, 0.15), (0.8, 0.15)]
mm, u = pcbnew.FromMM, pcbnew.ToMM

board = pcbnew.LoadBoard(SRC)
edge = board.GetBoardEdgesBoundingBox()
EX0, EY0, EX1, EY1 = u(edge.GetX()) + 0.5, u(edge.GetY()) + 0.5, u(edge.GetRight()) - 0.5, u(edge.GetBottom()) - 0.5


def rect(bb, grow=0.0):
    return (u(bb.GetX()) - grow, u(bb.GetY()) - grow, u(bb.GetRight()) + grow, u(bb.GetBottom()) + grow)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def seg_hits_rect(p, q, r, clr):
    """True if segment p-q (with half-width clr) touches rect r."""
    r = (r[0] - clr, r[1] - clr, r[2] + clr, r[3] + clr)
    if not hit((min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])), r):
        return False
    n = max(2, int(math.dist(p, q) / 0.1))
    for i in range(n + 1):
        x = p[0] + (q[0] - p[0]) * i / n
        y = p[1] + (q[1] - p[1]) * i / n
        if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            return True
    return False


fps = list(board.GetFootprints())
# the Nucleo hangs under the board: its outline on the top silk only runs through other parts -> F.Fab
for fp in fps:
    if 'NUCLEO' in str(fp.GetFPID().GetLibItemName()).upper():
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and isinstance(g, pcbnew.PCB_SHAPE):
                g.SetLayer(pcbnew.F_Fab)
pads, segs, bodies = [], [], {}
for fp in fps:
    ref = fp.GetReference()
    for p in fp.Pads():
        pads.append(rect(p.GetBoundingBox(), PAD_CLR))
    for g in fp.GraphicalItems():
        if g.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS) or not isinstance(g, pcbnew.PCB_SHAPE):
            continue
        if g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            w = u(g.GetWidth()) / 2
            segs.append(((u(g.GetStart().x), u(g.GetStart().y)), (u(g.GetEnd().x), u(g.GetEnd().y)), w + SILK_CLR))
        else:   # circles, arcs, rectangles, polygons: their bounding box as four segments
            x0, y0, x1, y1 = rect(g.GetBoundingBox())
            w = u(g.GetWidth()) / 2 + SILK_CLR
            segs += [((x0, y0), (x1, y0), w), ((x1, y0), (x1, y1), w), ((x1, y1), (x0, y1), w), ((x0, y1), (x0, y0), w)]
    try:
        bodies[ref] = rect(fp.GetCourtyard(pcbnew.F_Cu).BBox())
    except Exception:
        bodies[ref] = (0, 0, 0, 0)
    if bodies[ref][2] - bodies[ref][0] <= 0:      # footprint without a courtyard (PhotoMOS, Nucleo)
        bodies[ref] = rect(fp.GetBoundingBox(False))
placed = []
for d in board.GetDrawings():      # silk drawn on the board itself (texts, notes, logo)
    if d.GetLayer() == pcbnew.F_SilkS:
        placed.append(rect(d.GetBoundingBox(), SILK_CLR))


def text_box(f):
    return rect(f.GetBoundingBox(), SILK_CLR / 2)


def free(box, ref, strict):
    if box[0] < EX0 or box[1] < EY0 or box[2] > EX1 or box[3] > EY1:
        return False
    if any(hit(box, p) for p in pads):
        return False
    if any(hit(box, t) for t in placed):
        return False
    if any(seg_hits_rect(p, q, box, w) for p, q, w in segs):
        return False
    if strict:
        for r, b in bodies.items():
            if r != ref and b[2] - b[0] < 60 and hit(box, b):      # big modules (Nucleo, display) don't count
                return False
    return True


def candidates(fp):
    x0, y0, x1, y1 = bodies[fp.GetReference()]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out = []
    for gap in (0.1, 0.4, 0.8, 1.3, 2.0, 3.0):
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            for shift in (0, -1.0, 1.0, -2.0, 2.0):
                x = cx if dx == 0 else (x0 - gap if dx < 0 else x1 + gap)
                y = cy if dy == 0 else (y0 - gap if dy < 0 else y1 + gap)
                if dx == 0:
                    x += shift
                elif dy == 0:
                    y += shift
                elif shift:
                    continue
                out.append((x, y, dx, dy))
    return out


def try_place(fp, strict):
    f = fp.Reference()
    for h, th in SIZES:
        for rot in (0, 90):
            f.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
            f.SetTextThickness(mm(th))
            f.SetTextAngleDegrees(rot)
            f.SetLayer(pcbnew.F_SilkS)
            f.SetKeepUpright(True)
            for x, y, dx, dy in candidates(fp):
                f.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                b = text_box(f)
                # shift the text so it sits next to the body on the chosen side, not centred on its edge
                w2, h2 = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
                f.SetPosition(pcbnew.VECTOR2I(mm(x + dx * w2), mm(y + dy * h2)))
                b = text_box(f)
                if free(b, fp.GetReference(), strict):
                    placed.append(b)
                    return True
    return False


order = sorted(fps, key=lambda fp: (bodies[fp.GetReference()][2] - bodies[fp.GetReference()][0]) *
               (bodies[fp.GetReference()][3] - bodies[fp.GetReference()][1]))
hidden, loose = [], []
for fp in order:
    f = fp.Reference()
    if fp.IsFlipped():
        continue
    f.SetVisible(True)
    if try_place(fp, True):
        continue
    if try_place(fp, False):
        loose.append(fp.GetReference())
        continue
    f.SetVisible(False)
    hidden.append(fp.GetReference())

print('placed:', len(fps) - len(hidden), ' of them on top of another part body:', len(loose))
if loose:
    print('  under a neighbour body:', ', '.join(sorted(loose)))
if hidden:
    print('hidden (no room):', ', '.join(sorted(hidden)))
if DST == SRC:
    shutil.copy(SRC, SRC + '.bak_refs_' + time.strftime('%Y%m%d_%H%M%S'))
board.Save(DST)
print('saved', DST)
