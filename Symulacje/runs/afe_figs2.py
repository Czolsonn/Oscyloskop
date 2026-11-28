"""Rysunki do pracy, część 2 (te same narzędzia co afe_figs.py):
  Fig10 - kompensacja dzielnika: prostokąt 10 kHz, 24 V, trymer C5 = 5,6 / 15,6 / 25,6 pF (za mały / dobry / za duży)
  Fig11 - filtr antyaliasingowy Bessela sam: V(out5)/V(bufo) (wyjście PGA -> wyjście filtru), moduł i faza
Użycie (z Symulacje/):  python runs/afe_figs2.py [build|run|shot|all]
"""
import sys, os, re
sys.path.insert(0, 'runs')
from lt import *
from afe_figs import base, shot, white_ini, N

FIGS = ['Fig10_kompensacja_dzielnika', 'Fig11_filtr_Bessela']


def build():
    # --- Fig10: kompensacja dzielnika
    d = base()
    d = d.replace('SYMBOL voltage 0 160 R0', 'SYMBOL bv 0 160 R0')
    d = re.sub(r'SYMATTR InstName V1\nSYMATTR Value SINE\(0 40 50k\)\nSYMATTR Value2 AC 1\nSYMATTR SpiceLine Rser=50 Cpar=100p',
               lambda m: 'SYMATTR InstName B1\nSYMATTR Value V=24*tanh(30*sin(2*pi*10k*time))', d)
    assert 'InstName B1' in d
    d = d.replace('SYMATTR InstName C5\nSYMATTR Value 15.6p', 'SYMATTR InstName C5\nSYMATTR Value {ct}')
    assert 'Value {ct}' in d
    d = d.replace('!.ac dec 100 10 50Meg', '!.tran 0 210u 0 20n')
    d = d.replace('!.param gsel=0 kAC=0', '!.param gsel=0 kAC=0' + N + '.step param ct list 5.6p 15.6p 25.6p')
    wr(FIGS[0] + '.asc', d)
    s = ['[Transient Analysis]', '{', '   Npanes: 2', '   Active Pane: 1', '   {',
         '      traces: 1 {524290,0,"V(v_out)"}',
         "      X: ('\xb5',0,0.0001,1e-05,0.0002)",
         "      Y[0]: (' ',1,1.2,0.2,2.2)",
         "      Y[1]: ('m',0,1e+308,0.01,-1e+308)",
         "      Volts: (' ',1,0,1,1.2,0.2,2.2)",
         '      Log: 0 0 0', '   },', '   {',
         '      traces: 1 {524291,0,"V(in)"}',
         "      X: ('\xb5',0,0.0001,1e-05,0.0002)",
         "      Y[0]: (' ',0,-30,10,30)",
         "      Y[1]: ('m',0,1e+308,0.01,-1e+308)",
         "      Volts: (' ',0,0,0,-30,10,30)",
         '      Log: 0 0 0', '   }', '}']
    open(os.path.join(SIM, FIGS[0] + '.plt'), 'w', encoding='latin1', newline='\r\n').write('\n'.join(s) + '\n')

    # --- Fig11: filtr Bessela (sam): moduł i faza V(out5)/V(bufo)
    d = base()
    d = d.replace('!.ac dec 100 10 50Meg', '!.ac dec 200 10k 100Meg')
    wr(FIGS[1] + '.asc', d)
    s = ['[AC Analysis]', '{', '   Npanes: 1', '   {',
         '      traces: 1 {524290,0,"V(out5)/V(bufo)"}',
         "      X: ('M',0,10000,0,1e+08)",
         "      Y[0]: (' ',0,1e-05,10,1.2)",
         "      Y[1]: (' ',0,-180,30,0)",
         '      Log: 1 2 0', '      PltMag: 1', '      PltPhi: 1 0', '   }', '}']
    open(os.path.join(SIM, FIGS[1] + '.plt'), 'w', encoding='latin1', newline='\r\n').write('\n'.join(s) + '\n')


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('build', 'all'):
        build()
    if what in ('run', 'all'):
        for name in FIGS:
            L = run(name + '.asc', timeout=1800)
            print(name, 'ok' if os.path.exists(os.path.join(SIM, name + '.raw')) else 'NO RAW', [l for l in L.split('\n') if 'rror' in l][:3])
    if what in ('shot', 'all'):
        white_ini(True)
        try:
            for name in FIGS:
                print(shot(name))
        finally:
            white_ini(False)
