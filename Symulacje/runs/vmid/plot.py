import sys, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from spicelib import RawRead
D=sys.argv[1]
lab={'A':'A: C19 bezpośrednio na wyjściu','B':'B: R33 1 Ω + C19','C':'C: R33 + C19 + C29 (płytka)'}
col={'A':'#d62728','B':'#2ca02c','C':'#1f77b4'}
fig,(a1,a2)=plt.subplots(2,1,figsize=(8,6.5),sharex=True)
for v in 'ABC':
    r=RawRead('loop_%s.raw'%v); f=np.real(r.get_trace('frequency').get_wave())
    T=-r.get_trace('V(out)').get_wave()/r.get_trace('V(inm)').get_wave()
    m=20*np.log10(np.abs(T)); ph=np.degrees(np.unwrap(np.angle(T)))
    if ph[0]>90: ph-=360
    k=np.where((m[:-1]>=0)&(m[1:]<0))[0][0]
    pm=180+ph[k]
    a1.semilogx(f,m,color=col[v],label=lab[v]); a2.semilogx(f,ph,color=col[v])
    a1.plot(f[k],0,'o',color=col[v]); a2.plot(f[k],ph[k],'o',color=col[v])
    a2.annotate('zapas fazy %.0f°'%pm,(f[k],ph[k]),textcoords='offset points',xytext=(8,6 if v=='A' else -14),color=col[v],fontsize=9)
a1.axhline(0,color='k',lw=0.8); a2.axhline(-180,color='k',lw=0.8,ls='--')
a2.text(12,-175,'−180° = oscylacje',fontsize=9)
for a in (a1,a2): a.axvline(15.9e3,color='gray',ls=':'); a.grid(True,which='both',alpha=0.3)
a1.text(17e3,110,'f_z = 16 kHz',color='gray',fontsize=9)
a1.set_ylabel('Wzmocnienie pętli [dB]'); a2.set_ylabel('Faza pętli [°]'); a2.set_xlabel('Częstotliwość [Hz]')
a1.set_ylim(-60,140); a2.set_ylim(-200,0); a1.legend(loc='lower left',fontsize=9); a1.set_xlim(10,1e9)
fig.tight_layout(); fig.savefig(D+'/vmid_zapas_fazy.png',dpi=200)
fig,ax=plt.subplots(figsize=(8,3.8))
for v in 'ABC':
    s=RawRead('step_%s.raw'%v); t=np.abs(s.get_trace('time').get_wave()); y=s.get_trace('V(out)').get_wave()
    w=(t>4.5e-6)&(t<11e-6); ax.plot((t[w]-5e-6)*1e6,(y[w]-1.625)*1e3,color=col[v],label=lab[v])
ax.set_xlabel('Czas od skoku prądu 3 mA [µs]'); ax.set_ylabel('V_MID − 1,625 V [mV]'); ax.grid(alpha=0.3); ax.legend(fontsize=9)
fig.tight_layout(); fig.savefig(D+'/vmid_skok_obciazenia.png',dpi=200)
