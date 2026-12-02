#include "overlays/overlay_001.h"

s32 gOverlay1UnfinishedCount;
s32 gOverlay1Mode;
Overlay1CacheValueEntry gOverlay1ValueCache[64];
Overlay1ControlPoint *gOverlay1PathPreviousSample;
Overlay1ControlPoint *gOverlay1PathStartSample;
Overlay1ControlPoint *gOverlay1PathEndSample;
Overlay1ControlPoint *gOverlay1PathNextSample;
Overlay1PoolRecord *gOverlay1PathPoolCursor;
Overlay1PoolRecord gOverlay1PathPool[32];
Overlay2Shape *gOverlay1Entries;
Overlay2Shape *gOverlay1CollisionShape;
Overlay1PairMetrics gOverlay1PairMetrics;
Overlay1PathRecord *gOverlay1PointRecords;
Overlay1PathRecord *gOverlay1LastPointRecord;
Overlay1PathRecord *gOverlay1PreviousPathRecord;
Overlay1PathRecord *gOverlay1StartPathRecord;
Overlay1PathRecord *gOverlay1EndPathRecord;
Overlay1PathRecord *gOverlay1NextPathRecord;
Overlay2Point *gOverlay1CollisionPoints;
s32 gOverlay1RankedObjectId;
s32 gOverlay1RankUpdateFlag;
s32 gOverlay1CollisionPointCount;
s32 gOverlay1CollisionShapeCount;
s32 gOverlay1PathPoolExhausted;
s32 gOverlay1PathPoolGroup;
s32 gOverlay1PathRecordCount;
s32 gOverlay1Reset1D90;
s32 gOverlay1TickRate;
struct O1RankObject *gOverlay1RankLeader;
void *gOverlay1ActiveObject;
void *gOverlay1ActiveState;
s16 gOverlay1AnchorX;
s16 gOverlay1AnchorY;
f32 gOverlay1DistanceScale;
f32 gOverlay1MinSpacing;
f32 gOverlay1BaseSpacing;
f32 gOverlay1MaxSpacing;
f32 gOverlay1SpacingGain;
s32 gOverlay1Reset1DBC;
s8 gOverlay1LapCompleted[6];
u8 gOverlay1ModeVisits[5];
u8 gOverlay1PreviousModeVisits[5];
#include "game/math.h"

/* ---- overlay1PointerWrap ---- */


/* Pinned DKR/JFG scans have no exact donor; these are generic ring helpers. */

Overlay1PathRecord *overlay1PreviousPointer(Overlay1PathRecord *record) {
    record = (Overlay1PathRecord *)((size_t)record - sizeof(*record));
    if ((size_t)record < (size_t)gOverlay1PointRecords_o001Reloc) {
        record = gOverlay1LastPointRecord_o001Reloc;
    }
    return record;
}

Overlay1PathRecord *overlay1NextPointer(Overlay1PathRecord *record) {
    record++;
    if (record > gOverlay1LastPointRecord_o001Reloc) {
        record = gOverlay1PointRecords_o001Reloc;
    }
    return record;
}

/* ---- overlay1GetEntry ---- */


/* The pinned DKR v77/v80 and JFG object scans contain no exact donor. */
Overlay2Shape *overlay1GetEntry(s32 index) {
    Overlay2Shape *entries;

    entries = gOverlay1Entries_o001Reloc;
    return entries != NULL ? &entries[index] : NULL;
}

/* ---- overlay1GetEntryIndex ---- */


s32 overlay1GetEntryIndex(Overlay2Shape *entry) {
    return entry - gOverlay1Entries_o001Reloc;
}

/* ---- overlay1PreviousIndex ---- */


s32 overlay1PreviousIndex(s32 index) {
    index--;
    if (index < 0) {
        index = gOverlay1PathRecordCount_o001Reloc - 1;
    }
    return index;
}

/* ---- overlay1NextIndex ---- */


s32 overlay1NextIndex(s32 index) {
    index++;
    if (index >= gOverlay1PathRecordCount_o001Reloc) {
        index = 0;
    }
    return index;
}

