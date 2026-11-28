"""Copies the placement and routing of CH1 to CH2-CH4 (KiCad 10, pcbnew API).

Run with KiCad's own Python and with the PCB editor CLOSED:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/replicate_channels.py [in.kicad_pcb] [out.kicad_pcb] [pitch_mm]

The four channel sheets are separate schematic files, so their symbols have different UUIDs.
Footprints are therefore matched by topology: value + footprint, refined by what each pad is
connected to (Weisfeiler-Lehman colour refinement), separately inside every channel sheet.
Copied: position/rotation/side of every footprint, tracks and vias of the channel-internal nets
and of the shared power nets that lie inside the CH1 area.
Re-runnable: tracks/vias of the target channel inside its area are removed first (also shared-net
pieces such as a +5V trunk drawn there by hand), then CH1 is copied again.
NOT copied (different on every channel, route them by hand): tracks of the nets that leave the
channel - the ADC line CHx, DC/AC_CHx (PhotoMOS GPIO), CHx/A0, CHx/A1.
"""
import sys, os, shutil, time
from collections import defaultdict, Counter
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb')
DST = sys.argv[2] if len(sys.argv) > 2 else SRC
PITCH = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0
SHARED = {'GND', '+5V', '+3.3V', 'VDDA', '1.625V'}
CHANNELS = ['CH1', 'CH2', 'CH3', 'CH4']
mm = pcbnew.FromMM

board = pcbnew.LoadBoard(SRC)


def sheet_of(fp):
    s = fp.GetSheetname() if hasattr(fp, 'GetSheetname') else ''
    if not s:
        try:
            s = fp.GetFieldText('Sheetname')
        except Exception:
            s = ''
    return s


groups = defaultdict(list)
for fp in board.GetFootprints():
    s = sheet_of(fp)
    for ch in CHANNELS:
        if s.strip('/').endswith('Analog Input ' + ch):
            groups[ch].append(fp)
for ch in CHANNELS:
    print(ch, len(groups[ch]), 'footprints')


def colours(fps):
    """WL refinement inside one channel. Returns {reference: colour}."""
    inside = set(fp.GetReference() for fp in fps)
    pads_on_net = defaultdict(list)
    for fp in fps:
        for p in fp.Pads():
            pads_on_net[p.GetNetname()].append((fp.GetReference(), p.GetNumber()))
    col = {fp.GetReference(): (fp.GetValue(), str(fp.GetFPID().GetLibItemName())) for fp in fps}
    byref = {fp.GetReference(): fp for fp in fps}
    for _ in range(8):
        new = {}
        for ref, fp in byref.items():
            sig = []
            for p in fp.Pads():
                n = p.GetNetname()
                if n in SHARED or n.startswith('unconnected') or n == '':
                    other = (n if n in SHARED else '-',)
                else:
                    others = tuple(sorted((col[r], pn) for r, pn in pads_on_net[n] if not (r == ref and pn == p.GetNumber())))
                    ext = n.split('/')[-1].replace('CH1', 'CHx').replace('CH2', 'CHx').replace('CH3', 'CHx').replace('CH4', 'CHx') \
                        if not n.startswith('Net-(') else ''
                    other = (others, ext)
                sig.append((p.GetNumber(), other))
            new[ref] = hash((col[ref], tuple(sorted(sig, key=str))))
        if len(set(new.values())) == len(set(col.values())):
            col = new
            break
        col = new
    return col


ref_fp = {fp.GetReference(): fp for fp in groups['CH1']}
ref_col = colours(groups['CH1'])
ref_by_col = defaultdict(list)
for r, c in ref_col.items():
    ref_by_col[c].append(ref_fp[r])

# CH1 area: bounding box of its footprints
area = groups['CH1'][0].GetBoundingBox(False)
for fp in groups['CH1'][1:]:
    area.Merge(fp.GetBoundingBox(False))
area.Inflate(mm(1.0))

