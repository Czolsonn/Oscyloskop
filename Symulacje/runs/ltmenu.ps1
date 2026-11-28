# Wypisuje menu okna LTspice (nazwy i identyfikatory poleceń) - do automatyzacji eksportu.
param([string]$asc)
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices;
public class M {
 [DllImport("user32.dll")] public static extern IntPtr GetMenu(IntPtr h);
 [DllImport("user32.dll")] public static extern int GetMenuItemCount(IntPtr m);
 [DllImport("user32.dll")] public static extern IntPtr GetSubMenu(IntPtr m, int p);
 [DllImport("user32.dll")] public static extern uint GetMenuItemID(IntPtr m, int p);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetMenuString(IntPtr m, uint id, StringBuilder s, int max, uint flag);
}
"@
Get-Process LTspice -ErrorAction SilentlyContinue | Stop-Process -Force
$p = Start-Process "C:\Users\polus\AppData\Local\Programs\ADI\LTspice\LTspice.exe" -ArgumentList "`"$asc`"" -PassThru
$t = 0; while ($p.MainWindowHandle -eq 0 -and $t -lt 40) { Start-Sleep -Milliseconds 250; $p.Refresh(); $t++ }
Start-Sleep -Seconds 2
$menu = [M]::GetMenu($p.MainWindowHandle)
$n = [M]::GetMenuItemCount($menu)
for ($i = 0; $i -lt $n; $i++) {
    $sb = New-Object System.Text.StringBuilder 256
    [M]::GetMenuString($menu, $i, $sb, 256, 0x400) | Out-Null
    "== $($sb.ToString())"
    $sub = [M]::GetSubMenu($menu, $i)
    $k = [M]::GetMenuItemCount($sub)
    for ($j = 0; $j -lt $k; $j++) {
        $s2 = New-Object System.Text.StringBuilder 256
        [M]::GetMenuString($sub, $j, $s2, 256, 0x400) | Out-Null
        "   [$([M]::GetMenuItemID($sub, $j))] $($s2.ToString())"
    }
}
Stop-Process -Id $p.Id -Force