/* ---- overlay1WrapOffset ---- */


/* No corresponding DKR/JFG source or object match was found. */

f32 overlay1WrapOffset(f32 a, f32 b) {
    s32 segmentSize;
    s32 halfSize;
    f32 difference;
    f32 result;

    segmentSize = gOverlay1PathRecordCount_o001Reloc;
    difference = a - b;
    halfSize = segmentSize >> 1;
    result = difference;
    if (result < (f32)-halfSize) {
        result += (f32)segmentSize;
    }
    if ((f32)halfSize < result) {
        result -= (f32)segmentSize;
    }
    return result;
}

/* ---- overlay1SignedOffset ---- */


typedef struct Overlay1OffsetState {
    u8 pad00[0x383];
    s8 cycle;
    u8 pad384[0x18];
    f32 offset;
} Overlay1OffsetState;

typedef struct Overlay1OffsetObject {
    u8 pad00[0x64];
    Overlay1OffsetState *state;
} Overlay1OffsetObject;

/* Pinned DKR v77/v80 and JFG object scans found no exact donor. */

f32 overlay1SignedOffset(Overlay1OffsetObject *first,
                         Overlay1OffsetObject *second) {
    Overlay1OffsetState *firstState;
    Overlay1OffsetState *secondState;
    f32 firstOffset;
    f32 secondOffset;

    firstState = first->state;
    secondState = second->state;
    firstOffset = (firstState->cycle * gOverlay1PathRecordCount_o001Reloc) +
                  firstState->offset;
    secondOffset = (secondState->cycle * gOverlay1PathRecordCount_o001Reloc) +
                   secondState->offset;
    return firstOffset - secondOffset;
}

/* ---- overlay1FindType47ByAngle ---- */


typedef struct Overlay1ScanData {
    u8 pad00[8];
    u16 phase;
} Overlay1ScanData;

typedef struct Overlay1ScanObject {
    u8 pad00[0x44];
    s16 type;
    u8 pad46[0x1E];
    Overlay1ScanData *data;
} Overlay1ScanObject;

extern void **func_8000572C(s32 *start, s32 *end);
extern f32 overlay1WrapOffset(f32 first, f32 second);
extern f32 gOverlay1ScanLimit;

/* Indexed access lets IDO generate the cursor and retain the array-base web.
 * The phase scale is the authenticated rodata literal, not a cached global;
 * its constant web leaves the incoming angle first in the tied FP priority. */
Overlay1ScanObject *overlay1FindType47ByAngle(f32 angle) {
    s32 start;
    s32 end;
    Overlay1ScanObject **objects;
    Overlay1ScanData *data;
    Overlay1ScanObject *object;
    Overlay1ScanObject *best;
    f32 difference;
    f32 bestDifference;
    s32 index;

    objects = (Overlay1ScanObject **)func_8000572C(&start, &end);
    bestDifference = gOverlay1ScanLimit;
    best = NULL;
    index = start;
    if (start < end) {
        do {
            object = objects[index];
            if (object->type == 0x2F) {
                data = object->data;
                difference = overlay1WrapOffset(
                    (f32)data->phase * 0.1f,
                    angle);
                if ((difference > 0.0f) && (difference < bestDifference)) {
                    bestDifference = difference;
                    best = object;
                }
            }
            index++;
        } while (index < end);
    }
    return best;
}

/* ---- overlay1GetLinkedActive ---- */


typedef struct Overlay1LinkHeader {
    u8 pad0[7];
    u8 active;
} Overlay1LinkHeader;

typedef struct Overlay1LinkObject {
    u8 pad0[0x64];
    Overlay1LinkHeader *header;
} Overlay1LinkObject;

typedef struct Overlay1LinkState {
    u8 pad0[0x382];
    u8 mode;
    u8 pad383[0x11];
    Overlay1LinkObject *linked;
} Overlay1LinkState;

