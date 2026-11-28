import sys; sys.path.insert(0,'runs')
from final_build import *
import final_build as fb
VD='.param Vdac=if(kAC>0.5,0.715,1.576)'
SIG=('if({sig}==1, 2*sin(2*pi*1k*time), if({sig}==2, 40*sin(2*pi*1Meg*time), if({sig}==3, 40*tanh(350*sin(2*pi*1k*time)), '
     'if({sig}==4, 2.5+2.5*tanh(350*sin(2*pi*100k*time)), 12+sin(2*pi*10k*time)))))')
def f1(name='Analog Front End_final_1_signals.asc', sig=1, kac=0):
    make(name, ['.param sig=%d kAC=%d'%(sig,kac),
      '.param Rdac=511k', VD,
      '.param Rg=table(sig, 1,52.3, 2,1G, 3,1G, 4,110, 5,if(kAC>0.5,52.3,499))',
      '.param tstop=table(sig, 1,3m, 2,5u, 3,2m, 4,30u, 5,300u)',
      '.param Vsig=0',
      '.tran 0 {tstop} 0 {tstop/20000}',
      '.meas TRAN vo_max MAX V(v_out)\n.meas TRAN vo_min MIN V(v_out)\n.meas TRAN vo_avg AVG V(v_out)\n.meas TRAN vo_pp PARAM vo_max-vo_min\n.meas TRAN vin_pp PP V(in)'],
      'FINAL 1 - OUTPUT FOR EXAMPLE INPUT SIGNALS (transient).   Set  sig = 1..5  and  kAC = 0 (DC coupling) or 1 (AC coupling), then Run.\n'
      'Plot V(in) (the BNC input) and V(v_out) (the ADC pin). Gain and stop time are picked automatically from sig:\n'
      '  sig=1  sine 1 kHz, 2 V amplitude            G=20   (small signal, highest gain)\n'
      '  sig=2  sine 1 MHz, 40 V amplitude           G=1    (top of the band, large signal)\n'
      '  sig=3  square 1 kHz, +-40 V, 1 us edges     G=1    (shows the divider compensation: flat top = OK)\n'
      '  sig=4  logic square 100 kHz, 0..5 V         G=10   (signal with a DC part: DC mode keeps it, AC mode removes it)\n'
      '  sig=5  12 V DC + 1 V sine 10 kHz (ripple)   G=3 in DC mode, G=20 in AC mode  (AC mode removes the 12 V, so more gain can be used)\n'
      'All sources start at their mean value, so the AC-coupling capacitor is already charged (no 0.5 s settling to wait for).\n'
      'Rdac/Vdac = DAC offset trim (see FINAL 3). The BAT54S clamp is not modelled: above 3.3 V the real pin is clamped.')
    return name
def f2(name='Analog Front End_final_2_AC_response.asc'):
    make(name, ['.param sig=0 Vsig=0', '.param Rdac=511k', VD,
      '.step param Rg list 1G 499 110 52.3',
      '.step param kAC list 0 1',
      '.ac dec 100 0.1 50Meg',
      '.meas AC gmid FIND mag(V(v_out)) AT 1k\n.meas AC g10Hz FIND mag(V(v_out)) AT 10\n.meas AC g100k FIND mag(V(v_out)) AT 100k\n.meas AC g1M FIND mag(V(v_out)) AT 1Meg\n.meas AC f3db WHEN mag(V(v_out))=gmid/sqrt(2) FALL=1\n.meas AC f3db_low WHEN mag(V(v_out))=gmid/sqrt(2) RISE=1'],
      'FINAL 2 - FREQUENCY RESPONSE, all four gains, DC and AC coupling (8 curves in one run).\n'
      'Run, then plot V(v_out). Right-click the plot > Select Steps to show only some curves.\n'
      'Steps: Rg = 52.3 / 110 / 499 / 1G  ->  G = 20.12 / 10.09 / 3.004 / 1;  kAC = 0 DC coupling, 1 AC coupling.\n'
      'Results per step: View > SPICE Error Log (gmid, g1M, f3db, f3db_low). f3db_low exists only in AC mode (about 1.6 Hz).')
    return name
def f3(name='Analog Front End_final_3_offset_trim.asc'):
    make(name, ['.param sig=1 Vsig=0', '.step param trim list 0 1', '.step param kAC list 0 1',
      '.param Rdac=if(trim>0.5,511k,1G)', VD, '.param Rg=52.3',
      '.tran 0 3m 0 150n',
      '.meas TRAN vo_avg AVG V(v_out)\n.meas TRAN vo_max MAX V(v_out)\n.meas TRAN vo_min MIN V(v_out)\n.meas TRAN vn_avg AVG V(n)\n.meas TRAN zero_err_mV PARAM (vo_avg-1.65)*1000\n.meas TRAN zero_err_LSB PARAM (vo_avg-1.65)/0.00080566'],
      'FINAL 3 - OFFSET AT NODE N AND ITS CORRECTION WITH THE DAC.   Input: sine 1 kHz, 2 V amplitude, G = 20.\n'
      'trim = 0 : no trim resistor (Rdac = 1G)  = "before".     trim = 1 : Rdac = 511k from the DAC voltage Vdac to node N  = "after".\n'
      'kAC = 0 DC coupling, 1 AC coupling.  4 curves: plot V(v_out). The zero line should be 1.65 V (ADC mid-scale).\n'
      'Vdac (a voltage source standing in for the STM32 DAC, PA4): 1.576 V in DC mode, 0.715 V in AC mode.\n'
      'Results: View > SPICE Error Log -> vo_avg, zero_err_mV, zero_err_LSB for each step.\n'
      'The BAT54S clamp is not modelled: in the "before / AC" curve the real ADC pin would be clipped at about 3.3 V.')
    return name
_base=fb.base
def base_sig(expr):
    def b():
        return _base().replace('SYMATTR Value V={Vsig}','SYMATTR Value V='+expr)
    return b
def build_all():
    fb.base=base_sig(SIG); f1(); f3()
    fb.base=base_sig('0'); f2()
if __name__=='__main__':
    build_all()
    for n in ('Analog Front End_final_2_AC_response.asc','Analog Front End_final_3_offset_trim.asc'):
        L=run(n,timeout=1500); i=L.find('Measurement'); print(n); print(L[i:i+3000] if i>=0 else L[-1500:])
