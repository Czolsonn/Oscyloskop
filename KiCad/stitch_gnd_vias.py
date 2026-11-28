"""Adds GND stitching vias (and the 4 missing TMUX GND pin-3 connections) to the PCB (KiCad 10, pcbnew API).

Run with KiCad's own Python and with the PCB editor CLOSED:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/stitch_gnd_vias.py [in.kicad_pcb] [out.kicad_pcb]

A via is placed only where the filled GND copper exists on BOTH layers with room for the whole via,
so it can never violate clearance. Order of placement:
  1. tmux - pin 3 (GND) of U3/U4/U13/U16: short track under the body to a via (fill cannot reach it).
  2. pad  - a via within ~2 mm of every SMD GND pad (decoupling caps, op-amp GND pins, EP).
  3. isl  - every GND island (on F.Cu or B.Cu) that has no via/THT pad gets at least one.
  4. cut  - both sides of every non-GND track on B.Cu, every 3 mm in the analog area, 6 mm elsewhere.
  5. grid - remaining area: every 5 mm in the analog area, 10 mm elsewhere.
Re-runnable: existing GND vias count, so a second run only fills places that are still missing a via.
The .kicad_pro must sit next to the board, otherwise the net-class clearances (Input 0.6 mm) are unknown.
"""
import sys, os, math, shutil, time
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb')
DST = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else SRC
VIA_D, VIA_DRILL = 0.6, 0.3
ANALOG = (66.0, 60.0, 184.0, 107.0)        # x0, y0, x1, y1 of the four channels
TMUX = ['U3', 'U4', 'U13', 'U16']
mm, u = pcbnew.FromMM, pcbnew.ToMM

board = pcbnew.LoadBoard(SRC)
gnd = board.FindNet('GND')


def fill():
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def in_analog(x, y):
    return ANALOG[0] <= x <= ANALOG[2] and ANALOG[1] <= y <= ANALOG[3]


def add_via(x, y):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    v.SetWidth(mm(VIA_D))
    v.SetDrill(mm(VIA_DRILL))
    v.SetNet(gnd)
    board.Add(v)
    return v


def add_track(a, b, w=0.2):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pcbnew.VECTOR2I(mm(a[0]), mm(a[1])))
    t.SetEnd(pcbnew.VECTOR2I(mm(b[0]), mm(b[1])))
    t.SetWidth(mm(w))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(gnd)
    board.Add(t)


# 1. TMUX pin 3: track left under the body to a via between the S3 track and the 1.625 V pieces
fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
tmux_done = []
for ref in TMUX:
    pad = next(p for p in fps[ref].Pads() if p.GetNumber() == '3')
    if any(isinstance(t, pcbnew.PCB_TRACK) and t.GetNetname() == 'GND' and
           (t.GetStart() == pad.GetPosition() or t.GetEnd() == pad.GetPosition()) for t in board.GetTracks()):
        continue
    x, y = u(pad.GetPosition().x), u(pad.GetPosition().y)
    add_track((x, y), (x - 1.1, y))
    add_track((x - 1.1, y), (x - 1.4, y + 0.3))
    add_via(x - 1.4, y + 0.3)
    tmux_done.append(ref)

fill()
zone = next(z for z in board.Zones() if z.GetNetname() == 'GND')
full = {L: zone.GetFilledPolysList(L) for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
room = {}
for L, ps in full.items():
    c = pcbnew.SHAPE_POLY_SET(ps)
    c.Deflate(mm(VIA_D / 2 + 0.02), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.005))
    room[L] = c

# forbidden: any pad (+0.35 mm), small SMD parts' bodies, mounting holes (screw head)
forbid = []
for fp in board.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        forbid.append((u(bb.GetX()) - 0.35, u(bb.GetY()) - 0.35, u(bb.GetRight()) + 0.35, u(bb.GetBottom()) + 0.35))
    name = str(fp.GetFPID().GetLibItemName())
    if 'MountingHole' in name:
        x, y = u(fp.GetPosition().x), u(fp.GetPosition().y)
        forbid.append((x - 3.5, y - 3.5, x + 3.5, y + 3.5))
        continue
    try:
        cy = fp.GetCourtyard(pcbnew.F_Cu).BBox()
        w, h = u(cy.GetWidth()), u(cy.GetHeight())
        if 0 < w * h < 150 and not fp.IsFlipped():
            forbid.append((u(cy.GetX()), u(cy.GetY()), u(cy.GetRight()), u(cy.GetBottom())))
    except Exception:
        pass

vias = [(u(t.GetPosition().x), u(t.GetPosition().y)) for t in board.GetTracks()
        if isinstance(t, pcbnew.PCB_VIA) and t.GetNetname() == 'GND']
