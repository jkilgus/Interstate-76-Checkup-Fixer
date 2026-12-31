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
; MENU build (-DMENU): the in-mission Escape menu is a fixed-size picture pasted
; 1:1 into the frame, so the wide pixels make it too wide and, at 1600x1200, small.
; Its unlock call sets menuflag; unlockhook then draws it scaled (2x across,
; 2*FW/LW down, less if it would not fit) instead of 1:1.
%define menuflag    0x673e2c
%define MX0         0x5faf9c    ; menu rectangle in the game's 2D surface
%define MY0         0x5fafa0
%define MX1         0x5fafa4
%define MY1         0x5fafa8
%define FW          (LW + 2*MARGIN)
%define STEPY0      (0x8000 * LW / FW)      ; source rows per output row, 16.16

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
%ifdef MENU
    cmp dword [menuflag], 0
    je .nomenu
    mov dword [menuflag], 0
    cld
    call menustretch
.nomenu:
%endif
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

%ifdef MENU
align 4
menuunlock:                     ; replaces "call [unlock]" in the menu draw (0x49dc1f)
    mov dword [menuflag], 1
    push dword [esp+4]
    call dword [0x653f40]
    add esp, 4
    mov dword [menuflag], 0
    ret

align 4
menustretch:                    ; esi = private buffer, ebx = frame buffer (both kept)
    push esi
    push ebx
    sub esp, 32                 ; 0 w, 4 h, 8 stepy, 12 stepx, 16 out_w, 20 out_h, 24 y acc, 28 rows left
    mov eax, [MX1]
    sub eax, [MX0]
    jle .done
    mov [esp], eax
    mov ecx, [MY1]
    sub ecx, [MY0]
    jle .done
    mov [esp+4], ecx
    cmp dword [MX0], 0
    jl .done
    cmp dword [MY0], 0
    jl .done
    cmp dword [MX1], LW
    jg .done
    cmp dword [MY1], FH
    jg .done
    mov edx, STEPY0
    cmp ecx, (FH * STEPY0) >> 16
    jle .sy
    mov eax, ecx                ; too tall for the full scale: fit the frame height
    shl eax, 16
    xor edx, edx
    mov ebp, FH
    div ebp
    lea edx, [eax+1]
.sy:
    mov [esp+8], edx
    mov eax, edx                ; stepx = stepy * FW / LW
    mov ebp, FW
    mul ebp
    mov ebp, LW
    div ebp
    mov [esp+12], eax
    mov eax, [esp]
    shl eax, 16
    xor edx, edx
    div dword [esp+12]
    test eax, eax
    jz .done
    mov [esp+16], eax
    mov eax, [esp+4]
    shl eax, 16
    xor edx, edx
    div dword [esp+8]
    test eax, eax
    jz .done
    mov [esp+20], eax
    mov eax, [esp]              ; left = MARGIN + centre - out_w/2
    shr eax, 1
    add eax, [MX0]
    add eax, MARGIN
    mov edx, [esp+16]
    shr edx, 1
    sub eax, edx
    js .done
    mov edx, eax
    add edx, [esp+16]
    cmp edx, FW
    jg .done
    mov ecx, [esp+4]            ; top = centre - out_h/2, kept inside the frame
    shr ecx, 1
    add ecx, [MY0]
    mov edx, [esp+20]
    shr edx, 1
    sub ecx, edx
    jns .topok
    xor ecx, ecx
.topok:
    mov edx, ecx
    add edx, [esp+20]
    cmp edx, FH
    jle .hok
    mov edx, FH
    sub edx, ecx
    mov [esp+20], edx
.hok:
    imul ecx, [stride]
    lea ebx, [ebx+eax*2]
    add ebx, ecx                ; ebx = first output row
    mov eax, [MY0]
    imul eax, eax, LW*2
    add esi, eax
    mov eax, [MX0]
    lea esi, [esi+eax*2]        ; esi = menu's top left in the private buffer
    mov dword [esp+24], 0
    mov eax, [esp+20]
    mov [esp+28], eax
.orow:
    mov eax, [esp+24]
    shr eax, 16
    imul eax, eax, LW*2
    lea ebp, [esi+eax]          ; source row
    mov edi, ebx
    mov ecx, [esp+16]
    xor edx, edx
.opix:
    mov eax, edx
    shr eax, 16
    mov ax, [ebp+eax*2]
    cmp ax, KEY
    je .skip
    mov [edi], ax
.skip:
    add edi, 2
    add edx, [esp+12]
    dec ecx
    jnz .opix
    add ebx, [stride]
    mov eax, [esp+8]
    add [esp+24], eax
    dec dword [esp+28]
    jnz .orow
    mov edx, [esp+4]            ; wipe the 1:1 copy so the normal pass skips it
.frow:
    mov edi, esi
    mov ecx, [esp]
    mov eax, KEY
    rep stosw
    add esi, LW*2
    dec edx
    jnz .frow
.done:
    add esp, 32
    pop ebx
    pop esi
    ret
%endif
