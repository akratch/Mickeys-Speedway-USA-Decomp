#ifndef MICKEY_GAME_FONT_RESOURCES_H
#define MICKEY_GAME_FONT_RESOURCES_H

#include "game/font.h"
#include "n_audio/mbi.h"

typedef struct FontSpacingData {
    u8 width;
    u8 verticalExtent;
    u8 characterWidth;
    u8 height;
    u32 romOffset;
    s16 textureSize;
    u16 format;
    Gfx *displayList[2];
} FontSpacingData;

extern FontSpacingData *D_800D60E4;

void fontCreateDisplayList(FontSpacingData *texture, s32 unused);

#endif
