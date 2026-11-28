import sys; sys.path.insert(0,'runs')
from final_files import *
fb.base=lambda: base_sig('0')().replace('SYMATTR InstName C5\nSYMATTR Value 27p','SYMATTR InstName C5\nSYMATTR Value {C5}')
make('zz_f.asc',['.param sig=0 Vsig=0 kAC=0 Rg=1G','.param Rdac=511k',VD,'.step param C5 list 30p 31p 32p 33p 34p 35p',
  '.ac dec 50 10 10Meg','.meas AC gmid FIND mag(V(v_out)) AT 1k','.meas AC g20k FIND mag(V(v_out)) AT 20k','.meas AC g100k FIND mag(V(v_out)) AT 100k','.meas AC g1M FIND mag(V(v_out)) AT 1Meg'],'x')
L=run('zz_f.asc'); print(L[L.find('Measurement'):][:1800])
