#include "overlays/overlay_001.h"
#include "game/math.h"

/* ---- overlay1InitMotionScale ---- */

typedef struct O1Reference { u8 pad00[0xC]; f32 x; u8 pad10[4]; f32 y; } O1Reference;
typedef struct O1MotionWorld { u8 pad00[0x37C]; s16 angle; u8 pad37E[0x1A]; f32 scale; f32 heading; } O1MotionWorld;
extern f32 sqrtf(f32 value);
extern s32 overlay1PreviousIndex(s16 value);
void overlay1InitMotionScale(void) {
    f32 dx;
    f32 dy;
    f32 firstDistance;
    f32 secondDistance;
    dx = gOverlay1PathStartSample_o001Reloc->x - gOverlay1PathEndSample_o001Reloc->x;
    dy = gOverlay1PathStartSample_o001Reloc->z - gOverlay1PathEndSample_o001Reloc->z;
    firstDistance = sqrtf((dx * dx) + (dy * dy));
    dx = gOverlay1PathStartSample_o001Reloc->x - ((O1Reference *)gOverlay1ActiveObject_o001Reloc)->x;
    dy = gOverlay1PathStartSample_o001Reloc->z - ((O1Reference *)gOverlay1ActiveObject_o001Reloc)->y;
    secondDistance = sqrtf((dx * dx) + (dy * dy));
    ((O1MotionWorld *)gOverlay1ActiveState_o001Reloc)->scale = secondDistance / firstDistance;
    ((O1MotionWorld *)gOverlay1ActiveState_o001Reloc)->heading =
        (f32)overlay1PreviousIndex(((O1MotionWorld *)gOverlay1ActiveState_o001Reloc)->angle) +
        ((O1MotionWorld *)gOverlay1ActiveState_o001Reloc)->scale;
}

/* ---- overlay1InterpolatePath ---- */


typedef struct O1PathOffsetOwner { u8 pad00[0x398]; f32 pathOffset; } O1PathOffsetOwner;

/* Overlay 1's own `overlay1NextPointer` (module offset 0x28), reached through
 * the module's SYMBOL relocation record rather than an intra-module JUMP:
 * the shipped word stores immediate zero and `runlinkDownloadCode` supplies
 * the target, so the reference has to stay undefined in this object. */
extern f32 splinePos(f32 a, f32 b, f32 c, f32 d, f32 t);

/* The last two words were one spill slot: `originalWhole` homed at sp+0x38
 * against the target's sp+0x40, with all 83 instructions, the 0x68 frame and
 * every allocator lane already identical.  uopt's `spilltemps` lays each
 * register temporary at `frame_top - 4*(k+1)` for its slot index k, so the
 * home is a function of how many pooled temporaries precede it, and no
 * declaration permutation moves it -- all 90 were flat, and all 196 legal
 * statement orders reach only the two adjacent slots 0x38 and 0x3C.  Two edits
 * compose (neither works alone, L88): computing the integral position before
 * the four control-point addresses gives its web the earlier of the two slots,
 * and spelling the fraction as the expression at both call sites instead of a
 * tenth declared local removes one cell from the pool ahead of it, which lifts
 * the pair by four bytes onto sp+0x40 and sp+0x3C.  Each declared local costs
 * exactly one pool cell here: adding an unused one moves every home down by
 * one slot and the frame to 0x70. */
