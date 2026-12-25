# Linked at 0x18ab5c0. All game references are RIP-relative.
.intel_syntax noprefix
.global scale, micros, sample
scale:
    pushfq
    push rsi
    call sample
    vcvtsi2ss xmm0,xmm0,esi
    vmulss xmm0,xmm0,DWORD PTR [rip+factor]
    pop rsi
    popfq
    jmp resume_scale
.balign 32,0x90
micros:
    pushfq
    call sample
    popfq
    jmp resume_micros
.balign 16,0x90
sample:
    mov rsi,QWORD PTR [rip+frame_us]
    test rsi,rsi
    jz fallback
    cmp rsi,8333
    jae upper
    mov esi,8333
    ret
upper:
    cmp rsi,33333
    jbe done
    mov esi,33333
done:
    ret
fallback:
    mov esi,16667
    ret
factor:
    .float 0.000030
