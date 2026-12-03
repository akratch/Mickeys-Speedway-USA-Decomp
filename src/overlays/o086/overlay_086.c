#include "overlays/overlay_086.h"
#include "game/math.h"

void overlay86ProcessCurrent(Overlay86Object *owner) {
    Overlay86Current *current;

    current = *owner->currentSlot;
    if (current != NULL && current->resource != NULL && current->active != 0) {
        func_8005AF14(current, current->resource, owner);
        lightObject(owner, current, owner->context,
                             current->values[current->index]);
        current->active = 0;
    }
}

void overlay86ScaledVectorPosition(Overlay86Object *object,
                                   Overlay86RacerState *state, f32 *outX,
                                   f32 *outY, f32 *outZ) {
    s32 index;
    f32 vector[3];

    index = state->vectorIndex;

    if ((index < 0) || (index >= 10)) {
        index = 0;
    }

    vector[0] = gOverlay86Vectors[index].x * object->scale;
    vector[1] = gOverlay86Vectors[index].y * object->scale;
    vector[2] = gOverlay86Vectors[index].z * object->scale;
    pointListRPY(1, object, vector, vector);
    *outX = vector[0] + object->position.x;
    *outY = vector[1] + object->position.y;
    *outZ = vector[2] + object->position.z;
}

void overlay86BuildTransform(Overlay86Object *object,
                             Overlay86Object *transform) {
    s32 index;
    volatile Overlay86Vec3f target; /* required: without it the body is 4 words short */
    Overlay86Vec3f vector;
    Overlay86Current *current;
    s16 angle;

    index = ((Overlay86RacerState *)transform->state)->vectorIndex;
    if ((index < 0) || (index >= 10)) {
        index = 0;
    }
    current = *object->currentSlot;
    if ((current != 0) && (current->resource != 0) &&
        (current->resource->active != 0)) {
        overlay86ProcessCurrent_o086Reloc(object);
        target.x = current->position->x;
        target.y = current->position->y;
        target.z = current->position->z;
    } else {
        target.x = object->position.x;
        target.y = object->position.y;
        target.z = object->position.z;
    }
    transform->angle = object->angle + 0x8000;
    transform->tilt = 0;
    transform->roll = 0;
    vector.x = gOverlay86Vectors[index].x * transform->scale;
    vector.y = gOverlay86Vectors[index].y * transform->scale;
    vector.z = gOverlay86Vectors[index].z * transform->scale;
    pointListRPY(1, transform, &vector, &vector);
    transform->position.x = target.x - vector.x;
    transform->position.y = target.y - vector.y;
    transform->position.z = target.z - vector.z;
    angle = func_8000FAE0(transform->position.x,
                                          transform->position.y,
                                          transform->position.z);
    if (angle != -1) {
        transform->resultAngle = angle;
    }
}

/*
 * Exactness note: IDO assigns the five homed locals in reverse
 * declaration order here; keeping the owner comparison in node-first order
 * also preserves the target's two-load schedule.
 */
s16 overlay86SelectPosition(Overlay86Object *object, Overlay86State *output) {
    s32 start;
    s32 end;
    s32 selected;
    Overlay86Object **nodes;
    Overlay86Object *node;
    Overlay86RacerState *state;
    Overlay1PathRecord *record;

    state = object->state;
    record = overlay1FindPreviousUsable(state->selectedIndex, &selected);
    state->selectedIndex = overlay1NextIndex(selected);
    output->spawn.x = 0.0f;
    output->spawn.y = 0.0f;
    output->spawn.z = 0.0f;

    if (record != 0) {
        output->spawn.x = record->x;
        output->spawn.y = record->y + 96.0f;
        output->spawn.z = record->z;
        state->record = record;
        record->pathFlags |= 8;
        return record->angle + 0x4000;
    }

    nodes = func_8000572C(&start, &end);
    while (start < end) {
        node = nodes[start++];
        if ((node->kind == 5) && (node->ownerIndex == state->ownerIndex)) {
            output->spawn.x = node->position.x;
            output->spawn.y = node->position.y + 96.0f;
            output->spawn.z = node->position.z;
            state->record = 0;
            return node->angle;
        }
    }
    return 0;
}