void overlay1InterpolatePath(f32 *outX, f32 *outZ, s32 path, f32 offset) {
    f32 position;
    Overlay1PathRecord *table3Base;
    Overlay1ControlPoint *point1;
    Overlay1ControlPoint *point0;
    Overlay1ControlPoint *point2;
    Overlay1ControlPoint *point3;
    s32 originalWhole;
    s32 whole;
    s32 remaining;

    position = ((O1PathOffsetOwner *)gOverlay1ActiveState_o001Reloc)->pathOffset + offset;
    whole = (s32) position;
    originalWhole = whole;
    point0 = &gOverlay1PreviousPathRecord_o001Reloc->points[path];
    point1 = &gOverlay1StartPathRecord_o001Reloc->points[path];
    point2 = &gOverlay1EndPathRecord_o001Reloc->points[path];
    point3 = &gOverlay1NextPathRecord_o001Reloc->points[path];
    table3Base = gOverlay1NextPathRecord_o001Reloc;
    remaining = whole - 1;

    if (whole != 0) {
        do {
            table3Base = overlay1NextPointerReloc(table3Base);
            point0 = point1;
            point1 = point2;
            point2 = point3;
            point3 = &table3Base->points[path];
            whole = remaining;
            remaining--;
        } while (whole != 0);
    }

    *outX = splinePos(point0->x, point1->x, point2->x,
                                  point3->x, position - (f32) originalWhole);
    *outZ = splinePos(point0->z, point1->z, point2->z,
                                  point3->z, position - (f32) originalWhole);
}

/* ---- overlay1ResolveMotionPoint ---- */

typedef struct O1PathOwner { s16 angle; u8 pad02[0xA]; f32 x; f32 y; f32 z; } O1PathOwner;
extern f32 D_B4;
extern f32 D_B8;
extern s32 overlay1ActivateObject(void *owner);
extern void overlay1InterpolatePath(f32 *x, f32 *z, s32 path, f32 offset);
/* Assigning the measured distance through scale preserves the original FP
 * carrier web; the configured build emits all 100 instruction words exactly. */
void overlay1ResolveMotionPoint(O1PathOwner *owner, s32 path, f32 *outX,
                                f32 *outY, f32 *outZ) {
    f32 dx;
    f32 dz;
    f32 distance;
    f32 scale;
    if (overlay1ActivateObject(owner) == 0) {
        *outX = 0.0f;
        *outY = 0.0f;
        *outZ = 0.0f;
        return;
    }
    if (gOverlay1Mode == 1) {
        overlay1InterpolatePath(outX, outZ, path, 1.0f);
        dx = *outX - owner->x;
        dz = *outZ - owner->z;
        distance = sqrtf((dx * dx) + (dz * dz));
        scale = distance;
        if (scale > 0.0f) {
            scale = 1.0f / scale;
            dx *= scale;
            dz *= scale;
        }
        *outX = owner->x + (dx * 150.0f);
        *outY = owner->y + D_B4;
        *outZ = owner->z + (dz * 150.0f);
    } else {
        *outX = owner->x + (func_8002A8C0(owner->angle) * 150.0f);
        *outY = owner->y + D_B8;
        *outZ = owner->z + (func_8002A8BC(owner->angle) * 150.0f);
    }
}

/* ---- overlay1MeasureCurves ---- */

extern f32 overlay1EvaluateCurve(f32, f32, s32, s32, f32);
extern f32 sqrtf(f32);
/* Matched 2026-09-12. The residual was never statement shape: it was the
 * parameter model. The four integer controls have to be reloaded from their
 * argument homes at every call WITHOUT carrying volatile scheduling edges,
 * and `volatile` gives the reloads and the edges together -- as1's trace
 * chains every volatile reference in a block to the next, which pinned the
 * call-result copy fourth where the target places it first. Taking each
 * control's address instead makes it memory class, so every read is a load
 * from its home, and no edge is emitted; the copy then ties at aftercycles 0
 * with the four loads and the block collapses to ugen's emission order, which
 * is the target's. The same `*(s32 *)&x` bit-pattern idiom is used by
 * overlay1FindClosestSample in the sibling TU. Declaring the four controls
 * `f32` and passing their bit patterns is byte-identical, so the bytes do not
 * decide the parameter type; the narrower s32 reading is kept. */
