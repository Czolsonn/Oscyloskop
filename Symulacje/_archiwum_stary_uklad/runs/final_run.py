import sys, os, shutil, numpy as np; sys.path.insert(0,'runs')
from final_files import *
from spicelib import RawRead
OUT=os.path.join(SIM,"plot's","Final"); DAT=os.path.join(OUT,'data')
build_all()
def raw(n): return RawRead(os.path.join(SIM,n[:-4]+'.raw'),verbose=False)
logs={}
# ---- 2: AC
n='Analog Front End_final_2_AC_response.asc'; L=run(n); logs['2']=L
shutil.copy(os.path.join(SIM,n[:-4]+'.log'),os.path.join(DAT,'final_2_AC_response.log'))
r=raw(n); f=np.real(r.get_trace('frequency').get_wave(0)); cols=[f]; hdr=['f_Hz']
steps=r.get_steps(); print('AC steps',r.steps)
for i,st in enumerate(steps):
    v=r.get_trace('V(v_out)').get_wave(st); cols.append(20*np.log10(np.abs(v))); cols.append(np.degrees(np.unwrap(np.angle(v))))
    tag='Rg%s_kAC%d'%(('%g'%r.steps[i]['rg']),int(r.steps[i]['kac'])); hdr+=['dB_'+tag,'deg_'+tag]
np.savetxt(os.path.join(DAT,'final_2_AC_response.csv'),np.column_stack(cols),delimiter=',',header=','.join(hdr),comments='',fmt='%.6g')
# ---- 3: offset trim
n='Analog Front End_final_3_offset_trim.asc'; L=run(n); logs['3']=L
shutil.copy(os.path.join(SIM,n[:-4]+'.log'),os.path.join(DAT,'final_3_offset_trim.log'))
r=raw(n); print('trim steps',r.steps)
tt=np.linspace(0,3e-3,3001); cols=[tt]; hdr=['t_s']
for i,st in enumerate(r.get_steps()):
    t=np.abs(r.get_trace('time').get_wave(st))
    for tr in ('V(v_out)','V(n)','V(in)') if False else ('V(v_out)','V(n)'):
        cols.append(np.interp(tt,t,r.get_trace(tr).get_wave(st))); hdr.append('%s_trim%d_kAC%d'%(tr[2:-1],int(r.steps[i]['trim']),int(r.steps[i]['kac'])))
np.savetxt(os.path.join(DAT,'final_3_offset_trim.csv'),np.column_stack(cols),delimiter=',',header=','.join(hdr),comments='',fmt='%.6g')
# ---- 1: signals
TS={1:3e-3,2:5e-6,3:2e-3,4:30e-6,5:300e-6}
rows=[]
fb.base=base_sig(SIG)
for sig in range(1,6):
    tt=np.linspace(0,TS[sig],4001); cols=[tt]; hdr=['t_s']
    for kac in (0,1):
        f1('zz_f.asc',sig,kac); L=run('zz_f.asc',timeout=1500); m=meas(L)
        r=raw('zz_f.asc'); names=r.get_trace_names()
        innode=[x for x in names if x.lower() in ('v(n003)','v(in)')]
        t=np.abs(r.get_trace('time').get_wave(0))
        if kac==0:
            # input = V1+ node; find by name of B1 node p001? use I/O: take trace with largest swing among V(n00x)
            pass
        for tr in ('V(in)','V(v_out)','V(n)'):
            cols.append(np.interp(tt,t,r.get_trace(tr).get_wave(0))); hdr.append('%s_kAC%d'%(tr[2:-1],kac))
        rows.append((sig,kac,m)); print(sig,kac,m)
    np.savetxt(os.path.join(DAT,'final_1_sig%d.csv'%sig),np.column_stack(cols),delimiter=',',header=','.join(hdr),comments='',fmt='%.6g')
import json; json.dump(rows,open(os.path.join(DAT,'final_1_meas.json'),'w'),indent=1)
