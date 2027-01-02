# Interstate '76 Nitro community kit installer. Windows PowerShell 5.1 or later, nothing to install.
#
#   INSTALL.bat                         asks where the game is and where the patched copy goes
#   INSTALL.bat -Game "D:\I76Nitro"     same, without the first question
#   INSTALL.bat -Game ... -Dest ... -Yes     no questions at all (answers yes to the downloads and the sound fix)
#   -InPlace       patch the game folder itself instead of a copy
#   -NoDownload    never download; use dgVoodoo2_87_8.zip / cnc-ddraw.zip placed next to INSTALL.bat
#   -NoSoundFix    skip the A3D sound registration
#
# It builds every patched file from YOUR OWN nitro.exe / nitpatch.dll / zglide.dll / zdx5draw.dll with the
# patch files in kit\patches, and checks each result against the SHA-256 of the file that was play-tested.
param(
    [string]$Game,
    [string]$Dest,
    [switch]$InPlace,
    [switch]$Yes,
    [switch]$NoDownload,
    [switch]$NoSoundFix,
    [int]$ScreenWidth = 0,
    [int]$ScreenHeight = 0
)
$ErrorActionPreference = 'Stop'
trap {
    Write-Host ''
    Write-Host ('STOPPED: ' + $_.Exception.Message)
    Write-Host 'Nothing was started. If the folder needs admin rights, pick another one (not Program Files).'
    exit 1
}
$kit = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $kit
$onWindows = ($env:OS -eq 'Windows_NT')

$Wrappers = @(
    @{ Zip = 'dgVoodoo2_87_8.zip'; What = 'dgVoodoo2 2.87.8 (by Dege)'
       Url = 'https://github.com/dege-diosg/dgVoodoo2/releases/download/v2.87.8/dgVoodoo2_87_8.zip'
       Sha = '8f711a0cadd8d9b74a5092c2cc2805a07c5ace9940d5acd5e2eaf8007c979b9f'
       Files = @{ 'MS/x86/DDraw.dll' = 'DDraw.dgvoodoo.dll'; 'MS/x86/D3DImm.dll' = 'D3DImm.dll'; '3Dfx/x86/Glide2x.dll' = 'Glide2x.dgvoodoo.dll' }
       Folders = @() },
    @{ Zip = 'cnc-ddraw.zip'; What = 'cnc-ddraw 7.1.0.0 (by FunkyFr3sh)'
       Url = 'https://github.com/FunkyFr3sh/cnc-ddraw/releases/download/v7.1.0.0/cnc-ddraw.zip'
       Sha = '0b13ab89a64c9918189b1dadd449ef6ed3cb3b7b19cabd96d8adbd95505bb908'
       Files = @{ 'ddraw.dll' = 'DDraw.cncddraw.dll' }
       Folders = @('Shaders/') }
)
$WrapperSha = @{
    'DDraw.dgvoodoo.dll'   = '3ca5e2ea7cbcb9565d9d6a4bb4030c83c06170052a9b4f3552274c5360024ab7'
    'D3DImm.dll'           = '930e9061f3a476b9a7b33ed80df44ae8a9a9a712d05a3e3e2f07a4b22e9c8b74'
    'Glide2x.dgvoodoo.dll' = 'd34ad00b7290cf6fec8ee81a0fedd0ee761a223b922d0dbf973dd8f472dde9a6'
    'DDraw.cncddraw.dll'   = '85e0f7d530dfda134793a57cb3e76b0287dcc96892ee57162dd68f47283b03a9'
}

function Say([string]$text) { Write-Host $text }
function Step([string]$text) { Write-Host ''; Write-Host ('== ' + $text) }
function Sha([string]$path) {
    $s = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($s.ComputeHash([IO.File]::ReadAllBytes($path))) -replace '-', '').ToLower() }
    finally { $s.Dispose() }
}
function ShaBytes([byte[]]$bytes) {
    $s = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($s.ComputeHash($bytes)) -replace '-', '').ToLower() }
    finally { $s.Dispose() }
}
function Ask([string]$question) {
    if ($Yes) { return $true }
    $a = Read-Host ($question + ' [Y/n]')
    return -not ($a -match '^\s*n')
}
function Stop-Kit([string]$text) {
    Write-Host ''
    Write-Host ('STOPPED: ' + $text)
    exit 1
}

Say "Interstate '76 Nitro community kit"
Say 'Pop-in and terrain fixes, 60 FPS, real 1600x1200, 16:9 widescreen, Glide and Direct3D, controller setup.'

