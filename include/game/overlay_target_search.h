#ifndef GAME_OVERLAY_TARGET_SEARCH_H
#define GAME_OVERLAY_TARGET_SEARCH_H

#include "PR/ultratypes.h"

struct Overlay3State;
struct Overlay3Object;
struct Overlay4SearchKey;
struct Overlay4SearchObject;

/* The overlay 1 caller passes a sixth word. The retail implementation leaves it unused. */
void overlay3SelectTarget(f32 *outX, f32 *outZ, struct Overlay3State *state,
                          struct Overlay3Object *anchor, s32 updateRate, s32 unused);
void overlay4FindSearchPosition(f32 *outX, f32 *outZ, struct Overlay4SearchKey *key,
                                struct Overlay4SearchObject *anchor);

#endif
