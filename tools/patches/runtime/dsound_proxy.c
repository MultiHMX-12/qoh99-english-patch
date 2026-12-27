/* dsound.dll beside qoh99.exe: the English screen-layout patches applied in memory, for runs
   where qoh99.exe itself has to stay the original file (QOH99 Caster checks its SHA-256).
   Each patch is written only over the original bytes, so with the patched exe it does nothing.
   Every dsound export is passed on to the system dsound.dll. */
#include <windows.h>
#include "patches.h"          /* struct patch PATCHES[]: addr, len, orig[], new[] (tools/runtime.py) */

static HMODULE real, self;

static FARPROC real_proc(const char *name)
{
    if (!real) {
        char path[MAX_PATH];
        GetSystemDirectoryA(path, MAX_PATH - 16);
        lstrcatA(path, "\\dsound.dll");
        real = LoadLibraryA(path);
        if (real == self)                                      /* never ourselves */
            real = 0;
    }
    return real ? GetProcAddress(real, name) : 0;
}

/* every dsound.dll export, passed on as is (the movie player and COM use more than the game) */
#define FWD(name, args, call) \
    HRESULT WINAPI name args { \
        typedef HRESULT (WINAPI *fn) args; \
        static fn f; \
        if (!f) f = (fn)real_proc(#name); \
        return f ? f call : E_FAIL; }

FWD(DirectSoundCreate, (const GUID *g, void **o, IUnknown *u), (g, o, u))
FWD(DirectSoundCreate8, (const GUID *g, void **o, IUnknown *u), (g, o, u))
FWD(DirectSoundCaptureCreate, (const GUID *g, void **o, IUnknown *u), (g, o, u))
FWD(DirectSoundCaptureCreate8, (const GUID *g, void **o, IUnknown *u), (g, o, u))
FWD(DirectSoundEnumerateA, (void *cb, void *ctx), (cb, ctx))
FWD(DirectSoundEnumerateW, (void *cb, void *ctx), (cb, ctx))
FWD(DirectSoundCaptureEnumerateA, (void *cb, void *ctx), (cb, ctx))
FWD(DirectSoundCaptureEnumerateW, (void *cb, void *ctx), (cb, ctx))
FWD(GetDeviceID, (const GUID *src, GUID *dst), (src, dst))
FWD(DllGetClassObject, (const GUID *c, const GUID *i, void **o), (c, i, o))
FWD(DirectSoundFullDuplexCreate, (const GUID *a, const GUID *b, const void *c, const void *d, HWND w, DWORD l,
                                   void **e, void **f2, void **g, void **h), (a, b, c, d, w, l, e, f2, g, h))

HRESULT WINAPI DllCanUnloadNow(void)
{
    return S_FALSE;
}

static void apply(void)
{
    unsigned done = 0, already = 0;
    for (unsigned i = 0; i < sizeof PATCHES / sizeof PATCHES[0]; i++) {
        const struct patch *p = &PATCHES[i];
        unsigned char *at = (unsigned char *)p->addr;
        DWORD old;
        if (memcmp(at, p->orig, p->len) != 0) {
            already += memcmp(at, p->new_, p->len) == 0;
            continue;                                /* already patched, or not this build */
        }
        if (VirtualProtect(at, p->len, PAGE_EXECUTE_READWRITE, &old)) {
            memcpy(at, p->new_, p->len);
            VirtualProtect(at, p->len, old, &old);
            FlushInstructionCache(GetCurrentProcess(), at, p->len);
            done += memcmp(at, p->new_, p->len) == 0;
        }
    }
    char log[MAX_PATH];
    if (GetEnvironmentVariableA("QOH_EN_LOG", log, sizeof log)) {   /* set it to a file to check the patches */
        HANDLE f = CreateFileA(log, FILE_APPEND_DATA, FILE_SHARE_READ, 0, OPEN_ALWAYS, 0, 0);
        char line[96];
        DWORD n = wsprintfA(line, "qoh99 en patches: %u applied, %u already there, of %u\r\n",
                            done, already, (unsigned)(sizeof PATCHES / sizeof PATCHES[0]));
        WriteFile(f, line, n, &n, 0);
        CloseHandle(f);
    }
}

static int is_game(void)
{
    unsigned char *base = (unsigned char *)GetModuleHandleA(NULL);
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    return nt->OptionalHeader.ImageBase == 0x400000 && nt->FileHeader.TimeDateStamp == GAME_TIMESTAMP;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD why, LPVOID res)
{
    (void)res;
    self = inst;
    if (why == DLL_PROCESS_ATTACH && is_game())
        apply();
    return TRUE;
}
