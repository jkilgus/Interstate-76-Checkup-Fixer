# i76-tune.ps1: write the numbers from i76-settings.ini into a copy of a built nitro.exe
# (and the frame cap into a copy of nitpatch.dll). Windows PowerShell 5.1 or later, nothing to install.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File i76-tune.ps1 -Settings i76-settings.ini `
#       -BaseExe nitro.<build>.exe -OutExe nitro.custom.exe -BaseNitpatch nitpatch.orig.dll -OutNitpatch nitpatch.custom.dll
#
# BaseExe must be a build made with LOD, OBJ, VIEW, VTX2, TEX, SCRUB2 and CLOCK (see make_nitro_build.py):
# this script only changes numbers those patches put in place, it adds no code. Every spot is checked first.
param(
    [Parameter(Mandatory = $true)][string]$Settings,
    [Parameter(Mandatory = $true)][string]$BaseExe,
    [Parameter(Mandatory = $true)][string]$OutExe,
    [string]$BaseNitpatch,
    [string]$OutNitpatch
)
$ErrorActionPreference = 'Stop'
$inv = [Globalization.CultureInfo]::InvariantCulture

function Read-Ini([string]$path) {
    $h = @{}
    foreach ($line in [IO.File]::ReadAllLines($path)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith(';') -or $t.StartsWith('#') -or $t.StartsWith('[')) { continue }
        $i = $t.IndexOf('=')
        if ($i -lt 1) { continue }
        $v = $t.Substring($i + 1)
        $c = $v.IndexOf(';')
        if ($c -ge 0) { $v = $v.Substring(0, $c) }
        $h[$t.Substring(0, $i).Trim().ToLower()] = $v.Trim()
    }
    return $h
}

function Get-Num($h, [string]$key, [double]$default, [double]$min, [double]$max) {
    $v = $default
    if ($h.ContainsKey($key.ToLower()) -and $h[$key.ToLower()] -ne '') {
        $parsed = 0.0
        if (-not [double]::TryParse($h[$key.ToLower()], [Globalization.NumberStyles]::Float, $inv, [ref]$parsed)) {
            throw "$key = '$($h[$key.ToLower()])' is not a number"
        }
        $v = $parsed
    }
    if ($v -lt $min) { Write-Host "  $key $v is below $min, using $min"; $v = $min }
    if ($v -gt $max) { Write-Host "  $key $v is above $max, using $max"; $v = $max }
    return $v
}

function Test-Bytes([byte[]]$b, [int]$off, [string]$hex, [string]$what) {
    for ($i = 0; $i -lt $hex.Length / 2; $i++) {
        if ($b[$off + $i] -ne [Convert]::ToByte($hex.Substring(2 * $i, 2), 16)) {
            throw ("{0}: this exe was not built with that patch (file offset 0x{1:X})" -f $what, ($off + $i))
        }
    }
}

function Set-Float([byte[]]$b, [int]$off, [double]$value) {
    $f = [BitConverter]::GetBytes([single]$value)
    [Array]::Copy($f, 0, $b, $off, 4)
}

function Get-Float([byte[]]$b, [int]$off) { return [BitConverter]::ToSingle($b, $off) }

$s = Read-Ini $Settings
$terrain = Get-Num $s 'TerrainDetail' 8 1 16
$object = Get-Num $s 'ObjectDetail' 8 1 32
$shadow = Get-Num $s 'ShadowDistance' 8 1 32
$view = Get-Num $s 'ViewDistance' 4 1 6
$tex = [int](Get-Num $s 'GroundTexture' 3 0 6)
$scrub = Get-Num $s 'ScrubDistance' 2 1 2
$road = Get-Num $s 'RoadDistance' 4 1 6
$fps = Get-Num $s 'FrameRate' 60 20 120

[byte[]]$exe = [IO.File]::ReadAllBytes($BaseExe)
if ($exe.Length -lt 1074176) { throw "$BaseExe is not a clock-patched build (size $($exe.Length))" }

# terrain detail rings: mov [0x5009a8], ring / mov [0x5009ac], tolerance, in two routines
Test-Bytes $exe 0x94BD2 'c705a8095000' 'terrain rings'
Test-Bytes $exe 0x94BDC 'c705ac095000' 'terrain rings'
Test-Bytes $exe 0x97485 'c705a8095000' 'terrain rings'
Test-Bytes $exe 0x9748F 'c705ac095000' 'terrain rings'
$ring = 40.0 * $terrain * $terrain
$tol = 0.0017343750223517418 / ($terrain * $terrain)
Set-Float $exe 0x94BD8 $ring; Set-Float $exe 0x94BE2 $tol
Set-Float $exe 0x9748B $ring; Set-Float $exe 0x97495 $tol

# object detail scale (1.0 stock) and vehicle shadow range (50 stock), .rdata floats (+0xC00 from the clock patch)
$cur = Get-Float $exe 0xC3C04
if ($cur -le 0 -or $cur -gt 1) { throw "object detail: unexpected value $cur" }
$cur = Get-Float $exe 0xC3C10
if ($cur -lt 50 -or $cur -gt 5000) { throw "shadow range: unexpected value $cur" }
Set-Float $exe 0xC3C04 (1.0 / $object)
Set-Float $exe 0xC3C10 (50.0 * $shadow)

# view distance multiplier: fmul [0x4c0300] in the level loader
Test-Bytes $exe 0xB3C10 'd80d00034c00' 'view distance'
Set-Float $exe 0xBF700 $view

# ground texture level bias: mov eax, 0x88 - n
Test-Bytes $exe 0x96842 'b8' 'ground texture'
Test-Bytes $exe 0x96844 '000000' 'ground texture'
$exe[0x96843] = [byte](0x88 - $tex)

# scrub cull distance (120 stock; the 5x5 tile table from SCRUB2 covers up to 250)
Test-Bytes $exe 0x5E6CA 'b80c034c00' 'scrub tiles'
Set-Float $exe 0xC3E58 (120.0 * $scrub)

# road draw cut-off (450 stock)
$cur = Get-Float $exe 0xC4368
if ($cur -lt 450 -or $cur -gt 5000) { throw "road cut-off: unexpected value $cur" }
Set-Float $exe 0xC4368 (450.0 * $road)

[IO.File]::WriteAllBytes($OutExe, $exe)
Write-Host ("  terrain x{0}  objects x{1}  shadows x{2}  view x{3}  ground texture +{4}  scrub x{5}  road x{6}" -f $terrain, $object, $shadow, $view, $tex, $scrub, $road)

if ($BaseNitpatch -and $OutNitpatch) {
    [byte[]]$np = [IO.File]::ReadAllBytes($BaseNitpatch)
    $cur = Get-Float $np 0x1A54
    if ($np.Length -ne 14336 -or $cur -lt 0.005 -or $cur -gt 0.06) { throw "$BaseNitpatch is not the 2019 nitpatch.dll" }
    Set-Float $np 0x1A54 (1.0 / $fps)
    [IO.File]::WriteAllBytes($OutNitpatch, $np)
    Write-Host ("  frame cap {0} FPS" -f $fps)
}
