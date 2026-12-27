/* page dialog proc, WM_COMMAND (0x402616): ids outside 1000..1041 jumped to the default
 * return; window mode's box (2104) is one of them */
    .intel_syntax noprefix
    .text
    .globl command_glue
command_glue:                   /* edx = control id; [esp+8] = dialog (esi pushed) */
    cmp     edx, 0x838
    jne     1f
    push    dword ptr [esp+8]
    call    page_update
    add     esp, 4
1:  mov     eax, 0x40275c
    jmp     eax
