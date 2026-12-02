#ifndef OVERLAYS_COLLISION_SHAPE_H
#define OVERLAYS_COLLISION_SHAPE_H

#include "PR/ultratypes.h"

typedef struct Overlay2Line {
    f32 x1;
    f32 y1;
    f32 x2;
    f32 y2;
    u16 value1;
    u16 value2;
} Overlay2Line;

typedef struct Overlay2Point {
    s16 x;
    s16 y;
} Overlay2Point;

typedef struct Overlay2Node {
    u16 type;
    u16 index;
    union {
        f32 boundary;
        struct {
            u16 count;
            u16 pad6;
        } leaf;
    } data;
    struct Overlay2Node *side1;
    struct Overlay2Node *side0;
} Overlay2Node;

typedef struct Overlay2Shape {
    Overlay2Point *points;
    s32 pointCount;
    struct Overlay2Shape *previous;
    struct Overlay2Shape *next;
    s32 flags;
    Overlay2Node *nodes;
    Overlay2Line *lines;
} Overlay2Shape;

typedef struct Overlay2Hit {
    s16 x;
    s16 y;
    u16 index;
    s16 previous;
    s16 next;
    u16 owner;
    s32 flags;
} Overlay2Hit;

void overlay2Enable(Overlay2Shape *shape);
s32 overlay2ContainsPoint(f32 x, f32 y, Overlay2Shape *shape);

#endif