stats = {}
for k, ch in enumerate(CHANNELS[1:], start=1):
    dx = mm(PITCH * k)
    tgt_fp = {fp.GetReference(): fp for fp in groups[ch]}
    tgt_col = colours(groups[ch])
    tgt_by_col = defaultdict(list)
    for r, c in tgt_col.items():
        tgt_by_col[c].append(tgt_fp[r])
    pairs = []
    for c, srcs in ref_by_col.items():
        tgts = tgt_by_col.get(c, [])
        if len(tgts) != len(srcs):
            raise SystemExit('%s: no topological match for %s' % (ch, [f.GetReference() for f in srcs]))
        # identical topology (e.g. two 100n between +5V and GND): pair them in reference order
        pairs += list(zip(sorted(srcs, key=lambda f: f.GetReference()), sorted(tgts, key=lambda f: f.GetReference())))
    # net map from matched pads
    netmap = {}
    for s, t in pairs:
        tp = {p.GetNumber(): p for p in t.Pads()}
        for p in s.Pads():
            q = tp.get(p.GetNumber())
            if q is not None:
                netmap[p.GetNetname()] = q.GetNet()
    # placement
    for s, t in pairs:
        if t.IsFlipped() != s.IsFlipped():
            t.Flip(t.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else False)
        t.SetOrientation(s.GetOrientation())
        p = s.GetPosition()
        t.SetPosition(pcbnew.VECTOR2I(p.x + dx, p.y))
    # nets that leave the channel (ADC line, PhotoMOS GPIO, A0/A1): routed by hand, never copied or removed
    leaving = set()
    for s, _ in pairs:
        for p in s.Pads():
            n = p.GetNetname()
            if n and n not in SHARED and not n.startswith('Net-(') and 'Devider' not in n:
                leaving.add(n)          # CH1, DC/AC_CH1, CH1/A0, CH1/A1
    # remove what an earlier run copied into this channel (so the script can be re-run after CH1 changes)
    tarea = pcbnew.BOX2I(pcbnew.VECTOR2I(area.GetX() + dx, area.GetY()), pcbnew.VECTOR2I(area.GetWidth(), area.GetHeight()))
    own = {net.GetNetname() for n, net in netmap.items() if n not in leaving} - SHARED
    removed = 0
    tracks_now = list(board.GetTracks())
    gone = set()
    for tr in tracks_now:
        n = tr.GetNetname()
        pts = [tr.GetPosition()] if isinstance(tr, pcbnew.PCB_VIA) else [tr.GetStart(), tr.GetEnd()]
        if all(tarea.Contains(p) for p in pts) and (n in own or n in SHARED):
            gone.add(id(tr))
            removed += 1
    # tracks and vias
    for tr in tracks_now:
        if id(tr) in gone:
            board.Delete(tr)
    ncopy = 0
    for tr in [t for t in tracks_now if id(t) not in gone]:
        n = tr.GetNetname()
        if n in leaving or (n not in netmap and n not in SHARED):
            continue
        if isinstance(tr, pcbnew.PCB_VIA):
            if not area.Contains(tr.GetPosition()):
                continue
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(tr.GetPosition().x + dx, tr.GetPosition().y))
            v.SetWidth(tr.GetWidth(pcbnew.F_Cu))
            v.SetDrill(tr.GetDrill())
            v.SetViaType(tr.GetViaType())
            v.SetLayerPair(*[tr.TopLayer(), tr.BottomLayer()])
            new = v
        else:
            if not (area.Contains(tr.GetStart()) and area.Contains(tr.GetEnd())):
                continue
            new = pcbnew.PCB_TRACK(board)
            new.SetStart(pcbnew.VECTOR2I(tr.GetStart().x + dx, tr.GetStart().y))
            new.SetEnd(pcbnew.VECTOR2I(tr.GetEnd().x + dx, tr.GetEnd().y))
            new.SetWidth(tr.GetWidth())
            new.SetLayer(tr.GetLayer())
        new.SetNet(netmap[n] if n in netmap else board.FindNet(n))
        board.Add(new)
        ncopy += 1
    stats[ch] = (len(pairs), ncopy)
    print('%s: %d footprints placed, %d old tracks/vias removed, %d copied, offset %.1f mm' % (ch, len(pairs), removed, ncopy, PITCH * k))

if DST == SRC:
    shutil.copy(SRC, SRC + '.bak_replicate_' + time.strftime('%Y%m%d_%H%M%S'))
board.Save(DST)
print('saved', DST)
