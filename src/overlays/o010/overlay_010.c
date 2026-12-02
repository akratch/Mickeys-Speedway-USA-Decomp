#include "PR/ultratypes.h"
#include "game/font_resources.h"
#include "game/pi.h"

typedef struct Overlay10Loaded {
    u8 pad00[8];
    u8 value;
} Overlay10Loaded;


extern void viGetCurrentSize(s32 *width, s32 *height);
extern void *mmAlloc(s32 size, s32 tag);
extern void overlay45ResetState(void);

/* Pinned DKR v77/v80 and JFG scans contain no exact donor for this initializer.
 * Matched 2026-10-01 by writing every loop as a plain subscript loop.  The
 * 37-word plateau walked declared pointers with stores through [-1], copied
 * width and height into two more locals so the stores could not alias them,
 * read the entry table through a volatile pointer, and needed the unroller
 * switched off for the file.  With `array[i]` stores uopt knows the targets
 * are the static arrays, hoists width and height without copies, builds the
 * end-pointer tests itself and declines to unroll, so the per-file flag is
 * gone.  `j` is both the angle accumulator of the entry loop and the inner
 * index of the load loop, which is why the angle takes a saved register.  The
 * resource cursor is initialised and stepped in the last loop's own header;
 * initialised on the line above, its load is scheduled three words early. */
void overlay10Initialize(void) {
    s32 i;
    s32 j;
    s32 width;
    s32 height;
    Overlay10Loaded *loaded;
    FontSpacingData *resource;

    viGetCurrentSize(&width, &height);
    for (i = 0; i < 8; i++) {
        D_800D64E8[i].xpos = 0;
        D_800D64E8[i].ypos = 0;
        D_800D64E8[i].x1 = 0;
        D_800D64E8[i].y1 = 0;
        D_800D64E8[i].x2 = width - 1;
        D_800D64E8[i].y2 = height - 1;
        D_800D64E8[i].width = width;
        D_800D64E8[i].height = height;
        D_800D64E8[i].backgroundColourR = 0;
        D_800D64E8[i].backgroundColourG = 0;
        D_800D64E8[i].backgroundColourB = 0;
        D_800D64E8[i].backgroundColourA = 0;
        D_800D64E8[i].textColourR = 0xFF;
        D_800D64E8[i].textColourG = 0xFF;
        D_800D64E8[i].textColourB = 0xFF;
        D_800D64E8[i].textColourA = 0;
        D_800D64E8[i].textBGColourR = 0xFF;
        D_800D64E8[i].textBGColourG = 0xFF;
        D_800D64E8[i].textBGColourB = 0xFF;
        D_800D64E8[i].textBGColourA = 0;
        D_800D64E8[i].opacity = 0xFF;
        D_800D64E8[i].font = 0;
        D_800D64E8[i].flags = 0;
        D_800D64E8[i].textOffsetX = 0;
        D_800D64E8[i].textOffsetY = 0;
        D_800D64E8[i].textBox = 0;
    }
    for (i = 0; i < 32; i++) {
        D_800D60E8[i].number = 0xFF;
        D_800D60E8[i].text = 0;
        D_800D60E8[i].textColourR = 0xFF;
        D_800D60E8[i].textColourG = 0xFF;
        D_800D60E8[i].textColourB = 0xFF;
        D_800D60E8[i].textColourA = 0;
        D_800D60E8[i].textBGColourR = 0xFF;
        D_800D60E8[i].textBGColourG = 0xFF;
        D_800D60E8[i].textBGColourB = 0xFF;
        D_800D60E8[i].textBGColourA = 0;
        D_800D60E8[i].nextBox = 0;
    }
    D_800D6638 = mmAlloc(0x10010, 0x86);
    D_800D663C = mmAlloc(0x1000, 0x86);
    D_800D6638 += 0x10;
    j = 0;
    for (i = 0; i < 256; i++) {
        D_800D663C[i].font = 0xFF;
        D_800D663C[i].state = 0;
        D_800D663C[i].allocationOffset = j;
        j += 0x100;
        D_800D663C[i].chainLength = 0;
    }
    D_800D60E4 = (FontSpacingData *) piRomLoad(0x38);
    D_800D6640 = mmAlloc(0x200, 0x86);
    D_800D6644 = mmAlloc(0x200, 0x86);
    D_800D6648 = mmAlloc(0x200, 0x86);
    loaded = (Overlay10Loaded *)D_800D6640;
    for (i = 0, resource = D_800D60E4; i < 4; i++, resource++) {
        D_800D6628[i] = mmAlloc(0x400, 0x86);
        for (j = 0; j < 256; j++) {
            piRomLoadSection(0x39, loaded, resource->romOffset + j * resource->textureSize, 0x20);
            D_800D6628[i][j] = loaded->value;
        }
        fontCreateDisplayList(resource, 1);
    }
    D_800D60E0 = 0;
    D_800D664C = 0;
    D_800D664D = 0;
    overlay45ResetState();
}
