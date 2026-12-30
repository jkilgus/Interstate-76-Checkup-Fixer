bits 32
org 0x4c0400
%define GetModuleHandleA 0x4c1118
%define GetProcAddress   0x4c1138
%define RAWDT            0x503fd0
%define K005             0x4c1e54
%define K20              0x4c14ec
; scratch in the zero tail of .data's last page
%define qpc_fn   0x673e00
%define divisor  0x673e04
%define now      0x673e08
%define freq     0x673e10

tick:                               ; replaces GetTickCount in the frame timer
    cmp dword [qpc_fn], 0
    jne .have
    call init
.have:
    push now
    call dword [qpc_fn]
    mov ecx, [divisor]
    mov eax, [now+4]
    xor edx, edx
    div ecx
    mov eax, [now]
    div ecx                         ; eax = low 32 bits of QPC / divisor (1/8 ms units)
    ret

init:
    push esi
    push s_kernel
    call dword [GetModuleHandleA]
    mov esi, eax
    push s_qpf
    push esi
    call dword [GetProcAddress]
    push freq
    call eax
    mov eax, [freq]
    xor edx, edx
    mov ecx, 8000
    div ecx
    test eax, eax
    jnz .ok
    inc eax
.ok:
    mov [divisor], eax
    push s_winmm
    call dword [GetModuleHandleA]
    test eax, eax
    jz .skip
    push s_tbp
    push eax
    call dword [GetProcAddress]
    test eax, eax
    jz .skip
    push 1
    call eax                        ; timeBeginPeriod(1)
.skip:
    push s_qpc
    push esi
    call dword [GetProcAddress]
    mov [qpc_fn], eax
    pop esi
    ret

cloud:                              ; cloud drift per second, not per frame
    fxch st2
    fdiv dword [RAWDT]
    fmul dword [K005]
    fstp dword [esp+0x10]
    jmp 0x4345f3

align 4
k_unit:   dd 0.000125               ; seconds per tick unit
s_kernel: db "KERNEL32.dll",0
s_winmm:  db "WINMM.dll",0
s_qpc:    db "QueryPerformanceCounter",0
s_qpf:    db "QueryPerformanceFrequency",0
s_tbp:    db "timeBeginPeriod",0

; --- added after the first CLOCK build; appended so earlier addresses stay put ---
align 4
keyramp:                            ; held-key axis ramp: value += velocity * dt / 0.05
    fild dword [eax]                ; eax -> velocity, esi -> axis record
    fmul dword [RAWDT]
    fmul dword [K20]
    push eax
    fistp dword [esp]
    pop ecx
    mov edx, [esi+0x1c]
    add edx, ecx
    ret

align 4
trackscale:                         ; tracking camera pitch/yaw rate: degrees per 0.05 s, not per frame
    fmul dword [0x4c2098]
    fmul dword [RAWDT]
    fmul dword [K20]
    ret

align 4
k_idle: dd 0.075
flamegate:                          ; flamethrower tick 0x42b460, per active flamer: esi = flamer, edi = 0
    cmp dword [esi+0x10], edi       ; a shot landed on this flamer this frame?
    je .idle
    mov dword [esi+0x20], edi       ; +0x20 is a spare field: seconds since the last shot
.skip:
    add esp, 4
    jmp 0x42b575                    ; keep the flame as it is
.idle:
    cmp dword [esi+0x20], 0x3e4ccccd ; garbage or over 0.2 s: start again
    jbe .ok
    mov dword [esi+0x20], edi
.ok:
    fld dword [esi+0x20]
    fadd dword [RAWDT]
    fcom dword [k_idle]
    fnstsw ax
    test ah, 1
    jz .retract
    fstp dword [esi+0x20]
    jmp .skip
.retract:
    fsub dword [0x4c1e54]           ; one retract step (2 segments) per 0.05 s, as at 20 FPS
    fstp dword [esi+0x20]
    ret

align 4
fps20:                              ; AI speed controller 0x4057c0: wanted acceleration = speed error * FPS.
    fld dword [K20]                 ; Pin it to the 20 FPS value so the computer driver keeps its stock gain.
    ret

align 4
mortaim:                            ; mortar shell 0x4a4a60, in flight: ebp = shell, [esp+0x24] = this frame's move
    fld dword [esp+0x188]           ; the update's dt argument
    fmul dword [K20]                ; k = dt / 0.05
    fld dword [esp+0x24]
    fmul st0, st0
    fld dword [esp+0x28]
    fmul st0, st0
    faddp st1, st0
    fld dword [esp+0x2c]
    fmul st0, st0
    faddp st1, st0
    fsqrt                           ; |move|, k
    fld1
    fsub st0, st2                   ; 1-k, |move|, k
    fmulp st1, st0                  ; m = |move| * (1-k), k
%assign i 0
%rep 3
    fld dword [esp+0x24+i*4]
    fmul st0, st2
    fld dword [ebp+0x30+i*4]        ; current forward axis
    fmul st0, st2
    faddp st1, st0
    fstp dword [esp+0x24+i*4]       ; aim = move*k + forward*|move|*(1-k)
%assign i i+1
%endrep
    fstp st0
    fstp st0
    lea eax, [esp+0x104]            ; the instruction this call replaced
    ret
