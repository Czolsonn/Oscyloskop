# CMSIS-DSP (wybrane pliki)

Źródło: pakiet STM32Cube_FW_G4_V1.6.3, `Drivers/CMSIS/DSP` (ARM CMSIS-DSP V1.6.0, licencja Apache-2.0, `../LICENSE.txt`).

Skopiowane tylko pliki potrzebne do FFT (`Core/Src/fft.c`):

| Plik | Funkcja |
|---|---|
| `Source/TransformFunctions/arm_rfft_fast_f32.c`, `arm_rfft_fast_init_f32.c` | FFT sygnału rzeczywistego |
| `Source/TransformFunctions/arm_cfft_f32.c`, `arm_cfft_radix8_f32.c`, `arm_bitreversal2.c` | zespolone FFT używane wewnątrz |
| `Source/ComplexMathFunctions/arm_cmplx_mag_f32.c` | moduł liczby zespolonej |
| `Source/CommonTables/arm_common_tables.c`, `arm_const_structs.c` | tablice współczynników |

Nagłówki `arm_math.h`, `arm_common_tables.h`, `arm_const_structs.h` są w `Drivers/CMSIS/Include`
(już na ścieżce include projektu), a źródła kompilują się automatycznie, bo `Drivers` jest folderem źródeł.
Nie trzeba więc zmieniać ustawień projektu w CubeIDE.