typedef struct Overlay1LinkOwner {
    u8 pad0[0x64];
    Overlay1LinkState *state;
} Overlay1LinkOwner;

/* Pinned DKR v77/v80 and JFG scans classify overlay 1 as no donor. */
Overlay1LinkObject *overlay1GetLinkedActive(Overlay1LinkOwner *owner) {
    Overlay1LinkState *state;
    Overlay1LinkObject *linked;

    if (owner != NULL && (state = owner->state) != NULL &&
        ((1 << state->mode) & 0x1C) != 0 &&
        (linked = state->linked) != NULL && linked->header->active != 0) {
        return linked;
    }
    return NULL;
}

/* ---- overlay1GetRecord ---- */


/* Pinned DKR v77/v80 and JFG object scans found no exact donor. */
Overlay1PathRecord *overlay1GetRecord(s32 index) {
    if (gOverlay1PointRecords_o001Reloc != NULL && index < gOverlay1PathRecordCount_o001Reloc) {
        return &gOverlay1PointRecords_o001Reloc[index];
    }
    return NULL;
}

/* ---- overlay1FindType5ByKey ---- */


typedef struct Overlay1SearchRecord {
    u8 pad00[0x44];
    s16 type;
    u8 pad46[0x3E];
    s32 key;
} Overlay1SearchRecord;


/* Mickey-only reconstruction; the pinned DKR/JFG scans found no exact donor.
 * Evaluate the bounds before offsetting the cursor: this orders IDO's initial
 * temporary demands. The single-execution do/while and packed statement lines
 * below are inert source-shaping forms retained for exact compiler output;
 * see docs/cleanup-queue.md for the natural-spelling follow-up. */
Overlay1SearchRecord *overlay1FindType5ByKey(const s8 *key) {
  s32 start;
  s32 end;
  int typeMatches;

  Overlay1SearchRecord *record;
  Overlay1SearchRecord **cursor;
  cursor = ((Overlay1SearchRecord **) func_8000572C(&start, &end));
  if (start < end)
  {
    cursor += start; do
    {
      record = *(cursor++);
      start++;
 do { typeMatches = record->type == 5; if (typeMatches) { ; if ((*key) == (*record).key) { return record; } } } while (0);
    }
    while (end > start);
  }
  return (void *) 0;
}

/* ---- overlay1FindPreviousUsable ---- */


/* The pinned DKR v77/v80 and JFG object scans contain no exact donor.
 * Matched by reading both globals at every use with no count, bound or
 * pointer carriers, and a plain `while (i--)` loop. */
Overlay1PathRecord *overlay1FindPreviousUsable(s32 index, s32 *selectedIndex) {
    s32 i;
    Overlay1PathRecord *record;

    if (gOverlay1PointRecords_o001Reloc != NULL && index < gOverlay1PathRecordCount_o001Reloc) {
        i = gOverlay1PathRecordCount_o001Reloc;
        while (i--) {
            index--;
            if (index < 0) {
                index = gOverlay1PathRecordCount_o001Reloc - 1;
            }
            record = &gOverlay1PointRecords_o001Reloc[index];
            if (!(record->pathFlags & 4) && !(record->pathFlags & 8)) {
                *selectedIndex = index;
                return record;
            }
        }
    }
    *selectedIndex = -1;
    return NULL;
}

/* ---- overlay1ActivateObject ---- */


typedef struct Overlay1OwnerState {
    u8 pad000[0x37C];
    s16 recordIndex;
    u8 selector;
} Overlay1OwnerState;

typedef struct Overlay1Owner {
    u8 pad000[0x64];
    Overlay1OwnerState *state;
} Overlay1Owner;

extern f32 splinePos(f32, f32, f32, f32, f32);


/* Matched by discarding the inherited shape: the record is stored to gOverlay1EndPathRecord_o001Reloc
 * and read back from it (no `record` carrier, no volatile, no alias extern),
 * both chain helpers take one argument, the record index and the selector are
 * read through gOverlay1ActiveState_o001Reloc at each use, and the record address is a subscript of
 * the start pointer. */
