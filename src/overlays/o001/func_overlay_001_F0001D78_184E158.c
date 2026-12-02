#include "overlays/overlay_001.h"

typedef struct Overlay1MotionState {
    s8 index;
    u8 pad001[0x1A7];
    u16 flags;
    u8 pad1AA[0x1D2];
    s16 path;
    u8 selector;
    u8 selectorCopy;
    u8 pad380[3];
    s8 modeIndex;
    s8 maxIndex;
    u8 eventMode;
    u8 pad386;
    u8 timer;
    u8 timerState;
    u8 pad389[0x0F];
    f32 weight;
    f32 offset;
    u8 pad3A0[0x12];
    s8 mode3b2;
    u8 pad3B3[7];
    s16 lastMode;
    u8 pad3BC[0x44];
    s32 total;
    s32 split[22];
    u8 changed;
    u8 nextMode;
} Overlay1MotionState;

typedef struct Overlay1Level {
    u8 pad00[0x86];
    s8 laps;
} Overlay1Level;

typedef struct Overlay1Owner {
    u8 pad00[0xC];
    f32 x;
    u8 pad10[4];
    f32 z;
} Overlay1Owner;

typedef struct Overlay1Result {
    u8 mode;
    u8 pad01[7];
    s32 total;
    s32 split[7];
} Overlay1Result;

typedef struct Overlay1BestTime {
    s32 time;
    s32 pad04;
} Overlay1BestTime;

typedef struct Overlay1LevelRecord {
    Overlay1BestTime best[3];
    s32 lap;
    s32 pad1C;
} Overlay1LevelRecord;

typedef struct Overlay1ObjectRef {
    u8 pad00[0x64];
    Overlay1MotionState *state;
} Overlay1ObjectRef;

extern Overlay1Result *func_80028F54(void);
extern Overlay1ObjectRef **func_80005750(s32 *count);
extern void amSndPlay(u16 value, void **argument);
extern Overlay1LevelRecord *func_800291C4(void);
extern s32 levelGetNumber(void);
extern s32 levelGetBlurEffect(s32 level);
extern void func_8003A55C(s32 value);
extern void overlay7UpdateOwnerMode(void *owner, s32 previous);
extern void overlay68StartTimer(void);
extern void overlay7CommitSelection(s32 selection);
extern s32 overlay1TestDirection(void *direction, f32 x, f32 z);
extern void overlay1InitMotionScale(void);

extern s32 gO1Finishers;
extern s32 D_800C9484;
extern u8 D_8007BF0C;
extern u8 D_8007BEF8;
extern u8 gO1RankOrder[];
extern f32 gO1RankWeights[];

#define STATE ((Overlay1MotionState *)gOverlay1ActiveState_o001Reloc)
#define OWNER ((Overlay1Owner *)gOverlay1ActiveObject_o001Reloc)
#define PREV gOverlay1StartPathRecord_o001Reloc

/* Matched 2026-10-07 (lane e-ovl2). Rewritten from the target listing in
 * the overlay's idiom (lane p-ovl8, 2026-10-02) after decoding the module's
 * runtime relocation records per call site: the callees are func_80028F54
 * (results), func_80005750 (object list), overlay1FindClosestSample,
 * overlay1TestDirection, the ring helpers overlay1NextPointer/
 * overlay1PreviousPointer, amSndPlay, func_800291C4, levelGetNumber,
 * levelGetBlurEffect, func_8003A55C, overlay 7's owner-mode update (+0xAA0)
 * and commit (+0xDBC), overlay68StartTimer and overlay1InitMotionScale; the
 * D_D8 "global" is the literal -666.0f; two leading pads and the +0x5C/+0x50
 * pads place the homes (frame 0x70). Later lanes (a-ovl4, c-ovla, d-mid1)
 * found the list loop's element local, the count-first and state-first
 * compares, and `best = table[entry].best` ahead of the first table loop
 * (which ends the levelGetBlurEffect result's v0 range there).
 * What closed it, 62 -> 0: the current state is read through its pointer
 * at every use (STATE), never as a word. The earlier body read it as
 * `*(s32 *)&gOverlay1ActiveState_o001Reloc` in most regions to split its webs; through the word
 * spelling ugen evaluates the scaled selector before the ring base in the
 * switched block, and only the pointer spelling loads the base first, so
 * the base's lui is the then-block's first word and as1 lifts it above the
 * `switched` test as shipped. With one spelling everywhere the loop-1
 * cursor is the copy of the bound's state register, and the two rank sums
 * add the converted lap product first. */
