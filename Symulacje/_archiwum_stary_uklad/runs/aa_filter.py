import sys, subprocess, os, re
sys.path.insert(0,'runs')
from lt import *
import mux_pga as M
from opa_gain import vals
M.RG={2:499.0,5:124.0,10:54.9}
N=chr(92)+'n'
def build(gsel, filt, ra='1.62k', c1='30p', c2='22p', cf='22p'):
    txt=M.variant('1G','ac')
    txt=txt.replace('.ac dec 100 100 300Meg','.ac dec 100 1k 100Meg')
    i=txt.index('!.meas AC gmid'); j=txt.index('\r\n',i)
    m=N.join(['.meas AC gmid FIND mag(V(v_out)) AT 1k','.meas AC g500k FIND mag(V(v_out)) AT 500k','.meas AC g1M FIND mag(V(v_out)) AT 1Meg',
              '.meas AC g2M FIND mag(V(v_out)) AT 2Meg','.meas AC g4M FIND mag(V(v_out)) AT 4Meg','.meas AC g7M FIND mag(V(v_out)) AT 7Meg',
              '.meas AC f3db WHEN mag(V(v_out))=gmid/sqrt(2) FALL=1','.meas AC pk MAX mag(V(v_out))'])
    txt=txt[:i]+'!'+m+txt[j:]
    wr('zz_a.asc',txt)
    subprocess.run('taskkill /IM LTspice.exe /F',shell=True,capture_output=True)
    for e in ('.net','.log','.raw'):
        p=os.path.join(SIM,'zz_a'+e)
        if os.path.exists(p): os.remove(p)
    subprocess.run([LT,'-netlist',os.path.join(SIM,'zz_a.asc')],timeout=120)
    p=os.path.join(SIM,'zz_a.net'); n=open(p,encoding='latin1').read()
    n=n.replace('XU2 inm bufo 5+ 0 out5 LMH6642','XU2 bufo inm 5+ 0 out5 OPA354')
    n=re.sub(r'^C8 out5 inm 3\.7p','C8 out5 inm %s'%cf,n,flags=re.M)
    n=re.sub(r'^R6 out5 inm 1k','R6 out5 inm 499',n,flags=re.M)
    add=[]
    for g,r in M.RG.items():
        add.append(f'Rg{g} inm sw{g} {r}\n'+(f'Ron{g} sw{g} vref 2' if g==gsel else f'Coff{g} sw{g} vref 6p'))
    add.append('Cd vref 0 35p')
    if filt:
        assert re.search(r'^R10 V_out out5 47',n,flags=re.M)
        n=re.sub(r'^R10 V_out out5 47','R10 V_out fo 47',n,flags=re.M)
        add.append(f'Rsa out5 sk1 {ra}\nRsb sk1 skp {ra}\nCsa sk1 fo {c1}\nCsb skp 0 {c2}\nXU9 skp fo v33 0 fo OPA354\nCu9 v33 0 100n')
    n=n.replace('.backanno','\n'.join(add)+'\n.backanno'); open(p,'w',encoding='latin1').write(n)
    subprocess.run([LT,'-b',p],timeout=600)
    b=open(os.path.join(SIM,'zz_a.log'),'rb').read()
    return (b.decode('utf-16',errors='ignore') if b[1:2]==b'\x00' else b.decode('latin1')).replace('\r','')
if __name__=='__main__':
    for filt in (0,1):
        for g in (1,10):
            L=build(g,filt); m=vals(L)
            f3=re.search(r'f3db: .*?=\s*([-\d.eE+]+)',L)
            pc=lambda k:(10**((m[k]-m['gmid'])/20)-1)*100
            db=lambda k:m[k]-m['gmid']
            print(f"{'filtr' if filt else 'bez  '} G={g:2d} 500k {pc('g500k'):+.2f}%  1M {pc('g1m'):+.2f}%  2M {db('g2m'):+.2f}dB  4M {db('g4m'):+.2f}dB  7M {db('g7m'):+.2f}dB  f3dB {float(f3.group(1))/1e6 if f3 else 0:.2f}MHz  peak {m['pk']-m['gmid']:+.2f}dB")
