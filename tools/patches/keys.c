/* Keyboard in Config.exe. Bindings are DirectInput scan codes - key positions, which is what
 * the game reads. Config.exe gets them from DirectInput only when it can acquire the keyboard;
 * it can't under Wine (set up for a NULL window with DISCL_FOREGROUND), and the fallback,
 * GetKeyboardState, gives virtual keys:
 *  - the key config (FUN_00401570) then indexed the virtual-key buffer by scan code: every
 *    key landed on the wrong binding;
 *  - the controller test (FUN_00401600) translates with a fixed QWERTY/JIS scan code ->
 *    virtual key table, wrong for the letters on AZERTY and other layouts.
 * Here both go through the active layout (MapVirtualKey) for the keys that depend on it, and
 * the key names shown are the layout's (GetKeyNameText), so AZERTY's W shows as w and is
 * stored as the scan code the game sees for that key. */
#include "game.h"

#define KEY_ENTRY 0x24

static unsigned (__stdcall *map_vk)(unsigned, unsigned);
static int (__stdcall *key_name)(long, char *, int);
static int ready;

static int layout_key(int vk)       /* virtual keys whose position depends on the layout */
{
    return (vk >= '0' && vk <= '9') || (vk >= 'A' && vk <= 'Z') || (vk >= 0xba && vk <= 0xc0) ||
           (vk >= 0xdb && vk <= 0xdf) || vk == 0xe2;
}

static void setup(void)
{
    if (ready)
        return;
    ready = 1;
    void *user32 = GetModuleHandleA("user32.dll");
    if (user32) {
        map_vk = GetProcAddress(user32, "MapVirtualKeyA");
        key_name = GetProcAddress(user32, "GetKeyNameTextA");
    }
}

static int sc_vk(int sc)            /* scan code -> virtual key, for the fallback */
{
    int vk = dik_to_vk[sc];
    if (map_vk && sc < 0x80 && layout_key(vk))
        vk = map_vk(sc, 1) & 0xff;                          /* MAPVK_VSC_TO_VK */
    return vk;
}

/* names of the layout-dependent keys as the layout calls them */
static void layout_names(void)
{
    if (!key_name)
        return;
    for (u8 *e = key_table; *(int *)(e + 0x20) != -1; e += KEY_ENTRY) {
        int sc = *(int *)(e + 0x20);
        char name[32];
        if (sc >= 0x80 || !layout_key(dik_to_vk[sc]) || key_name((long)sc << 16, name, sizeof name) <= 0)
            continue;
        int n = 0;
        for (; n < 31 && name[n]; n++)
            e[n] = name[n];
        e[n] = 0;
        if (n == 1 && e[0] >= 'A' && e[0] <= 'Z')
            e[0] += 'a' - 'A';                              /* the table's letters are lower case */
    }
}

int input_init(void *wnd)               /* in place of the call to input_setup at start */
{
    int r = input_setup(wnd);
    setup();
    layout_names();
    return r;
}

/* key config: 256 bytes by scan code (replaces FUN_00401570) */
int read_keys(u8 *buf)
{
    setup();
    if (di_keyboard) {
        di_result = di_keyboard->vt->GetDeviceState(di_keyboard, 256, buf);
        if (di_result) {
            di_reacquire();
            di_result = di_keyboard->vt->GetDeviceState(di_keyboard, 256, buf);
        }
    }
    if (!di_acquired) {
        u8 vk[256];
        GetKeyboardState(vk);
        for (int i = 0; i < 256; i++)
            buf[i] = vk[sc_vk(i)];
    }
    return 1;
}

/* controller test: is this scan code down (replaces FUN_00401600) */
int key_down(unsigned sc)
{
    setup();
    sc &= 0xff;
    return di_state[di_acquired ? sc : sc_vk(sc)] & 0x80;
}
