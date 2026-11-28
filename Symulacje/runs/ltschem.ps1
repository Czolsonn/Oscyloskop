# Zrzut SCHEMATU z LTspice do PNG z białym tłem (do pracy).
# Tymczasowo ustawia tło schematu na białe w %APPDATA%\LTspice.ini (SchematicColor4), otwiera .asc
# w dużym oknie, "Zoom to fit" (spacja), zapisuje okno przez PrintWindow i przywraca LTspice.ini.
param([string]$asc, [string]$png, [int]$w = 3400, [int]$h = 2100, [int]$wait = 5)
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Windows.Forms
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W {
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
 [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool r);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
 public struct RECT { public int L, T, R, B; }
}
"@
[W]::SetProcessDPIAware() | Out-Null
$ini = Join-Path $env:APPDATA "LTspice.ini"
$bak = "$ini.bak_schem"
Copy-Item $ini $bak -Force
try {
    (Get-Content $ini) -replace '^SchematicColor4=.*', 'SchematicColor4=16777215' | Set-Content $ini -Encoding ascii
    Get-Process LTspice -ErrorAction SilentlyContinue | Stop-Process -Force
    $p = Start-Process "C:\Users\polus\AppData\Local\Programs\ADI\LTspice\LTspice.exe" -ArgumentList "`"$asc`"" -PassThru
    $t = 0; while ($p.MainWindowHandle -eq 0 -and $t -lt 40) { Start-Sleep -Milliseconds 250; $p.Refresh(); $t++ }
    $hw = $p.MainWindowHandle
    [W]::ShowWindow($hw, 1) | Out-Null
    [W]::MoveWindow($hw, 0, 0, $w, $h, $true) | Out-Null
    Start-Sleep -Seconds 2
    [W]::SetForegroundWindow($hw) | Out-Null
    Start-Sleep -Milliseconds 400
    [System.Windows.Forms.SendKeys]::SendWait(" ")          # Zoom to fit
    Start-Sleep -Seconds $wait
    $r = New-Object W+RECT; [W]::GetWindowRect($hw, [ref]$r) | Out-Null
    $bmp = New-Object System.Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T)
    $g = [System.Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
    [W]::PrintWindow($hw, $dc, 2) | Out-Null
    $g.ReleaseHdc($dc); $g.Dispose(); $bmp.Save($png); $bmp.Dispose()
    Stop-Process -Id $p.Id -Force
    "saved $png"
}
finally {
    Start-Sleep -Milliseconds 500
    Copy-Item $bak $ini -Force
    Remove-Item $bak -Force
}