f32 overlay1MeasureCurves(f32 startX, f32 startY,
                          f32 endX, f32 endY,
                          s32 controlX1, s32 controlY1,
                          s32 controlX2, s32 controlY2,
                          s32 segmentCount) {
    f32 t = 0.0f;
    volatile f64 unusedLocal;
    volatile f32 total = 0.0f;
    f32 previousX = overlay1EvaluateCurve(startX, endX, *(s32 *)&controlX1, *(s32 *)&controlX2, 0.0f);
    f32 previousY = overlay1EvaluateCurve(startY, endY, *(s32 *)&controlY1, *(s32 *)&controlY2, 0.0f);
    f32 step;
    f32 x;
    f32 y;
    f32 dx;
    f32 dy;
    s32 remaining = segmentCount - 1;
    if (segmentCount != 0) {
        step = 1.0f / (f32)segmentCount;
        do {
            t += step;
            x = overlay1EvaluateCurve(startX, endX, *(s32 *)&controlX1, *(s32 *)&controlX2, t);
            y = overlay1EvaluateCurve(startY, endY, *(s32 *)&controlY1, *(s32 *)&controlY2, t);
            dx = x - previousX;
            dy = y - previousY;
            total += sqrtf((dx * dx) + (dy * dy));
            previousX = x;
            previousY = y;
        } while (remaining--);
    }
    return total;
}

/* ---- overlay1Noop ---- */


/* DKR v77/v80 and JFG have no overlay-1 donor; this is a generic no-op. */
void overlay1Noop(void) {
}

/* ---- overlay1LoadBuildRecords ---- */


/* Canonical typed owner of Overlay 1 text +0x10C8..+0x19B8. */

typedef struct Overlay1PackedRecord {
    s16 type;
    u8 size;
    u8 pad03;
    s16 value4;
    u8 pad06[2];
    s16 value8;
    u8 group;
    u8 slot;
    union {
        u16 index;
        u8 byte;
    } link;
} Overlay1PackedRecord;

typedef struct Overlay1MetricCursor {
    u8 pad00[0x14];
    Overlay1ControlPoint metric;
} Overlay1MetricCursor;

extern void GetRomlistInfo(
    Overlay1PackedRecord **records, s32 *size, s32 resource);
extern s32 D_1D98Read;
extern u8 D_8007BEF8;
extern u8 D_8007BEFC;
extern s32 gOverlay1RankDelta;
extern s32 gOverlay1ModeConstant;
extern u8 D_8007BF04;
extern f32 D_BC;
extern f32 D_C0;
extern f32 D_C4;
extern f32 D_C8;
extern f32 D_CC;
extern f32 D_D0;
extern f32 D_D4;
extern u8 D_0_Clear[];
extern void mmFree(void *memory);
extern void *mmAlloc(s32 size, s32 tag);
extern u8 *gOverlay1MissingLargeContext;
extern void _bzero(void *records, int size);
extern void overlay1BuildPointRecord(
    Overlay1PathRecord *record, Overlay1PackedRecord *packed, s32 mode);
extern void SetLinkSlot(s32 value, s32 type, s32 severity);
extern f32 func_overlay_001_F0000F84_184D364(
    f32 x0, f32 y0, f32 x1, f32 y1, f32 x2, f32 y2, f32 x3, f32 y3,
    s32 scale);

/* Matched 2026-10-02. Written from the listing in the overlay's while (i--)
 * and record-walk shape, with identities from the runtime relocation table.
 * The lines below the body are padding: later functions in this file match
 * on their physical line numbers. */

