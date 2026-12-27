/* Config.exe keyboard: keys.c */
    .intel_syntax noprefix
    /* key config's WM_TIMER handler: read_keys instead of FUN_00401570 */
    .section .at_401d72, "ax"
    call    READ_KEYS
    /* controller test's key check (FUN_004015f0): key_down instead of FUN_00401600 */
    .section .at_4015f5, "ax"
    call    KEY_DOWN
    /* start (FUN_004028d0): input setup, then the layout's key names */
    .section .at_4029ad, "ax"
    call    INPUT_INIT
