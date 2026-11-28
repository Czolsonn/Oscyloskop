import os, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from spicelib import RawRead
SIM = r'C:\Users\polus\OneDrive\Pulpit\Projekty\Oscyloskop\Symulacje'
OUT = os.path.join(SIM, "plot's", 'AFE_v2')
VREF, LSB = 3.25, 3.25 / 4096
r = RawRead(os.path.join(SIM, 'Analog Front End_v2_3_1MHz.raw'))
GAIN = {1: 0.04958, 2: 0.04958, 3: 0.48452, 4: 0.04958}   # input -> ADC at 1 kHz (SIM 1)
TIT = {1: 'sine 1 MHz, 32 V amplitude, G1', 2: 'square 1 MHz, +-32 V, G1',
       3: 'square 1 MHz, +-3.3 V, G10', 4: 'square 100 kHz, +-32 V, G1'}


def wave(s, name, t0, t1, n=2 ** 14):
    t = np.abs(r.get_trace('time').get_wave(s)); v = r.get_trace(name).get_wave(s)
    tu = np.linspace(t0, t1, n, endpoint=False)
    return tu, np.interp(tu, t, v)


def harm(s, name, f0):
    # 10 whole periods at the end of the run, rectangular window -> exact bins
    tstop = 12e-6 if f0 > 5e5 else 30e-6
    t, v = wave(s, name, tstop - 10 / f0, tstop)
    X = np.fft.rfft(v) / len(v) * 2
    f = np.fft.rfftfreq(len(v), t[1] - t[0])
    return {k: abs(X[np.argmin(abs(f - k * f0))]) for k in range(1, 16, 2)}


fig, axs = plt.subplots(2, 2, figsize=(12, 8)); axs = axs.flatten()
for s in range(4):
    sig = s + 1
    t1 = 12e-6 if sig < 4 else 30e-6
    t0 = t1 - (3e-6 if sig < 4 else 12e-6)
    t, vo = wave(s, 'V(v_out)', t0, t1); _, vi = wave(s, 'V(n001)', t0, t1)
    ideal = 1.625 + vi * GAIN[sig]
    ax = axs[s]
    ax.axhspan(0, VREF, color='#e8f2e8', zorder=0)
    ax.plot((t - t0) * 1e6, ideal, color='C3', lw=0.9, alpha=0.7, label='input x gain (ideal, no filter)')
    ax.plot((t - t0) * 1e6, vo, color='C0', lw=1.4, label='V(v_out), ADC pin')
    ax.set_ylim(-0.3, 3.6); ax.set_xlabel('time [us]'); ax.set_ylabel('ADC pin [V]')
    ax.set_title('sig=%d: %s   (ADC pin %.3f...%.3f V)' % (sig, TIT[sig], vo.min(), vo.max()), fontsize=9)
    ax.grid(alpha=0.3)
    if s == 0: ax.legend(fontsize=7, loc='lower left')
fig.suptitle('SIM 3: edge of the ADC range (green band = 0...3.25 V)', fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(os.path.join(OUT, 'SIM3_1MHz_time.png'), dpi=130); plt.close(fig)

# zoom of one edge (sig 4)
t, vo = wave(3, 'V(v_out)', 24.5e-6, 26.5e-6); _, vi = wave(3, 'V(n001)', 24.5e-6, 26.5e-6)
_, bu = wave(3, 'V(bufo)', 24.5e-6, 26.5e-6)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot((t - 24.5e-6) * 1e9, 1.625 + vi * 0.04958, 'C3', lw=0.9, label='input x gain (ideal)')
ax.plot((t - 24.5e-6) * 1e9, bu, 'C2', lw=1, label='V(bufo), PGA output (before the filter)')
ax.plot((t - 24.5e-6) * 1e9, vo, 'C0', lw=1.5, label='V(v_out), ADC pin')
ax.axhline(VREF, color='0.5', ls=':'); ax.axhline(0, color='0.5', ls=':')
ax.set_xlabel('time [ns]'); ax.set_ylabel('V'); ax.grid(alpha=0.3); ax.legend(fontsize=8)
ax.set_title('SIM 3, sig=4: one edge of the +-32 V square (G1)')
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'SIM3_edge_zoom.png'), dpi=130); plt.close(fig)

# harmonics table
print('sig f[MHz]  ideal[mV]  ADC[mV]  atten[dB]  ADC[LSB]   alias@3.47M  alias@5.47M')
rows = []
for s, f0 in ((1, 1e6), (2, 1e6), (3, 1e6), (3, 1e5)):
    hi = harm(s, 'V(n001)', f0); ho = harm(s, 'V(v_out)', f0)
    for k in (1, 3, 5, 7, 9, 11):
        fk = k * f0; idl = hi[k] * GAIN[s + 1]
        al = lambda fs: abs(fk - fs * round(fk / fs))
        if idl < 1e-4: continue
        print('%d  %5.1f  %9.1f  %8.2f  %8.1f  %9.1f   %9.2f    %9.2f' % (s + 1, fk / 1e6, idl * 1e3, ho[k] * 1e3,
              20 * np.log10(ho[k] / idl), ho[k] / LSB, al(3.47e6) / 1e6, al(5.47e6) / 1e6))
shutil.copy(os.path.join(SIM, 'Analog Front End_v2_3_1MHz.asc'), OUT)
