import sys, subprocess, os, re
sys.path.insert(0,'runs')
from lt import *
from opa_gain import variant, vals
N=chr(92)+'n'
RG={2:1000.0,5:249.0,10:110.0}
def build(gsel, cf):
    txt=variant('1G','ac')   # base AC netlist template, R9 (Rg) = 1G
    wr('zz_m.asc',txt)
    subprocess.run('taskkill /IM LTspice.exe /F',shell=True,capture_output=True)
    for e in ('.net','.log','.raw'):
        p=os.path.join(SIM,'zz_m'+e)
        if os.path.exists(p): os.remove(p)
    subprocess.run([LT,'-netlist',os.path.join(SIM,'zz_m.asc')],timeout=120)
    p=os.path.join(SIM,'zz_m.net'); n=open(p,encoding='latin1').read()
    n=n.replace('XU2 inm bufo 5+ 0 out5 LMH6642','XU2 bufo inm 5+ 0 out5 OPA354')
    n=re.sub(r'^C8 out5 inm 3\.7p','C8 out5 inm %s'%cf,n,flags=re.M)
    add=['* TMUX1104 model: selected leg Rg+2ohm, off legs Rg + 6pF, drain 35pF']
    for g,r in RG.items():
        if g==gsel: add.append(f'Rg{g} inm sw{g} {r}\nRon{g} sw{g} vref 2')
        else: add.append(f'Rg{g} inm sw{g} {r}\nCoff{g} sw{g} vref 6p')
    add.append('Cs4 inm_dummy vref 6p\nCd vref 0 35p')
    n=n.replace('.backanno','\n'.join(add)+'\n.backanno')
    open(p,'w',encoding='latin1').write(n)
    subprocess.run([LT,'-b',p],timeout=600)
    b=open(os.path.join(SIM,'zz_m.log'),'rb').read()
    return (b.decode('utf-16',errors='ignore') if b[1:2]==b'\x00' else b.decode('latin1')).replace('\r','')
if __name__=="__main__":
  for g in (1,2,5,10):
      for cf in ('3.7p','10p','15p','22p'):
          m=vals(build(g,cf))
          e=lambda k:(10**((m[k]-m['gmid'])/20)-1)*100
          print(f'G={g:2d} Cf={cf:5s} gain1k={10**(m["gmid"]/20)/0.02808:6.3f} err100k={e("g100k"):+.2f}% err1M={e("g1m"):+.2f}% peak_out5={m["pk"]-m["a1k"]:+.1f}dB')
