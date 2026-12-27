/* glue for window16.c: entered by 5-byte calls placed over the game's instructions
 * (window16_sites.S); each does what it replaced, keeps the registers, calls the C */
    .intel_syntax noprefix
    .text

/* 0x44f7f6 / 0x44f81e: mov ds:dd_bpp, eax  (eax = desktop bit depth) */
    .globl bpp_glue
bpp_glue:
    push    ecx
    push    edx
    push    eax
    call    window_bpp
    add     esp, 4
    pop     edx
    pop     ecx
    mov     ds:0x66ee58, eax
    ret

/* 0x44fa72: back buffer, mov [esp+0x74], DDSCAPS_OFFSCREENPLAIN (desc at esp+0xc) */
    .globl backbuf_glue
backbuf_glue:
    mov     dword ptr [esp+4+0x74], 0x40
    pushad
    lea     eax, [esp+32+4+0xc]
    push    eax
    call    surface_desc
    add     esp, 4
    popad
    ret

/* 0x44fe61: picture, mov [esp+0x84], OFFSCREENPLAIN|SYSTEMMEMORY (desc at esp+0x1c) */
    .globl picture_glue
picture_glue:
    mov     dword ptr [esp+4+0x84], 0x840
    pushad
    lea     eax, [esp+32+4+0x1c]
    push    eax
    call    surface_desc
    add     esp, 4
    popad
    ret

/* 0x44fd20: call 0x44def0 (conversion tables) */
    .globl tables_glue
tables_glue:
    call    pixel_format
    mov     eax, 0x44def0
    jmp     eax
