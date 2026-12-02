#ifndef OVERLAYS_OVERLAY_001_H
#define OVERLAYS_OVERLAY_001_H

#include "PR/ultratypes.h"
#include "overlays/collision_shape.h"

typedef struct Overlay1PairMetric {
    f32 distance;
    f32 angle;
    s32 valid;
} Overlay1PairMetric;

typedef union Overlay1PairMetrics {
    Overlay1PairMetric byPlayer[6][6];
    Overlay1PairMetric entries[36];
} Overlay1PairMetrics;

typedef struct Overlay1CacheValueEntry {
    s16 keyA;
    s16 keyB;
    u32 value;
} Overlay1CacheValueEntry;

typedef struct Overlay1ControlPoint {
    f32 x;
    f32 z;
    f32 score;
    s8 rank;
    u8 pad0D[3];
} Overlay1ControlPoint;

typedef struct Overlay1PoolBits {
    u8 high;
    u8 group : 6;
    u8 unused : 1;
    u8 active : 1;
} Overlay1PoolBits;

typedef union Overlay1PoolFlags {
    u16 value;
    Overlay1PoolBits bits;
    struct {
        u8 count;
        u8 type;
    } bytes;
} Overlay1PoolFlags;

typedef struct Overlay1PoolRecord {
    s16 x[32];
    s16 y[32];
    u8 selector[32];
    u8 mode[32];
    Overlay1PoolFlags flags;
    u8 padC2[6];
    u32 value;
} Overlay1PoolRecord;

extern Overlay1CacheValueEntry gOverlay1ValueCache_o001Reloc[64];
extern Overlay1ControlPoint *gOverlay1PathPreviousSample_o001Reloc;
extern Overlay1ControlPoint *gOverlay1PathStartSample_o001Reloc;
extern Overlay1ControlPoint *gOverlay1PathEndSample_o001Reloc;
extern Overlay1ControlPoint *gOverlay1PathNextSample_o001Reloc;
extern Overlay1PoolRecord *gOverlay1PathPoolCursor_o001Reloc;
extern Overlay1PoolRecord gOverlay1PathPool_o001Reloc[32];

typedef struct Overlay1PathRecord {
    f32 x;
    f32 y;
    f32 z;
    s16 angle;
    u16 motionFlags;
    u16 pathFlags;
    u8 pad12[2];
    Overlay1ControlPoint points[8];
} Overlay1PathRecord;

extern Overlay1PathRecord *gOverlay1PointRecords_o001Reloc;
extern Overlay1PathRecord *gOverlay1LastPointRecord_o001Reloc;
extern Overlay1PathRecord *gOverlay1PreviousPathRecord_o001Reloc;
extern Overlay1PathRecord *gOverlay1StartPathRecord_o001Reloc;
extern Overlay1PathRecord *gOverlay1EndPathRecord_o001Reloc;
extern Overlay1PathRecord *gOverlay1NextPathRecord_o001Reloc;
extern Overlay2Point *gOverlay1CollisionPoints_o001Reloc;
extern s32 gOverlay1RankedObjectId_o001Reloc;
extern s32 gOverlay1RankUpdateFlag_o001Reloc;
extern s32 gOverlay1CollisionPointCount_o001Reloc;
extern s32 gOverlay1CollisionShapeCount_o001Reloc;
extern s32 gOverlay1PathPoolExhausted_o001Reloc;
extern s32 gOverlay1PathPoolGroup_o001Reloc;
extern s32 gOverlay1PathRecordCount_o001Reloc;

extern s32 gOverlay1UnfinishedCount;
extern s32 gOverlay1Mode;
extern Overlay2Shape *gOverlay1Entries_o001Reloc;
extern Overlay2Shape *gOverlay1CollisionShape_o001Reloc;
extern Overlay1PairMetrics gOverlay1PairMetrics_o001Reloc;

Overlay1PathRecord *overlay1PreviousPointer(Overlay1PathRecord *record);
Overlay1PathRecord *overlay1NextPointer(Overlay1PathRecord *record);
Overlay1PathRecord *overlay1NextPointerReloc(Overlay1PathRecord *record);
s32 overlay1FindClosestSample(f32 x, f32 y, Overlay1PathRecord *source, f32 weight);

Overlay1PathRecord *overlay1FindPreviousUsable(s32 index, s32 *selectedIndex);
s32 overlay1NextIndex(s32 index);
Overlay2Shape *overlay1GetEntry(s32 index);
s32 overlay1GetEntryIndex(Overlay2Shape *entry);


extern s32 gOverlay1Reset1D90_o001Reloc;
extern s32 gOverlay1TickRate_o001Reloc;
extern struct O1RankObject *gOverlay1RankLeader_o001Reloc;
extern void *gOverlay1ActiveObject_o001Reloc;
extern void *gOverlay1ActiveState_o001Reloc;
extern s16 gOverlay1AnchorX_o001Reloc;
extern s16 gOverlay1AnchorY_o001Reloc;
extern f32 gOverlay1DistanceScale_o001Reloc;
extern f32 gOverlay1MinSpacing_o001Reloc;
extern f32 gOverlay1BaseSpacing_o001Reloc;
extern f32 gOverlay1MaxSpacing_o001Reloc;
extern f32 gOverlay1SpacingGain_o001Reloc;
extern s32 gOverlay1Reset1DBC_o001Reloc;
extern s8 gOverlay1LapCompleted_o001Reloc[6];
extern u8 gOverlay1ModeVisits_o001Reloc[5];
extern u8 gOverlay1PreviousModeVisits_o001Reloc[5];

extern s32 gOverlay1BuildFailureSlot_o001Reloc;
extern f32 gOverlay1FrameTicks_o001Reloc;
extern u8 gOverlay1ObjectMappingTable_o001Reloc[10][10];

#endif