void overlay86Init(Overlay86Object *object, Overlay86Entry *entry) {
    Overlay86State *state = object->state;
    state->mode = 0;
    state->targetIndex = entry->type;
    state->loopSound = 0;
    state->effectSound = 0;
    object->resultAngle = -1;
    object->flags |= 0x400;
}

/* Resident callees of func_overlay_086_F0000474_18D22AC. */
s32 amSndPlayXYZ(s32, f32, f32, f32, s32, void *);
s32 amSndSetVolXYZ(s32, s32);
s32 amSndSetPitchXYZ(s32, s32);
s32 controlPlayerReInit(void *, s32, s32, s32, s32, s32, s32);
s32 amSndSetXYZ(s32, f32, f32, f32);
s32 amSndStopXYZ();
s32 func_800291D8(s32);
s32 mathRnd(s32, s32);
s32 mathOneFloatPY(void *, void *);
void *func_80005820(u8);
s32 func_800498FC(u8, s32, f32, s32, s32, s32, s32);
s32 func_8005ABA8(void *, s32, f32);
void func_8005AD64(void *, s32, s32, f32);
s32 overlay7CommitSelection(s32);

/* 662 words, frame 0xA8.  From the allocator's own records
 * (matching-complete:docs/history/lastmile-region-boundary.md):
 * a call's unused result is a v0 web that occupies the call's whole basic
 * block, so a pointer loaded after the call in that block is denied v0 (L101
 * is block-granular).  `func_8005AD64` is the last call before both the
 * case-0 `target->link` access (+0x48) and the `racer->record` access
 * (+0x3E0), its result is never used,
 * and declaring it `void` removes the web: both loads then take v0 as the ROM
 * does.  An `if (1) { }` region boundary between the call and the load is the
 * byte-identical alternative.  Both accesses are written as the expression
 * itself rather than through the declared `result` carrier (L145), which
 * keeps `result` a head-only web on a0 by argument affinity.
 * Also required: the one-argument `amSndStopXYZ` calls (the ROM cannot
 * distinguish them from two-argument calls whose a1 already holds the
 * pointer, and the arity frees a1 for the command pointer), the split advance
 * `*cursor++ = 0xC; cursor += 5;`, the payload stores in memory order, and the
 * cursor definition folded onto the `0x2C` store line for as1's tie (L59).
 * Eleven declarations give the 0xA8 frame; a twelfth is 0xB0.
 * controlPlayerReInit is declared with integer position parameters and the
 * ROM loads the target's position words with integer loads, so they are read
 * through `*(s32 *)&target->position.x` rather than as floats. */
