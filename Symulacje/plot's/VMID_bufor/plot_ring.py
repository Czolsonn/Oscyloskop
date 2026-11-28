import sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from spicelib import RawRead
D=sys.argv[1]
col={'A':'#d62728','B':'#2ca02c','C':'#1f77b4'}
lab={'A':'A: C19 bezpośrednio na wyjściu (zapas fazy 0°)','B':'B: R33 1 Ω + C19 (89°)','C':'C: R33 + C19 + C29, płytka (41°)'}
def get(v):
    s=RawRead('long_%s.raw'%v); t=np.abs(s.get_trace('time').get_wave()); y=s.get_trace('V(out)').get_wave()
    base=y[(t>3e-6)&(t<4.9e-6)].mean(); return (t-5e-6)*1e6,(y-base)*1e3
fig,(a1,a2)=plt.subplots(2,1,figsize=(8,6.5))
t,y=get('A'); w=t>-2; a1.plot(t[w],y[w],color=col['A'],label=lab['A'])
for v in 'BC':
    t,y=get(v); w=t>-2; a1.plot(t[w],y[w],color=col[v],label=lab[v],lw=1)
a1.set_title('Skok prądu obciążenia 3 mA w chwili 0 – widok 75 µs',fontsize=10)
a1.set_xlabel('Czas [µs]'); a1.set_ylabel('Zmiana V_MID [mV]'); a1.grid(alpha=0.3); a1.legend(fontsize=8,loc='lower right')
for v in 'BC':
    t,y=get(v); w=(t>-0.1)&(t<1.5); a2.plot(t[w]*1e3,y[w],color=col[v],label=lab[v])
t,y=get('A'); w=(t>-0.1)&(t<1.5); a2.plot(t[w]*1e3,y[w],color=col['A'],label=lab['A'])
a2.set_title('Pierwsze 1,5 µs po skoku (powiększenie)',fontsize=10)
a2.set_xlabel('Czas [ns]'); a2.set_ylabel('Zmiana V_MID [mV]'); a2.grid(alpha=0.3)
sec=a2.secondary_yaxis('right',functions=(lambda x:x/0.793,lambda x:x*0.793)); sec.set_ylabel('[LSB]')
sec1=a1.secondary_yaxis('right',functions=(lambda x:x/0.793,lambda x:x*0.793)); sec1.set_ylabel('[LSB]')
fig.tight_layout(); fig.savefig(D+'/vmid_dzwonienie.png',dpi=200)
for v in 'ABC':
    t,y=get(v); w=t>0; print(v,'min %.2f max %.2f mV'%(y[w].min(),y[w].max()), 'pp after 40us: %.3f mV'%(np.ptp(y[t>40])))