# ---------------------------------------------------------------- where is the game
Step 'Finding your game'
if (-not $Game) {
    $guess = ''
    foreach ($g in @((Join-Path (Split-Path -Parent $root) 'I76Nitro'), 'C:\I76Nitro')) {
        if ($g -and (Test-Path (Join-Path $g 'nitro.exe'))) { $guess = $g; break }
    }
    if ($Yes) { $Game = $guess }
    else {
        $prompt = 'Folder that holds nitro.exe (you can drag the folder onto this window)'
        if ($guess) { $prompt += " [$guess]" }
        $Game = Read-Host $prompt
        if (-not $Game) { $Game = $guess }
    }
}
if ($Game) { $Game = $Game.Trim().Trim('"').TrimEnd('\', '/') }
if (-not $Game -or -not (Test-Path (Join-Path $Game 'nitro.exe'))) {
    Stop-Kit "there is no nitro.exe in '$Game'. Install the patched Nitro pack (nitro.zip) first, then run INSTALL.bat again."
}
$Game = (Resolve-Path $Game).Path.TrimEnd('\', '/')
Say "Game folder: $Game"

# ---------------------------------------------------------------- read the patch files, find the stock files
$patches = @()
foreach ($f in (Get-ChildItem (Join-Path $kit 'patches') -Filter '*.json' | Sort-Object Name)) {
    $patches += ,(Get-Content -Raw $f.FullName | ConvertFrom-Json)
}
function Find-Source($folder, $patch) {
    foreach ($n in $patch.source) {
        $p = Join-Path $folder $n
        if ((Test-Path $p) -and ((Get-Item $p).Length -eq $patch.source_size) -and ((Sha $p) -eq $patch.source_sha256)) { return $p }
    }
    return $null
}
$bad = @()
foreach ($p in $patches) {
    if (-not (Find-Source $Game $p)) { if ($bad -notcontains $p.source[0]) { $bad += $p.source[0] } }
}
if ($bad.Count) {
    Stop-Kit ("these files are not the ones from the patched Nitro pack (nitro.zip, the 2019 community version): " + ($bad -join ', ') +
        ". The kit only knows that version. If another patch changed them, start from a fresh unpack of nitro.zip.")
}
Say 'Your game files are the patched Nitro pack the kit was made for.'

# ---------------------------------------------------------------- where does the patched copy go
Step 'Where the patched copy goes'
if ($InPlace) { $Dest = $Game }
if (-not $Dest) {
    $Dest = $Game + '-Community'
    if (-not $Yes) {
        Say "The kit makes a copy of your game folder and patches the copy. Your original stays as it is."
        $a = Read-Host "Copy to [$Dest]  (Enter = yes, or type another folder, or HERE to patch the original folder itself)"
        if ($a) {
            $a = $a.Trim().Trim('"').TrimEnd('\', '/')
            if ($a -eq 'HERE') { $Dest = $Game } else { $Dest = $a }
        }
    }
}
if ($Dest -ne $Game) {
    if (Test-Path (Join-Path $Dest 'nitro.exe')) {
        Say "Updating the copy that is already in $Dest"
    } else {
        Say "Copying the game to $Dest (about 150 MB)..."
        if (-not (Test-Path $Dest)) { New-Item -ItemType Directory -Path $Dest | Out-Null }
        Copy-Item -Path (Join-Path $Game '*') -Destination $Dest -Recurse -Force
    }
    $Dest = (Resolve-Path $Dest).Path.TrimEnd('\', '/')
} else {
    Say "Patching in place: $Dest"
}
$running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'nitro*' })
if ($running.Count) { Stop-Kit 'the game is running. Close it and run INSTALL.bat again.' }

# ---------------------------------------------------------------- build the patched files
Step 'Building the patched files from your own game files'
foreach ($keep in @(@('nitro.exe', 'nitro.orig.exe'), @('nitpatch.dll', 'nitpatch.orig.dll'), @('zglide.dll', 'zglide.orig.dll'))) {
    $o = Join-Path $Dest $keep[1]
    if (-not (Test-Path $o)) {
        $p = $patches | Where-Object { $_.source[0] -eq $keep[0] } | Select-Object -First 1
        Copy-Item (Find-Source $Dest $p) $o
        Say ("  kept the original " + $keep[0] + " as " + $keep[1])
    }
}
foreach ($p in $patches) {
    $out = Join-Path $Dest $p.target
    if ((Test-Path $out) -and ((Sha $out) -eq $p.sha256)) { Say ("  ok (already there)  " + $p.target); continue }
    $srcPath = Find-Source $Dest $p
    if (-not $srcPath) { Stop-Kit ("can't find the stock " + $p.source[0] + " in " + $Dest) }
    $src = [IO.File]::ReadAllBytes($srcPath)
    $buf = New-Object byte[] ([int]$p.size)
    $pos = 0
    foreach ($op in $p.ops) {
        if ($op.o -eq 'c') {
            [Array]::Copy($src, [int]$op.a, $buf, $pos, [int]$op.n)
            $pos += [int]$op.n
        } elseif ($op.o -eq 'd') {
            $h = [string]$op.h
            for ($i = 0; $i -lt $h.Length; $i += 2) { $buf[$pos] = [Convert]::ToByte($h.Substring($i, 2), 16); $pos++ }
        } elseif ($op.o -eq 'z') {
            $pos += [int]$op.n
        } else { Stop-Kit ('bad patch file for ' + $p.target) }
    }
    if ($pos -ne [int]$p.size -or (ShaBytes $buf) -ne $p.sha256) { Stop-Kit ($p.target + ' did not come out right. Nothing was started; please report this.') }
    [IO.File]::WriteAllBytes($out, $buf)
    Say ("  built  " + $p.target)
}

# ---------------------------------------------------------------- the two graphics wrappers
Step 'Graphics wrappers (dgVoodoo2 and cnc-ddraw, free tools by other people)'
$wrappersOk = $true
foreach ($w in $Wrappers) {
    $need = $false
    foreach ($k in $w.Files.Keys) {
        $t = Join-Path $Dest $w.Files[$k]
        if (-not (Test-Path $t) -or (Sha $t) -ne $WrapperSha[$w.Files[$k]]) { $need = $true }
    }
    foreach ($d in $w.Folders) { if (-not (Test-Path (Join-Path $Dest $d.TrimEnd('/')))) { $need = $true } }
    if (-not $need) { Say ("  ok (already there)  " + $w.What); continue }

    $zip = $null
    $places = @($root, $kit)
    if ($env:USERPROFILE) { $places += (Join-Path $env:USERPROFILE 'Downloads') }
    foreach ($place in $places) {
        $c = Join-Path $place $w.Zip
        if ((Test-Path $c) -and ((Sha $c) -eq $w.Sha)) { $zip = $c; break }
    }
    if (-not $zip -and -not $NoDownload) {
        Say ("  " + $w.What + ' is needed. Official download: ' + $w.Url)
        if (Ask '  Download it now?') {
            $tmp = Join-Path $root $w.Zip
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
                (New-Object Net.WebClient).DownloadFile($w.Url, $tmp)
            } catch { Say ('  download failed: ' + $_.Exception.Message) }
            if (Test-Path $tmp) {
                if ((Sha $tmp) -eq $w.Sha) { $zip = $tmp }
                else { Say '  the downloaded file is not the version this kit was tested with, so it was not used.' }
            }
        }
    }
    if (-not $zip) {
        $wrappersOk = $false
        Say ("  MISSING: " + $w.What + ". Download " + $w.Url)
        Say ("  put " + $w.Zip + " next to INSTALL.bat (don't unpack it) and run INSTALL.bat again.")
        continue
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($e in $z.Entries) {
            $name = $e.FullName.Replace('\', '/')
            $target = $null
            if ($w.Files.ContainsKey($name)) { $target = Join-Path $Dest $w.Files[$name] }
            else {
                foreach ($d in $w.Folders) {
                    if ($name.StartsWith($d) -and -not $name.EndsWith('/')) { $target = Join-Path $Dest ($name.Replace('/', [IO.Path]::DirectorySeparatorChar)) }
                }
            }
            if (-not $target) { continue }
            $dir = Split-Path -Parent $target
            if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir | Out-Null }
            $in = $e.Open()
            try {
                $o = [IO.File]::Create($target)
                try { $in.CopyTo($o) } finally { $o.Dispose() }
            } finally { $in.Dispose() }
        }
    } finally { $z.Dispose() }
    foreach ($k in $w.Files.Keys) {
        if ((Sha (Join-Path $Dest $w.Files[$k])) -ne $WrapperSha[$w.Files[$k]]) { Stop-Kit ($w.Files[$k] + ' from ' + $w.Zip + ' is not the tested file.') }
    }
    Say ("  installed  " + $w.What)
}

# ---------------------------------------------------------------- wrapper settings, sized for this screen
Step 'Settings for the wrappers'
$sw = $ScreenWidth; $sh = $ScreenHeight
if (-not $sw -or -not $sh) {
    try {
        foreach ($v in (Get-CimInstance Win32_VideoController)) {
            if ($v.CurrentVerticalResolution -and [int]$v.CurrentVerticalResolution -gt $sh) {
                $sw = [int]$v.CurrentHorizontalResolution; $sh = [int]$v.CurrentVerticalResolution
            }
        }
    } catch { }
}
if (-not $sw -or -not $sh) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds
        $sw = $b.Width; $sh = $b.Height
    } catch { }
}
if (-not $sw -or -not $sh -or $sh -lt 480) { $sw = 1920; $sh = 1080 }
# 4:3 picture and 16:9 picture, as big as fits this screen
$h43 = $sh; $w43 = [int][Math]::Round($sh * 4 / 3)
if ($w43 -gt $sw) { $w43 = $sw; $h43 = [int][Math]::Round($sw * 3 / 4) }
$h169 = $sh; $w169 = [int][Math]::Round($sh * 16 / 9)
if ($w169 -gt $sw) { $w169 = $sw; $h169 = [int][Math]::Round($sw * 9 / 16) }
Say "  screen ${sw}x${sh}: 4:3 picture drawn at ${w43}x${h43}, widescreen at ${w169}x${h169}"
$latin = [Text.Encoding]::GetEncoding(28591)
foreach ($n in @('dgVoodoo.conf', 'dgVoodoo.conf.wide169', 'dgVoodoo.conf.d3d1600', 'dgVoodoo.conf.nosync', 'dgVoodoo.conf.wide169nosync', 'ddraw.ini', 'ddraw.ini.multicore')) {
    $text = [IO.File]::ReadAllText((Join-Path (Join-Path $kit 'configs') $n), $latin)
    if ($n -notlike 'ddraw.ini*') {
        $text = $text.Replace('= 3840x2160', "= ${w169}x${h169}").Replace('= 2880x2160', "= ${w43}x${h43}")
    }
    $t = Join-Path $Dest $n
    if (Test-Path $t) {
        $old = [IO.File]::ReadAllText($t, $latin)
        if ($old -eq $text) { Say "  ok (already there)  $n"; continue }
        if (-not (Test-Path ($t + '.before-kit'))) { Copy-Item $t ($t + '.before-kit'); Say "  your old $n is kept as $n.before-kit" }
    }
    [IO.File]::WriteAllText($t, $text, $latin)
    Say "  wrote  $n"
}

