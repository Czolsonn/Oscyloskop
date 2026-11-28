import sys
sys.path.insert(0, 'runs')
from lt import *
N = chr(92) + 'n'
d = rd('Analog Front End.asc')
def rep(a, b, n=1):
    global d
    assert d.count(a) == n, (a, d.count(a))
    d = d.replace(a, b)
# 1. reference: VREF+ of the Nucleo = 3.25 V feeds the divider (R1) and the VMID divider (R2/R3)
rep('SYMATTR InstName V2\nSYMATTR Value 3.3', 'SYMATTR InstName V2\nSYMATTR Value 3.25')
rep('FLAG 656 32 v33', 'FLAG 656 32 vdda')
rep('FLAG 816 720 v33', 'FLAG 816 720 vdda')
# V4 (3.3 V) now supplies the filter op-amp U2 (Nucleo 3V3)
rep('FLAG 1120 -928 V+', 'FLAG 1120 -928 v33')
# 2. PhotoMOS LED from a 3.3 V GPIO: high = closed = DC coupling
rep('SYMATTR Value PULSE(0 5 0.5m 1u 1u 0.4m 1m 100)', 'SYMATTR Value {3.3*(1-kAC)}')
# 3. TMUX1104: VDD and EN to +5 V, A0/A1 from the 74HC595 (3.3 V logic)
add = ['FLAG 1712 576 5+', 'FLAG 1728 784 5+', 'FLAG 1664 784 a0', 'FLAG 1696 784 a1',
       'FLAG 1600 896 a0', 'FLAG 1600 976 0', 'FLAG 1696 896 a1', 'FLAG 1696 976 0',
       # 10 M from the op-amp input to VMID (AC coupling bias)
       'FLAG 1408 160 inp', 'FLAG 1312 192 inp', 'FLAG 1312 272 Vref']
i = d.index('SYMBOL ')
d = d[:i] + '\n'.join(add) + '\n' + d[i:]
sym = ['SYMBOL voltage 1600 880 R0', 'WINDOW 123 0 0 Left 0', 'WINDOW 39 0 0 Left 0',
       'SYMATTR InstName VA0', 'SYMATTR Value {3.3*(gsel-2*floor(gsel/2))}',
       'SYMBOL voltage 1696 880 R0', 'WINDOW 123 0 0 Left 0', 'WINDOW 39 0 0 Left 0',
       'SYMATTR InstName VA1', 'SYMATTR Value {3.3*floor(gsel/2)}',
       'SYMBOL res 1296 176 R0', 'SYMATTR InstName R10', 'SYMATTR Value 10Meg']
i = d.index('TEXT ')
d = d[:i] + '\n'.join(sym) + '\n' + d[i:]
# 4. VMID buffer output: 1 ohm in series with the 10 uF (R33 in KiCad)
rep('SYMATTR InstName C13\nSYMATTR Value 10\xb5\nSYMATTR SpiceLine Rser=0.02 Lser=1.5n',
    'SYMATTR InstName C13\nSYMATTR Value 10\xb5\nSYMATTR SpiceLine Rser=1.02 Lser=1.5n')
# 5. directives
rep('!.param Rg=1G', '!.param gsel=0 kAC=0')
rep('noopiter gminsteps=0\n', 'noopiter gminsteps=0 abstol=1e-10 reltol=0.003 vntol=1e-5\n')
rep('!.nodeset V(5+)=5 V(v33)=3.3 V(n)=1.65 V(bufo)=1.65 V(vref)=1.65 V(mid)=1.65 V(inm)=1.65 V(out5)=1.65 V(v_out)=1.65',
    '!.nodeset V(5+)=5 V(v33)=3.3 V(vdda)=3.25 V(n)=1.625 V(inp)=1.625 V(bufo)=1.625 V(vref)=1.625 V(mid)=1.625 V(out5)=1.625 V(v_out)=1.625')
note = N.join([';gsel = gain (TMUX1104 A1 A0 from the 74HC595):  0 = G1 (S1, open)   1 = G2 (S2, 499)   2 = G5 (S3, 124)   3 = G10 (S4, 54.9)',
               'kAC = coupling:  0 = DC (PhotoMOS closed, GPIO high)   1 = AC (PhotoMOS open, 10 nF + 10 M to VMID)',
               'vdda = VREF+ of the Nucleo (3.25 V) = ADC full scale;  v33 = 3V3 of the Nucleo (filter op-amp supply)'])
d = d.replace('TEXT 1176 -248 Left 2 !.param gsel=0 kAC=0', 'TEXT 1176 -248 Left 2 !.param gsel=0 kAC=0\nTEXT 1176 -200 Left 2 ' + note)
wr('Analog Front End.asc', d)
print('ok')
