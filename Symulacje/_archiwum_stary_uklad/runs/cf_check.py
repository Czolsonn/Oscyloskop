import sys; sys.path.insert(0,'runs')
from lt import *
d=rd('Analog Front End_final_2_AC_response.asc')
def rep(a,b):
    global d
    assert d.count(a)==1,(a,d.count(a)); d=d.replace(a,b)
rep('SYMATTR InstName C8\r\nSYMATTR Value 3.7p','SYMATTR InstName C8\r\nSYMATTR Value {Cf}')
rep('SYMATTR InstName C9\r\nSYMATTR Value 2p','SYMATTR InstName C9\r\nSYMATTR Value {Cs}')
rep('.step param Rg list 1G 499 110 52.3','.param Rg=1G Cs=2p')
rep('.step param kAC list 0 1','.param kAC=0')
rep('.ac dec 100 0.1 50Meg','.ac dec 100 1k 300Meg')
i=d.index('!.meas AC gmid'); j=d.index('\r\n',i)
N=chr(92)+'n'
m=N.join(['.meas AC gmid FIND mag(V(v_out)) AT 1k','.meas AC g1M FIND mag(V(v_out)) AT 1Meg','.meas AC pk_adc MAX mag(V(v_out))','.meas AC pk_amp MAX mag(V(out5))','.meas AC f_pk WHEN mag(V(out5))=pk_amp','.meas AC amp1k FIND mag(V(out5)) AT 1k'])
d=d[:i]+'!'+m+d[j:]
d=d.replace('!.param sig=0 Vsig=0','!.param sig=0 Vsig=0'+N+'.step param Cf list 1f 3.6p',1)
for cs in ('2p','6p'):
    wr('zz_cf.asc',d.replace('Cs=2p','Cs='+cs))
    L=run('zz_cf.asc'); k=L.find('Measurement'); print('Cs',cs); print(L[k:k+1500].replace('\n\n','\n'))
