# inp.ps1: tiny input/screenshot driver for the game window.
#   -Shot name            full-screen DPI-aware screenshot, saved 1280 wide to shots\name.jpg
#   -Click x,y            click at game coords (640x480 menu space mapped to the 4:3 area of the screen), held 150 ms
#   -Keys "ENTER,DOWN"    press keys (scan codes), 120 ms each
#   -Start bat / -Stop    start a launcher detached / close the game window
param([string]$Shot, [int[]]$Click, [string]$Keys, [string]$Start, [switch]$Stop, [int]$Wait = 0, [int]$Hold = 150)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class N {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [StructLayout(LayoutKind.Sequential)] public struct MI { public int dx, dy; public uint data, flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] public struct KI { public ushort vk, scan; public uint flags, time; public IntPtr extra; public uint pad1, pad2; }
  [StructLayout(LayoutKind.Explicit)] public struct INPUT { [FieldOffset(0)] public uint type; [FieldOffset(8)] public MI mi; [FieldOffset(8)] public KI ki; }
  [DllImport("user32.dll", SetLastError=true)] public static extern uint SendInput(uint n, INPUT[] p, int cb);
  public static void Mouse(int x, int y, uint flags) { var i = new INPUT[1]; i[0].type = 0; i[0].mi.dx = x; i[0].mi.dy = y; i[0].mi.flags = flags; SendInput(1, i, Marshal.SizeOf(typeof(INPUT))); }
  public static void Key(ushort scan, bool up, bool ext) { var i = new INPUT[1]; i[0].type = 1; i[0].ki.scan = scan; i[0].ki.flags = 8u | (up ? 2u : 0u) | (ext ? 1u : 0u); SendInput(1, i, Marshal.SizeOf(typeof(INPUT))); }
}
"@
[void][N]::SetProcessDPIAware()
$W = [N]::GetSystemMetrics(0); $H = [N]::GetSystemMetrics(1)
$out = Join-Path $PSScriptRoot "..\..\nitro-test-notes\terrain-shots"
if ($Start) { if (Get-Process nitro -ErrorAction SilentlyContinue) { "nitro already running"; exit 1 }; Start-Process cmd.exe -ArgumentList "/c `"$Start`"" -WindowStyle Minimized; "started" }
if ($Wait) { Start-Sleep -Milliseconds $Wait }
$g = Get-Process nitro -ErrorAction SilentlyContinue
if ($g) { "nitro pid $($g.Id) responding=$($g.Responding) foreground=$([N]::GetForegroundWindow() -eq $g.MainWindowHandle)" } else { "nitro not running" }
function Test-Front { $p = Get-Process nitro -ErrorAction SilentlyContinue; if (-not $p -or [N]::GetForegroundWindow() -ne $p.MainWindowHandle) { "REFUSED: the game is not in front, nothing clicked or typed"; exit 3 } }
if ($Click) {
  Test-Front
  $gw = [int]($H * 4 / 3); $ox = [int](($W - $gw) / 2)
  $px = $ox + [int]($Click[0] * $gw / 640); $py = [int]($Click[1] * $H / 480)
  $ax = [int]($px * 65535 / ($W - 1)); $ay = [int]($py * 65535 / ($H - 1))
  [N]::Mouse($ax, $ay, 0x8001); Start-Sleep -Milliseconds 250
  [N]::Mouse(3, 0, 0x0001); Start-Sleep -Milliseconds 120; [N]::Mouse(-3, 0, 0x0001); Start-Sleep -Milliseconds 250
  [N]::Mouse(0, 0, 0x0002); Start-Sleep -Milliseconds $Hold; [N]::Mouse(0, 0, 0x0004)
  "clicked game ($($Click[0]),$($Click[1])) = screen ($px,$py)"; Start-Sleep -Milliseconds 700
}
if ($Keys) {
  Test-Front
  $map = @{ ENTER=0x1C; ESC=0x01; SPACE=0x39; UP=0xC8; DOWN=0xD0; LEFT=0xCB; RIGHT=0xCD; TAB=0x0F; Y=0x15; N=0x31; F1=0x3B; F2=0x3C; F3=0x3D; F4=0x3E; F5=0x3F; F6=0x40; ONE=0x02; TWO=0x03; THREE=0x04; V=0x2F; W=0x11; A=0x1E; S=0x1F; D=0x20 }
  foreach ($k in $Keys.Split(',')) { $c = $map[$k.Trim().ToUpper()]; $ext = $c -ge 0x80; $sc = [uint16]($c -band 0x7F); [N]::Key($sc, $false, $ext); Start-Sleep -Milliseconds $Hold; [N]::Key($sc, $true, $ext); Start-Sleep -Milliseconds 400 }
  "keys sent: $Keys"
}
if ($Shot) {
  $bmp = New-Object System.Drawing.Bitmap $W, $H
  $gr = [System.Drawing.Graphics]::FromImage($bmp); $gr.CopyFromScreen(0, 0, 0, 0, $bmp.Size)
  $small = New-Object System.Drawing.Bitmap $bmp, 1280, ([int]($H * 1280 / $W))
  $f = Join-Path $out "$Shot.jpg"; $small.Save($f, [System.Drawing.Imaging.ImageFormat]::Jpeg); $gr.Dispose(); $bmp.Dispose(); $small.Dispose(); "shot $f ($W x $H)"
}
if ($Stop) { $g = Get-Process nitro -ErrorAction SilentlyContinue; if ($g) { [void]$g.CloseMainWindow(); Start-Sleep 4; $g.Refresh(); if (-not $g.HasExited) { Stop-Process -Id $g.Id -Force; "forced closed" } else { "closed cleanly" } } }
