import sys, subprocess, os, re
sys.path.insert(0, 'runs')
from lt import *

N = chr(92) + 'n'
d0 = rd('Analog Front End_final_2_AC_response.asc')


def variant(rg, analysis):
    d = d0

    def rep(a, b):
        nonlocal d
        assert d.count(a) == 1, (a, d.count(a))
        d = d.replace(a, b)

    rep('.step param Rg list 1G 499 110 52.3', '.param Rg=%s' % rg)
    rep('.step param kAC list 0 1', '.param kAC=0')
    i = d.index('!.meas AC gmid')
    j = d.index('\r\n', i)
    if analysis == 'ac':
        rep('.ac dec 100 0.1 50Meg', '.ac dec 100 100 300Meg')
        m = N.join(['.meas AC gmid FIND mag(V(v_out)) AT 1k', '.meas AC g100k FIND mag(V(v_out)) AT 100k',
                    '.meas AC g1M FIND mag(V(v_out)) AT 1Meg',
                    '.meas AC f3db WHEN mag(V(v_out))=gmid/sqrt(2) FALL=1', '.meas AC pk MAX mag(V(out5))',
                    '.meas AC a1k FIND mag(V(out5)) AT 1k'])
    else:
        rep('.ac dec 100 0.1 50Meg', '.noise V(v_out) V1 dec 50 10 300Meg')
        m = '.meas NOISE vn_rms INTEG V(onoise)'
    i = d.index('!.meas AC gmid')
    j = d.index('\r\n', i)
    return d[:i] + '!' + m + d[j:]


def runnet(txt, opa):
    subprocess.run('taskkill /IM LTspice.exe /F', shell=True, capture_output=True)
    wr('zz_o.asc', txt)
    for e in ('.net', '.log', '.raw'):
        p = os.path.join(SIM, 'zz_o' + e)
        if os.path.exists(p):
            os.remove(p)
    subprocess.run([LT, '-netlist', os.path.join(SIM, 'zz_o.asc')], timeout=120)
    p = os.path.join(SIM, 'zz_o.net')
    n = open(p, encoding='latin1').read()
    assert 'XU2 inm bufo 5+ 0 out5 LMH6642' in n
    if opa:
        n = n.replace('XU2 inm bufo 5+ 0 out5 LMH6642', 'XU2 bufo inm 5+ 0 out5 OPA354')
    open(p, 'w', encoding='latin1').write(n)
    subprocess.run([LT, '-b', p], timeout=600)
    b = open(os.path.join(SIM, 'zz_o.log'), 'rb').read()
    t = (b.decode('utf-16', errors='ignore') if b[1:2] == b'\x00' else b.decode('latin1')).replace('\r', '')
    return t, n


def vals(log):
    out = {}
    for line in log.split('\n'):
        m = re.match(r'^(\w+): .*?=\s*\(?([-\d.eE+]+)', line)
        if m:
            out[m.group(1).lower()] = float(m.group(2))
    return out


if __name__ == "__main__" and len(sys.argv) > 1:
    L, n = runnet(variant('1G', 'ac'), 0)
    print(n[-700:])
    print([l for l in L.split('\n') if ':' in l and 'Instance' not in l and 'Cpar' not in l][:30])
    sys.exit()

if __name__ == "__main__":
  for opa in (0, 1):
      for rg in ('1G', '110', '52.3'):
          L, _ = runnet(variant(rg, 'ac'), opa)
          m = vals(L)
          L2, _ = runnet(variant(rg, 'noise'), opa)
          mn = vals(L2)
          e = lambda k: (10 ** ((m[k] - m['gmid']) / 20) - 1) * 100
          print('OPA354' if opa else 'LMH6642', 'Rg', rg,
                'err100k %.2f%% err1M %.2f%% f3dB %.2f MHz peak %.1f dB' % (e('g100k'), e('g1m'), m.get('f3db', 0) / 1e6, m['pk'] - m['a1k']),
                'noise_rms', mn.get('vn_rms'))
