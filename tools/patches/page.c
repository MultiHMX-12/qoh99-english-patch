/* Startup page: "16-bit colour mode" (1043) only matters in fullscreen, so grey it out while
 * "window mode" (2104) is ticked - when the page is filled and when the box is clicked. */
#include "game.h"

#define ID_WINDOW    0x838
#define ID_16BIT     0x413
#define BM_GETCHECK  0xf0

void page_update(void *dlg)
{
    int window = SendDlgItemMessageA(dlg, ID_WINDOW, BM_GETCHECK, 0, 0) != 0;
    EnableWindow(GetDlgItem(dlg, ID_16BIT), !window);
}

void page_init(void *dlg)       /* in place of the calls to page_fill */
{
    page_fill(dlg);
    page_update(dlg);
}
