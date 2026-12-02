#ifndef OVERLAY_002_H
#define OVERLAY_002_H

#include "PR/ultratypes.h"
#include "game/math.h"
#include "overlays/collision_shape.h"

/* A region of the partition being built: a line range plus its split. */
typedef struct Overlay2Region {
    s32 boundaryAxis;
    f32 boundaryValue;
    struct Overlay2Region *side1;
    struct Overlay2Region *side0;
    u16 start;
    u16 count;
} Overlay2Region;

typedef struct Overlay2BoundaryCandidate {
    s32 lineIndex;
    u16 side0Count;
    u16 side1Count;
    u16 crossingCount;
    u16 axis;
    f32 value;
} Overlay2BoundaryCandidate;

typedef struct Overlay2RouteState {
    u8 group;
    u8 order;
} Overlay2RouteState;

typedef struct Overlay2ObjectHeader {
    u8 pad00[0xB];
    u8 order;
} Overlay2ObjectHeader;

typedef struct Overlay2RouteObject {
    u8 pad00[0xC];
    f32 x;
    f32 y;
    f32 z;
    u8 pad18[0x24];
    Overlay2ObjectHeader *header;
    u8 pad40[4];
    s16 type;
    u8 pad46[0x1E];
    Overlay2RouteState *route;
    u8 pad68[0x29];
    u8 disabled;
} Overlay2RouteObject;

typedef struct Overlay2RouteInput {
    u8 pad00[0xA];
    u8 group;
    u8 order;
} Overlay2RouteInput;

typedef struct Overlay2ColorObject {
    u8 pad0[0x64];
    u8 *state;
} Overlay2ColorObject;



extern s32 mathDiffAngle(s32 first, s32 second);
extern void *mmAlloc(s32 size, s32 tag);
extern void _bzero(void *memory, int size);
extern s32 mmGetDelay(void);
extern void mmSetDelay(s32 state);
extern void mmFree(void *memory);
extern void mmAllocAtAddr(s32 size, void *memory, s32 tag);
extern Overlay2RouteObject **func_8000572C(s32 *start, s32 *end);
extern f32 func_8000BCB0(f32 x0, f32 y0, f32 z0, f32 x1, f32 y1,
                         f32 z1);
extern u32 joyGetButtons(s32 controller);
#endif
