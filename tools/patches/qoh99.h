/* qoh99.exe: the game's variables and imports used by the patches */
#ifndef __ASSEMBLER__
#define __stdcall __attribute__((stdcall))

#define movie_device  (*(unsigned *)0x4ab8a8)    /* MCI device of the opening (0 when closed) */
#define movie_place   ((int (__stdcall *)(long, long, long, long))0x474cd0)   /* MCI_PUT WINDOW|CLIENT */
#define mciSendCommandA (**(unsigned (__stdcall **)(unsigned, unsigned, unsigned, void *))0x499280)
#endif

/* DirectDraw setup (0x44f740 .. 0x44fd90) */
#ifndef __ASSEMBLER__
#define dd_bpp        (*(int *)0x66ee58)          /* bit depth the game draws in: 8 or 16 only */
#define primary_desc  ((unsigned *)0x6afc40)      /* DDSURFACEDESC of the locked primary: pixel format source */
#endif

/* configuration and imports used by standalone.c */
#ifndef __ASSEMBLER__
#define game_cfg      (*(char **)0x613de0)        /* +0x6c: 1 = fullscreen, 0 = window */
#define OpenFile_imp  (**(int (__stdcall **)(const char *, void *, unsigned))0x4990ac)
#endif

/* start-up and the opening, used by standalone.c */
#ifndef __ASSEMBLER__
#define game_entry          ((void (*)(void))0x494545)  /* the CRT entry point */
#define ddraw_iat           ((void **)0x499000)         /* DirectDrawEnumerateA, DirectDrawCreate */
#define LoadLibraryA_imp    (**(void *(__stdcall **)(const char *))0x4990b0)
#define GetProcAddress_imp  (**(void *(__stdcall **)(void *, const char *))0x499140)
#define GetModuleFileNameA_imp (**(unsigned (__stdcall **)(void *, char *, unsigned))0x4991a8)
#endif
#define movie_open    0x474b80                    /* ecx = file name; opens and sizes the opening */
#define movie_state   0x4ab8ac                    /* 0 open, 1 playing, 2 over (the title follows) */
