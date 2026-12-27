/* 16-bit colour mode greyed out in window mode: page.c / page.S */
    .intel_syntax noprefix
    .section .at_4025e5, "ax"
    call    PAGE_INIT
    .section .at_4026a2, "ax"
    call    PAGE_INIT
    .section .at_402616, "ax"
    ja      COMMAND_GLUE
