# crop.ps1 -Name n -Rect x,y,w,h [-Zoom 1]   full-resolution crop of the screen saved as PNG in terrain-shots
# crop.ps1 -Name n -Diff a,b                 count pixels that differ between two crops and save a highlight image
param([string]$Name, [int[]]$Rect, [double]$Zoom = 1, [string[]]$Diff)
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Drawing @"
using System; using System.Drawing; using System.Drawing.Imaging; using System.Runtime.InteropServices;
public static class C {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  static byte[] Get(Bitmap b) { var d = b.LockBits(new Rectangle(0,0,b.Width,b.Height), ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb); var r = new byte[d.Stride*b.Height]; Marshal.Copy(d.Scan0, r, 0, r.Length); b.UnlockBits(d); return r; }
  public static int Diff(string a, string b, string o) {
    using (var x = new Bitmap(a)) using (var y = new Bitmap(b)) { var p = Get(x); var q = Get(y); int n = 0;
      for (int i = 0; i < p.Length; i += 4) { int d = Math.Abs(p[i]-q[i]) + Math.Abs(p[i+1]-q[i+1]) + Math.Abs(p[i+2]-q[i+2]);
        if (d > 60) { n++; p[i]=0; p[i+1]=0; p[i+2]=255; } else { p[i]/=2; p[i+1]/=2; p[i+2]/=2; } p[i+3]=255; }
      using (var z = new Bitmap(x.Width, x.Height, PixelFormat.Format32bppArgb)) { var d = z.LockBits(new Rectangle(0,0,z.Width,z.Height), ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb); Marshal.Copy(p, 0, d.Scan0, p.Length); z.UnlockBits(d); z.Save(o); } return n; } }
}
"@
[void][C]::SetProcessDPIAware()
$out = Join-Path $PSScriptRoot '..\..\nitro-test-notes\terrain-shots' | Resolve-Path
if ($Diff) { "differing pixels: " + [C]::Diff("$out\$($Diff[0]).png", "$out\$($Diff[1]).png", "$out\$Name.png"); exit }
$b = New-Object Drawing.Bitmap $Rect[2], $Rect[3]; $g = [Drawing.Graphics]::FromImage($b); $g.CopyFromScreen($Rect[0], $Rect[1], 0, 0, $b.Size)
if ($Zoom -ne 1) { $s = New-Object Drawing.Bitmap $b, ([int]($Rect[2]*$Zoom)), ([int]($Rect[3]*$Zoom)); $s.Save("$out\$Name.png") } else { $b.Save("$out\$Name.png") }
"saved $out\$Name.png"
