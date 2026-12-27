/* window mode in 16 bits: window16.c / window16.S */
    .intel_syntax noprefix
    .section .at_44f7f6, "ax"
    call    BPP_GLUE
    .section .at_44f81e, "ax"
    call    BPP_GLUE
    .section .at_44fa72, "ax"
    call    BACKBUF_GLUE
    nop; nop; nop
    .section .at_44fe61, "ax"
    call    PICTURE_GLUE
    nop; nop; nop; nop; nop; nop
    .section .at_44fd20, "ax"
    call    TABLES_GLUE
