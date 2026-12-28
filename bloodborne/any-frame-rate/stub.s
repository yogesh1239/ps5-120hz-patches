# Added code of the "Any Frame Rate" entry. Link at 0x5495000. LIVE=0x575a908 (time of this frame), T0..T3=0x5ad3800 +0/16/32/48
# (values for this frame), BACK1=0x1972a84, BACK2=0xae4628.

.text
.globl _start
_start:
table:  vbroadcastss LIVE(%rip),%xmm0
        vmulps c1(%rip),%xmm0,%xmm1
        vmovaps %xmm1,T1(%rip)
        vmulps c3(%rip),%xmm0,%xmm1
        vmovaps %xmm1,T3(%rip)
        vbroadcastss one(%rip),%xmm2
        vdivps %xmm0,%xmm2,%xmm1
        vmovaps %xmm1,T2(%rip)
        vmulps cl(%rip),%xmm0,%xmm0
        vbroadcastss k6(%rip),%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss k5(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss k4(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss k3(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss k2(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss one(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1
        vmulps %xmm0,%xmm1,%xmm1
        vbroadcastss one(%rip),%xmm3
        vaddps %xmm3,%xmm1,%xmm1

        vmovaps %xmm1,T0(%rip)
        ret
        .balign 16,0x90
freecam: movl LIVE(%rip),%edi
        movl %edi,-0x30(%rbp)
        jmp BACK1
        .balign 16,0x90
ragdoll: movl LIVE(%rip),%eax
        movl %eax,0x60(%rdi)
        movq 0x20(%rdi),%rcx
        movq %rdi,%rax
        jmp BACK2
        .balign 16,0
c1:     .float 30,-1,1.5,-1.5
c3:     .float 1,-3,3,45
cl:     .float -6.694306539426292,5.469646703818639,-12.92348748277341,0
one:    .float 1
k2:     .float 0.5
k3:     .float 0.16666666666666666
k4:     .float 0.041666666666666664
k5:     .float 0.008333333333333333
k6:     .float 0.001388888888888889
