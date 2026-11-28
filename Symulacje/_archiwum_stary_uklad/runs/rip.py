import sys; sys.path.insert(0,'runs')
from lt import *
d=rd('Analog Front End_supply.asc')
d=d.replace('PULSE(0 5 0.5m 1u 1u 0.4m 1m 100)','0').replace('.ac dec 50 1 10Meg','.ac dec 50 0.1 10Meg')
d=d.replace('.meas AC lsb_10Hz','.meas AC lsb_1Hz FIND mag(V(code)) AT 1'+chr(92)+'n.meas AC lsb_3Hz FIND mag(V(code)) AT 3'+chr(92)+'n.meas AC lsb_10Hz')
for rg in ('52.3','1G'):
  for r1a,r1,cb in (('5.23k','52.3k','10u'),('499','57.6k','100u'),('499','57.6k','47u')):
    e=d.replace('SYMATTR Value 52.3k','SYMATTR Value '+r1).replace('SYMATTR Value 5.23k','SYMATTR Value '+r1a).replace('Cbias=10u','Cbias='+cb).replace('Rg=52.3','Rg='+rg)
    wr('zz_shelf.asc',e)
    L=run('zz_shelf.asc'); m=meas(L); print(rg,r1a,r1,cb,{k:round(v,3) for k,v in m.items() if k.startswith('lsb')})