# ---------------------------------------------------------------- launchers, settings file, tuner
Step 'Launchers'
Copy-Item (Join-Path $kit 'i76-tune.ps1') (Join-Path $Dest 'i76-tune.ps1') -Force
foreach ($f in (Get-ChildItem (Join-Path $kit 'launchers'))) {
    $t = Join-Path $Dest $f.Name
    if ($f.Name -eq 'i76-settings.ini' -and (Test-Path $t)) {
        Say '  kept your i76-settings.ini'
        # settings that came with a later kit: add their lines, leave everything else as it is
        $mine = [IO.File]::ReadAllText($t, $latin)
        foreach ($line in [IO.File]::ReadAllLines($f.FullName, $latin)) {
            if ($line -match '^\s*(\w+)\s*=' -and $mine -notmatch ('(?m)^\s*' + $Matches[1] + '\s*=')) {
                if (-not $mine.EndsWith("`n")) { $mine += "`r`n" }
                $mine += $line + "`r`n"
                [IO.File]::WriteAllText($t, $mine, $latin)
                Say ('  added the new setting: ' + $line.Trim())
            }
        }
        continue
    }
    Copy-Item $f.FullName $t -Force
    Say ('  ' + $f.Name)
}

# files that came out of a downloaded zip carry Windows' "from the internet" mark; take it off ours
try { Get-ChildItem $Dest -File | Where-Object { $_.Name -like '*.bat' -or $_.Name -eq 'i76-tune.ps1' } | Unblock-File -ErrorAction SilentlyContinue } catch { }

