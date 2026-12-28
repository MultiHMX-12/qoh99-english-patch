/* Config.exe: the game's variables, functions and imports used by the patches */
#ifndef __ASSEMBLER__
typedef unsigned char u8;
#define __stdcall __attribute__((stdcall))

typedef struct DIDevice DIDevice;
struct DIDevice { struct { void *m[9];
    long (__stdcall *GetDeviceState)(DIDevice *, unsigned long, void *); } *vt; };   /* vtable +0x24 */

#define di_keyboard   (*(DIDevice **)0x40cdf8)   /* NULL if DirectInputCreate failed */
#define di_acquired   (*(int *)0x40c9c8)         /* 1 once Acquire succeeded: buffers hold DIK codes */
#define di_result     (*(long *)0x40c9c0)
#define dik_to_vk     ((const u8 *)0x40b030)     /* DIK scan code -> virtual key */
#define di_reacquire  ((void (*)(void))0x4014b0)
#define GetKeyboardState (**(int (__stdcall **)(u8 *))0x409104)
#endif

/* the startup page (dialog INITIALPAGE) */
#ifndef __ASSEMBLER__
#define page_fill     ((void (*)(void *))0x402350)         /* settings -> the page's controls */
#define GetDlgItem    (**(void *(__stdcall **)(void *, int))0x4090f0)
#define SendDlgItemMessageA (**(long (__stdcall **)(void *, int, unsigned, unsigned, long))0x4090f4)
#define EnableWindow  (**(int (__stdcall **)(void *, int))0x409144)
#endif

/* input */
#ifndef __ASSEMBLER__
#define input_setup   ((int (*)(void *))0x401080)           /* DirectInput + joysticks, at start */
#define di_state      ((const u8 *)0x40ccf8)                /* keyboard state the controller test reads */
#define key_table     ((u8 *)0x40b158)                      /* {char name[32]; int dik;} ..., dik -1 ends */
#define GetModuleHandleA (**(void *(__stdcall **)(const char *))0x40907c)
#define GetProcAddress   (**(void *(__stdcall **)(void *, const char *))0x409058)
#endif
