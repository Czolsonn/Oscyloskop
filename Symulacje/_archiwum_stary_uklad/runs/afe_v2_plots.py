"""Plots SIM 1 (AC) and SIM 2 (signals) of the 4-channel front end into plot's/AFE_v2/."""
import os, shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from spicelib import RawRead

SIM = r'C:\Users\polus\OneDrive\Pulpit\Projekty\Oscyloskop\Symulacje'
OUT = os.path.join(SIM, "plot's", 'AFE_v2')
os.makedirs(OUT, exist_ok=True)
VREF = 3.25

# ---------------------------------------------------------------- SIM 1
r = RawRead(os.path.join(SIM, 'Analog Front End_v2_1_AC.raw'))
f = np.abs(r.get_trace('frequency').get_wave(0))
names = ['G1', 'G2', 'G5', 'G10']
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 8.5))
for step in range(8):
    f = np.abs(r.get_trace('frequency').get_wave(step))
    v = np.abs(r.get_trace('V(v_out)').get_wave(step))
    ref = np.interp(1e3, f, v)
    gi, ki = step % 4, step // 4
    lab = '%s, %s' % (names[gi], 'AC coupling' if ki else 'DC coupling')
    ls = '--' if ki else '-'
    a1.semilogx(f, 20 * np.log10(v), ls, color='C%d' % gi, lw=1.3, label=lab)
    a2.semilogx(f, (v / ref - 1) * 100, ls, color='C%d' % gi, lw=1.3)
a1.set_ylabel('V(v_out) / V(in) [dB]'); a1.set_ylim(-60, 0); a1.grid(which='both', alpha=0.3)
a1.legend(ncol=4, fontsize=7.5, loc='lower center')
a1.set_title('SIM 1: frequency response BNC input -> ADC pin (4 gains x DC/AC coupling)')
a2.axhspan(-1, 1, color='#e8f2e8'); a2.axvline(1e6, color='0.5', ls=':')
a2.set_xlim(0.5, 5e6); a2.set_ylim(-12, 4); a2.grid(which='both', alpha=0.3)
a2.set_xlabel('frequency [Hz]'); a2.set_ylabel('gain relative to 1 kHz [%]')
a2.set_title('Deviation from the 1 kHz gain (green = +-1 %, dotted = 1 MHz)', fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'SIM1_AC_response.png'), dpi=140); plt.close(fig)

# ---------------------------------------------------------------- SIM 2
r = RawRead(os.path.join(SIM, 'Analog Front End_v2_2_signals.raw'))
TIT = {1: 'sine 1 kHz, 24 V amplitude, G1, DC', 2: 'square 10 kHz +-24 V, G1, DC',
       3: 'sine 1 kHz, 2 V amplitude, G10, DC', 4: '24 V DC + 1 V sine 10 kHz, G1, DC',
       5: '24 V DC + 1 V sine 10 kHz, G10, AC', 6: 'OVER RANGE: sine 40 V, G1, DC',
       7: 'OVER RANGE: sine 10 V, G10, DC'}
fig, axs = plt.subplots(4, 2, figsize=(12, 13))
axs = axs.flatten()
for s in range(7):
    t = np.abs(r.get_trace('time').get_wave(s))
    vo = r.get_trace('V(v_out)').get_wave(s)
    vi = r.get_trace('V(n001)').get_wave(s)
    sc, unit = (1e3, 'ms') if t[-1] > 1e-3 else (1e6, 'us')
    ax = axs[s]
    ax.axhspan(0, VREF, color='#e8f2e8', zorder=0)
    ax.plot(t * sc, vo, color='C0', lw=1.2, label='V(v_out), ADC pin')
    ax.set_ylim(-0.3, 3.6); ax.set_ylabel('ADC pin [V]', color='C0'); ax.set_xlabel('time [%s]' % unit)
    ax.set_title('sig=%d: %s' % (s + 1, TIT[s + 1]), fontsize=9)
    ax2 = ax.twinx(); ax2.plot(t * sc, vi, color='C3', lw=0.8, alpha=0.7, label='V(n001), BNC input')
    ax2.set_ylabel('input [V]', color='C3')
    if s == 0:
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, fontsize=7, loc='lower left')
axs[7].axis('off')
fig.suptitle('SIM 2: input signals, DC/AC coupling and clipping (green band = ADC range 0...3.25 V)', fontsize=11)
fig.tight_layout(rect=(0, 0, 1, 0.97)); fig.savefig(os.path.join(OUT, 'SIM2_signals.png'), dpi=130); plt.close(fig)

for n in ('Analog Front End.asc', 'Analog Front End_v2_1_AC.asc', 'Analog Front End_v2_2_signals.asc'):
    shutil.copy(os.path.join(SIM, n), OUT)
print('done')
