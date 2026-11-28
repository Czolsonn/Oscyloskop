/*
 * fft.h - widmo amplitudowe sygnału rzeczywistego (krok A9), na bibliotece CMSIS-DSP.
 *
 * Okno -> arm_rfft_fast_f32 (N rzeczywistych próbek, N <= 4096) -> arm_cmplx_mag_f32
 * -> N/2 + 1 prążków od 0 do fs/2 w dBV RMS.
 */
#ifndef FFT_H_INCLUDED
#define FFT_H_INCLUDED

#include <stdint.h>

#define FFT_NMAX 4096

enum { WIN_HANN = 0, WIN_RECT, WIN_FLAT, WIN_N };
extern const char *const fft_win_name[WIN_N];

void fft_init(void);   /* tablica do wyznaczania okna (4 kB RAM) */

/*
 * x    : wejście, n próbek [V]; NADPISYWANE - po powrocie zawiera wynik: n/2 + 1 poziomów
 *        prążków k = 0 .. n/2 (f = k * fs / n) w dBV RMS
 * work : bufor roboczy n floatów (wynik FFT z biblioteki)
 * n    : potęga 2, 32 ... FFT_NMAX
 * win  : WIN_*
 * Zwraca czas obliczeń w cyklach 156 MHz (okno + FFT + moduł + dB).
 */
uint32_t fft_spectrum(float *x, float *work, int n, int win);

#endif