extern s32 gO1Finishers;
extern u8 gO1RankOrder[];
void overlay1LoadBuildRecords(void) {
    Overlay1PathRecord *large;
    Overlay1PackedRecord *records;
    s32 size;
    Overlay1PackedRecord *record;
    Overlay1PackedRecord *entry;
    Overlay1PackedRecord *node;
    s32 offset;
    s32 i;
    s32 j;
    s32 k;
    s32 value;
    Overlay1PathRecord *sourceA;
    Overlay1PathRecord *sourceB;
    Overlay1PathRecord *sourceC;
    Overlay2Shape *group;
    Overlay2Shape *link;
    Overlay2Point *point;
    f32 score;
    f32 maximum;
    f32 minimum;
    f32 scale;
    s32 *highest;
    s32 candidate;

    GetRomlistInfo(&records, &size, 1);
    gOverlay1CollisionPointCount_o001Reloc = 0;
    gOverlay1CollisionShapeCount_o001Reloc = 0;
    gOverlay1PathRecordCount_o001Reloc = 0;
    gO1Finishers = 0;
    gOverlay1Reset1D90_o001Reloc = 0;
    gOverlay1Reset1DBC_o001Reloc = 0;
    gOverlay1RankLeader_o001Reloc = 0;
    gOverlay1UnfinishedCount = D_8007BEF8 - D_8007BEFC;
    gOverlay1Mode = 3;
    switch (D_8007BF04) {
    case 2:
        gOverlay1MinSpacing_o001Reloc = 1.0f;
        gOverlay1BaseSpacing_o001Reloc = 1.0f;
        gOverlay1MaxSpacing_o001Reloc = 1.25f;
        gOverlay1SpacingGain_o001Reloc = 0.25f;
        break;
    case 1:
        gOverlay1MinSpacing_o001Reloc = 0.8f;
        gOverlay1BaseSpacing_o001Reloc = 0.98f;
        gOverlay1MaxSpacing_o001Reloc = 1.15f;
        gOverlay1SpacingGain_o001Reloc = 0.5f;
        break;
    case 0:
        gOverlay1MinSpacing_o001Reloc = 0.65f;
        gOverlay1BaseSpacing_o001Reloc = 0.9f;
        gOverlay1MaxSpacing_o001Reloc = 1.1f;
        gOverlay1SpacingGain_o001Reloc = 0.75f;
        break;
    }
    i = 6;
    while (i--) {
        gO1RankOrder[i] = 0xFF;
    }

    for (offset = 0, record = records; offset < size; offset += record->size, record = (Overlay1PackedRecord *)((u8 *)record + record->size)) {
        if (record->type == 0xC8) {
            gOverlay1CollisionPointCount_o001Reloc++;
            highest = &gOverlay1CollisionShapeCount_o001Reloc;
            candidate = record->group + 1;
            k = candidate;
            if (*highest < k) gOverlay1CollisionShapeCount_o001Reloc = k;
        }
    }

    if (gOverlay1CollisionShapeCount_o001Reloc == 0) {
        goto large;
    }
    {
        if (gOverlay1Entries_o001Reloc != NULL) {
            mmFree(gOverlay1Entries_o001Reloc);
        }
        if (gOverlay1CollisionPoints_o001Reloc != NULL) {
            mmFree(gOverlay1CollisionPoints_o001Reloc);
        }
        gOverlay1Entries_o001Reloc = mmAlloc(gOverlay1CollisionShapeCount_o001Reloc * sizeof(Overlay2Shape), 0x85);
        gOverlay1CollisionPoints_o001Reloc = mmAlloc(gOverlay1CollisionPointCount_o001Reloc * sizeof(Overlay2Point), 0x85);
        k = gOverlay1CollisionShapeCount_o001Reloc;
        while (k--) {
            gOverlay1Entries_o001Reloc[k].points = NULL;
            gOverlay1Entries_o001Reloc[k].pointCount = 0;
            gOverlay1Entries_o001Reloc[k].previous = NULL;
            gOverlay1Entries_o001Reloc[k].next = NULL;
            gOverlay1Entries_o001Reloc[k].flags = 0;
            gOverlay1Entries_o001Reloc[k].nodes = NULL;
            gOverlay1Entries_o001Reloc[k].lines = NULL;
        }
        for (offset = 0, entry = records; offset < size; offset += entry->size, entry = (Overlay1PackedRecord *)((u8 *)entry + entry->size)) {
            if (entry->type == 0xC8) {
                gOverlay1Entries_o001Reloc[entry->group].pointCount++;
            }
        }
        for (j = 0, k = 0; k < gOverlay1CollisionShapeCount_o001Reloc; k++) {
            gOverlay1Entries_o001Reloc[k].points = &gOverlay1CollisionPoints_o001Reloc[j];
            j += gOverlay1Entries_o001Reloc[k].pointCount;
        }
        for (offset = 0, entry = records; offset < size; offset += entry->size, entry = (Overlay1PackedRecord *)((u8 *)entry + entry->size)) {
            if (entry->type == 0xC8) {
                group = &gOverlay1Entries_o001Reloc[entry->group];
                point = &group->points[entry->slot];
                point->x = entry->value4;
                point->y = entry->value8;
            }
        }
        for (offset = 0, node = records; offset < size; offset += node->size, node = (Overlay1PackedRecord *)((u8 *)node + node->size)) {
            if (node->type == 0xC9) {
                group = &gOverlay1Entries_o001Reloc[node->group];
                group->flags = node->slot;
                if (node->link.byte != 0) {
                    link = &gOverlay1Entries_o001Reloc[node->link.byte];
                    while (link->next != NULL) {
                        link = link->next;
                    }
                    if (link == group) {
                        overlay1GetEntryIndex(link);
                    } else {
                        link->next = group;
                        group->previous = link;
                    }
                }
            }
        }
        j = gOverlay1CollisionShapeCount_o001Reloc - 1;
        group = &gOverlay1Entries_o001Reloc[1];
        while (j-- > 0) {
            if (group->previous == NULL) {
                overlay2Enable(group);
            }
            group++;
        }
        gOverlay1CollisionShape_o001Reloc = overlay1GetEntry(1);
        return;
    }
large:
    {
        for (offset = 0, record = records; offset < size; offset += record->size, record = (Overlay1PackedRecord *)((u8 *)record + record->size)) {
            if (record->type == 0xCA) {
                highest = &gOverlay1PathRecordCount_o001Reloc;
                candidate = record->link.index + 1;
                k = candidate;
                if (*highest < k) gOverlay1PathRecordCount_o001Reloc = k;
            }
        }
        value = gOverlay1PathRecordCount_o001Reloc * sizeof(Overlay1PathRecord);
        if (value != 0) {
            gOverlay1PointRecords_o001Reloc = mmAlloc(value, 0x85);
            _bzero(gOverlay1PointRecords_o001Reloc, value);
            for (offset = 0, record = records; offset < size; offset += record->size, record = (Overlay1PackedRecord *)((u8 *)record + record->size)) {
                if (record->type == 0xCA) {
                    overlay1BuildPointRecord(&gOverlay1PointRecords_o001Reloc[record->link.index], record, 0);
                }
            }
        } else {
            gOverlay1PointRecords_o001Reloc = NULL;
        }
        if (gOverlay1PointRecords_o001Reloc != NULL) {
            gOverlay1Mode = 1;
        } else {
            gOverlay1Mode = 0;
            SetLinkSlot(gOverlay1BuildFailureSlot_o001Reloc, 2, 2);
            return;
        }
        gOverlay1LastPointRecord_o001Reloc = &gOverlay1PointRecords_o001Reloc[gOverlay1PathRecordCount_o001Reloc - 1];
        for (offset = 0, record = records; offset < size; offset += record->size, record = (Overlay1PackedRecord *)((u8 *)record + record->size)) {
            if (record->type == 0xCA) {
                large = &gOverlay1PointRecords_o001Reloc[record->link.index];
                maximum = 0.0f;
                minimum = 3.4028235e38f; sourceA = overlay1NextPointer(large);
                sourceB = overlay1NextPointer(sourceA);
                sourceC = overlay1PreviousPointer(large);
                i = 8;
                while (i--) {
                    score = func_overlay_001_F0000F84_184D364(
                        sourceC->points[i].x, sourceC->points[i].z,
                        large->points[i].x, large->points[i].z,
                        sourceA->points[i].x, sourceA->points[i].z,
                        sourceB->points[i].x, sourceB->points[i].z, 0x10);
                    large->points[i].score = score;
                    if (large->points[i].rank != 0) {
                        if (maximum < score) {
                            maximum = score;
                        }
                        if (score < minimum) {
                            minimum = score;
                        }
                    }
                }
                if (maximum != minimum) {
                    scale = 51.0f / (maximum - minimum);
                    i = 8;
                    while (i--) {
                        if (large->points[i].rank != 0) {
                            large->points[i].rank += (maximum - large->points[i].score) * scale;
                            if (i == 3) {
                                large->points[i].rank += 5;
                            }
                        }
                    }
                }
            }
        }
        scale = 0.0f;
        sourceA = gOverlay1PointRecords_o001Reloc;
        i = gOverlay1PathRecordCount_o001Reloc;
        while (i--) {
            scale += sourceA->points[3].score;
        }
        gOverlay1DistanceScale_o001Reloc = scale / (f32)gOverlay1PathRecordCount_o001Reloc;
        i = 5;
        while (i--) {
            gOverlay1ModeVisits_o001Reloc[i] = 0;
        }
    }
}
/*
 * The last six words were the two running-maximum updates. The shipped code
 * reads the count through a held address and stores it by name, which is
 * overlay1AssignRecordIndex's statement group: a pointer read, the candidate
 * in its own local, a copy of it, then the store. The closing average reuses
 * sourceA and scale so the frame keeps its 23 cells.
 */






































