void func_overlay_001_F0001D78_184E158(s32 index, Overlay1Level *level, s32 count) {
    Overlay1ObjectRef *ref;
    Overlay1BestTime *best;
    s32 switched;
    s32 objectCount;
    s32 pad5C;
    Overlay1Result *results;
    f32 position;
    s32 pad50;
    Overlay1ObjectRef **list;
    s32 entry;
    s32 j;
    Overlay1LevelRecord *table;
    s32 valid;
    s32 i;
    Overlay1PathRecord *record;

    results = func_80028F54();
    list = func_80005750(&objectCount);
    if (!(STATE->flags & 1)) {
        STATE->selector = overlay1FindClosestSample(OWNER->x, OWNER->z, gOverlay1StartPathRecord_o001Reloc, STATE->weight);
        STATE->selectorCopy = STATE->selector;
    }
    if (!(STATE->flags & 8)) {
        position = (f32)(STATE->modeIndex * gOverlay1PathRecordCount_o001Reloc) + STATE->offset;
    }
    switched = 0;
    if (!(STATE->flags & 8)) {
        if (overlay1TestDirection(gOverlay1EndPathRecord_o001Reloc, OWNER->x, OWNER->z) != 0) {
            switched = 1;
            record = overlay1NextPointer(gOverlay1NextPathRecord_o001Reloc);
            gOverlay1PreviousPathRecord_o001Reloc = PREV;
            gOverlay1StartPathRecord_o001Reloc = gOverlay1EndPathRecord_o001Reloc;
            gOverlay1EndPathRecord_o001Reloc = gOverlay1NextPathRecord_o001Reloc;
            gOverlay1NextPathRecord_o001Reloc = record;
            STATE->path = gOverlay1EndPathRecord_o001Reloc - gOverlay1PointRecords_o001Reloc;
            if (PREV->motionFlags == 0) {
                if (STATE->changed) {
                    STATE->changed = 0;
                    STATE->modeIndex++;
                } else if (STATE->modeIndex < level->laps) {
                    STATE->modeIndex++;
                    gOverlay1ModeVisits_o001Reloc[STATE->modeIndex]++;
                    STATE->nextMode = gOverlay1PreviousModeVisits_o001Reloc[STATE->modeIndex];
                    if (STATE->modeIndex == level->laps) {
                        STATE->split[2] = (STATE->total / 3 - STATE->split[1] / 3 - STATE->split[0] / 3) * 3;
                    }
                    if (STATE->modeIndex < 0) {
                        STATE->modeIndex = 0;
                    }
                    if (!(STATE->flags & 1) && STATE->modeIndex > 0 && STATE->modeIndex < 3) {
                        amSndPlay(0x1FC, NULL);
                    }
                    if (STATE->modeIndex > 0) {
                        gOverlay1LapCompleted_o001Reloc[STATE->index] = 1;
                    }
                    if (STATE->maxIndex < STATE->modeIndex) {
                        STATE->maxIndex = STATE->modeIndex;
                    }
                    if (STATE->modeIndex == level->laps && gOverlay1UnfinishedCount == 1 && !(STATE->flags & 1)) {
                        if (results->mode == 1) {
                            valid = 0;
                            table = func_800291C4();
                            entry = levelGetBlurEffect(levelGetNumber());
                            best = table[entry].best;
                            for (j = 0; j < STATE->modeIndex; j++) {
                                if (STATE->split[j] < table[entry].lap || table[entry].lap == 0) {
                                    valid = 1;
                                }
                            }
                            for (j = 0; j < 3; j++) {
                                if (STATE->total < best[j].time || best[j].time == 0) {
                                    valid = 1;
                                }
                            }
                            if (valid) {
                                func_8003A55C(5);
                            } else {
                                func_8003A55C(6);
                            }
                        } else if (STATE->eventMode == 0) {
                            func_8003A55C(5);
                        } else if (STATE->eventMode < 4) {
                            func_8003A55C(0x1B);
                        } else {
                            func_8003A55C(6);
                        }
                    }
                    if (STATE->modeIndex > 0) {
                        if (STATE->modeIndex + 1 == level->laps) {
                            overlay7UpdateOwnerMode(gOverlay1ActiveObject_o001Reloc, level->laps);
                        } else if (STATE->modeIndex == level->laps) {
                            overlay7UpdateOwnerMode(gOverlay1ActiveObject_o001Reloc, level->laps);
                            if (!(STATE->flags & 1)) {
                                gOverlay1UnfinishedCount--;
                                STATE->flags |= 0x11;
                            }
                            gO1Finishers++;
                            if (D_8007BF0C != 0 && gOverlay1UnfinishedCount == 1 && D_8007BEF8 == gO1Finishers + 1) {
                                i = objectCount;
                                while (i--) {
                                    ref = list[i];
                                    ref->state->flags |= 1;
                                }
                                gOverlay1UnfinishedCount = 0;
                                func_8003A55C(0x1B);
                            }
                            STATE->lastMode = STATE->nextMode;
                            results[STATE->index].total = STATE->total;
                            for (j = 0; j < STATE->modeIndex; j++) {
                                results[STATE->index].split[j] = STATE->split[j];
                            }
                            if (results->mode == 1) {
                                overlay68StartTimer();
                            }
                        } else {
                            overlay7UpdateOwnerMode(gOverlay1ActiveObject_o001Reloc, level->laps);
                        }
                        if (gO1Finishers >= count - 1) {
                            D_800C9484 = 1;
                        }
                    }
                }
            }
            STATE->mode3b2 = PREV->motionFlags;
        } else if (overlay1TestDirection(gOverlay1StartPathRecord_o001Reloc, OWNER->x, OWNER->z) == 0) {
            switched = 1;
            record = overlay1PreviousPointer(gOverlay1PreviousPathRecord_o001Reloc);
            gOverlay1NextPathRecord_o001Reloc = gOverlay1EndPathRecord_o001Reloc;
            gOverlay1EndPathRecord_o001Reloc = PREV;
            gOverlay1StartPathRecord_o001Reloc = gOverlay1PreviousPathRecord_o001Reloc;
            gOverlay1PreviousPathRecord_o001Reloc = record;
            STATE->path = gOverlay1EndPathRecord_o001Reloc - gOverlay1PointRecords_o001Reloc;
            if (gOverlay1EndPathRecord_o001Reloc->motionFlags == 0 && STATE->lastMode == 0xFF && STATE->changed == 0) {
                STATE->changed = 1;
                if (STATE->modeIndex != -1) {
                    STATE->modeIndex--;
                }
            }
            STATE->mode3b2 = gOverlay1EndPathRecord_o001Reloc->motionFlags;
        }

        if (switched) {
            gOverlay1PathPreviousSample_o001Reloc = &gOverlay1PreviousPathRecord_o001Reloc->points[STATE->selector];
            gOverlay1PathStartSample_o001Reloc = &PREV->points[STATE->selector];
            gOverlay1PathEndSample_o001Reloc = &gOverlay1EndPathRecord_o001Reloc->points[STATE->selector];
            gOverlay1PathNextSample_o001Reloc = &gOverlay1NextPathRecord_o001Reloc->points[STATE->selector];
        }
        overlay1InitMotionScale();
    }
    if (!(STATE->flags & 8)) {
        gO1RankWeights[index] = (f32)(STATE->modeIndex * gOverlay1PathRecordCount_o001Reloc) + STATE->offset;
    } else {
        gO1RankWeights[index] = -666.0f;
    }
    gO1RankOrder[index] = STATE->index;
    if (!(STATE->flags & 8) && gO1RankWeights[index] < position) {
        if (STATE->timer >= gOverlay1TickRate_o001Reloc) {
            STATE->timer -= gOverlay1TickRate_o001Reloc;
            return;
        }
        if (!(STATE->flags & 1)) {
            overlay7CommitSelection(8);
        }
        STATE->timerState = 1;
        STATE->timer = 0xF0;
        return;
    }
    STATE->timer = 0xF0;
    STATE->timerState = 0;
}
