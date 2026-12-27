/* The opening (System/opening.avi, 320x240) plays in an MCIAVI child window. Every frame the
 * game places it with MCI_PUT WINDOW|CLIENT (0x474cd0): the whole game window, or 320x240
 * centred with "keep the screen at 320x240". Wine refuses that call (MCI_DGV_PUT_CLIENT), so
 * the movie stays 320x240 in the corner. After it, place the window and stretch the picture
 * ourselves with WINDOW and DESTINATION (once per change). */
#include "qoh99.h"

#define MCI_PUT                  0x842
#define MCI_WAIT                 0x2
#define MCI_DGV_RECT             0x10000
#define MCI_DGV_PUT_DESTINATION  0x40000
#define MCI_DGV_PUT_WINDOW       0x200000

static unsigned last_device;
static long last_x, last_y, last_w, last_h;

int __stdcall movie_put(long x, long y, long w, long h)
{
    int ok = movie_place(x, y, w, h);
    if (!movie_device || (movie_device == last_device && x == last_x && y == last_y && w == last_w && h == last_h))
        return ok;
    struct { unsigned long callback; long x, y, w, h; } put = { 0, x, y, w, h };      /* MCI rect: x, y, width, height */
    unsigned e = mciSendCommandA(movie_device, MCI_PUT, MCI_WAIT | MCI_DGV_RECT | MCI_DGV_PUT_WINDOW, &put);
    put.x = 0; put.y = 0;                                                          /* picture: inside the window */
    e |= mciSendCommandA(movie_device, MCI_PUT, MCI_WAIT | MCI_DGV_RECT | MCI_DGV_PUT_DESTINATION, &put);
    if (!e) {
        last_device = movie_device; last_x = x; last_y = y; last_w = w; last_h = h;
    }
    return ok;
}
