"""Moves LCSC part numbers into an 'LCSC' field and marks the hand-soldered parts (schematic + PCB).

Run with KiCad's own Python and with KiCad CLOSED:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" KiCad/lcsc_fields.py [VALUE=C123456 ...]

VALUE=C123456 gives every symbol with that Value the LCSC number (e.g. OPA354AIDDAR=C1848193).

Rules (per placed symbol):
  - Description is an LCSC number (C123456)   -> LCSC = that number, Description cleared
  - else PART_NUMBER_(LCSC) holds a number     -> LCSC = that number
  - else (no LCSC number at all)               -> hand-soldered: in_bom no, in_pos_files no
The same is written to the footprints on the PCB (field LCSC, exclude from BOM / position files),
so the JLC BOM and CPL contain only the parts JLC assembles. Backups: *.bak_lcsc_<time>.
"""
import os, re, glob, shutil, sys, time
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.join(HERE, 'Oscyloskop')
PCB = os.path.join(PRJ, 'Oscyloskop.kicad_pcb')
LCSC_RE = re.compile(r'^C\d{3,}$')
stamp = time.strftime('%Y%m%d_%H%M%S')
BY_VALUE = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)


def blocks(text):
    """(start, end) of every placed symbol block '\\t(symbol\\n\\t\\t(lib_id ...' at sheet level."""
    for m in re.finditer(r'\n\t\(symbol\n\t\t\((?:lib_name|lib_id) ', text):
        i, depth, s = m.start() + 2, 0, False
        j = i
        while True:
            c = text[j]
            if c == '"' and text[j - 1] != '\\':
                s = not s
            elif not s:
                if c == '(':
                    depth += 1
                elif c == ')':
                    depth -= 1
                    if depth == 0:
                        yield i, j + 1
                        break
            j += 1


def prop(block, name):
    m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % re.escape(name), block)
    return m.group(1) if m else None


root = os.path.join(PRJ, 'Oscyloskop.kicad_sch')
sheets = [root] + [os.path.join(PRJ, f) for f in re.findall(r'"([^"/\\]+\.kicad_sch)"', open(root, encoding='utf-8').read())]
result = {}          # reference -> LCSC number or None (hand-soldered)
for path in sorted(set(sheets)):     # only sheets used by the root schematic
    text = open(path, encoding='utf-8').read()
    out, last, changed = [], 0, 0
    for a, b in blocks(text):
        blk = text[a:b]
        ref = prop(blk, 'Reference') or ''
        if ref.startswith('#'):
            continue
        desc = prop(blk, 'Description') or ''
        part = prop(blk, 'PART_NUMBER_(LCSC)') or ''
        have = prop(blk, 'LCSC') or ''          # set by an earlier run
        given = BY_VALUE.get(prop(blk, 'Value') or '', '')
        lcsc = next((v for v in (given, desc, part, have) if LCSC_RE.match(v)), None)
        new = blk
        if lcsc:
            if LCSC_RE.match(desc):
                new = new.replace('(property "Description" "%s"' % desc, '(property "Description" ""', 1)
            if prop(new, 'LCSC') is None:
                # copy the Description property block (position, hidden) and rename it
                m = re.search(r'\n\t\t\(property "Description" "(?:[^"\\]|\\.)*"\n.*?\n\t\t\)', new, re.S)
                field = re.sub(r'\(property "Description" "(?:[^"\\]|\\.)*"', lambda _: '(property "LCSC" "%s"' % lcsc, m.group(0), 1)
                if '(hide yes)' not in field:
                    field = field.replace('\n\t\t\t(show_name', '\n\t\t\t(hide yes)\n\t\t\t(show_name', 1)
                new = new[:m.end()] + field + new[m.end():]
            else:
                new = re.sub(r'\(property "LCSC" "[^"]*"', '(property "LCSC" "%s"' % lcsc, new, 1)
            new = new.replace('(in_bom no)', '(in_bom yes)', 1).replace('(in_pos_files no)', '(in_pos_files yes)', 1)
        else:
            new = new.replace('(in_bom yes)', '(in_bom no)', 1).replace('(in_pos_files yes)', '(in_pos_files no)', 1)
        result[ref] = (lcsc, prop(new, 'Description') or '')
        if new != blk:
            changed += 1
        out.append(text[last:a]); out.append(new); last = b
    out.append(text[last:])
    if changed:
        shutil.copy(path, path + '.bak_lcsc_' + stamp)
        open(path, 'w', encoding='utf-8', newline='\n').write(''.join(out))
    print('%-28s %d symbols changed' % (os.path.basename(path), changed))

board = pcbnew.LoadBoard(PCB)
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref not in result:
        continue
    lcsc, desc = result[ref]
    if fp.HasField('Description'):
        fp.SetField('Description', desc)        # keep the PCB in sync with the schematic
    if lcsc:
        fp.SetField('LCSC', lcsc)
        fp.GetField('LCSC').SetVisible(False)
        fp.SetExcludedFromBOM(False)
        fp.SetExcludedFromPosFiles(False)
    else:
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
shutil.copy(PCB, PCB + '.bak_lcsc_' + stamp)
board.Save(PCB)

jlc = sorted((r for r, v in result.items() if v[0]), key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
hand = sorted((r for r, v in result.items() if not v[0]), key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
print('JLC assembles (%d): %s' % (len(jlc), ', '.join(jlc)))
print('hand-soldered (%d): %s' % (len(hand), ', '.join(hand)))