void func_overlay_086_F0000474_18D22AC(Overlay86Object *object, s32 steps) {
    f32 elapsed;
    s32 shake;
    f32 targetX;
    f32 targetY;
    f32 targetZ;
    f32 scale;
    s32 result;
    s16 *cursor;
    Overlay86State *state;
    Overlay86RacerState *racer;
    Overlay86Object *target;

    elapsed = (f32) steps;
    state = object->state;
    state->packets[0] = 0x2000;
    target = func_80005820(state->targetIndex);
    if (target != NULL) {
        racer = target->state;
        shake = 0;
        result = state->mode;
        if (result != 0) {
            func_8005ABA8(object, 0x3C88CE70, elapsed);
            state->packets[0] = 0x22;
            state->packets[2] = 0x24; cursor = &state->packets[4];
            state->packets[1] = state->shakePhase;
            state->packets[3] = state->shakePhase;
            /* Keep the cursor definition on the 0x2C store line for the as1 tie. */
            if (state->shakeLevel != 0) {
                state->wobblePhase = (s16) (state->wobblePhase + (steps << 9));
                if (state->mode != 2) {
                    state->shakeLevel = (s16) (state->shakeLevel - (steps * 0x11));
                    if (state->shakeLevel < 0) {
                        state->shakeLevel = 0;
                    }
                    result = state->effectSound;
                    if (result == 0) {
                        amSndPlayXYZ(0x1BE, object->position.x, object->position.y, object->position.z, 1, &state->effectSound);
                    } else if (result != 0) {
                        amSndSetXYZ(result, object->position.x, object->position.y, object->position.z);
                    }
                } else {
                    result = state->effectSound;
                    if (result != 0) {
                        amSndStopXYZ(result);
                    }
                }
                shake = (s32) (func_8002A8C0(state->wobblePhase) * 1024.0f);
                *cursor++ = 0xC;
                cursor += 5;
                cursor[-5] = (s16) state->shakeLevel;
                cursor[-4] = 3;
                cursor[-3] = (s16) (state->shakeLevel * 2);
                cursor[-2] = 0xB;
                cursor[-1] = (s16) shake;
            } else {
                result = state->effectSound;
                if (result != 0) {
                    amSndStopXYZ(result);
                }
            }
            *cursor = 0x2000;
        }
        if (steps != 0) {
            scale = 0.05f;
            do {
                switch (state->mode) {
                case 0:
                    if ((racer->unk170 != 0) && !(racer->unk1A8 & 1)) {
                        overlay86ScaledVectorPosition_o086Reloc(target, racer, &targetX, &targetY, &targetZ);
                        object->angle = (s16) (target->angle + 0x8000);
                        object->tilt = -0x1000;
                        object->roll = 0;
                        object->position.x = targetX;
                        object->position.y = (f32) (targetY + 320.0f);
                        object->position.z = targetZ;
                        object->resultAngle = func_8000FAE0(object->position.x, object->position.y, object->position.z);
                        state->timer = 0x3C;
                        state->mode = 1U;
                        state->speed = 0.0f;
                        state->shakeLevel = 0;
                        state->height = 320.0f;
                        func_800498FC(state->targetIndex, 0x3F4CCCCD, -1.0f, 0, 0, 0, 0);
                        func_800291D8(0x5A);
                        object->flags = (s16) (object->flags & 0xFBFF);
                        func_8005AD64(object, 1, -1, 0.0f);
                        target->link->flags &= 0xFFFE;
                    } else {
                        steps = 0;
                    }
                    break;
                case 1:
                    overlay86ScaledVectorPosition_o086Reloc(target, racer, &targetX, &targetY, &targetZ);
                    if ((state->timer != 0) && (steps != 0)) {
loop_26:
                        object->position.x += (targetX - object->position.x) * 0.1f;
                        object->position.z += (targetZ - object->position.z) * 0.1f;
                        state->speed = state->height * scale;
                        if (state->speed > 10.0f) {
                            state->speed = 10.0f;
                        }
                        steps -= 1;
                        state->timer = (s16) (state->timer - 1);
                        state->height = (f32) (state->height - state->speed);
                        if ((state->timer != 0) && (steps != 0)) {
                            goto loop_26;
                        }
                    }
                    object->position.y = (f32) (state->height + targetY);
                    if (state->timer == 0) {
                        object->angle = (s16) (overlay86SelectPosition_o086Reloc(target, state) + 0x8000);
                        object->tilt = -0x1000;
                        object->position.x = (f32) state->spawn.x;
                        object->position.y = (f32) (state->spawn.y + 400.0f);
                        object->position.z = (f32) state->spawn.z;
                        overlay86BuildTransform_o086Reloc(object, target);
                        controlPlayerReInit(target, *(s32 *)&target->position.x, *(s32 *)&target->position.y, *(s32 *)&target->position.z, (s32) target->angle, (s32) target->tilt, (s32) target->roll);
                        racer->unk191 = 1;
                        racer->unk170 = 0U;
                        racer->unk1A8 = (u16) (racer->unk1A8 & 0xFFF7);
                        state->mode = 2U;
                        state->shakeLevel = 0x400;
                        state->timer = 0x5A;
                        func_800498FC(state->targetIndex, 0x3EB33333, 0.0f, 0, 0, 0, 0x80);
                        overlay7CommitSelection(9);
                    }
                    result = func_8000FAE0(object->position.x, object->position.y, object->position.z);
                    if (result != -1) {
                        object->resultAngle = result;
                    }
                    break;
                case 2:
                case 3:
                    if ((state->timer != 0) && (steps != 0)) {
loop_37:
                        state->speed = (f32) ((state->spawn.y - object->position.y) * scale);
                        if (state->speed < -6.0f) {
                            state->speed = -6.0f;
                        }
                        steps -= 1;
                        object->position.y = (f32) (object->position.y + state->speed);
                        state->timer = (s16) (state->timer - 1);
                        if ((state->timer != 0) && (steps != 0)) {
                            goto loop_37;
                        }
                    }
                    overlay86BuildTransform_o086Reloc(object, target);
                    target->roll = (s16) shake;
                    if (state->timer == 0) {
                        if (state->mode == 2) {
                            state->timer = 0x1E;
                            state->mode = 3U;
                        } else {
                            amSndPlayXYZ(0x1BF, object->position.x, object->position.y, object->position.z, 4, NULL);
                            racer->unk191 = 0;
                            racer->unk16C = 1;
                            func_8005AD64(target, 0xC, -1, 0.0f);
                            state->spinYaw = 0;
                            state->spinPitch = 0;
                            state->spinRoll = 0;
                            state->timer = 0xB4;
                            state->mode = 4U;
                            state->speed = 0;
                            if (racer->record != NULL) {
                                racer->record->pathFlags &= 0xFFF7;
                                racer->record = NULL;
                            }
                            target->link->flags |= 1;
                        }
                    }
                    result = func_8000FAE0(object->position.x, object->position.y, object->position.z);
                    if (result != -1) {
                        object->resultAngle = result;
                    }
                    break;
                case 4:
                    if ((state->timer != 0) && (steps != 0)) {
loop_52:
                        state->speed = (f32) (state->speed + scale);
                        object->angle = (s16) (object->angle + state->spinYaw);
                        object->tilt = (s16) (object->tilt + state->spinPitch);
                        object->roll = (s16) (object->roll + state->spinRoll);
                        if (state->spinYaw >= -0x3F) {
                            state->spinYaw -= 2;
                        }
                        if (state->spinPitch < 0x80) {
                            state->spinPitch += 8;
                        }
                        if (state->spinRoll >= -0x7F) {
                            state->spinRoll -= 8;
                        }
                        steps -= 1;
                        state->timer = (s16) (state->timer - 1);
                        if ((state->timer != 0) && (steps != 0)) {
                            goto loop_52;
                        }
                    }
                    if (state->timer == 0) {
                        object->resultAngle = -1;
                        object->flags = (s16) (object->flags | 0x400);
                        state->mode = 0U;
                    } else {
                        if (state->speed > 5.0f) {
                            state->speed = 5.0f;
                        }
                        if (object->tilt >= 0x4001) {
                            object->tilt = 0x4000;
                        }
                        if (object->roll < -0x2000) {
                            object->roll = -0x2000;
                        }
                        object->velocity.z = (f32) (-state->speed * elapsed);
                        mathOneFloatPY(object, &object->velocity);
                        object->position.x += object->velocity.x * elapsed;
                        object->position.y += object->velocity.y * elapsed;
                        object->position.z += object->velocity.z * elapsed;
                        result = func_8000FAE0(object->position.x, object->position.y, object->position.z);
                        if (result != -1) {
                            object->resultAngle = result;
                        }
                    }
                    break;
                }
            } while (steps != 0);
        }
        if (state->mode != 0) {
            steps = state->loopSound;
            if (steps == 0) {
                amSndPlayXYZ(0x16, object->position.x, object->position.y, object->position.z, 1, &state->loopSound);
                steps = state->loopSound;
                if (steps != 0) {
                    amSndSetVolXYZ(steps, 0x7F);
                }
            }
            steps = state->loopSound;
            if (steps != 0) {
                scale = state->speed * 8.0f;
                if (scale < 0.0f) {
                    scale = -scale;
                }
                scale += 100.0f;
                if (scale > 150.0f) {
                    scale = 150.0f;
                }
                scale += (f32) mathRnd(-5, 5);
                amSndSetXYZ(state->loopSound, object->position.x, object->position.y, object->position.z);
                amSndSetPitchXYZ(state->loopSound, (u32) scale & 0xFF);
                if (state->mode == 4) {
                    amSndSetVolXYZ(state->loopSound, ((s32) (state->timer * 0x7F) / 180) & 0xFF);
                }
            }
            shake = (s32) (state->speed * 256.0f);
            if (shake < 0) {
                shake = -shake;
            }
            shake += 0x800;
            if (shake >= 0x1001) {
                shake = 0x1000;
            }
            state->shakePhase = (s16) (state->shakePhase + (shake * (s32) elapsed));
            return;
        }
        steps = state->loopSound;
        if (steps != 0) {
            amSndStopXYZ(steps);
        }
    }
}
