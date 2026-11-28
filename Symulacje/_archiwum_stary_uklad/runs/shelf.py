import sys; sys.path.insert(0,'runs')
from lt import *
d=rd('Analog Front End_supply.asc')
d=d.replace('SYMATTR Value2 AC 0','SYMATTR Value2 AC 1').replace('kRail=1 ','kRail=0 ')
d=d.replace('PULSE(0 5 0.5m 1u 1u 0.4m 1m 100)','0')
d=d.replace('.ac dec 50 1 10Meg','.ac dec 20 10m 100k')
i=d.index('TEXT -304 800'); j=d.index('TEXT -304 1048')
m=['.meas AC g10m FIND mag(V(v_out)) AT 10m','.meas AC g1 FIND mag(V(v_out)) AT 1','.meas AC g10 FIND mag(V(v_out)) AT 10','.meas AC g100 FIND mag(V(v_out)) AT 100','.meas AC g1k FIND mag(V(v_out)) AT 1k']
d=d[:i]+'TEXT -304 800 Left 2 !'+(chr(92)+'n').join(m)+'\r\n'+d[j:]
for r1a,r1,cb in (('5.23k','52.3k','10u'),('5.23k','52.3k','1p'),('499','57.6k','100u')):
    e=d.replace('SYMATTR Value 52.3k','SYMATTR Value '+r1).replace('SYMATTR Value 5.23k','SYMATTR Value '+r1a).replace('Cbias=10u','Cbias='+cb)
    wr('zz_shelf.asc',e)
    L=run('zz_shelf.asc'); print(r1a,r1,cb,meas(L))
