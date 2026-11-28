"""SIM 3: signals at the edge of the ADC range at 1 MHz (sine, square) + square 100 kHz, FFT of the ADC pin."""
import sys, re
sys.path.insert(0, 'runs')
from lt import *
N = chr(92) + 'n'
d = rd('Analog Front End.asc')
d = '\n'.join(l for l in d.split('\n') if not l.startswith('TEXT') or '!.meas' not in l)
VIN = ('if(sig==1, 32*sin(2*pi*1Meg*time), if(sig==2, 32*tanh(100*sin(2*pi*1Meg*time)),'
       ' if(sig==3, 3.3*tanh(100*sin(2*pi*1Meg*time)), 32*tanh(100*sin(2*pi*100k*time)))))')
d = d.replace('SYMBOL voltage 0 160 R0', 'SYMBOL bv 0 160 R0')
d = re.sub(r'SYMATTR InstName V1\nSYMATTR Value SINE\(0 40 50k\)\nSYMATTR Value2 AC 1\nSYMATTR SpiceLine Rser=50 Cpar=100p',
           lambda m: 'SYMATTR InstName B1\nSYMATTR Value V=' + VIN, d)
assert 'V=if(sig' in d
d = d.replace('!.ac dec 100 10 50Meg', '!.tran 0 {tstop} 0 {tstop/20000}')
d = d.replace('!.param gsel=0 kAC=0', '!' + N.join([
    '.step param sig list 1 2 3 4',
    '.param gsel=table(sig, 1,0, 2,0, 3,3, 4,0)',
    '.param kAC=0',
    '.param tstop=table(sig, 1,12u, 2,12u, 3,12u, 4,30u)']))
d = d.rstrip('\n') + '\nTEXT -304 600 Left 2 !' + N.join([
    '.meas TRAN vo_max MAX V(v_out) FROM 2u', '.meas TRAN vo_min MIN V(v_out) FROM 2u',
    '.meas TRAN vo_pp PARAM vo_max-vo_min']) + '\n'
d = d.rstrip('\n') + '\nTEXT -304 900 Left 2 ;' + N.join([
    'SIM 3 - EDGE OF THE ADC RANGE AT 1 MHz (transient). Plot V(n001) = input and V(v_out) = ADC pin.',
    '  sig=1  sine 1 MHz, 32 V amplitude (full scale at G1)',
    '  sig=2  square 1 MHz, +-32 V, edges about 3 ns, G1',
    '  sig=3  square 1 MHz, +-3.3 V, G10 (full scale at G10)',
    '  sig=4  square 100 kHz, +-32 V, G1 (shape of one edge after the filter)',
    'FFT of V(v_out): View -> FFT, use the last 10 us.']) + '\n'
wr('Analog Front End_v2_3_1MHz.asc', d)
L = run('Analog Front End_v2_3_1MHz.asc', timeout=1800)
print('\n'.join(l for l in L.split('\n') if re.match(r'\s*\d+\s', l) or 'Measurement' in l or 'rror' in l))