# ---------------------------------------------------------------- controller setup app
Step 'Controller setup app'
$csc = $null
if ($env:WINDIR) {
    foreach ($c in @('Framework64', 'Framework')) {
        $p = Join-Path $env:WINDIR ("Microsoft.NET\$c\v4.0.30319\csc.exe")
        if (-not $csc -and (Test-Path $p)) { $csc = $p }
    }
}
$cs = Join-Path $kit 'controller-setup'
$appOk = $false
if ($csc) {
    $exe = Join-Path $Dest 'I76ControllerSetup.exe'
    $ErrorActionPreference = 'Continue'
    $log = & $csc /nologo /target:winexe /optimize+ /platform:anycpu ("/out:" + $exe) /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Core.dll (Join-Path (Join-Path $cs 'src') '*.cs') 2>&1
    $built = ($LASTEXITCODE -eq 0)
    $ErrorActionPreference = 'Stop'
    if ($built -and (Test-Path $exe)) {
        $appOk = $true
        Copy-Item (Join-Path $cs 'README.md') (Join-Path $Dest 'I76ControllerSetup-README.txt') -Force
        Say '  built I76ControllerSetup.exe from the source in this kit (it sits next to nitro.exe)'
    } else {
        Say '  could not build the controller app:'
        $log | ForEach-Object { Say ('    ' + $_) }
    }
} else {
    Say '  skipped: the C# compiler that comes with Windows (.NET Framework 4) was not found.'
}

