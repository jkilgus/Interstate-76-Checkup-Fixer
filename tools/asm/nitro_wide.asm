; Widescreen cave for nitro.exe (lives in the clock patch's cave, after its code).
; Build: nasm -f bin -DLW=1200 -DFH=1200 -DMARGIN=200 nitro_wide.asm -o nitro_wide.bin
;
; The game keeps a 4:3 Glide frame (FW x FH, e.g. 1600x1200) that the wrapper
; stretches over a wide screen. Everything the game draws is told the screen is
; only LW wide (LW = FW * (4/3) / screen aspect), which makes its pixels look
; wide to the engine; the engine already corrects for that (320x200 heritage).
;  - 2D (HUD, text, mirror) is drawn into a private LW x FH buffer and copied
;    into the middle of the real frame buffer when the game unlocks it.
;  - 3D goes through Glide; zglide.dll adds MARGIN to every X.
;  - the frame cameras get their frustum widened by MARGIN on each side, so
;    the 3D fills the whole frame while the HUD stays a centred 4:3 block.
bits 32
org 0x4c0740
%define HeapAlloc   0x4c1128
%define game_heap   0x591294
%define UnlockDisp  0x60b6ec
%define K01         0x4c4cf4
; scratch in the zero tail of .data's last page (clock patch uses 0x673e00-0x673e17)
%define priv        0x673e20
%define lfb         0x673e24
%define stride      0x673e28
%define KEY         0xF81F

lockhook:                       ; after LockDisplay: eax = frame buffer, [esp+0x10] = its stride
    mov [lfb], eax
    mov edx, [esp+0x10]
    mov [stride], edx
    mov eax, [priv]
    test eax, eax
    jnz .have
    push LW*FH*2 + 64
    push 0
    push dword [game_heap]
    call dword [HeapAlloc]
    mov [priv], eax
    push edi
    mov edi, eax
    mov ecx, LW*FH
    mov eax, KEY
    cld
    rep stosw
    pop edi
    mov eax, [priv]
.have:
    mov edx, LW                 ; surface width the game will see
    ret

align 4
unlockhook:                     ; copy what the game drew into the real frame buffer, then unlock
    pushad
    mov esi, [priv]
    test esi, esi
    jz .out
    mov ebx, [lfb]
    test ebx, ebx
    jz .out
    add ebx, MARGIN*2
    mov edx, FH
    cld
.row:
    mov edi, esi
    mov ecx, LW
.scan:
    mov eax, KEY
    repe scasw
    je .rowdone
    mov ax, [edi-2]
    mov ebp, edi
    sub ebp, esi
    mov [ebx+ebp-2], ax
    mov word [edi-2], KEY
    test ecx, ecx
    jnz .scan
.rowdone:
    add esi, LW*2
    add ebx, [stride]
    dec edx
    jnz .row
.out:
    popad
    jmp dword [UnlockDisp]

align 4
camhook:                        ; in the frustum builder, esi = camera, clip floats just stored
    push eax
    mov eax, [esi+0x3c]
    mov eax, [eax+0x14]
    test eax, eax
    jz .skip
    cmp eax, [priv]
    jne .skip
    fld dword [esi+0x1c]
    fsub dword [marginf]
    fstp dword [esi+0x1c]
    fld dword [esi+0x24]
    fadd dword [marginf]
    fstp dword [esi+0x24]
.skip:
    pop eax
    fdiv dword [esi+8]          ; replaced instructions
    fld dword [K01]
    ret

align 4
marginf: dd __float32__(MARGINF)
