# Glide "tires in the sky" texture corruption

**Symptom:** in `-glide` mode with high texture settings, the sky and ground get painted with
the wrong textures (tires, fire). Pausing (Esc) clears it for a while, lower texture settings
and a bigger emulated card only delay it. Seen for years, with nGlide and dgVoodoo2 alike.

**Cause:** a bug in the game's own Glide renderer, `zglide.dll`
(SHA-256 `c3004f8c...5cf7`). It hands out texture memory on the 3dfx card with a bump
allocator (`[0x1001fd20]` = next free address). Voodoo cards can't have a texture cross a
2 MB boundary, so the allocator tracks the next boundary in MB in `[0x1001f898]`
(starts at 2). When a texture would cross it, the code does:

```
mov eax, [0x1001f898]
mov dword [0x1001fd20], 0x200000   ; BUG: always jumps to 2 MB
add eax, 2
mov [0x1001f898], eax
```

The first crossing (at 2 MB) is right by luck. Every later one (4 MB, 6 MB, ...) sends the
allocator back to 2 MB, and new textures get uploaded on top of ones still in use. It also
doesn't recompute the end address after jumping, and the boundary counter is never reset
when the allocator moves to the second texture unit or flushes, so boundaries get skipped.

**Fix** (`tools/patch_zglide.py`, 36 bytes at RVA `0x1a95` plus 4 relocation entries):
compute the next boundary from the current address instead of the counter.

```
mov eax, [0x1001fd20]           ; old next-free
lea ecx, [eax + 0x200000]
and ecx, 0xFFE00000             ; next 2 MB boundary
cmp edi, ecx                    ; edi = old + size
jle done
sub edi, eax
add edi, ecx                    ; edi = boundary + size, so the max-address check is right
mov [0x1001fd20], ecx
```

When the card is really full, the existing max-address check now fails properly and the
game's own evict-and-reuse path kicks in, instead of silently overwriting.

Patched file SHA-256: `5e3079e1beda3ef61d4ffdf4b3d76ed86e8a3ee444668884ba2b8f18dc1028f0`.
Status: built and checked by disassembly, **not yet play-tested**.
