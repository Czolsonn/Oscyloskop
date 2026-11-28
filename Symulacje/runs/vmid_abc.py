"""Bufor VMID (U10, OPA354 jako wtórnik 1,625 V) - trzy warianty wyjścia, wykresy do pracy w stylu LTspice:
   A - bez niczego (samo wyjście wzmacniacza)
   B - same pojemności: C19 10 uF i C29 100 nF bezpośrednio na wyjściu
   C - rezystor i pojemności (płytka): R33 1 Ohm szeregowo z C19 10 uF, C29 100 nF na wyjściu
1) zapas fazy: wzmocnienie pętli T = -V(out)/V(inm), źródło wstrzykujące Vt między wyjściem a wejściem odwracającym
2) odpowiedź na skok obciążenia 3 mA (prąd Rg jednego kanału przy G10)
Użycie (z Symulacje/): python runs/vmid_abc.py [run|shot|all]
"""
import os, re, sys, shutil, subprocess
SIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(SIM, 'runs', 'vmid_abc')
OUT = os.path.join(SIM, "plot's", 'VMID_bufor')
LT = r'C:\Users\polus\AppData\Local\Programs\ADI\LTspice\LTspice.exe'
INI = r'C:\Users\polus\AppData\Roaming\LTspice.ini'
LIB = os.path.join(SIM, 'sboc018c', 'OPA354-PSpiceFiles', 'SCHEMATIC1', 'TransientSimulation', 'OPA354.lib')

COMMON = f'''.include "{LIB}"
.step param v list 1 2 3
.param c19=if(v==1,1e-18,10u) c29=if(v==1,1e-18,100n) r33=if(v==3,1,1u)
V5 vp 0 5
Vin inp 0 1.625
X1 inp inm vp 0 out OPA354
R33 out n19 {{r33}}
C19 n19 0 {{c19}}
C29 out 0 {{c29}}
.options noopiter gminsteps=0 abstol=1e-10 reltol=0.003 vntol=1e-5
.nodeset V(out)=1.625 V(inm)=1.625 V(n19)=1.625
'''
NETS = {
    'vmid_ABC_petla': '* VMID: wzmocnienie petli A/B/C\n' + COMMON +
        'Vt inm out AC 1\nIload out 0 0\n.ac dec 100 10 1G\n.end\n',
    'vmid_ABC_skok': '* VMID: skok obciazenia 3 mA A/B/C\n' + COMMON +
        'Vt inm out 0\nIload out 0 PULSE(0 3m 5u 10n 10n 5u 20u)\n.tran 0 15u 0 2n\n.end\n',
}
PLT = {
    'vmid_ABC_petla': ['[AC Analysis]', '{', '   Npanes: 1', '   {',
        '      traces: 1 {524290,0,"-V(out)/V(inm)"}',
        "      X: ('M',0,10,0,1e+09)",
        "      Y[0]: (' ',0,0.001,20,10000000)",
        "      Y[1]: (' ',0,-180,30,0)",
        '      Log: 1 2 0', '      PltMag: 1', '      PltPhi: 1 0', '   }', '}'],
    'vmid_ABC_skok': ['[Transient Analysis]', '{', '   Npanes: 2', '   Active Pane: 1', '   {',
        '      traces: 1 {524290,0,"V(out)-1.626015"}',
        "      X: ('\xb5',0,4e-06,1e-06,1.2e-05)",
        "      Y[0]: ('m',0,-0.003,0.001,0.003)",
        "      Y[1]: ('m',0,1e+308,0.01,-1e+308)",
        "      Volts: ('m',0,0,0,-0.003,0.001,0.003)",
        '      Log: 0 0 0', '   },', '   {',
        '      traces: 1 {34603011,0,"I(Iload)"}',
        "      X: ('\xb5',0,4e-06,1e-06,1.2e-05)",
        "      Y[0]: ('m',0,0,0.0005,0.0035)",
        "      Y[1]: ('m',0,1e+308,0.01,-1e+308)",
        "      Amps: ('m',0,0,0,0,0.0005,0.0035)",
        '      Log: 0 0 0', '   }', '}'],
}


def run():
    os.makedirs(WORK, exist_ok=True)
    subprocess.run('taskkill /IM LTspice.exe /F', shell=True, capture_output=True)
    for name, net in NETS.items():
        cir = os.path.join(WORK, name + '.cir')
        open(cir, 'w', encoding='latin1').write(net)
        open(os.path.join(WORK, name + '.plt'), 'w', encoding='latin1', newline='\r\n').write('\n'.join(PLT[name]) + '\n')
        for e in ('.raw', '.log'):
            p = os.path.join(WORK, name + e)
            if os.path.exists(p): os.remove(p)
        subprocess.run([LT, '-b', cir], timeout=900)
        print(name, 'ok' if os.path.exists(os.path.join(WORK, name + '.raw')) else 'NO RAW')


def shot():
    from PIL import Image
    bak = INI + '.bak_vmid'
    shutil.copy(INI, bak)
    try:
        t = open(INI, encoding='latin1').read()
        for k, v in (('WaveColor0', 16777215), ('WaveColor1', 0), ('WaveColor2', 12582912), ('WaveColor3', 255),
                     ('WaveColor4', 32768), ('Grid', 12632256), ('DataPenWidth', 2), ('grid', 'true'),
                     ('InActiveAxis', 0), ('WaveformViewerFontSize', 14)):
            t = re.sub(r'^%s=.*$' % k, '%s=%s' % (k, v), t, flags=re.M)
        open(INI, 'w', encoding='latin1', newline='').write(t)
        os.makedirs(OUT, exist_ok=True)
        for name in NETS:
            png = os.path.join(OUT, name + '.png')
            subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(SIM, 'runs', 'ltshot.ps1'),
                            '-raw', os.path.join(WORK, name + '.raw'), '-png', png], timeout=120)
            im = Image.open(png); w, h = im.size
            im.crop((12, 140, w - 12, h - 52)).save(png)
            print(png)
    finally:
        shutil.copy(bak, INI); os.remove(bak)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('run', 'all'): run()
    if what in ('shot', 'all'): shot()
