/* Window mode runs at the desktop's bit depth (0x44f740 takes it from GetDisplayMode), but the
 * game only draws in 8 or 16 bits: on a 24/32-bit desktop the first picture fails to load
 * ("wall.img を展開できませんでした", title init fails). Here window mode on such a desktop
 * runs in 16 bits: the back buffer and the pictures are RGB565 surfaces (DirectDraw converts
 * when the back buffer goes to the window), and the colour conversion tables (0x44def0) are
 * built for RGB565 instead of the primary's format. Fullscreen sets its own 8/16-bit mode and
 * is left alone. */
#include "qoh99.h"

#define DDSD_PIXELFORMAT  0x1000
#define DDPF_RGB          0x40

static int force16;

/* the bit depth window mode takes from the desktop -> the one it draws in */
int window_bpp(int bpp)
{
    if (bpp == 8 || bpp == 16)
        return bpp;
    force16 = 1;
    return 16;
}

static void rgb565(unsigned *pf)            /* DDPIXELFORMAT */
{
    pf[0] = 0x20; pf[1] = DDPF_RGB; pf[2] = 0; pf[3] = 16;
    pf[4] = 0xf800; pf[5] = 0x07e0; pf[6] = 0x001f; pf[7] = 0;
}

/* DDSURFACEDESC of an offscreen surface about to be created */
void surface_desc(unsigned *desc)
{
    if (!force16)
        return;
    desc[1] |= DDSD_PIXELFORMAT;
    rgb565(desc + 0x48 / 4);
}

/* before the conversion tables are built from primary_desc */
void pixel_format(void)
{
    if (force16)
        rgb565(primary_desc + 0x48 / 4);
}