# ---------------------------------------------------------------- A3D sound fix (per user)
Step 'Sound fix'
$clsid = '{D8F1EEE0-F634-11CF-8700-00A0245D918B}'
$on = @('@echo off',
    "rem Registers the game's own dll\a3d.dll (Aureal A3D) for YOUR Windows user only. Without it the game falls back to a",
    'rem sound path that leaves the last effect looping. Nothing machine-wide. Undo: OPTIONAL-sound-fix-OFF.bat',
    ('reg add "HKCU\Software\Classes\WOW6432Node\CLSID\' + $clsid + '" /ve /d "A3d Object" /f >nul'),
    ('reg add "HKCU\Software\Classes\WOW6432Node\CLSID\' + $clsid + '\InprocServer32" /ve /d "%~dp0dll\a3d.dll" /f >nul'),
    ('reg add "HKCU\Software\Classes\WOW6432Node\CLSID\' + $clsid + '\InprocServer32" /v ThreadingModel /d Apartment /f >nul'),
    'reg add "HKCU\Software\Classes\A3d" /ve /d "A3d Object" /f >nul',
    ('reg add "HKCU\Software\Classes\A3d\CLSID" /ve /d "' + $clsid + '" /f >nul'),
    'echo Sound fix is on for this Windows user.')
$off = @('@echo off',
    'rem Takes the per-user A3D registration from OPTIONAL-sound-fix-ON.bat out again.',
    ('reg delete "HKCU\Software\Classes\WOW6432Node\CLSID\' + $clsid + '" /f >nul 2>nul'),
    'reg delete "HKCU\Software\Classes\A3d" /f >nul 2>nul',
    'echo Sound fix is off for this Windows user.')
[IO.File]::WriteAllText((Join-Path $Dest 'OPTIONAL-sound-fix-ON.bat'), (($on -join "`r`n") + "`r`n"), [Text.Encoding]::ASCII)
[IO.File]::WriteAllText((Join-Path $Dest 'OPTIONAL-sound-fix-OFF.bat'), (($off -join "`r`n") + "`r`n"), [Text.Encoding]::ASCII)
$soundOn = $false
if ($NoSoundFix -or -not $onWindows) {
    Say '  not switched on. Run OPTIONAL-sound-fix-ON.bat in the game folder if a sound effect keeps looping.'
} elseif (-not (Test-Path (Join-Path (Join-Path $Dest 'dll') 'a3d.dll'))) {
    Say '  skipped: dll\a3d.dll is not in this game folder.'
} else {
    Say "  The game's sound needs its own dll\a3d.dll registered, or the last sound effect can loop forever."
    Say '  This writes two keys for your Windows user only (no admin). OPTIONAL-sound-fix-OFF.bat removes them.'
    if (Ask '  Switch the sound fix on?') {
        $ErrorActionPreference = 'Continue'
        & (Join-Path $Dest 'OPTIONAL-sound-fix-ON.bat') | ForEach-Object { Say ('  ' + $_) }
        $ErrorActionPreference = 'Stop'
        $soundOn = $true
    } else { Say '  left off.' }
}

# ---------------------------------------------------------------- done
Step 'Done'
if (-not $wrappersOk) {
    Say 'NOT READY YET: a graphics wrapper is missing (see above). Get the zip, then run INSTALL.bat again.'
    exit 2
}
Say "Your patched game is in: $Dest"
Say 'To play, open that folder and run:'
Say '    PLAY-custom-settings-glide-cncddraw-menus.bat'
Say 'It reads i76-settings.ini (next to it): detail distances, frame rate, VSync, GroundFixes = on or off, Widescreen = 16:9 or off.'
Say 'Leave the black launcher window open while you play. Other launchers: see READ-ME-FIRST.txt.'
if ($appOk) { Say 'Controller: run I76ControllerSetup.exe in that folder.' }
Say 'In the game, set Options > Graphics detail sliders to the top (Terrain Resolution High, Visibility Range max).'
exit 0
