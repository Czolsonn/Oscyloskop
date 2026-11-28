import sys; sys.path.insert(0,'runs')
from final_build import *

def col(blk, sec):
    s = blk.split('Measurement: ' + sec)[1].split('Measurement:')[0]
    return [float(x.split()[1]) for x in s.strip().splitlines() if x.strip() and x.split()[0].isdigit()]

for kac, pts in ((0, (1.5, 1.75)), (1, (0.6, 0.9))):
    make('zz_f.asc', ['.param kAC=%d Rdac=511k Vsig=0' % kac, '.step param Rg list 1G 499 110 52.3',
                      '.step param Vdac list %g %g %g' % (pts[0]-0.01, pts[0], pts[1]),
                      '.dc V1 0 1u 1u', '.meas DC vout FIND V(v_out) AT 0', '.meas DC vn FIND V(n) AT 0',
                      '.meas DC vr FIND V(vref) AT 0'], 'x')
    L = run('zz_f.asc')
    blk = L[L.index('Measurement: vout'):]
    v = col(blk, 'vout'); n = col(blk, 'vn'); r = col(blk, 'vr')
    print('kAC', kac, len(v), 'vref', r[0])
    v = v[-8:]; n = n[-8:]
    for g, name in enumerate(('20', '10', '3', '1')):
        a, b = v[g], v[g + 4]
        x = pts[0] + (1.65 - a) * (pts[1] - pts[0]) / (b - a)
        na, nb = n[g], n[g + 4]
        print(' G', name, 'Vdac for Vout=1.65: %.4f' % x, ' dVout/dVdac %.4f' % ((b - a) / (pts[1] - pts[0])),
              ' V_N there %.5f' % (na + (nb - na) * (x - pts[0]) / (pts[1] - pts[0])))
