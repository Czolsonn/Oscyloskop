# Schemat LTspice -> wektorowy .emf (Tools > Write image to .emf file) -> PNG o dużej rozdzielczości, białe tło.
# Tło schematu tymczasowo białe (SchematicColor12 w %APPDATA%\LTspice.ini), potem przywrócone.
param([string]$asc, [string]$png, [int]$width = 4000)
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool r);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr w, IntPtr l);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, System.Text.StringBuilder s, int n);
}
"@
[W]::SetProcessDPIAware() | Out-Null
$emf = [System.IO.Path]::ChangeExtension($png, ".emf")
if (Test-Path $emf) { Remove-Item $emf -Force }
$ini = Join-Path $env:APPDATA "LTspice.ini"
$bak = "$ini.bak_emf"
Copy-Item $ini $bak -Force
try {
    (Get-Content $ini) -replace '^SchematicColor12=.*', 'SchematicColor12=16777215' | Set-Content $ini -Encoding ascii
    Get-Process LTspice -ErrorAction SilentlyContinue | Stop-Process -Force
    $p = Start-Process "C:\Users\polus\AppData\Local\Programs\ADI\LTspice\LTspice.exe" -ArgumentList "`"$asc`"" -PassThru
    $t = 0; while ($p.MainWindowHandle -eq 0 -and $t -lt 40) { Start-Sleep -Milliseconds 250; $p.Refresh(); $t++ }
    $hw = $p.MainWindowHandle
    [W]::ShowWindow($hw, 3) | Out-Null                       # maksymalizacja
    Start-Sleep -Seconds 2
    [W]::SetForegroundWindow($hw) | Out-Null
    Start-Sleep -Milliseconds 300
    [System.Windows.Forms.SendKeys]::SendWait(" ")          # Zoom to fit
    Start-Sleep -Seconds 1
    [W]::PostMessage($hw, 0x0111, [IntPtr]32940, [IntPtr]0) | Out-Null   # WM_COMMAND: Write image to .emf
    $t = 0; $title = ""                                      # czekaj na okno "Zapisywanie jako" / "Save As"
    while ($t -lt 40) {
        Start-Sleep -Milliseconds 250; $t++
        $sb = New-Object System.Text.StringBuilder 256
        [W]::GetWindowText([W]::GetForegroundWindow(), $sb, 256) | Out-Null
        $title = $sb.ToString()
        if ($title -match "Zapis|Save") { break }
    }
    Start-Sleep -Milliseconds 800
    [System.Windows.Forms.SendKeys]::SendWait($emf)          # okno "Zapisz jako": nazwa pliku
    Start-Sleep -Milliseconds 400
    [System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
    $t = 0; while (-not (Test-Path $emf) -and $t -lt 40) { Start-Sleep -Milliseconds 250; $t++ }
    Start-Sleep -Seconds 1
    Stop-Process -Id $p.Id -Force
}
finally {
    Start-Sleep -Milliseconds 500
    Copy-Item $bak $ini -Force
    Remove-Item $bak -Force
}
if (-not (Test-Path $emf)) { "BLAD: nie powstal plik emf"; exit 1 }

# EMF -> PNG: rysowanie metapliku na dużej bitmapie z białym tłem
$mf = New-Object System.Drawing.Imaging.Metafile $emf
$hgt = [int]($width * $mf.Height / $mf.Width)
$bmp = New-Object System.Drawing.Bitmap $width, $hgt
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.Clear([System.Drawing.Color]::White)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.DrawImage($mf, 0, 0, $width, $hgt)
$g.Dispose(); $mf.Dispose()
$bmp.Save($png, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
"saved $png ($width x $hgt), emf: $emf"