/*
 * The adopted clear is four source lines shorter than the pointer walk.
 * These lines keep later matched functions on their original numbers.
 */
/* ---- overlay1InitializeModeState ---- */


typedef struct Overlay1ModeInput {
    u8 pad00[0xC];
    f32 x;
    u8 pad10[4];
    f32 y;
} Overlay1ModeInput;

typedef struct Overlay1ModeSource {
    u8 pad00[0xE];
    u16 value;
} Overlay1ModeSource;

typedef struct Overlay1ModeState {
    u8 pad00[0x37C];
    s16 value;
    u8 mode;
    u8 previousMode;
    u8 phase;
    u8 pad381[0x17];
    s32 selector;
} Overlay1ModeState;

extern void func_overlay_001_F0000BD4_184CFB4(void);
extern u8 func_overlay_001_F0000614_184C9F4(
    f32 x, f32 y, Overlay1ModeSource *source, s32 selector);

void overlay1InitializeModeState(s32 value) {
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->value = value;
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->mode = 3;
    func_overlay_001_F0000BD4_184CFB4();
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->pad381[0x31] =
        (u8)((Overlay1ModeSource *)gOverlay1StartPathRecord_o001Reloc)->value;
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->mode =
        func_overlay_001_F0000614_184C9F4(
            ((Overlay1ModeInput *)gOverlay1ActiveObject_o001Reloc)->x,
            ((Overlay1ModeInput *)gOverlay1ActiveObject_o001Reloc)->y,
            (Overlay1ModeSource *)gOverlay1StartPathRecord_o001Reloc,
            ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->selector);
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->previousMode =
        ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->mode;
    ((Overlay1ModeState *)gOverlay1ActiveState_o001Reloc)->phase = 0;
}

