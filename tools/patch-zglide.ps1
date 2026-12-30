<#
.SYNOPSIS
  Patches Interstate '76 Nitro's Glide renderer (zglide.dll) to fix the "tires in the sky"
  texture mix-ups. See docs/glide-texture-bug.md for the analysis.

.DESCRIPTION
  Reads the ORIGINAL zglide.dll (132,608 bytes, SHA-256 c3004f8c...e5cf7) and writes a patched
  copy. The original is never modified. Every patch checks the bytes it replaces first.

  Fixes:
    1 boundary   the 2 MB boundary jump always went to 2 MB; now goes to the next boundary,
                 and the texture remembers its real address (it used to keep the old one)
    2 one-tmu    never spill into a second texture unit: the renderer only ever switches
                 unit 0 on, so textures on unit 1 are drawn with whatever unit 0 holds
    3 free       answer the game's "is this texture loaded" (SetState 11) and "forget this
                 texture" (SetState 12) calls, which the Direct3D renderer handles and the
                 Glide one ignored
    4 count      UpdateTexture left a dead entry in the sorted cache table
    5 table-full when all 1024 cache entries are used, reuse or flush instead of silently
                 drawing with the wrong texture

.EXAMPLE
  .\patch-zglide.ps1 -In zglide.orig.dll -Out zglide.patched.dll
#>
param(
    [Parameter(Mandatory)] [string] $In,
    [Parameter(Mandatory)] [string] $Out,
    [string[]] $Skip = @()      # names of fixes to leave out, for testing (boundary, one-tmu, free, count, table-full, flush-now)
)
$ErrorActionPreference = 'Stop'
$OrigSha = 'C3004F8C250A6F7B745791991AEF4BD13214E188A6DD4307F632E449D8FE5CF7'

$inPath = (Resolve-Path $In).Path
if ((Get-FileHash $inPath -Algorithm SHA256).Hash -ne $OrigSha) { throw "$In is not the original zglide.dll (SHA-256 mismatch). Patch only from the original." }
[byte[]] $b = [IO.File]::ReadAllBytes($inPath)

$TextRva = 0x1000; $TextRaw = 0x400
function Off([int] $rva) { $rva - $TextRva + $TextRaw }
function HexBytes([string] $hex) { [byte[]] (($hex -replace '[^0-9a-fA-F]', '') -split '(..)' | Where-Object { $_ } | ForEach-Object { [Convert]::ToByte($_, 16) }) }
function Rel32([int] $fromNext, [int] $to) { [BitConverter]::GetBytes([int]($to - $fromNext)) }
function Patch([int] $rva, [byte[]] $old, [byte[]] $new, [string] $what) {
    if ($old.Length -ne $new.Length) { throw "$what : length mismatch" }
    $o = Off $rva
    for ($i = 0; $i -lt $old.Length; $i++) { if ($b[$o + $i] -ne $old[$i]) { throw ("{0}: unexpected byte at RVA 0x{1:x}" -f $what, ($rva + $i)) } }
    [Array]::Copy($new, 0, $b, $o, $new.Length)
}

# --- base relocation table helpers (.reloc at RVA 0x183000, raw 0x1DA00) -------------------
$pe = [BitConverter]::ToInt32($b, 0x3c)
$relocRva = [BitConverter]::ToInt32($b, $pe + 24 + 96 + 40)
$relocSize = [BitConverter]::ToInt32($b, $pe + 24 + 96 + 44)
if ($relocRva -ne 0x183000) { throw 'unexpected .reloc location' }
$relocRaw = 0x1DA00
function RelocSlots([int] $page) {
    # file offsets of the 16-bit entries of the block for this page
    $p = $relocRaw
    while ($p -lt $relocRaw + $relocSize) {
        $va = [BitConverter]::ToInt32($b, $p); $sz = [BitConverter]::ToInt32($b, $p + 4)
        if ($sz -lt 8) { break }
        if ($va -eq $page) { return ,@(for ($e = $p + 8; $e -lt $p + $sz; $e += 2) { $e }) }
        $p += $sz
    }
    throw ("no reloc block for page 0x{0:x}" -f $page)
}
function RemoveReloc([int] $rva) {
    $want = 0x3000 -bor ($rva -band 0xFFF)
    foreach ($e in (RelocSlots ($rva -band -bnot 0xFFF))) {
        if ([BitConverter]::ToUInt16($b, $e) -eq $want) { $b[$e] = 0; $b[$e + 1] = 0; return }
    }
    throw ("reloc entry for RVA 0x{0:x} not found" -f $rva)
}
function AddReloc([int] $rva) {
    # reuse an entry freed by RemoveReloc in the same page block (type 0 = padding, skipped by the loader)
    foreach ($e in (RelocSlots ($rva -band -bnot 0xFFF))) {
        if ([BitConverter]::ToUInt16($b, $e) -eq 0) { [Array]::Copy([BitConverter]::GetBytes([uint16](0x3000 -bor ($rva -band 0xFFF))), 0, $b, $e, 2); return }
    }
    throw ("no free reloc slot for RVA 0x{0:x}" -f $rva)
}

