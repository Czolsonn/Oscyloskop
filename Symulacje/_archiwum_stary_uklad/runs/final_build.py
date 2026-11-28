import sys; sys.path.insert(0,'runs')
from lt import *
NL=chr(92)+'n'
def base():
    d=rd('Analog Front End.asc')
    lines=d.replace('\r\n','\n').split('\n')
    out=[]; i=0
    # drop old TEXT directives
    lines=[l for l in lines if not l.startswith('TEXT ')]
    d='\n'.join(lines)
    def rep(a,b,n=1):
        nonlocal d
        assert d.count(a)==n,(a,d.count(a))
        d=d.replace(a,b)
    # V2 (3.3 V at the bias resistor) removed; V4 becomes the 3.3 V rail
    rep('SYMBOL voltage 656 96 R180\nWINDOW 0 39 53 Left 2\nWINDOW 3 24 16 Left 2\nWINDOW 123 0 0 Left 0\nWINDOW 39 0 0 Left 0\nSYMATTR InstName V2\nSYMATTR Value 3.3\n','')
    rep('FLAG 656 0 0\n','')
    rep('FLAG 656 80 v33\n','FLAG 656 -96 v33\nFLAG 720 48 0\n')
    rep('FLAG 1120 -928 V+\n','FLAG 1120 -928 v33\nFLAG 1280 -928 dac\nFLAG 1280 -848 0\nFLAG 944 48 dac\nFLAG 64 160 in\n')
    # filtered bias feed R1a + Cb
    rep('WIRE 1440 -80 1408 -80\n','WIRE 720 -16 656 -16\nWIRE 656 80 656 -16\nWIRE 944 160 944 128\nWIRE 1440 -80 1408 -80\n')
    rep('WIRE 1024 160 880 160\n','WIRE 944 160 880 160\nWIRE 1024 160 944 160\n')
    # input source: V1 (AC 1, 50 ohm) in series with behavioural signal source B1
    rep('FLAG 0 256 0\n','FLAG 0 336 0\n')
    rep('SYMATTR Value SINE(0 40 50k)','SYMATTR Value 0')
    rep('SYMATTR Value PULSE(0 5 0.5m 1u 1u 0.4m 1m 100)','SYMATTR Value {5*kAC}')
    rep('SYMATTR InstName R10\nSYMATTR Value 100','SYMATTR InstName R10\nSYMATTR Value 47')
    rep('SYMATTR InstName C5\nSYMATTR Value 27p','SYMATTR InstName C5\nSYMATTR Value 33.7p')
    add='''SYMBOL res 640 -112 R0
SYMATTR InstName R1a
SYMATTR Value 499
SYMBOL cap 704 -16 R0
SYMATTR InstName Cb
SYMATTR Value 100µ
SYMATTR SpiceLine Rser=0.02 Lser=1.5n
SYMBOL res 928 32 R0
SYMATTR InstName Rdac
SYMATTR Value {Rdac}
SYMBOL voltage 1280 -944 R0
WINDOW 123 0 0 Left 0
WINDOW 39 0 0 Left 0
SYMATTR InstName Vdac
SYMATTR Value {Vdac}
SYMBOL bv 0 240 R0
WINDOW 3 -330 150 Left 2
SYMATTR InstName B1
SYMATTR Value V={Vsig}
'''
    return d.rstrip('\n')+'\n'+add
COMMON=['.options plotwinsize=0 numdgt=15 noopiter gminsteps=0 abstol=1e-10 reltol=0.003 vntol=1e-5',
 '.nodeset V(5+)=5 V(v33)=3.3 V(n)=1.65 V(bufo)=1.65 V(vref)=1.65 V(mid)=1.65 V(inm)=1.65 V(out5)=1.65 V(v_out)=1.65']
def make(name, directives, comment):
    d=base(); y=440
    for t in COMMON+directives:
        d+='TEXT -304 %d Left 2 !%s\n'%(y,t.replace('\n',NL)); y+=40*(1+t.count('\n'))
    d+='TEXT -304 %d Left 2 ;%s\n'%(y+40,comment.replace('\n',NL))
    wr(name,d.replace('\n','\r\n'))
