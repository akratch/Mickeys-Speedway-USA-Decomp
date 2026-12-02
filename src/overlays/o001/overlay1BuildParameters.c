#include "PR/ultratypes.h"

s32 gOverlay1BuildFailureSlot = 1;
f32 gOverlay1FrameTicks = 0.0f;

/* Each row supplies the relation code used for a pair of object classes. */
u8 gOverlay1ObjectMappingTable[10][10] = {
    {1, 2, 3, 3, 4, 4, 3, 3, 3, 3},
    {2, 1, 3, 3, 4, 4, 3, 3, 3, 3},
    {4, 4, 1, 2, 4, 4, 2, 2, 2, 3},
    {3, 3, 2, 1, 4, 4, 2, 2, 2, 3},
    {4, 4, 4, 4, 1, 2, 3, 3, 3, 3},
    {4, 4, 4, 4, 2, 1, 4, 4, 4, 4},
    {4, 4, 2, 2, 4, 4, 1, 2, 2, 3},
    {4, 4, 2, 2, 4, 4, 2, 1, 2, 3},
    {4, 4, 2, 2, 4, 4, 2, 2, 1, 3},
    {3, 3, 3, 3, 4, 4, 3, 3, 3, 1},
};
