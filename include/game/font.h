#ifndef MICKEY_GAME_FONT_H
#define MICKEY_GAME_FONT_H

#include "PR/ultratypes.h"

typedef struct DialogueBox {
    /* 0x00 */ u8 unused;
    /* 0x01 */ u8 textNum;
    /* 0x02 */ u8 payload[0x1A];
    /* 0x1C */ struct DialogueBox *nextBox;
} DialogueBox;

typedef struct DialogueTextElement {
    /* 0x00 */ u8 unused;
    /* 0x01 */ u8 number;
    /* 0x02 */ u8 pad2[2];
    /* 0x04 */ char *text;
    /* 0x08 */ s16 posX;
    /* 0x0A */ s16 posY;
    /* 0x0C */ s16 offsetX;
    /* 0x0E */ s16 offsetY;
    /* 0x10 */ u8 textColourR;
    /* 0x11 */ u8 textColourG;
    /* 0x12 */ u8 textColourB;
    /* 0x13 */ u8 textColourA;
    /* 0x14 */ u8 textBGColourR;
    /* 0x15 */ u8 textBGColourG;
    /* 0x16 */ u8 textBGColourB;
    /* 0x17 */ u8 textBGColourA;
    /* 0x18 */ u8 opacity;
    /* 0x19 */ u8 font;
    /* 0x1A */ u16 flags;
    /* 0x1C */ DialogueBox *nextBox;
} DialogueTextElement;

/* Resident dialogue-window state; field offsets are confirmed by Mickey. */
typedef struct DialogueBoxBackground {
    /* 0x00 */ s16 xpos;
    /* 0x02 */ s16 ypos;
    /* 0x04 */ s16 x1;
    /* 0x06 */ s16 y1;
    /* 0x08 */ s16 x2;
    /* 0x0A */ s16 y2;
    /* 0x0C */ s16 width;
    /* 0x0E */ s16 height;
    /* 0x10 */ u8 backgroundColourR;
    /* 0x11 */ u8 backgroundColourG;
    /* 0x12 */ u8 backgroundColourB;
    /* 0x13 */ u8 backgroundColourA;
    /* 0x14 */ u8 textColourR;
    /* 0x15 */ u8 textColourG;
    /* 0x16 */ u8 textColourB;
    /* 0x17 */ u8 textColourA;
    /* 0x18 */ u8 textBGColourR;
    /* 0x19 */ u8 textBGColourG;
    /* 0x1A */ u8 textBGColourB;
    /* 0x1B */ u8 textBGColourA;
    /* 0x1C */ u8 opacity;
    /* 0x1D */ u8 font;
    /* 0x1E */ u16 flags;
    /* 0x20 */ s16 textOffsetX;
    /* 0x22 */ s16 textOffsetY;
    /* 0x24 */ DialogueBox *textBox;
} DialogueBoxBackground;

/* Resident glyph layout from font.c. That TU records the JFG font.h
 * cross-check and Mickey's authority for the fields. */
typedef struct FontGlyphData {
    u8 font;
    u8 character;
    u16 allocationOffset;
    u8 state;
    u8 chainLength;
    u16 textureOffset;
    u16 textureOffset2;
    u8 left;
    u8 top;
    u8 right;
    u8 bottom;
    u8 advance;
} FontGlyphData;

extern DialogueTextElement D_800D60E8[32];
extern DialogueBoxBackground D_800D64E8[8];
extern u8 *D_800D6628[4];

extern u8 D_800D60E0;
extern u8 *D_800D6638;
extern FontGlyphData *D_800D663C;

/* Three 0x200-byte buffers allocated by overlay10Initialize. */
extern char *D_800D6640;
extern char *D_800D6644;
extern char *D_800D6648;
extern u8 D_800D664C;
extern u8 D_800D664D;

void func_8004D39C(char *input, char *output);
FontGlyphData *func_8004C690(u8 character);
s32 fontStringWidth(char *text, s32 font, s32 convertString);
void fontSetWindowNoise(u8 red, u8 green, u8 blue);
void fontSetWindow0(s32 width, s32 height);
void fontColour(s32 red, s32 green, s32 blue, s32 alpha, s32 opacity);
void fontWindowColour(s32 windowId, s32 red, s32 green, s32 blue, s32 alpha);
void fontWindowFontColour(s32 windowId, s32 red, s32 green, s32 blue,
                          s32 alpha, s32 opacity);
void fontWindowFontBackground(s32 windowId, s32 red, s32 green, s32 blue,
                              s32 alpha);

#endif
