/* qoh99_en.exe, the copy run without QOH99 Caster:
 * - always a window. Fullscreen asks for a 640x480 16-bit display mode that a modern desktop
 *   refuses (SetDisplayMode fails, "DirectDrawInit failed"), and the caster needs the shared
 *   QOHcnf.key set to fullscreen; window mode at any desktop depth is window16.c's.
 * - the window mode is never written back to QOHcnf.key (standalone.S save_glue).
 * - DirectDraw is System32's even when another ddraw.dll sits beside the exe (QOH99 Caster's):
 *   DDRAW.dll is gone from the import table and en_start loads it by full path, through
 *   GetProcAddress, so Windows compatibility fixes (ForceDirectDrawEmulation) still apply.
 * - the opening needs the Indeo 5 decoder, missing on modern Windows: without a system one the
 *   ir50_32.dll beside the exe is installed for this process only (no registry change); with
 *   neither the opening is skipped instead of failing (standalone.S movie_glue).
 * - the two win quotes the caster hashes (tir_MES1.Img, Mik_Mes7.Img) must stay the Japanese
 *   originals in System\WinMes; their English copies are read from English\ instead. */
#include "qoh99.h"

static int saved_mode = -1;                 /* the configuration's own value, kept for saving */

/* in place of "mov eax, [0x613de0]" before the display setup: -> the configuration, window mode */
char *force_window(void)
{
    char *cfg = game_cfg;
    if (saved_mode < 0)
        saved_mode = *(int *)(cfg + 0x6c);
    *(int *)(cfg + 0x6c) = 0;
    return cfg;
}

/* the configuration lies in the buffer the game writes to QOHcnf.key (0x485453): around that
 * write the saved value is put back, so the file keeps what the caster and Config.exe set */
void mode_for_save(void)
{
    if (saved_mode >= 0)
        *(int *)(game_cfg + 0x6c) = saved_mode;
}

void mode_after_save(void)
{
    if (saved_mode >= 0)
        *(int *)(game_cfg + 0x6c) = 0;
}

static const char *const REDIRECT[] = { "tir_mes1.img", "mik_mes7.img" };

static int same(const char *a, const char *b)           /* ASCII, case-insensitive */
{
    for (;; a++, b++) {
        char x = *a, y = *b;
        if (x >= 'A' && x <= 'Z') x += 32;
        if (y >= 'A' && y <= 'Z') y += 32;
        if (x != y) return 0;
        if (!x) return 1;
    }
}

int __stdcall en_openfile(const char *name, void *of, unsigned style)
{
    const char *base = name, *p;
    char path[64];
    for (p = name; *p; p++)
        if (*p == '\\' || *p == '/')
            base = p + 1;
    for (unsigned i = 0; i < sizeof REDIRECT / sizeof REDIRECT[0]; i++)
        if (same(base, REDIRECT[i])) {
            const char *pre = ".\\English\\";
            int n = 0;
            while (*pre) path[n++] = *pre++;
            for (p = base; *p && n < 63; ) path[n++] = *p++;
            path[n] = 0;
            int h = OpenFile_imp(path, of, style);
            if (h != -1)
                return h;
        }
    return OpenFile_imp(name, of, style);
}

/* the game calls OpenFile through this instead of its import slot */
int (__stdcall *const en_openfile_ptr)(const char *, void *, unsigned) = en_openfile;

static void *k32(const char *name)
{
    return GetProcAddress_imp(LoadLibraryA_imp("kernel32.dll"), name);
}

static char *cat(char *d, const char *s)
{
    while (*d) d++;
    while ((*d = *s++)) d++;
    return d;
}

static void *system_dll(const char *name)
{
    char path[280];
    ((unsigned (__stdcall *)(char *, unsigned))k32("GetSystemDirectoryA"))(path, 260);
    cat(path, "\\");
    cat(path, name);
    return LoadLibraryA_imp(path);
}

/* the entry point: DirectDraw from System32 into the import slots, then the game */
void en_start(void)
{
    void *dd = system_dll("ddraw.dll");
    int (__stdcall *protect)(void *, unsigned, unsigned, unsigned *) = k32("VirtualProtect");
    unsigned old;
    protect(ddraw_iat, 8, 4 /* PAGE_READWRITE */, &old);
    ddraw_iat[0] = GetProcAddress_imp(dd, "DirectDrawEnumerateA");
    ddraw_iat[1] = GetProcAddress_imp(dd, "DirectDrawCreate");
    protect(ddraw_iat, 8, old, &old);
    game_entry();
}

#define VIDC 0x63646976                         /* 'vidc' */
#define IV50 0x30357669                         /* 'iv50' */

static int decoder(void *vfw)
{
    void *(__stdcall *open)(unsigned, unsigned, unsigned) = GetProcAddress_imp(vfw, "ICOpen");
    int (__stdcall *close)(void *) = GetProcAddress_imp(vfw, "ICClose");
    void *ic = open ? open(VIDC, IV50, 2 /* ICMODE_DECOMPRESS */) : 0;
    if (ic)
        close(ic);
    return ic != 0;
}

/* before the opening is opened: 1 = it can play */
int opening_ready(void)
{
    void *vfw = system_dll("msvfw32.dll"), *ir, *proc;
    char path[280], *p, *slash;
    if (!vfw)
        return 0;
    if (decoder(vfw))
        return 1;
    GetModuleFileNameA_imp(0, path, 260);
    for (p = slash = path; *p; p++)
        if (*p == '\\')
            slash = p + 1;
    *slash = 0;
    cat(path, "ir50_32.dll");
    ir = LoadLibraryA_imp(path);
    proc = ir ? GetProcAddress_imp(ir, "DriverProc") : 0;
    int (__stdcall *install)(unsigned, unsigned, void *, const char *, unsigned) = GetProcAddress_imp(vfw, "ICInstall");
    if (!proc || !install)
        return 0;
    install(VIDC, IV50, proc, 0, 1 /* ICINSTALL_FUNCTION */);
    return decoder(vfw);
}