added = {'tmux': len(tmux_done)}


def valid(x, y):
    for f in forbid:
        if f[0] <= x <= f[2] and f[1] <= y <= f[3]:
            return False
    pt = pcbnew.VECTOR2I(mm(x), mm(y))
    return room[pcbnew.F_Cu].Contains(pt) and room[pcbnew.B_Cu].Contains(pt)


def near(x, y, r):
    return any((vx - x) ** 2 + (vy - y) ** 2 < r * r for vx, vy in vias)


def place(x, y, rmax, spacing, kind):
    """Nearest valid point to (x, y) within rmax that keeps `spacing` to other GND vias."""
    step = 0.1
    for k in range(int(rmax / step) + 1):
        r = k * step
        n = max(1, int(2 * math.pi * r / step))
        for i in range(n):
            a = 2 * math.pi * i / n
            px, py = round(x + r * math.cos(a), 3), round(y + r * math.sin(a), 3)
            if valid(px, py) and not near(px, py, spacing):
                add_via(px, py)
                vias.append((px, py))
                added[kind] = added.get(kind, 0) + 1
                return True
    return False


# 2. next to SMD GND pads
for fp in board.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() != 'GND' or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        x, y = u(p.GetPosition().x), u(p.GetPosition().y)
        if not near(x, y, 2.0):
            place(x, y, 2.2, 1.2, 'pad')

# 3. islands without any via or THT GND pad
tht = [(u(p.GetPosition().x), u(p.GetPosition().y)) for fp in board.GetFootprints() for p in fp.Pads()
       if p.GetNetname() == 'GND' and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
unstitched = []
for L, ps in full.items():
    for i in range(ps.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(ps.Outline(i))
        for h in range(ps.HoleCount(i)):
            one.AddHole(ps.Hole(i, h))
        inside = lambda q: one.Contains(pcbnew.VECTOR2I(mm(q[0]), mm(q[1])))
        if any(inside(q) for q in vias + tht):
            continue
        bb = one.BBox()
        x0, y0, x1, y1 = u(bb.GetX()), u(bb.GetY()), u(bb.GetRight()), u(bb.GetBottom())
        cand = [(x0 + i * 0.25, y0 + j * 0.25) for i in range(int((x1 - x0) / 0.25) + 1) for j in range(int((y1 - y0) / 0.25) + 1)]
        cand = [q for q in cand if inside(q) and valid(*q)]
        if not cand:
            unstitched.append((board.GetLayerName(L), round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)))
            continue
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        q = min(cand, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
        add_via(*q); vias.append(q); added['isl'] = added.get('isl', 0) + 1
        far = max(cand, key=lambda c: (c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2)
        if (far[0] - q[0]) ** 2 + (far[1] - q[1]) ** 2 > 36 and not near(*far, 3):
            add_via(*far); vias.append(far); added['isl'] += 1

# 4. both sides of every non-GND track on B.Cu
for t in list(board.GetTracks()):
    if isinstance(t, pcbnew.PCB_VIA) or t.GetLayer() != pcbnew.B_Cu or t.GetNetname() == 'GND':
        continue
    a = (u(t.GetStart().x), u(t.GetStart().y)); b = (u(t.GetEnd().x), u(t.GetEnd().y))
    L = math.dist(a, b)
    if L < 1.5:
        continue
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    off = u(t.GetWidth()) / 2 + 0.3 + VIA_D / 2 + 0.15
    mid = in_analog((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    S = 3.0 if mid else 6.0
    n = max(1, int(L / S))
    for k in range(n + 1):
        s = L * k / n if n else L / 2
        px, py = a[0] + dx * s, a[1] + dy * s
        for sgn in (1, -1):
            place(px - sgn * dy * off, py + sgn * dx * off, 0.8, 0.8 * S, 'cut')

# 5. regular grid over the rest
bb = board.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = u(bb.GetX()), u(bb.GetY()), u(bb.GetRight()), u(bb.GetBottom())
for S, inside_analog in ((5.0, True), (10.0, False)):
    y = Y0 + 2.5
    while y < Y1:
        x = X0 + 2.5
        while x < X1:
            if in_analog(x, y) == inside_analog and not near(x, y, 0.7 * S):
                place(x, y, 1.5, 0.7 * S, 'grid')
            x += S
        y += S

print('added:', added, ' total GND vias now:', len(vias))
if tmux_done:
    print('TMUX pin 3 connected:', ', '.join(tmux_done))
for w in unstitched:
    print('island with no room for a via (route a track to it):', w)
if DST == SRC:
    shutil.copy(SRC, SRC + '.bak_stitch_' + time.strftime('%Y%m%d_%H%M%S'))
fill()
board.Save(DST)
print('saved', DST)
