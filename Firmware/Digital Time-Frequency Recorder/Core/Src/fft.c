/*
 * fft.c - widmo sygnału rzeczywistego na CMSIS-DSP (ARM, Apache-2.0; źródła w Drivers/CMSIS/DSP).
 *
 * 1. Odjęcie średniej i okno w(i) = a0 - a1 cos(2 pi i/N) + a2 cos(4 pi i/N) - a3 cos(6 pi i/N) + a4 cos(8 pi i/N)
 *    (Hann, prostokątne, flat-top). Bibliotek okien ta wersja CMSIS-DSP (V1.6) nie ma.
 * 2. arm_rfft_fast_f32: FFT N próbek rzeczywistych (bez skalowania). Wynik upakowany:
 *    out[0] = Re X[0], out[1] = Re X[N/2], dalej pary (Re, Im) X[k] dla k = 1 .. N/2-1.
 * 3. arm_cmplx_mag_f32: |X[k]|.
 * 4. Amplituda sinusa w prążku k (1 <= k < N/2): A = 2 |X[k]| / (N a0), a0 = wzmocnienie koherentne okna;
 *    prążki 0 i N/2: A = |X| / (N a0). Poziom: 20 log10(A / sqrt 2) [dBV RMS].
 */
#include "fft.h"
#include "main.h"
#include "arm_math.h"

const char *const fft_win_name[WIN_N] = { "Hann", "Prost", "FlatT" };

#define QN (FFT_NMAX / 4)
static float qsin[QN + 1];                  /* sin(2 pi i / 4096), i = 0..1024 - do okna */
static arm_rfft_fast_instance_f32 rfft;
static int rfft_n;

void fft_init(void)
{
    for (int i = 0; i <= QN; i++) qsin[i] = sinf(6.28318530718f * (float)i / (float)FFT_NMAX);
}

/* cos(2 pi i / 4096) dla dowolnego i */
static inline float tcos(int i)
{
    i &= FFT_NMAX - 1;
    if (i <= QN)     return  qsin[QN - i];
    if (i <= 2 * QN) return -qsin[i - QN];
    if (i <= 3 * QN) return -qsin[3 * QN - i];
    return qsin[i - 3 * QN];
}

/* współczynniki okien (a0, a1, a2, a3, a4) */
static const float wcoef[WIN_N][5] = {
    { 0.5f,        0.5f,        0.0f,         0.0f,         0.0f },          /* Hann */
    { 1.0f,        0.0f,        0.0f,         0.0f,         0.0f },          /* prostokątne */
    { 0.21557895f, 0.41663158f, 0.277263158f, 0.083578947f, 0.006947368f },  /* flat-top (Matlab) */
};

uint32_t fft_spectrum(float *x, float *work, int n, int win)
{
    uint32_t t0 = DWT->CYCCNT;
    const int M = n / 2, step = FFT_NMAX / n;
    const float *a = wcoef[win];

    if (rfft_n != n) {                              /* inicjalizacja instancji dla danego N */
        arm_rfft_fast_init_f32(&rfft, (uint16_t)n);
        rfft_n = n;
    }

    /* 1. średnia i okno */
    float mean = 0.0f;
    for (int i = 0; i < n; i++) mean += x[i];
    mean /= (float)n;
    for (int i = 0; i < n; i++) {
        float w = a[0];
        if (a[1] != 0.0f) {
            int k = i * step;
            w = a[0] - a[1] * tcos(k) + a[2] * tcos(2 * k) - a[3] * tcos(3 * k) + a[4] * tcos(4 * k);
        }
        x[i] = (x[i] - mean) * w;
    }

    /* 2. FFT (x jest niszczone przez bibliotekę) i 3. moduły -> x[0..M] */
    arm_rfft_fast_f32(&rfft, x, work, 0);
    x[0] = fabsf(work[0]);
    x[M] = fabsf(work[1]);
    arm_cmplx_mag_f32(&work[2], &x[1], (uint32_t)(M - 1));

    /* 4. dBV RMS */
    const float norm = 2.0f / ((float)n * a[0]) * 0.70710678f;   /* |X| -> wartość skuteczna */
    for (int k = 0; k <= M; k++) {
        float rms = x[k] * norm * ((k == 0 || k == M) ? 0.5f : 1.0f);
        x[k] = 20.0f * log10f(rms > 1e-9f ? rms : 1e-9f);
    }
    return DWT->CYCCNT - t0;
}