s32 overlay1ActivateObject(Overlay1Owner *owner) {
    Overlay1OwnerState *state;

    gOverlay1ActiveObject_o001Reloc = 0;
    gOverlay1ActiveState_o001Reloc = 0;
    if (owner == 0) {
        return 0;
    }
    gOverlay1ActiveObject_o001Reloc = owner;
    state = owner->state;
    if (state == 0) {
        return 0;
    }
    gOverlay1ActiveState_o001Reloc = state;
    if (gOverlay1Mode == 1) {
        gOverlay1EndPathRecord_o001Reloc = &gOverlay1PointRecords_o001Reloc[
            ((Overlay1OwnerState *)gOverlay1ActiveState_o001Reloc)->recordIndex];
        gOverlay1StartPathRecord_o001Reloc = overlay1PreviousPointer(gOverlay1EndPathRecord_o001Reloc);
        gOverlay1PreviousPathRecord_o001Reloc = overlay1PreviousPointer(gOverlay1StartPathRecord_o001Reloc);
        gOverlay1NextPathRecord_o001Reloc = overlay1NextPointerReloc(gOverlay1EndPathRecord_o001Reloc);
        gOverlay1PathPreviousSample_o001Reloc = &gOverlay1PreviousPathRecord_o001Reloc->points[((Overlay1OwnerState *)gOverlay1ActiveState_o001Reloc)->selector];
        gOverlay1PathStartSample_o001Reloc = &gOverlay1StartPathRecord_o001Reloc->points[((Overlay1OwnerState *)gOverlay1ActiveState_o001Reloc)->selector];
        gOverlay1PathEndSample_o001Reloc = &gOverlay1EndPathRecord_o001Reloc->points[((Overlay1OwnerState *)gOverlay1ActiveState_o001Reloc)->selector];
        gOverlay1PathNextSample_o001Reloc = &gOverlay1NextPathRecord_o001Reloc->points[((Overlay1OwnerState *)gOverlay1ActiveState_o001Reloc)->selector];
    }
    return 1;
}

s32 overlay1FindClosestSample(f32 x, f32 y, Overlay1PathRecord *source,
                              f32 weight) {
    Overlay1ControlPoint *first;
    Overlay1ControlPoint *current;
    Overlay1ControlPoint *third;
    Overlay1ControlPoint *fourth;
    f32 bestDistance;
    s32 bestIndex;
    s32 index;

    bestDistance = 3.4028234663852886e+38;
    bestIndex = -1;
    first = &overlay1PreviousPointer(source)->points[7];
    current = &source->points[7];
    source = overlay1NextPointerReloc(source);
    third = &source->points[7];
    fourth = &overlay1NextPointerReloc(source)->points[7];
    index = 7;
    do {
        if (current->rank != 0) {
            f32 sampleX;
            f32 sampleY;
            f32 dx;
            f32 dy;
            f32 distance;

            sampleX = splinePos(first->x, current->x, third->x,
                                fourth->x, weight);
            sampleY = splinePos(first->z, current->z, third->z,
                                fourth->z, weight);
            dx = x - sampleX;
            dy = y - sampleY;
            distance = dx * dx + dy * dy;
            if (distance < bestDistance) {
                bestDistance = distance;
                bestIndex = index;
            }
        }
        first--;
        current--;
        third--;
        fourth--;
    } while (index--);
    return bestIndex;
}

/* ---- overlay1TestDirection ---- */


typedef struct Overlay1Direction {
    f32 x;
    u8 pad4[4];
    f32 z;
    s16 angle;
} Overlay1Direction;

extern s32 mathDiffAngle(s32, s16);

/* Exact at +0x758; DKR v77/v80 and JFG have no exact donor for this predicate. */
s32 overlay1TestDirection(Overlay1Direction *direction, f32 x, f32 z) {
    s32 angle;

    angle = Arctanf(x - direction->x, z - direction->z);
    return mathDiffAngle(angle, direction->angle) > 0;
}
