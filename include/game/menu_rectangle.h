#ifndef GAME_MENU_RECTANGLE_H
#define GAME_MENU_RECTANGLE_H

#include "PR/ultratypes.h"

typedef struct MenuRectangle {
    s16 left;
    s16 top;
    s16 right;
    s16 bottom;
    u32 colour;
} MenuRectangle;

#endif