/* ---- overlay1BuildObjectMappings ---- */


typedef struct Overlay1BuildData {
    s8 rank;
    s8 index;
    u8 pad02[0x1A6];
    u16 flags;
} Overlay1BuildData;

typedef struct Overlay1BuildObject {
    u8 pad00[0xC];
    f32 x;
    u8 pad10[4];
    f32 y;
    u8 pad18[0x4C];
    Overlay1BuildData *data;
    Overlay1BuildData *innerData;
} Overlay1BuildObject;

typedef struct Overlay1BuildState {
    u8 pad00[0x381];
    s8 byte381;
    s8 byte382;
    s8 byte383;
    s8 byte384;
    u8 pad385[0x1B];
    f32 scale;
    u8 pad3A4[0x5C];
    s32 word400;
    s32 word404;
    s32 word408;
    s32 word40C;
    s32 word410;
} Overlay1BuildState;

extern Overlay1BuildObject **func_80005750(s32 *count);
extern void func_8001CB0C(Overlay1BuildObject *object);
extern void overlay1BuildActivateReloc(Overlay1BuildObject *object);
extern void overlay1InitializeModeState(s32 value);

void overlay1BuildObjectMappings(volatile s32 unused) {
    s32 count;
    Overlay1BuildObject **base;
    Overlay1BuildObject *object;
    Overlay1BuildData *data;
    Overlay1BuildData *innerData;
    s32 remaining;
    s32 inner;

    base = func_80005750(&count);
    if (gOverlay1Mode != 0) {
        remaining = count;
        while (remaining--) {
            object = base[remaining];
            data = object->data;
            if (data->rank >= (D_8007BEF8 - D_8007BEFC)) {
                data->flags |= 1;
                func_8001CB0C(object);
            } else {
                data->flags |= 0x20;
            }
            overlay1BuildActivateReloc(object);
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->scale = 1.0f;
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->byte381 = 0;
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->byte382 = 0;
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->byte383 = -1;
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->byte384 = 0;
            ((Overlay1BuildState *)gOverlay1ActiveState_o001Reloc)->word400 = 0;
            *(s16 *)((u8 *)gOverlay1ActiveState_o001Reloc + 0x3BA) = 0xFF;
            *(f32 *)((u8 *)gOverlay1ActiveState_o001Reloc + 0x3D0) = object->x;
            *(f32 *)((u8 *)gOverlay1ActiveState_o001Reloc + 0x3D4) = object->y;
            *(f32 *)((u8 *)gOverlay1ActiveState_o001Reloc + 0x3D8) = object->x;
            *(f32 *)((u8 *)gOverlay1ActiveState_o001Reloc + 0x3DC) = object->y;
            if (gOverlay1Mode == 1) {
                overlay1InitializeModeState(0);
                for (inner = 0; inner < 5; inner++) {
                    ((s32 *)gOverlay1ActiveState_o001Reloc)[0x101 + inner] = 0;
                }
            }
            inner = count;
            while (inner--) {
                data = base[remaining]->data;
                innerData = base[inner]->data;
                *((u8 *)gOverlay1ActiveState_o001Reloc + 0x3A8 + inner) =
                    gOverlay1ObjectMappingTable_o001Reloc[data->index][innerData->index];
            }
        }
    }
}


/* ---- overlay1ReleaseRecords ---- */


extern void mmFree(void *resource);

/* DKR v77/v80 and JFG have generic teardown loops, but no exact donor. */
void overlay1ReleaseRecords(void) {
    s32 remaining;
    Overlay2Shape *record;

    if (gOverlay1CollisionShapeCount_o001Reloc != 0) {
        remaining = gOverlay1CollisionShapeCount_o001Reloc - 1;
        record = &gOverlay1Entries_o001Reloc[1];
        while (remaining-- > 0) {
            if (record->nodes != NULL) {
                mmFree(record->nodes);
            }
            record++;
        }
        mmFree(gOverlay1Entries_o001Reloc);
        mmFree(gOverlay1CollisionPoints_o001Reloc);
        gOverlay1Entries_o001Reloc = NULL;
        gOverlay1CollisionPoints_o001Reloc = NULL;
    }
    if (gOverlay1PointRecords_o001Reloc != NULL) {
        mmFree(gOverlay1PointRecords_o001Reloc);
    }
}

/* ---- overlay1CallReset ---- */


/* DKR v77/v80 and JFG have no overlay-1 donor for this wrapper. */
extern void overlay1ResetReloc(void);

void overlay1CallReset(void) {
    overlay1ResetReloc();
}
