"""Draws the PCB floor plan (Dokumentacja/PCB_plan_rozmieszczenia.png). Coordinates = KiCad board coordinates."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

fig, ax = plt.subplots(figsize=(15, 10.6))


def box(x0, y0, x1, y1, fc, ec, label='', ls='-', fs=9, alpha=0.35, lw=1.5, z=1):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, ls=ls, lw=lw, alpha=alpha, zorder=z))
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc='none', ec=ec, ls=ls, lw=lw, zorder=z + 0.5))
    if label:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, ha='center', va='center', fontsize=fs, zorder=10)


def hole(x, y, r, ec='k'):
    ax.add_patch(Circle((x, y), r, fc='w', ec=ec, lw=1.5, zorder=6))


ax.add_patch(FancyBboxPatch((50, 50), 150, 100, boxstyle='round,pad=0,rounding_size=2.5', fc='#f4f8f4', ec='k', lw=2, zorder=0))
# BNC + analog channels (already placed)
for i, x in enumerate((75, 105, 135, 165)):
    box(x - 4.8, 36, x + 4.8, 50, '#bbbbbb', '#555', 'BNC\nCH%d' % (i + 1), fs=8, alpha=0.6)
    box(x - 7.4, 50, x + 7.4, 57, '#dddddd', '#777', alpha=0.6)
    box(x - 6, 57, x + 17, 106, '#9fd59f', '#2a7a2a', 'CH%d\n(gotowy)' % (i + 1), fs=10, alpha=0.45)
# morpho socket holes (THT, Nucleo below)
for x0, name in ((92.2, 'CN10'), (153.2, 'CN7')):
    box(x0, 71.5, x0 + 4.0, 119.5, '#5577cc', '#2244aa', alpha=0.5)
    ax.text(x0 + 2, 121.5, name, ha='center', fontsize=8, color='#2244aa')
box(92, 65.75, 160, 148.25, 'none', '#2244aa', ls='--', alpha=0)
ax.text(126, 146.5, 'NUCLEO pod płytką (spód), USB ST-LINK przy dolnej krawędzi', ha='center', fontsize=8, color='#2244aa')
# display on its socket, 11 mm above the board
box(88, 100, 162, 148, '#ffe08a', '#c09000',
    'WYŚWIETLACZ 2,4" (na gnieździe, ~11 mm nad płytką)\npod nim wolno: U7 74HC595, ścieżki SPI, A0/A1\n'
    'otwory tulejek: wg zmierzonego modułu, min. 3 mm od otworów CN10/CN7', fs=9, alpha=0.35, lw=2, ls='--')
box(85, 105, 88, 128, '#c09000', '#806000', alpha=0.8)
ax.text(83.5, 116.5, 'J8\n1×9', ha='right', va='center', fontsize=8)
box(119, 98, 131, 103, '#ff9966', '#cc4400', 'U7', fs=8, alpha=0.8, z=7)
# charger module, bottom-left corner, USB-C at the left edge
box(51, 130, 82, 148, '#7799ff', '#1133aa', 'ŁADOWARKA IP2326\n~31×18 mm', fs=9, alpha=0.45, lw=2)
box(49, 134.5, 54, 143.5, '#999', '#333', alpha=0.9, z=5)
ax.text(47.5, 139, 'USB-C', rotation=90, ha='right', va='center', fontsize=8)
for y in (132, 146):
    hole(56, y, 1.1)
ax.text(58, 149.3, 'M2 (zmierz rozstaw!)', fontsize=7)
ax.text(80.5, 131.5, 'B+\nBM\nB−', fontsize=7, va='top', ha='right')
# power and VMID buffer
box(51, 108, 84, 128, '#ffbbbb', '#aa2222',
    'ZASILANIE\nJ5 (bateria), J6 (wyłącznik), F1,\nTLV1117 + C1/R41 + 10µ/100n\ndzielnik baterii R36/R37', fs=8, alpha=0.4)
box(51, 84, 67, 106, '#e0c0ff', '#7733aa', 'BUFOR\nVMID\nU10\n+ R55/R56\nC17/C19\nC21/C29\nR33', fs=8, alpha=0.45)
# user controls
box(166, 108, 199, 149, '#ffd0f0', '#aa2288', alpha=0.35, lw=2)
ax.text(182.5, 110.2, 'PANEL STEROWANIA', ha='center', fontsize=9, color='#aa2288')
for i, y in enumerate((117, 130, 143)):
    ax.add_patch(Circle((175, y), 6, fc='#eeccee', ec='#aa2288', lw=1.5, zorder=5))
    ax.text(175, y, 'EC11\n' + 'TXY'[i], ha='center', va='center', fontsize=7, zorder=6)
for i, lab in enumerate(['CH1', 'CH2', 'CH3', 'CH4', 'AUTO', 'RUN']):
    x = 188 + (i % 2) * 8
    y = 117 + (i // 2) * 13
    box(x - 3, y - 3, x + 3, y + 3, '#ffffff', '#aa2288', lab, fs=6, alpha=0.9, z=6)
ax.text(192, 152.5, 'przyciski 6×6 mm', ha='center', fontsize=7, color='#aa2288')
# M3 mounting holes
for x, y in ((54, 54), (196, 54), (196, 103)):
    hole(x, y, 1.6)
    ax.text(x, y - 2.6, 'M3', fontsize=7, ha='center')
# buses
ax.annotate('', xy=(88, 106), xytext=(96, 101), arrowprops=dict(arrowstyle='->', color='#cc4400', lw=1.5))
ax.text(97, 99.3, 'SPI z CN10', fontsize=7, color='#cc4400')
ax.plot([67, 182], [107, 107], '-', color='#7733aa', lw=2.5, alpha=0.7)
ax.text(67, 108.6, 'pas szyn: 1,625 V / +5V / +3.3V / VDDA + A0/A1, DC/AC  (y ≈ 106–108)', fontsize=7, color='#7733aa')
ax.set_xlim(44, 203)
ax.set_ylim(158, 32)
ax.set_aspect('equal')
ax.set_xticks(range(50, 201, 10))
ax.set_yticks(range(50, 151, 10))
ax.grid(alpha=0.25)
ax.set_xlabel('x [mm]')
ax.set_ylabel('y [mm]')
ax.set_title('Plan płytki 150 × 100 mm (współrzędne jak w KiCad) — przerywane: elementy nad/pod płytką', fontsize=11)
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'PCB_plan_rozmieszczenia.png'), dpi=120, bbox_inches='tight')