$done = @()

# --- 1 boundary: fcn.10001930, RVA 0x1a95, 36 bytes -----------------------------------------
# old: if (end > counter<<20) { next = 0x200000; counter += 2 }          (always 2 MB, end not redone)
# new: b = (next + 2MB) & ~(2MB-1); if (end > b) { end = b + size; next = b; entry.addr = b }
if ($Skip -notcontains 'boundary') {
    Patch 0x1a95 (HexBytes '8b0d98f80110 c1e114 3bf9 7e17 a198f80110 c70520fd011000002000 83c002 a398f80110') `
                 (HexBytes 'a120fd0110 8d8800002000 81e10000e0ff 3bf9 7e0f 2bf8 03f9 890d20fd0110 894e1c 9090') 'boundary'
    0x1a97, 0x1aa3, 0x1aa9, 0x1ab5 | ForEach-Object { RemoveReloc $_ }
    0x1a96, 0x1ab0 | ForEach-Object { AddReloc $_ }
    $done += 'boundary'
}

# --- 2 one-tmu: FirstDevice, RVA 0x1d7e -----------------------------------------------------
# old: mov ecx,[esp+20h] (TMU count from grSstQueryHardware) ; new: xor ecx,ecx / inc ecx / nop
if ($Skip -notcontains 'one-tmu') {
    Patch 0x1d7e (HexBytes '8b4c2420') (HexBytes '33c9 41 90') 'one-tmu'
    $done += 'one-tmu'
}

# --- 4 count: UpdateTexture, RVA 0x34f5: inc edx -> nop (removed entry really leaves the table)
if ($Skip -notcontains 'count') {
    Patch 0x34f5 (HexBytes '42') (HexBytes '90') 'count'
    $done += 'count'
}

# --- 5 table-full: fcn.10001850 -------------------------------------------------------------
# old: if (count >= capacity) return;   new: go to the out-of-memory path (reuse a slot or flush)
if ($Skip -notcontains 'table-full') {
    Patch 0x189f (HexBytes '7d5c') (HexBytes '7d60') 'table-full jge'
    Patch 0x1901 (HexBytes '909090909090') (HexBytes '8b5c2414 ebde') 'table-full stub'   # mov ebx,[esp+14h] / jmp 100018e5
    $done += 'table-full'
}

# --- 3 free: SetState 11 (query) and 12 (free), code in the slack at the end of .text -------
if ($Skip -notcontains 'free') {
    if ($Skip -contains 'count') { throw "'free' needs 'count' (it reuses UpdateTexture's removal code)" }
    $cave = 0x17b7c                       # first byte after the original code; 132 zero bytes follow
    $here = $cave + 0x17                  # address the call/pop pair yields (position independent, no relocs needed)
    [byte[]] $c = @()
    $c += HexBytes '83f808'                                   # 00 cmp eax,8            (eax = state-2)
    $c += HexBytes '0f86'; $c += Rel32 ($cave + 0x09) 0x2ddc  # 03 jbe  -> original jump table
    $c += HexBytes '83e809'                                   # 09 sub eax,9            (0 = query, 1 = free)
    $c += HexBytes '83f801'                                   # 0c cmp eax,1
    $c += HexBytes '7740'                                     # 0f ja   ret0 (51)
    $c += HexBytes '50'                                       # 11 push eax
    $c += HexBytes 'e800000000'                               # 12 call $+5
    $c += HexBytes '59'                                       # 17 pop ecx
    $c += HexBytes '8b91'; $c += Rel32 $here 0x1fd4c          # 18 mov edx,[ecx+d]      (cache table)
    $c += HexBytes '85d2'                                     # 1e test edx,edx
    $c += HexBytes '742e'                                     # 20 jz   pop_ret0 (50)   (no device yet)
    $c += HexBytes '8d442404'                                 # 22 lea eax,[esp+4]      (fake texture struct: [eax+8] = key)
    $c += HexBytes '50'                                       # 26 push eax
    $c += HexBytes '8bc4'                                     # 27 mov eax,esp          (pointer to it)
    $c += HexBytes '8d89'; $c += Rel32 $here 0x1910           # 29 lea ecx,[ecx+d]      (key compare function)
    $c += HexBytes '51 50 52'                                 # 2f push ecx / eax / edx
    $c += HexBytes 'e8'; $c += Rel32 ($cave + 0x37) 0x48b0    # 32 call binary search
    $c += HexBytes '83c410'                                   # 37 add esp,10h
    $c += HexBytes '59'                                       # 3a pop ecx              (0 = query, 1 = free)
    $c += HexBytes '85c0'                                     # 3b test eax,eax
    $c += HexBytes '7410'                                     # 3d jz   ret (4f)        (not cached: return 0)
    $c += HexBytes 'e30b'                                     # 3f jecxz found_query (4c)
    $c += HexBytes '53 55 56 57'                              # 41 push ebx / ebp / esi / edi
    $c += HexBytes '8bf8'                                     # 45 mov edi,eax
    $c += HexBytes 'e9'; $c += Rel32 ($cave + 0x4c) 0x34cf    # 47 jmp  UpdateTexture's "drop this entry" tail
    $c += HexBytes '33c0 40'                                  # 4c xor eax,eax / inc eax
    $c += HexBytes 'c3'                                       # 4f ret
    $c += HexBytes '59'                                       # 50 pop ecx
    $c += HexBytes '33c0'                                     # 51 xor eax,eax
    $c += HexBytes 'c3'                                       # 53 ret
    if ($c.Length -ne 0x54) { throw "cave length $($c.Length)" }
    Patch $cave (New-Object byte[] $c.Length) $c 'free cave'
    [byte[]] $j = HexBytes 'e9'; $j += Rel32 (0x2dd7 + 5) $cave
    Patch 0x2dd7 (HexBytes '83f808 7750') $j 'free hook'
    $done += 'free'
}

# --- 6 flush-now: fcn.10001850, RVA 0x18f3 --------------------------------------------------
# old: nothing reusable -> set the "flush at end of frame" flag, leave the wrong texture bound, drop the frame
# new: nothing reusable -> flush the cache now and load the texture into the empty memory.
#      Glide draws each triangle as it is sent, so textures of triangles already drawn are not needed any more.
#      Only if the cache is already empty (texture larger than the whole card) fall back to the old flag.
if ($Skip -notcontains 'flush-now') {
    $cave2 = 0x17bd0                      # right after the 'free' code
    $here2 = $cave2 + 5
    [byte[]] $c = @()
    $c += HexBytes 'e800000000'                                 # 00 call $+5
    $c += HexBytes '59'                                         # 05 pop ecx
    $c += HexBytes '8b81'; $c += Rel32 $here2 0x1fd4c           # 06 mov eax,[ecx+d]      (cache table)
    $c += HexBytes '83780400'                                   # 0c cmp dword [eax+4],0  (entries in use)
    $c += HexBytes '740a'                                       # 10 je   nofit (1c)
    $c += HexBytes 'e8'; $c += Rel32 ($cave2 + 0x17) 0x17f0     # 12 call flush-all
    $c += HexBytes 'e9'; $c += Rel32 ($cave2 + 0x1c) 0x1893     # 17 jmp  "load as a new texture"
    $c += HexBytes 'c781'; $c += Rel32 $here2 0x178ea0; $c += HexBytes '01000000'   # 1c mov dword [ecx+d],1 (old flag)
    $c += HexBytes 'e9'; $c += Rel32 ($cave2 + 0x2b) 0x18fd     # 26 jmp  function exit
    if ($c.Length -ne 0x2b) { throw "cave2 length $($c.Length)" }
    Patch $cave2 (New-Object byte[] $c.Length) $c 'flush-now cave'
    [byte[]] $j = HexBytes 'e9'; $j += Rel32 (0x18f3 + 5) $cave2; $j += HexBytes '9090909090'
    Patch 0x18f3 (HexBytes 'c705a08e171001000000') $j 'flush-now hook'
    RemoveReloc 0x18f5
    $done += 'flush-now'
}

# .text VirtualSize 0x16B7C -> 0x16C00 so the added code is inside the section
if ($done -contains 'free' -or $done -contains 'flush-now') {
    $vs = $pe + 24 + 224 + 8
    if ([BitConverter]::ToInt32($b, $vs) -ne 0x16B7C) { throw 'unexpected .text VirtualSize' }
    [Array]::Copy([BitConverter]::GetBytes([int]0x16C00), 0, $b, $vs, 4)
}

$outPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
if ($outPath -eq $inPath) { throw 'refusing to overwrite the original' }
[IO.File]::WriteAllBytes($outPath, $b)
"patched: $($done -join ', ')"
"wrote $outPath"
"SHA-256 $((Get-FileHash $outPath -Algorithm SHA256).Hash)"


