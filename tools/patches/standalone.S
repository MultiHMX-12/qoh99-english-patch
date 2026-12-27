/* standalone.c: the opening, and the QOHcnf.key write (0x48545a: call 0x4607d0, ecx = file, edx = buffer, size
 * pushed, callee pops it) with the configuration's own window mode in the buffer */
    .intel_syntax noprefix
#include "qoh99.h"
    .text

/* in place of "call movie_open" (ecx = file name): skip the opening when it cannot play */
    .globl movie_glue
movie_glue:
    push    ecx
    call    opening_ready
    pop     ecx
    test    eax, eax
    jz      1f
    mov     eax, movie_open
    jmp     eax
1:  mov     DWORD PTR ds:movie_state, 2
    ret

    .globl save_glue
save_glue:
    push    ecx
    push    edx
    call    mode_for_save
    pop     edx
    pop     ecx
    push    DWORD PTR [esp + 4]         /* the size again */
    mov     eax, 0x4607d0
    call    eax
    push    eax
    call    mode_after_save
    pop     eax
    ret     4
