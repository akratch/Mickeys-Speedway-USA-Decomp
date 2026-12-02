#ifndef OVERLAYS_OVERLAY1_PATH_MODES_H
#define OVERLAYS_OVERLAY1_PATH_MODES_H

#include "PR/ultratypes.h"

typedef struct O1PhysicsPathMode {
    s32 (*test)(void);
    void (*position)(f32 *x, f32 *z);
    s32 (*heading)(f32 x, f32 z);
    u16 mask;
} O1PhysicsPathMode;

#endif
