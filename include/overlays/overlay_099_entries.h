#ifndef OVERLAY_099_ENTRIES_H
#define OVERLAY_099_ENTRIES_H

#include "PR/ultratypes.h"

typedef struct Overlay99Object Overlay99Object;

typedef struct Overlay99Entry {
    f32 value00;
    f32 value04;
    f32 value08;
    f32 value0C;
    f32 value10;
    f32 value14;
    f32 value18;
    f32 value1C;
    f32 value20;
    f32 value24;
    s16 kind28;
    s8 mode2A;
    s8 spawnMode2B;
    Overlay99Object *object2C;
} Overlay99Entry;

void overlay99InitializeEntries(s32 count, Overlay99Entry *source, f32 x, f32 y);

#endif
