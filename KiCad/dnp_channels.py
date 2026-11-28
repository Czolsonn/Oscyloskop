"""Marks whole analog channels as DNP (not assembled by JLC), or brings them back (KiCad 10).

Run with KiCad's own Python and with KiCad CLOSED:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/dnp_channels.py CH3 CH4          # CH3, CH4 not assembled
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/dnp_channels.py --off CH3 CH4    # assemble them again

Every symbol of the channel sheet gets (dnp yes) in the schematic and the DNP attribute on the PCB.
The LCSC numbers stay, so the channel can be ordered later. export_jlc.py leaves DNP parts out of BOM and CPL.
"""
import os, re, sys, shutil, time
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, 'Oscyloskop')
PCB = os.path.join(PRJ, 'Oscyloskop.kicad_pcb')
off = '--off' in sys.argv
channels = [a.upper() for a in sys.argv[1:] if not a.startswith('--')]
stamp = time.strftime('%Y%m%d_%H%M%S')
old, new = ('(dnp yes)', '(dnp no)') if off else ('(dnp no)', '(dnp yes)')

root = open(os.path.join(PRJ, 'Oscyloskop.kicad_sch'), encoding='utf-8').read()
files = dict(re.findall(r'\(property "Sheetname" "Analog Input (CH\d)".*?\(property "Sheetfile" "([^"]+)"', root, re.S))
for ch in channels:
    path = os.path.join(PRJ, files[ch])
    text = open(path, encoding='utf-8').read()
    # only placed symbols (their attribute block starts with a tab-tab indent), not lib_symbols
    count = len(re.findall(r'\n\t\t' + re.escape(old), text))
    shutil.copy(path, path + '.bak_dnp_' + stamp)
    open(path, 'w', encoding='utf-8', newline='\n').write(text.replace('\n\t\t' + old, '\n\t\t' + new))
    print('%s (%s): %d symbols -> %s' % (ch, files[ch], count, new))

board = pcbnew.LoadBoard(PCB)
n = 0
for fp in board.GetFootprints():
    sheet = fp.GetSheetname() if hasattr(fp, 'GetSheetname') else ''
    if any(sheet.strip('/').endswith('Analog Input ' + ch) for ch in channels):
        fp.SetDNP(not off)
        n += 1
shutil.copy(PCB, PCB + '.bak_dnp_' + stamp)
board.Save(PCB)
print('PCB: %d footprints %s' % (n, 'assembled again' if off else 'marked DNP'))
