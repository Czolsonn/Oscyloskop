"""Exports everything JLCPCB needs into Produkcja/ (KiCad 10).

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/export_jlc.py

  Produkcja/Oscyloskop_gerber.zip   gerbers + drill files      -> "Add gerber file"
  Produkcja/BOM_JLC.csv             Comment, Designator, Footprint, LCSC Part #   -> PCB Assembly, BOM
  Produkcja/CPL_JLC.csv             Designator, Mid X, Mid Y, Layer, Rotation     -> PCB Assembly, CPL
Parts marked "exclude from BOM / position files" (hand-soldered) are left out of BOM and CPL.
"""
import os, csv, shutil, subprocess, zipfile, tempfile, re
from collections import OrderedDict
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, 'Oscyloskop', 'Oscyloskop.kicad_pcb')
OUT = os.path.join(os.path.dirname(HERE), 'Produkcja')
CLI = r'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'
LAYERS = 'F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'

os.makedirs(OUT, exist_ok=True)
tmp = tempfile.mkdtemp(prefix='jlc_')
run = lambda *a: subprocess.run([CLI, *a], check=True, capture_output=True, text=True)

# gerbers + drill -> zip
run('pcb', 'export', 'gerbers', '--layers', LAYERS, '--subtract-soldermask', '-o', tmp + os.sep, PCB)
run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-separate-th',
    '--drill-origin', 'absolute', '-o', tmp + os.sep, PCB)
zpath = os.path.join(OUT, 'Oscyloskop_gerber.zip')
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(tmp)):
        if not f.endswith('.pos'):
            z.write(os.path.join(tmp, f), f)
print('gerber zip:', zpath, '(%d files)' % len(zipfile.ZipFile(zpath).namelist()))

# BOM and CPL from the footprints (attributes set by lcsc_fields.py)
board = pcbnew.LoadBoard(PCB)
org = pcbnew.VECTOR2I(0, 0)      # absolute origin, same as the gerbers and drill files
groups = OrderedDict()
cpl = []
missing = []
natural = lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0))
for fp in sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference())):
    ref = fp.GetReference()
    if fp.IsDNP():
        continue
    lcsc = fp.GetFieldText('LCSC') if fp.HasField('LCSC') else ''
    if not fp.IsExcludedFromBOM():
        key = (fp.GetValue(), str(fp.GetFPID().GetLibItemName()), lcsc)
        groups.setdefault(key, []).append(ref)
        if not lcsc:
            missing.append(ref)
    if not fp.IsExcludedFromPosFiles():
        p = fp.GetPosition()
        cpl.append([ref, '%.4fmm' % pcbnew.ToMM(p.x - org.x), '%.4fmm' % -pcbnew.ToMM(p.y - org.y),
                    'Bottom' if fp.IsFlipped() else 'Top', '%g' % (fp.GetOrientationDegrees() % 360)])

with open(os.path.join(OUT, 'BOM_JLC.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (val, fpn, lcsc), refs in groups.items():
        w.writerow([val, ','.join(refs), fpn, lcsc])
with open(os.path.join(OUT, 'CPL_JLC.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    w.writerows(cpl)
shutil.rmtree(tmp, ignore_errors=True)
print('BOM: %d lines, %d parts' % (len(groups), sum(len(r) for r in groups.values())))
print('CPL: %d parts' % len(cpl))
if missing:
    print('in BOM without an LCSC number:', ', '.join(missing))
