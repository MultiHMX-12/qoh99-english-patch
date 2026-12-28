/* dsound.dll beside qoh99.exe: the English patch applied in memory, so that qoh99.exe stays the
   original file (QOH99 Caster checks its SHA-256).
   - the screen-layout patches (patches.h): each is written only over the original bytes;
   - the two win quotes the caster also checks (tir_MES1.Img, Mik_Mes7.Img) stay the Japanese
     originals in System\WinMes: the game's OpenFile is sent to English\ for them.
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

#define OPENFILE_IAT ((FARPROC *)0x4990ac)          /* qoh99.exe's import slot for OpenFile */

typedef HFILE (WINAPI *openfile_fn)(LPCSTR, LPOFSTRUCT, UINT);
static openfile_fn game_openfile;
static char english[MAX_PATH];                        /* "<game folder>\English\" */

static HFILE WINAPI en_openfile(LPCSTR name, LPOFSTRUCT of, UINT style)
{
    static const char *const redirect[] = { "tir_mes1.img", "mik_mes7.img" };
    const char *base = name, *p;
    for (p = name; *p; p++)
        if (*p == '\\' || *p == '/')
            base = p + 1;
    for (unsigned i = 0; i < sizeof redirect / sizeof redirect[0]; i++)
        if (lstrcmpiA(base, redirect[i]) == 0 && lstrlenA(english) + lstrlenA(base) < MAX_PATH) {
            char path[MAX_PATH];
            lstrcpyA(path, english);
            lstrcatA(path, base);
            HFILE h = game_openfile(path, of, style);
            if (h != HFILE_ERROR)
                return h;
        }
    return game_openfile(name, of, style);
}

static void hook_openfile(void)
{
    char *slash = english;
    GetModuleFileNameA(NULL, english, MAX_PATH - 16);
    for (char *p = english; *p; p++)
        if (*p == '\\')
            slash = p + 1;
    lstrcpyA(slash, "English\\");
    DWORD old;
    if (VirtualProtect(OPENFILE_IAT, sizeof *OPENFILE_IAT, PAGE_READWRITE, &old)) {
        game_openfile = (openfile_fn)*OPENFILE_IAT;
        *OPENFILE_IAT = (FARPROC)en_openfile;
        VirtualProtect(OPENFILE_IAT, sizeof *OPENFILE_IAT, old, &old);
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
    if (why == DLL_PROCESS_ATTACH && is_game()) {
        apply();
        hook_openfile();
    }
    return TRUE;
}
