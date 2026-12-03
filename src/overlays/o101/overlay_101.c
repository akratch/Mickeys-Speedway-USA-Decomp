#include "overlays/overlay_101.h"



/* Tier B: consumer strides and independent neighboring LOCAL identities
 * bound these storage families. The entry allocator/dispatcher scans 40.
 * Tier D: 16 root/order/node slots and 32 text slots are bounded storage
 * views, not recovered original declarations; constructors select 0..11.
 * Order entries point into the root allocation. Roots link to child nodes.
 * Construction and release share the same 20-byte node type.
 * Only ordinary compiler section alignment follows the final entry. */
O101View_D_0 D_0;
O101Elem_gOverlay101Order gOverlay101Order[16];
Node20 gOverlay101Resources20[16];
O101Elem_D_340 D_340[16];
O101Elem_D_540 D_540[32];
s32 gOverlay101GlobalX;
s32 gOverlay101GlobalY;
O101Elem_gOverlay101Entries gOverlay101Entries[40];

typedef char O101RootSlotSize[(sizeof(O101Elem_D_0) == 28) ? 1 : -1];
typedef char O101RootStorageSize[(sizeof(O101View_D_0) == 448) ? 1 : -1];
typedef char O101OrderSlotSize[(sizeof(O101Elem_gOverlay101Order) == 4) ? 1 : -1];
typedef char O101Node20Size[(sizeof(Node20) == 20) ? 1 : -1];
typedef char O101Node32Size[(sizeof(O101Elem_D_340) == 32) ? 1 : -1];
typedef char O101TextNodeSize[(sizeof(O101Elem_D_540) == 24) ? 1 : -1];
typedef char O101AnimationEntrySize[(sizeof(O101Elem_gOverlay101Entries) == 48) ? 1 : -1];

/* Pinned DKR v77/v80 and JFG scans classify overlay 101 as no donor. */
void overlay101Initialize(void) {
    if (D_8007BF44 > 0) {
        mainChangeLevel(1, 0, 0, 15, 1, 0);
        return;
    }

    amTuneSetFade(0.5f, 0);
    if (D_8007BF48 == -1) {
        mainTitlePageInit(1);
    } else {
        mainChangeLevel(D_8007BF48, 0, 0,
                                 D_8007BF50, 1, 0);
        mainSetMode(D_8007BF54);
    }
    D_8007BF58 = 0;
    func_80001608();
}

/* Pinned DKR v77/v80 and JFG scans found no exact donor for this pool scan. */
void *overlay101AllocateEntry(void) {
    O101Elem_gOverlay101Entries *entry;
    void *result;
    s32 count;
    register s32 remaining;

    count = o101ActiveEntryCount;
    entry = &gOverlay101Entries[0];
    remaining = 0x27;
    if (o101ActiveEntryCount < 0x28) {
        do {
            if (entry->m0.type == 0) {
                o101ActiveEntryCount = count + 1;
                return entry;
            }
            entry++;
        } while (remaining--);
    }
    result = NULL;
    return result;
}

Overlay101Node *overlay101FindEntry(Overlay101Node *head, s32 value,
                                    s32 occurrence) {
    s32 current;
    s32 found;
    Overlay101Node *node;

    found = 0;
    current = head->value;
    node = head->next;
    if ((node != NULL) && (current != 0)) {
        do {
            if (current == value) {
                if (found == occurrence) {
                    return node;
                }
                found++;
            }
            current = node->value;
            node = node->next;
        } while ((node != NULL) && (current != 0));
    }
    return NULL;
}

void overlay101UpdateEntry(Overlay101TimedEntry *entry, s32 step) {
    s32 x;
    s32 y;
    s32 elapsed;
    Overlay101Output *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        x = entry->endX;
        y = entry->endY;
        o101ActiveEntryCount--;
    } else {
        x = entry->startX +
            ((entry->endX - entry->startX) * elapsed) / entry->duration;
        y = entry->startY +
            ((entry->endY - entry->startY) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->x = x;
        output->y = y;
    }
}

void overlay101SchedulePair(s32 index, s32 x, s32 y, f32 seconds,
                            s32 submitValue) {
    s32 duration;
    Overlay101PairEntry *entry;
    Overlay101PairSlot *slot;

    slot = &D_0.el[index].m0;
    duration = seconds * 60.0f;
    if (duration > 0) {
        entry = overlay101AllocateEntry();
        if (entry != NULL) {
            slot = &D_0.el[index].m0;
            entry->output = slot;
            entry->type = 1;
            entry->startX = slot->x;
            entry->startY = slot->y;
            entry->endX = x;
            entry->endY = y;
            entry->elapsed = 0;
            entry->duration = duration;
            if (submitValue > 0) {
                overlay101UpdateEntry((void *)entry, submitValue);
            }
        }
    } else {
        slot->x = x;
        slot->y = y;
    }
}

void overlay101UpdateEntry12(Overlay101TimedEntry12 *entry, s32 step) {
    s32 x;
    s32 y;
    s32 elapsed;
    Overlay101Output12 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        x = entry->endX;
        y = entry->endY;
        o101ActiveEntryCount--;
    } else {
        x = entry->startX +
            ((entry->endX - entry->startX) * elapsed) / entry->duration;
        y = entry->startY +
            ((entry->endY - entry->startY) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->x = x;
        output->y = y;
    }
}

void overlay101SchedulePair12(s32 index, s32 x, s32 y, f32 seconds,
                              s32 submitValue) {
    s32 duration;
    Overlay101PairEntry12 *entry;
    Overlay101PairSlot12 *slot;

    slot = &D_0.el[index].m1;
    duration = seconds * 60.0f;
    if (duration > 0) {
        entry = overlay101AllocateEntry();
        if (entry != NULL) {
            slot = &D_0.el[index].m1;
            entry->output = slot;
            entry->type = 2;
            entry->startX = slot->x;
            entry->startY = slot->y;
            entry->endX = x;
            entry->endY = y;
            entry->elapsed = 0;
            entry->duration = duration;
            if (submitValue > 0) {
                overlay101UpdateEntry12((void *)entry, submitValue);
            }
        }
    } else {
        slot->x = x;
        slot->y = y;
    }
}

void overlay101ActivateSlot(s32 index) {
    Overlay101Slot_ActivateSlot *slot;
    slot = &D_0.el[index].m2;
    if (slot->state == 0) {
        amSndPlay(0x1F7, 0);
        slot->state = 1;
        slot->value = 0;
    } else if (slot->state == 3) {
        slot->state = 1;
    }
}

void overlay101AdvanceSlot(s32 index) {
    Overlay101Slot_AdvanceSlot *slot;
    s32 state;

    slot = &D_0.el[index].m3;
    state = slot->state;
    if (state == 2) {
        slot->state = 3;
        slot->value = 0x40;
    } else if (state == 1) {
        slot->state = 3;
    }
}

void overlay101PromoteSlot(s32 index) {
    Overlay101Slot_PromoteSlot *target;
    Overlay101Slot_PromoteSlot *previous;
    Overlay101Slot_PromoteSlot *current;
    s32 count;
    s32 i;

    target = &D_0.el[index].m4;
    i = 1;
    previous = gOverlay101Order[0].m0;
    gOverlay101Order[0].m0 = target;
    count = o101OrderCounter;
    while (i < count && previous != target) {
            current = gOverlay101Order[i].m0;
            gOverlay101Order[i].m0 = previous;
            previous = current;
            i++;
    }
}

void overlay101UpdateByte17(Overlay101ByteEntry17_UpdateByte17 *entry, s32 step) {
    s32 value;
    s32 elapsed;
    Overlay101ByteOutput17 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        value = entry->end;
        o101ActiveEntryCount--;
    } else {
        value = entry->start +
            ((entry->end - entry->start) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) output->value = value;
}

void overlay101ScheduleByte17(s32 index, s32 value, f32 seconds,
                              s32 submitValue) {
    s32 duration;
    Overlay101ByteEntry17_ScheduleByte17 *entry;
    Overlay101ByteSlot17 *slot;

    slot = &D_0.el[index].m5;
    duration = seconds * 60.0f;
    if (duration > 0) {
        entry = overlay101AllocateEntry();
        if (entry != NULL) {
            slot = &D_0.el[index].m5;
            entry->output = slot;
            entry->type = 6;
            entry->start = slot->value;
            entry->end = value;
            entry->elapsed = 0;
            entry->duration = duration;
            if (submitValue > 0) overlay101UpdateByte17((void *)entry, submitValue);
        }
    } else {
        slot->value = value;
    }
}

void overlay101UpdateByte16(Overlay101ByteEntry16_UpdateByte16 *entry, s32 step) {
    s32 value;
    s32 elapsed;
    Overlay101ByteOutput16 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        value = entry->end;
        o101ActiveEntryCount--;
    } else {
        value = entry->start +
            ((entry->end - entry->start) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) output->value = value;
}

void overlay101ScheduleByte16(s32 index, s32 value, f32 seconds,
                              s32 submitValue) {
    s32 duration;
    Overlay101ByteEntry16_ScheduleByte16 *entry;
    Overlay101ByteSlot16 *slot;

    slot = &D_0.el[index].m6;
    duration = seconds * 60.0f;
    if (duration > 0) {
        entry = overlay101AllocateEntry();
        if (entry != NULL) {
            slot = &D_0.el[index].m6;
            entry->output = slot;
            entry->type = 7;
            entry->start = slot->value;
            entry->end = value;
            entry->elapsed = 0;
            entry->duration = duration;
            if (submitValue > 0) overlay101UpdateByte16((void *)entry, submitValue);
        }
    } else {
        slot->value = value;
    }
}

void overlay101UpdateEntry8(Overlay101TimedEntry8 *entry, s32 step) {
    s32 x;
    s32 y;
    s32 elapsed;
    Overlay101Output8 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        x = entry->endX;
        y = entry->endY;
        o101ActiveEntryCount--;
    } else {
        x = entry->startX +
            ((entry->endX - entry->startX) * elapsed) / entry->duration;
        y = entry->startY +
            ((entry->endY - entry->startY) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->x = x;
        output->y = y;
    }
}

void overlay101ScheduleLinkedPair(s32 index, s32 key, s32 x, s32 y,
                                  f32 seconds, s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedSlot *slot;
    Overlay101LinkedEntry *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m7, 1, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 8;
                entry->startX = slot->x;
                entry->startY = slot->y;
                entry->endX = x;
                entry->endY = y;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateEntry8(entry, submitValue);
                }
            }
        } else {
            slot->x = x;
            slot->y = y;
        }
    }
}

/* ---- overlay101UpdateEntry8B (+0xB28) ---- */
void overlay101UpdateEntry8B(Overlay101TimedEntry8 *entry, s32 step) {
    s32 x;
    s32 y;
    s32 elapsed;
    Overlay101Output8 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        x = entry->endX;
        y = entry->endY;
        o101ActiveEntryCount--;
    } else {
        x = entry->startX +
            ((entry->endX - entry->startX) * elapsed) / entry->duration;
        y = entry->startY +
            ((entry->endY - entry->startY) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->x = x;
        output->y = y;
    }
}

void overlay101ScheduleLinkedPair2(s32 index, s32 key, s32 x, s32 y,
                                   f32 seconds, s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedSlot2 *slot;
    Overlay101LinkedEntry2 *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m8, 2, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 9;
                entry->startX = slot->x;
                entry->startY = slot->y;
                entry->endX = x;
                entry->endY = y;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateEntry8B(entry, submitValue);
                }
            }
        } else {
            slot->x = x;
            slot->y = y;
        }
    }
}

void overlay101UpdateFloat12(Overlay101FloatEntry *entry, s32 step) {
    s32 elapsed;
    f32 value;
    Overlay101Float12Output *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        value = entry->end;
        o101ActiveEntryCount--;
    } else {
        value = entry->start +
                ((entry->end - entry->start) * (f32)elapsed) /
                    (f32)entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->value = value;
    }
}

void overlay101ScheduleLinkedFloat(s32 index, s32 key, f32 value, f32 seconds,
                                   s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedFloatSlot *slot;
    Overlay101LinkedFloatEntry *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m9, 2, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 10;
                entry->start = slot->value;
                entry->end = value;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateFloat12(entry, submitValue);
                }
            }
        } else {
            slot->value = value;
        }
    }
}

void overlay101UpdateDelta16(Overlay101DeltaEntry *entry, s32 step) {
    s32 elapsed;
    s32 value;
    Overlay101Delta16Output *output;

    elapsed = (entry->elapsed += step);
    value = entry->start;
    if (elapsed >= entry->duration) {
        entry->type = 0;
        value += entry->delta;
        o101ActiveEntryCount--;
    } else {
        value += (entry->delta * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->value = value;
    }
}

void overlay101ScheduleLinkedScaled(s32 index, s32 key, f32 value, f32 seconds,
                                    s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedScaledSlot *slot;
    Overlay101LinkedScaledEntry *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m10, 2, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 11;
                entry->start = slot->value;
                entry->end = value * gOverlay101TimedScale_o101Reloc;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateDelta16(entry, submitValue);
                }
            }
        } else {
            slot->value = value * gOverlay101ImmediateScale_o101Reloc;
        }
    }
}

void overlay101UpdateByte18(Overlay101Byte18Entry *entry, s32 step) {
    s32 elapsed;
    f32 value;
    Overlay101Byte18Output *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        value = entry->end;
        o101ActiveEntryCount--;
    } else {
        value = entry->start +
                ((entry->end - entry->start) * (f32)elapsed) /
                    (f32)entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->value = value;
    }
}

void overlay101ScheduleLinkedByte(s32 index, s32 key, s32 value, f32 seconds,
                                  s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedByteSlot *slot;
    Overlay101LinkedByteEntry *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m11, 2, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 12;
                entry->start = slot->value;
                entry->end = value;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateByte18(entry, submitValue);
                }
            }
        } else {
            slot->value = value;
        }
    }
}

/* ---- overlay101UpdateEntry8C (+0x11E0) ---- */
void overlay101UpdateEntry8C(Overlay101TimedEntry8 *entry, s32 step) {
    s32 x;
    s32 y;
    s32 elapsed;
    Overlay101Output8 *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        x = entry->endX;
        y = entry->endY;
        o101ActiveEntryCount--;
    } else {
        x = entry->startX +
            ((entry->endX - entry->startX) * elapsed) / entry->duration;
        y = entry->startY +
            ((entry->endY - entry->startY) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->x = x;
        output->y = y;
    }
}

void overlay101ScheduleLinkedPair3(s32 index, s32 key, s32 x, s32 y,
                                   f32 seconds, s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedSlot3 *slot;
    Overlay101LinkedEntry3 *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m12, 3, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 13;
                entry->startX = slot->x;
                entry->startY = slot->y;
                entry->endX = x;
                entry->endY = y;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateEntry8C(entry, submitValue);
                }
            }
        } else {
            slot->x = x;
            slot->y = y;
        }
    }
}

void overlay101UpdateColor(Overlay101ColorEntry *entry, s32 step) {
    s32 red;
    s32 green;
    s32 blue;
    s32 alpha;
    s32 elapsed;
    Overlay101ColorOutput *output;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        entry->type = 0;
        red = entry->endRed;
        green = entry->endGreen;
        blue = entry->endBlue;
        alpha = entry->endAlpha;
        o101ActiveEntryCount--;
    } else {
        red = entry->startRed +
            ((entry->endRed - entry->startRed) * elapsed) / entry->duration;
        green = entry->startGreen +
            ((entry->endGreen - entry->startGreen) * elapsed) / entry->duration;
        blue = entry->startBlue +
            ((entry->endBlue - entry->startBlue) * elapsed) / entry->duration;
        alpha = entry->startAlpha +
            ((entry->endAlpha - entry->startAlpha) * elapsed) / entry->duration;
    }
    output = entry->output;
    if (output != NULL) {
        output->red = red;
        output->green = green;
        output->blue = blue;
        output->alpha = alpha;
    }
}

void overlay101ScheduleLinkedColor(s32 index, s32 key, s32 red, s32 green,
                                   s32 blue, s32 alpha, f32 seconds,
                                   s32 submitValue) {
    volatile s16 reservation;
    Overlay101LinkedColorSlot *slot;
    Overlay101LinkedColorEntry *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m13, 3, key);
    if (slot != NULL) {
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 14;
                entry->startRed = slot->red;
                entry->startGreen = slot->green;
                entry->startBlue = slot->blue;
                entry->startAlpha = slot->alpha;
                entry->endRed = red;
                entry->endGreen = green;
                entry->endBlue = blue;
                entry->endAlpha = alpha;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateColor(entry, submitValue);
                }
            }
        } else {
            slot->red = red;
            slot->green = green;
            slot->blue = blue;
            slot->alpha = alpha;
        }
    }
}

void overlay101UpdateFrames(Overlay101FrameEntry *entry, s32 step) {
    Overlay101FrameOutput *output;
    s32 delay;

    delay = (entry->delay -= step);
    if (delay < 0) {
        output = entry->output;
        if (output != NULL) {
            entry->delay = 0;
            entry->elapsed -= delay;
            if (entry->elapsed >= entry->duration) {
                do {
                    output->frame++;
                    entry->elapsed -= entry->duration;
                } while (entry->elapsed >= entry->duration);
            }
            if (output->frame >= output->frameCount) {
                output->frame = output->frameCount;
                entry->type = 0;
                o101ActiveEntryCount--;
            }
        } else {
            entry->type = 0;
            o101ActiveEntryCount--;
        }
    }
}

void overlay101ScheduleFrames(s32 index, s32 key, f32 fraction, f32 rate,
                              f32 seconds, s32 submitValue) {
    volatile s16 reservation;
    Overlay101FrameSlot *slot;
    Overlay101FrameSchedule *entry;
    s32 duration;

    slot = overlay101FindEntry(&D_0.el[index].m14, 3, key);
    if (slot != NULL) {
        if (fraction >= 0.0f && fraction <= 1.0f) {
            slot->frame = (s32)(slot->frameCount * fraction);
        }
        duration = seconds * 60.0f;
        if (duration > 0) {
            entry = overlay101AllocateEntry();
            if (entry != NULL) {
                entry->output = slot;
                entry->type = 15;
                entry->delay = rate * 60.0f;
                entry->elapsed = 0;
                entry->duration = duration;
                if (submitValue > 0) {
                    overlay101UpdateFrames((void *)entry, submitValue);
                }
            }
        }
    }
}

void overlay101UpdateGlobalPair(Overlay101GlobalPairEntry_UpdateGlobalPair *entry, s32 step) {
    s32 elapsed;

    elapsed = (entry->elapsed += step);
    if (elapsed >= entry->duration) {
        gOverlay101GlobalX = entry->endX;
        gOverlay101GlobalY = entry->endY;
        entry->type = 0;
        o101ActiveEntryCount--;
        return;
    }
    gOverlay101GlobalX = entry->startX +
        ((entry->endX - entry->startX) * elapsed) / entry->duration;
    gOverlay101GlobalY = entry->startY +
        ((entry->endY - entry->startY) * entry->elapsed) / entry->duration;
}

void overlay101ScheduleGlobalPair(s32 x, s32 y, f32 seconds,
                                  s32 submitValue) {
    Overlay101GlobalPairEntry_ScheduleGlobalPair *entry;
    s32 duration;

    duration = seconds * 60.0f;
    if (duration > 0) {
        entry = overlay101AllocateEntry();
        if (entry != NULL) {
            entry->output = NULL;
            entry->type = 16;
            entry->startX = gOverlay101GlobalX;
            entry->startY = gOverlay101GlobalY;
            entry->endX = x;
            entry->endY = y;
            entry->elapsed = 0;
            entry->duration = duration;
            if (submitValue > 0) {
                overlay101UpdateGlobalPair((void *)entry, submitValue);
            }
        }
    } else {
        gOverlay101GlobalX = x;
        gOverlay101GlobalY = y;
    }
}

/* Pinned DKR v77/v80 and JFG scans classify overlay 101 as no donor. */
void overlay101DispatchActive(s32 value) {
    O101Elem_gOverlay101Entries *entry;
    s32 remaining;

    if (o101ActiveEntryCount > 0) {
        entry = &gOverlay101Entries[0];
        remaining = 39;
        do {
            switch (entry->m1.type) {
                case 1:
                    overlay101UpdateEntry((void *)entry, value);
                    break;
                case 2:
                    overlay101UpdateEntry12((void *)entry, value);
                    break;
                case 6:
                    overlay101UpdateByte17((void *)entry, value);
                    break;
                case 7:
                    overlay101UpdateByte16((void *)entry, value);
                    break;
                case 8:
                    overlay101UpdateEntry8((void *)entry, value);
                    break;
                case 9:
                    overlay101UpdateEntry8B((void *)entry, value);
                    break;
                case 10:
                    overlay101UpdateFloat12((void *)entry, value);
                    break;
                case 11:
                    overlay101UpdateDelta16((void *)entry, value);
                    break;
                case 12:
                    overlay101UpdateByte18((void *)entry, value);
                    break;
                case 13:
                    overlay101UpdateEntry8C((void *)entry, value);
                    break;
                case 14:
                    overlay101UpdateColor((void *)entry, value);
                    break;
                case 15:
                    overlay101UpdateFrames((void *)entry, value);
                    break;
                case 16:
                    overlay101UpdateGlobalPair((void *)entry, value);
                    break;
                case 3:
                case 4:
                case 5:
                    break;
            }
            entry++;
        } while (remaining--);
    }
}

void overlay101Reset(Overlay101Event *events) {
    o101Events = events;
    o101EventIndex = 0;
    o101EventClock = 0;
}


/* Pinned DKR v77/v80 and JFG scans classify overlay 101 as no donor. */
void overlay101DispatchEvents(s32 step) {
    Overlay101Event *events;
    Overlay101Event *event;
    s32 remaining;
    s32 delay;
    s32 finished;
    s32 packed;

    events = o101Events;
    if (events == 0) {
        return;
    }
    if ((s16)events[o101EventIndex].type == 0) {
        return;
    }
    o101EventClock += step;
    finished = 0;
    do {
        event = &o101Events[o101EventIndex];
        delay = (s32)(event->time * 60.0f);
        remaining = o101EventClock - delay;
        if (remaining >= 0) {
            switch ((u16)event->type) {
                case 0:
                    return;
                case 1:
                    overlay101SchedulePair(event->index, event->value8,
                        event->valueC, event->value18.f, remaining);
                    break;
                case 2:
                    overlay101SchedulePair12(event->index, event->value8,
                        event->valueC, event->value18.f, remaining);
                    break;
                case 3:
                    overlay101ActivateSlot(event->index);
                    break;
                case 4:
                    overlay101AdvanceSlot(event->index);
                    break;
                case 5:
                    overlay101PromoteSlot(event->index);
                    break;
                case 6:
                    overlay101ScheduleByte17(event->index, event->value8,
                        event->value18.f, remaining);
                    break;
                case 7:
                    overlay101ScheduleByte16(event->index, event->value8,
                        event->value18.f, remaining);
                    break;
                case 8:
                    overlay101ScheduleLinkedPair(event->index, event->key,
                        event->value8, event->valueC, event->value18.f, remaining);
                    break;
                case 9:
                    overlay101ScheduleLinkedPair2(event->index, event->key,
                        event->value8, event->valueC, event->value18.f, remaining);
                    break;
                case 10:
                    overlay101ScheduleLinkedFloat(event->index, event->key,
                        event->value10.f, event->value18.f, remaining);
                    break;
                case 11:
                    overlay101ScheduleLinkedScaled(event->index, event->key,
                        event->value10.f, event->value18.f, remaining);
                    break;
                case 12:
                    overlay101ScheduleLinkedByte(event->index, event->key,
                        event->value8, event->value18.f, remaining);
                    break;
                case 13:
                    overlay101ScheduleLinkedPair3(event->index, event->key,
                        event->value8, event->valueC, event->value18.f, remaining);
                    break;
                case 14:
                    packed = event->valueC;
                    overlay101ScheduleLinkedColor(event->index, event->key,
                        event->value8 >> 16, event->value8 & 0xFF,
                        packed >> 16, packed & 0xFF, event->value18.f, remaining);
                    break;
                case 15:
                    overlay101ScheduleFrames(event->index, event->key,
                        event->value10.f, event->value14.f, event->value18.f,
                        remaining);
                    break;
                case 16:
                    overlay101ScheduleGlobalPair(event->value8, event->valueC,
                        event->value18.f, remaining);
                    break;
                case 17:
                    overlay101Initialize();
                    o101PresentationDone = 1;
                    break;
                case 18:
                    D_8007BF60 = 1;
                    break;
            }
            o101EventIndex++;
        } else {
            finished = 1;
        }
    } while (finished == 0);
}
#undef o101Events
#undef o101EventIndex
#undef o101EventClock
#undef o101PresentationDone

/* DKR and JFG use the same G_SETSCISSOR macro semantics, but neither pinned
 * object set contains this clipping helper as an exact donor. */
void overlay101SetScissor(Overlay101Gfx **displayList, register s32 left, s32 top,
                          s32 right, s32 bottom) {
    s32 width;
    s32 height;

    if ((right >= left) && (bottom >= top)) {
        viGetCurrentSize(&width, &height);
        if ((right > 0) && (left < width) &&
            (bottom > 0) && (top < height)) {
            if (left < 0) {
                left = 0;
            }
            if ((u32)width < (u32)right) {
                right = width - 1;
            }
            if (top < 0) {
                top = 0;
            }
            if ((u32)height < (u32)bottom) {
                bottom = height - 1;
            }
        } else {
            left = 0;
            top = 0;
            right = 0;
            bottom = 0;
        }
    } else {
        left = 0;
        top = 0;
        right = 0;
        bottom = 0;
    }

    {
        Overlay101Gfx *command;
        command = (*displayList)++;
        command->words.w0 = 0xE7000000;
        command->words.w1 = 0;
    }
    {
        Overlay101Gfx *command;
        command = (*displayList)++;
        command->words.w0 = 0xED000000 |
                      (((s32)((f32)left * 4.0f) & 0xFFF) << 12) |
                      ((s32)((f32)top * 4.0f) & 0xFFF);
        command->words.w1 = (((s32)((f32)right * 4.0f) & 0xFFF) << 12) |
                      ((s32)((f32)bottom * 4.0f) & 0xFFF);
    }
}

/* DKR v77/v80 and JFG have viewport-clipping relatives but no exact donor. */
s32 overlay101GetBounds(Overlay101BoundsNode_GetBounds *node, s32 *leftOut,
                         s32 *topOut, s32 *rightOut, s32 *bottomOut) {
    s32 left;
    s32 top;
    s32 right;
    s32 bottom;
    s32 valid;
    s32 screenWidth;
    s32 screenHeight;

    valid = 0;
    if ((node->type == 2) || (node->type == 4)) {
        viGetCurrentSize(&screenWidth, &screenHeight);
        left = node->x;
        top = node->y;
        right = node->x + node->width;
        bottom = node->y + node->height;
        if (node->type != 4) {
            left += 4;
            top += 0xC;
            right -= 4;
            bottom -= 4;
        }
        if ((left < screenWidth) && (top < screenHeight) && (right >= 0) &&
            (bottom >= 0)) {
            if (left < 0) {
                left = 0;
            }
            if ((u32)right >= (u32)screenWidth) {
                right = screenWidth - 1;
            }
            if (top < 0) {
                top = 0;
            }
            if ((u32)bottom >= (u32)screenHeight) {
                bottom = screenHeight - 1;
            }
            *leftOut = left;
            valid = 1;
            *topOut = top;
            *rightOut = right;
            *bottomOut = bottom;
        }
    }
    if (valid == 0) {
        *leftOut = 0;
        *topOut = 0;
        *rightOut = 0;
        *bottomOut = 0;
    }
}

/* DKR v77/v80 and JFG contain related sprite/HUD draw pipelines but no exact
 * object donor for this element renderer. */
void overlay101DrawElement(Gfx **displayList, Overlay101BoundsNode_DrawElement *node,
                           Overlay101Element *element) {
    s32 x;
    s32 y;
    s32 red;
    s32 green;
    s32 blue;
    s32 alpha;
    s32 left;
    s32 top;
    s32 right;
    s32 bottom;
    u8 saved0;
    u8 saved1;
    u8 *pixels;
    u8 *savedPixel;

    if ((node->type == 2) || (node->type == 4)) {
        if ((element->index > 0) && (element->alpha > 0) &&
            ((pixels = element->pixels) != 0)) {
            savedPixel = 0;
            x = node->x + element->x;
            y = node->y + element->y;
            if (element->index < element->count) {
                savedPixel = pixels + element->index;
                saved0 = savedPixel[0];
                saved1 = savedPixel[1];
                if (o101PresentationTicks & 8) {
                    savedPixel[0] = 0x24;
                    savedPixel[1] = 0;
                } else {
                    savedPixel[0] = 0;
                }
            } else {
                savedPixel = 0;
            }
            red = (element->red * node->opacity) / 255;
            green = (element->green * node->opacity) / 255;
            blue = (element->blue * node->opacity) / 255;
            alpha = (element->alpha * node->scale) / 255;

            fontUseFont(element->kind);
            fontBackground(0, 0, 0, 0);
            fontColour(red, green, blue, 0xFF, alpha);
            overlay101GetBounds(node, &left, &top, &right, &bottom);
            overlay101SetScissor(displayList, left, top, right, bottom);
            fontPrintXY(displayList, x, y, (char *)pixels,
                                       element->flags);
            overlay101SetScissor(displayList, 0, 0, 1000, 1000);

            if (savedPixel != 0) {
                savedPixel[0] = saved0;
                savedPixel[1] = saved1;
            }
        }
    }
}

/* ---- func_overlay_101_F0002510_18DDD30 (+0x2510) ---- */
/* The SDK GBI header takes _SHIFTL/_SHIFTR from mbi.h; spelled as the SDK does. */
#define _SHIFTL(v, s, w) \
    ((unsigned int)(((unsigned int)(v) & ((0x01 << (w)) - 1)) << (s)))
#define _SHIFTR(v, s, w) \
    ((unsigned int)(((unsigned int)(v) >> (s)) & ((0x01 << (w)) - 1)))

/*
 * The body uses the SDK GBI macros, the y origin is tested from its own local
 * and copied after the clip tests, and the bounds call's result is consumed
 * by x (times zero: the call then delivers v0 into the clip block, so bottom
 * takes v0 and left s3). The display list is read before the stride, an
 * empty test of y at the right clamp makes y outrank node for s4, the row
 * mask is carried by originY from right after rows (it outranks sourceX and
 * drawWidth), the scaling statements are in the target's order, and each
 * edge is copied from its origin and then grown, which gives the sums the
 * target's operand order.
 */
void func_overlay_101_F0002510_18DDD30(Gfx **dList, Overlay101ClipNode *node,
                                       Overlay101TextureElement *element) {
    Overlay101Texture *texture;
    Gfx *gfx;
    u16 *source;
    s32 x;
    s32 y;
    s32 shift;
    s32 rows;
    s32 sourceX;
    s32 sourceY;
    s32 drawX;
    s32 drawY;
    s32 left;
    s32 top;
    s32 right;
    s32 bottom;
    s32 stride;
    s32 drawWidth;
    s32 drawHeight;
    s32 chunkRows;
    s32 edgeX;
    s32 edgeY;
    s32 originY;

    if ((node->type != 2) && (node->type != 4)) {
        return;
    }
    texture = element->texture;
    if (texture == NULL) {
        return;
    }
    x = overlay101GetBounds(node, &left, &top, &right, &bottom) * 0 + node->x + element->x;
    originY = node->y + element->y;
    y = originY;
    edgeX = x;
    edgeY = originY;
    edgeX += texture->width;
    edgeY += texture->height;
    if ((right < x) || (bottom < originY) || (edgeX < left) || (edgeY < top)) {
        return;
    }
    overlay101SetScissor(dList, left, top, right, bottom);
    rows = 0x800 / texture->width;
    if (rows >= 8) {
        shift = 3;
    } else if (rows >= 4) {
        shift = 2;
    } else {
        shift = 1;
    }
    rows = 1 << shift;
    originY = rows - 1;
    gfx = *dList;
    stride = texture->width * rows;
    if (x < left) {
        drawX = left;
        sourceX = left - x;
    } else {
        drawX = x;
        sourceX = 0;
    }
    drawWidth = texture->width - sourceX;
    if ((right - drawX) < drawWidth) {
        drawWidth = right - drawX; if (y) {}
    }
    if (y < top) {
        drawY = top;
        sourceY = top - y;
    } else {
        drawY = y;
        sourceY = 0;
    }
    drawHeight = texture->height - sourceY;
    if ((bottom - drawY) < drawHeight) {
        drawHeight = bottom - drawY;
    }
    source = &texture->pixels[stride * (sourceY >> shift)];
    drawX *= 4;
    drawY *= 4;
    drawWidth *= 4;
    sourceX <<= 5;
    sourceY = (sourceY & originY) << 5;
    gSPDisplayList(gfx++, o101ClockTextureState);
    gDPSetPrimColor(gfx++, 0, 0, node->intensity, node->intensity, node->intensity, node->alpha);
    while (drawHeight > 0) {
        gDPLoadTextureBlockS(gfx++, source, G_IM_FMT_RGBA, G_IM_SIZ_16b, texture->width, rows, 0,
                             G_TX_CLAMP, G_TX_CLAMP, G_TX_NOMASK, G_TX_NOMASK, G_TX_NOLOD, G_TX_NOLOD);
        chunkRows = rows - (sourceY >> 5);
        if (drawHeight < chunkRows) {
            chunkRows = drawHeight;
        }
        gSPTextureRectangle(gfx++, drawX, drawY, drawX + drawWidth, drawY + chunkRows * 4, G_TX_RENDERTILE,
                            sourceX, sourceY, 1 << 10, 1 << 10);
        drawHeight -= chunkRows;
        sourceY = 0;
        drawY += chunkRows * 4;
        source += stride;
    }
    *dList = gfx;
    texDPInit(dList);
    overlay101SetScissor(dList, 0, 0, 1000, 1000);
}
#undef _SHIFTL
#undef _SHIFTR

/*
 * Overlay 101 text +0x29A4..+0x2C3C. Three facts decide the code, and two of
 * them look like noise:
 *
 * 1. `(element->color & 0xFF) | 0xFFFFFF00` -- the mask is a no-op on a `u8`
 *    and folds away at zero byte cost, but cfe still emits it, so ugen
 *    allocates a THIRD expression temporary at that statement instead of two.
 *    ugen hands out caller-saved temporaries from a FIFO free list; without
 *    the extra allocation the list runs one place behind the shipped code
 *    from the `0xFB000000` constant onwards. Consuming one extra temporary
 *    here keeps the list in phase.
 * 2. Building the final command's `w0` constant before its `w1` constant fixes
 *    which of the two gets the earlier temporary, and
 * 3. folding that pair onto one physical line retires as1's `lineno` tie so the
 *    two stores keep the shipped order anyway. [L59]
 *
 * The rotation test sits after the third command build, which is where the
 * target has it and which frees the 0xFFFFFF00 constant onto a1, and the
 * nested-assignment carriers at the second and fourth commands restore the
 * temporary ring that move rotates.  `right` and `bottom` are declared and
 * unused on purpose -- they reserve the two stack homes the shipped frame has
 * between `syncCommand` and `command` [L121]. `primColorCommand` and
 * `syncCommand` are those two carriers, named for their packets.
 */
void overlay101DrawTransformed(Overlay101Gfx **displayList, void *matrix,
                               void *vertices, Overlay101DrawNode_DrawTransformed *node,
                               Overlay101TransformElement *element) {
    s32 bounds0;
    s32 bounds1;
    s32 bounds2;
    s32 bounds3;
    s32 screenWidth;
    s32 screenHeight;
    s32 rotated;
    Overlay101Transform transform;
    Overlay101Gfx *primColorCommand;
    Overlay101Gfx *syncCommand;
    s32 right;
    s32 bottom;
    Overlay101Gfx *command;

    if (((element->color != 0) && (!(element->scale <= 0.0f))) &&
        ((node->type == 2) || (node->type == 4))) {
        viGetCurrentSize(&screenWidth, &screenHeight);
        transform.rotateZ = 0;
        transform.rotateY = 0;
        transform.rotateX = element->rotation;
        transform.scale = element->scale;
        transform.x = ((f32)(node->x + element->x)) -
                      ((f32)(((u32)screenWidth) >> 1));
        transform.y = ((f32)(((u32)screenHeight) >> 1)) -
                      ((f32)(node->y + element->y));
        transform.z = 0.0f;
        transform.depth = element->depth;
        command = (*displayList)++;
        command->words.w1 = 0;
        command->words.w0 = 0xE7000000;
        command = (primColorCommand = (*displayList)++);
        command->words.w0 = 0xFA000000;
        command->words.w1 = (element->color & 0xFF) | 0xFFFFFF00;
        command = (*displayList)++;
        command->words.w1 = 0xFFFFFF00;
        command->words.w0 = 0xFB000000;
        if (element->rotation != 0)
            rotated = 1;
        else
            rotated = 0;
        overlay101GetBounds(node, &bounds0, &bounds1, &bounds2, &bounds3);
        overlay101SetScissor(displayList, bounds0, bounds1, bounds2,
                                   bounds3);
        if (element->scale == 1.0f)
            sprSetTextureFilter(0);
        camDo2DSprite(displayList, matrix, vertices,
                                       &transform, element->object, rotated,
                                       element->color);
        if (element->scale == 1.0f)
            sprSetTextureFilter(1);
        command = (syncCommand = (*displayList)++);
        command->words.w1 = 0;
        command->words.w0 = 0xE7000000;
        command = (*displayList)++;
        command->words.w0 = 0xFA000000; command->words.w1 = 0xFFFFFFFF;
        overlay101SetScissor(displayList, 0, 0, 1000, 1000);
        (void)right;
        (void)bottom;
    }
}

/* DKR v77/v80 and JFG have no exact donor for this four-rectangle builder. */
void overlay101BuildFrame(Gfx **displayList, s32 x, s32 y, s32 width, s32 height,
                          s32 color) {
    MenuRectangle *rect;
    MenuRectangle batch[4];

    rect = batch;
    rect[0].left = x;
    rect[0].top = y;
    rect[0].right = x + 1;
    rect[0].bottom = y + height;
    rect[0].colour = color;
    rect[1].left = x;
    rect[1].top = y + height - 1;
    rect[1].right = x + width;
    rect[1].bottom = y + height;
    rect[1].colour = color;
    rect[2].left = x + width - 1;
    rect[2].top = y + 1;
    rect[2].right = x + width;
    rect[2].bottom = y + height - 1;
    rect[2].colour = color;
    rect += 3;
    rect->left = x + 1;
    rect->top = y;
    rect->right = x + width;
    rect->bottom = y + 1;
    rect->colour = color;

    frontDrawRectangles(displayList, 4, batch, 0);
}

/* ---- overlay101BuildIntensityColors (+0x2CE4) ---- */
void overlay101BuildIntensityColors(s32 intensity, s32 alpha, u32 *full,
                                    u32 *dim, u32 *dimmer, u32 *darkest) {
    s32 component;
    s32 blue;

    if (full != NULL) {
        component = (intensity * 0xFF) >> 8;
        *full = (component << 24) | (component << 16) | (component << 8) |
                (alpha & 0xFF);
    }
    if (dim != NULL) {
        component = (intensity * 0x78) >> 8;
        blue = (intensity * 0x40) >> 8;
        *dim = (component << 24) | (component << 16) | (blue << 8) |
               (alpha & 0xFF);
    }
    if (dimmer != NULL) {
        component = (intensity * 0xF0) >> 8;
        blue = (intensity * 0x80) >> 8;
        *dimmer = (component << 24) | (component << 16) | (blue << 8) |
                  (alpha & 0xFF);
    }
    if (darkest != NULL) {
        component = (intensity * 0x10) >> 8;
        *darkest = (component << 16) | (component << 8) | (alpha & 0xFF);
    }
}

/* The two `if (1)` blocks are uopt region boundaries, and each is required
 * for the shipped bytes. Only a control-flow construct opens a region: a bare
 * compound statement compiles the same as no block at all. The first one
 * renumbers every geometry web -- it is what puts x, x + width, x + 1 and
 * y + height in a0..a3 and lets a2 carry y + 1 once x is dead. The second is
 * a join point between the two `trailingColor` reads, which is what stops
 * uopt from folding them into one load; that is why trailingColor needs no
 * `volatile` while leadingColor, whose two reads have no join between them,
 * still does. The operand order of the four geometry sums does not matter,
 * and dropping leadingColor's `volatile` folds its pair and costs an
 * instruction. The converse (trailingColor `volatile` too, second block
 * deleted) keeps size and registers but schedules two colour loads late. */
void overlay101BuildBorder(Overlay101Gfx **displayList, s32 x, s32 y,
                           s32 width, s32 height, s32 intensity, s32 alpha,
                           s32 swapColors) {
    u32 trailingColor;
    volatile u32 leadingColor;
    volatile u32 interiorColor;
    MenuRectangle *rect;
    MenuRectangle rects[5];

    if (swapColors != 0) {
        overlay101BuildIntensityColors(
            intensity + 1, alpha, (u32 *)&leadingColor,
            (u32 *)&trailingColor, (u32 *)&interiorColor, NULL);
    } else {
        overlay101BuildIntensityColors(
            intensity + 1, alpha, (u32 *)&trailingColor,
            (u32 *)&leadingColor, (u32 *)&interiorColor, NULL);
    }

    rect = rects;
    rect[0].left = x;
    rect[0].top = y;
    rect[0].right = x + 1;
    rect[0].bottom = y + height - 1;
    rect[1].left = x;
    rects[0].colour = leadingColor;
    rect[1].top = y + height - 1;
    rect[1].right = x + width;
    if (1) {
        rect[1].bottom = y + height;
        rects[1].colour = leadingColor;
        rect[2].left = x + width - 1;
        rect[2].top = y + 1;
    }
    rect[2].right = x + width;
    rect[2].bottom = y + height - 1;
    rects[2].colour = trailingColor;
    rect[3].left = x + 1;
    if (1) {
    }
    rect[3].top = y;
    rect[3].right = x + width;
    rect[3].bottom = y + 1;
    rects[3].colour = trailingColor;

    rect += 4;
    rect->left = x + 1;
    rect->top = y + 1;
    rect->right = x + width - 1;
    rect->bottom = y + height - 1;
    rect->colour = interiorColor;

    frontDrawRectangles(displayList, 5, rects, 0);
}

/* Pinned DKR v77/v80 and JFG scans classify overlay 101 as no donor.
 *
 * The colours, the dimensions and the records are plain locals, with no
 * padded work struct, no `volatile` and no `if (1)` regions:
 *   - `out = records` is assigned before the BuildIntensityColors call, so
 *     the pointer's value reaches the record stores across a call. uopt then
 *     still folds every store address to a frame offset but does not prove
 *     the stores miss the four address-taken colours, so each record reloads
 *     its colour with no qualifier, and the last record goes through the
 *     pointer's own register. Assigning it after the call folds the first
 *     three records' reads into one load.
 *   - x, y, width and height are ordinary locals shared by the mode 1/3 arm
 *     and the mode 2 arm, which is what colours the mode 1/3 height.
 *   - the right and bottom edges are the expressions `x + width` and
 *     `y + height` at each use; uopt commons them and spills the one that
 *     crosses calls to a compiler temporary below the record array.
 *   - `out` is declared between the colours and the array, which is the
 *     four-byte cell above the records. */
void overlay101DrawPanel(Overlay101Gfx **displayList, Overlay101Panel *panel) {
    s32 x;
    s32 y;
    s32 width;
    s32 height;
    u32 full;
    u32 dimmer;
    u32 dim;
    u32 darkest;
    MenuRectangle *out;
    MenuRectangle records[20];

    overlay101SetScissor(displayList, 0, 0, 1000, 1000);

    if ((panel->mode == 1) || (panel->mode == 3)) {
        x = panel->currentX +
            (((panel->x - panel->currentX) * panel->phase) >> 6);
        y = panel->currentY +
            (((panel->y - panel->currentY) * panel->phase) >> 6);
        width = 32 + (((panel->width - 32) * panel->phase) >> 6);
        height = 32 + (((panel->height - 32) * panel->phase) >> 6);
        overlay101BuildFrame(displayList, x, y, width, height, 0xC0C0C0FF);
    } else if (panel->mode == 2) {
        out = records;
        x = panel->x;
        y = panel->y;
        width = panel->width;
        height = panel->height;

        overlay101BuildIntensityColors(panel->intensity + 1, panel->alpha,
                                            &full, &dim, &dimmer, &darkest);

        out->left = x + 1;
        out->top = y + 12;
        out->right = x + 3;
        out->bottom = y + height - 1;
        out->colour = dimmer;
        out++;

        out->left = x + 1;
        out->top = y + height - 3;
        out->right = x + width - 1;
        out->bottom = y + height - 1;
        out->colour = dimmer;
        out++;

        out->left = x + width - 3;
        out->top = y + 12;
        out->right = x + width - 1;
        out->bottom = y + height - 1;
        out->colour = dimmer;
        out++;

        out->left = x;
        out->top = y + 12;
        out->right = x + 1;
        out->bottom = y + height;
        out->colour = dim;
        out++;

        out->left = x + 1;
        out->top = y + height - 1;
        out->right = x + width;
        out->bottom = y + height;
        out->colour = dim;
        out++;

        out->left = x + width - 4;
        out->top = y + 12;
        out->right = x + width - 3;
        out->bottom = y + height - 3;
        out->colour = dim;
        out++;

        out->left = x + 3;
        out->top = y + 12;
        out->right = x + 4;
        out->bottom = y + height - 3;
        out->colour = full;
        out++;

        out->left = x + 4;
        out->top = y + height - 4;
        out->right = x + width - 3;
        out->bottom = y + height - 3;
        out->colour = full;
        out++;

        out->left = x + width - 1;
        out->top = y + 12;
        out->right = x + width;
        out->bottom = y + height;
        out->colour = full;
        out++;

        out->left = x + 4;
        out->top = y + 12;
        out->right = x + width - 4;
        out->bottom = y + height - 4;
        out->colour = darkest;
        out++;

        frontDrawRectangles(displayList, 10, records, 0);

        overlay101BuildBorder(displayList, x, y, 12, 12,
                                   panel->intensity, panel->alpha, 0);
        overlay101BuildBorder(displayList, x + 12, y, width - 36, 12,
                                   panel->intensity, panel->alpha, 0);
        overlay101BuildBorder(displayList, x + width - 24, y, 12, 12,
                                   panel->intensity, panel->alpha, 0);
        overlay101BuildBorder(displayList, x + width - 12, y, 12, 12,
                                   panel->intensity, panel->alpha, 0);

        if (panel->content != NULL) {
            overlay101SetScissor(displayList, x + 14, y + 2,
                                      x + width - 26, y + 10);
            fontUseFont(2);
            fontBackground(0, 0, 0, 0);
            fontColour(0, 0, 0, 255, panel->alpha);
            fontPrintXY(displayList, x + 14, y + 2,
                                       panel->content, 0);
            overlay101SetScissor(displayList, 0, 0, 1000, 1000);
        }
    } else if (panel->mode == 0) {
        func_8002F618(displayList, o101Panel, panel->currentX,
                                        panel->currentY, 255, 255, 255,
                                        panel->alpha);
    }
}

#define O101_PRIM(packet, color)                                            \
    {                                                                       \
        Overlay101Gfx *macroCommand = (Overlay101Gfx *)(packet);            \
        macroCommand->words.w0 = 0xFA000000;                                      \
        macroCommand->words.w1 = (color);                                         \
    }

#define O101_VERTICES(packet, address)                                      \
    {                                                                       \
        Overlay101Gfx *macroCommand = (Overlay101Gfx *)(packet);            \
        void *macroAddress = (void *)(address);                             \
        macroCommand->words.w0 =                                                  \
            ((((((u32)macroAddress & 6U) | 0x60U) & 0xFFU) << 16) |        \
             0x04000000U) | 0x80U;                                         \
        macroCommand->words.w1 = (u32)macroAddress;                               \
    }

#define O101_DRAW(packet, address)                                          \
    {                                                                       \
        Overlay101Gfx *macroCommand = (Overlay101Gfx *)(packet);            \
        macroCommand->words.w0 = 0x05510060;                                      \
        macroCommand->words.w1 = (u32)(address);                                  \
    }

#define O101_SYNC(packet)                                                   \
    {                                                                       \
        Overlay101Gfx *macroCommand = (Overlay101Gfx *)(packet);            \
        macroCommand->words.w0 = 0xE7000000;                                      \
        macroCommand->words.w1 = 0;                                               \
    }

/* 238 words, the -152 frame. DKR/JFG are donor-negative.
 *
 * The packets are the O101_* macros. `item = 2` must share the line of the
 * `do`: as1 breaks the tie between the hoisted alpha 255 and the item 2 by
 * source line, and on its own earlier line the 2 is loaded first (2 words). */
void overlay101DrawClock(Overlay101Gfx **displayList, Mtx **matrices, Overlay101Vertex **vertexCursor, s32 originX, s32 originY)
{
  Overlay101ClockPoint *source;
  Overlay101Vertex *vertex;
  f32 major;
  f32 middle;
  Overlay101PhaseSpill phaseSpill;
  f32 scaledA;
  f32 scaledB;
  s32 majorWhole;
  s32 middleWhole;
  s32 remainder;
  s32 timeValue;
  s32 angle;
  s32 item;
  s32 point;
  s32 baseX;
  s32 baseY;
  u32 spent;
  originX *= 10;
  originY *= 10;
  baseX = originX;
  baseY = originY;
  func_80022A44(0.1f);
  camStandardOrtho(displayList, matrices);
  func_80022A44(1.0f);
  timeValue = o101ClockTicks;
  major = ((f32) timeValue) / 216000.0f;
  majorWhole = (s32) major;
  remainder = timeValue - (majorWhole * 216000);
  middle = ((f32) remainder) / 3600.0f;
  middleWhole = (s32) middle;
  spent = ((u32) (majorWhole * 216000)) + ((u32) (3600 * middleWhole));
  phaseSpill.minor.write = ((f32) (timeValue - ((s32) spent))) / 60.0f;
  vertex = *vertexCursor;
  texDPTextureX(displayList, o101ClockTexture, 4, 0);
  O101_PRIM((*displayList)++, 0xFFFFFFA0);
  O101_VERTICES((*displayList)++, (void *) (((u32) vertex) + 0x80000000U));
  O101_DRAW((*displayList)++, D_800002D8);
  O101_SYNC((*displayList)++);
  O101_PRIM((*displayList)++, 0xFFFFFFFF);
  source = o101ClockPoints;
  item = 2; do /* same line: see above */
  {
    if (item == 2)
    {
      angle = (s32) ((major * 65536.0f) / 24.0f);
      scaledA = func_8002A8BC(angle) * 10.0f;
      scaledB = func_8002A8C0(angle) * 10.0f;
      point = 4;
    }
    else if (item == 1)
    {
      angle = (s32) ((middle * 65536.0f) / 60.0f);
      scaledA = func_8002A8BC(angle) * 10.0f;
      scaledB = 10.0f;
      scaledB = func_8002A8C0(angle) * scaledB;
      point = 4;
    }
    else
    {
      angle = (((s32) phaseSpill.minor.read) << 16) / 60;
      scaledA = func_8002A8BC(angle) * 10.0f;
      scaledB = func_8002A8C0(angle) * 10.0f;
      point = 4;
    }
    if (point--)
    {
      do
      {
        vertex->x = baseX + ((s32) ((source->y * scaledB) + (scaledA * source->x)));
        vertex->y = baseY + ((s32) ((scaledA * source->y) - ((*source).x * scaledB)));
        vertex->z = 0;
        vertex->red = 0;
        vertex->green = 0;
        vertex->blue = 0;
        vertex->alpha = 255;
        source++;
        vertex++;
      }
      while (point--);
    }
  }
  while (item--);
  *vertexCursor = vertex;
}
#undef O101_PRIM
#undef O101_VERTICES
#undef O101_DRAW
#undef O101_SYNC

void overlay101DrawChain(Gfx **context, Mtx **mtx, s32 *vertices,
                         Overlay101DrawChain *chain) {
    register Overlay101DrawNode_DrawChain *node;
    s32 type;

    if (chain->enabled != 0) {
        camStandardOrtho(context, mtx);
        if (chain->mode != 4) {
            overlay101DrawPanel(context, chain);
        }
        node = chain->next;
        type = chain->type;
        while (node != NULL) {
            switch (type) {
                case 1: {
                    Overlay101DrawNode_DrawChain *current = node;
                    func_overlay_101_F0002510_18DDD30(context, chain, node);
                    type = current->type;
                    node = current->next;
                    break;
                }
                case 2: {
                    Overlay101DrawNode_DrawChain *current = node;
                    overlay101DrawTransformed(context, mtx, vertices, chain,
                                                  node);
                    type = current->type;
                    node = current->next;
                    break;
                }
                case 3: {
                    Overlay101DrawNode_DrawChain *current = node;
                    overlay101DrawElement(context, chain, node);
                    type = current->type;
                    node = current->next;
                    break;
                }
                default:
                    node = NULL;
                    break;
            }
        }
    }
}

void overlay101UpdateChains(s32 step) {
    s32 count;
    s32 type;
    O101Elem_gOverlay101Order *order;
    Overlay101UpdateChain *chain;
    Overlay101UpdateNode *node;

    o101PresentationTicks += step;
    o101ClockTicks += step;
    count = o101OrderCounter;
    if (count--) {
        order = &gOverlay101Order[count];
        do {
            chain = order->m1;
            if (chain->state == 1) {
                chain->amount += step * 4;
                if (chain->amount >= 0x40) {
                    chain->state = 2;
                }
            } else if (chain->state == 3) {
                chain->amount -= step * 4;
                if (chain->amount <= 0) {
                    chain->state = 0;
                }
            }

            node = chain->next;
            type = chain->type;
            if ((node != NULL) && (type != 0)) {
                do {
                    if ((type == 2) && (node->flags & 1)) {
                        texAnimateSprite(
                            node->resource, &node->flags, node->value13,
                            &node->flags - 1, step);
                    }
                    type = node->type;
                    node = node->next;
                } while ((node != NULL) && (type != 0));
            }
            order--;
        } while (count--);
    }
}

void overlay101DrawSlots(Gfx **context, Mtx **matrices, s32 y) {
    s32 count;
    s32 first;
    O101Elem_gOverlay101Order *slot;

    count = o101OrderCounter;
    first = 1;
    if (count--) {
        slot = &gOverlay101Order[count];
        do {
            overlay101DrawChain(context, matrices, y, slot->m2);
            if (first != 0) {
                overlay101DrawClock(context, matrices, y, 0x6E, 0x4D);
                first = 0;
            }
            slot--;
        } while (count--);
    }
}

/* ---- func_overlay_101_F0003A58_18DF278 (+0x3A58) ---- */


/* Tier A: stock IDO with this TU's R4300 multiply-scheduler flag reproduces
 * the owned text. Array expressions preserve the builder family's shared
 * address webs; group mode is initialized before geometry. */
void func_overlay_101_F0003A58_18DF278(void) {
    s32 length;
    void *handle;

#define INIT_GROUP(group, px, pwidth, py, pheight, value0, value1, labelIndex) \
    D_0.el[1 + group].m15.mode = 0; \
    D_0.el[1 + group].m15.x = (px); \
    D_0.el[1 + group].m15.width = (pwidth); \
    D_0.el[1 + group].m15.y = (py); \
    D_0.el[1 + group].m15.height = (pheight); \
    D_0.el[1 + group].m15.value12 = (value0); \
    D_0.el[1 + group].m15.value14 = (value1); \
    D_0.el[1 + group].m15.color16 = 0xFF; \
    D_0.el[1 + group].m15.color17 = 0xFF; \
    D_0.el[1 + group].m15.childType = 0; \
    D_0.el[1 + group].m15.child = 0; \
    D_0.el[1 + group].m15.data18 = o101LabelPointers[(labelIndex)]; \
    gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1 + (group)]; \
    o101OrderCounter = o101OrderCounter + 1

#define ADD_NODE32(group, nodeX, nodeY, nodeScale, nodeValue, nodeColor, imageId) \
    D_340[o101Node32Counter_o101Reloc].m0.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m0.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m0.scale = (nodeScale); \
    D_340[o101Node32Counter_o101Reloc].m0.value10 = (nodeValue); \
    D_340[o101Node32Counter_o101Reloc].m0.color12 = (nodeColor); \
    D_340[o101Node32Counter_o101Reloc].m0.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m0.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m0.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m0.previousType = D_0.el[1 + group].m15.childType; \
    D_340[o101Node32Counter_o101Reloc].m0.previous = D_0.el[1 + group].m15.child; \
    D_340[o101Node32Counter_o101Reloc].m0.handle = handle; \
    D_0.el[1 + group].m15.childType = 2; \
    D_0.el[1 + group].m15.child = &D_340[o101Node32Counter_o101Reloc].m0; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

#define ADD_NODE20(group, nodeX, nodeY, imageId) \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = (nodeX); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].y = (nodeY); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; \
    handle = func_80036DD0(imageId); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.el[1 + group].m15.childType; \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.el[1 + group].m15.child; \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = handle; \
    D_0.el[1 + group].m15.childType = 1; \
    D_0.el[1 + group].m15.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; \
    o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1

#define ADD_TEXT(group, labelIndex, textX, textY, c0, c1, c2, c3) \
    D_540[o101TextNodeCount].m0.x = (textX); \
    D_540[o101TextNodeCount].m0.y = (textY); \
    length = overlay101ByteLength(o101LabelPointers[(labelIndex)]); \
    D_540[o101TextNodeCount].m0.length = (u8)length; \
    D_540[o101TextNodeCount].m0.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m0.mode = 2; \
    D_540[o101TextNodeCount].m0.color0 = (c0); \
    D_540[o101TextNodeCount].m0.color1 = (c1); \
    D_540[o101TextNodeCount].m0.color2 = (c2); \
    D_540[o101TextNodeCount].m0.color3 = (c3); \
    D_540[o101TextNodeCount].m0.kind = 4; \
    D_540[o101TextNodeCount].m0.text = o101LabelPointers[(labelIndex)]; \
    D_540[o101TextNodeCount].m0.previousType = D_0.el[1 + group].m15.childType; \
    D_540[o101TextNodeCount].m0.previous = D_0.el[1 + group].m15.child; \
    D_0.el[1 + group].m15.childType = 3; \
    D_0.el[1 + group].m15.child = &D_540[o101TextNodeCount].m0; \
    o101TextNodeCount = o101TextNodeCount + 1

#define INIT_GROUP0() \
    D_0.el[1 + 0].m15.mode = 4; \
    D_0.el[1 + 0].m15.value12 = 0x140; \
    D_0.el[1 + 0].m15.value14 = 0xF0; \
    D_0.el[1 + 0].m15.data18 = o101WindowLabel00; \
    D_0.el[1 + 0].m15.color16 = 0xFF; \
    D_0.el[1 + 0].m15.color17 = 0xFF; \
    D_0.el[1 + 0].m15.x = 0; \
    D_0.el[1 + 0].m15.width = 0; \
    D_0.el[1 + 0].m15.y = 0; \
    D_0.el[1 + 0].m15.height = 0; \
    D_0.el[1 + 0].m15.childType = 0; \
    D_0.el[1 + 0].m15.child = 0; \
    gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; \
    o101OrderCounter = o101OrderCounter + 1

    INIT_GROUP0();
    ADD_NODE32(0, 242, 334, 1.0f, 0, 0xFF, 145);

    INIT_GROUP(1, 32, 24, 48, 36, 224, 168, 0);
    ADD_TEXT(1, 1, 112, 144, 255, 255, 255, 255);
    ADD_TEXT(1, 2, 112, 154, 255, 255, 255, 255);
    ADD_NODE20(1, -100, 14, 4);

    INIT_GROUP(2, 32, 104, 80, 57, 160, 126, 3);
    ADD_TEXT(2, 4, 80, 112, 255, 255, 255, 255);
    ADD_NODE20(2, 32, 14, 11);

    INIT_GROUP(3, 32, 64, 58, 24, 204, 192, 5);
    ADD_NODE20(3, 6, 14, 6);

    INIT_GROUP(4, 40, -132, 40, -132, 240, 132, 6);
    ADD_TEXT(4, 7, 120, 96, 255, 255, 255, 255);
    ADD_TEXT(4, 8, 120, 106, 255, 255, 255, 255);
    ADD_TEXT(4, 9, 120, 116, 255, 255, 255, 255);
    ADD_NODE20(4, 80, 14, 14);

    INIT_GROUP(5, -64, -12, 64, 16, 96, 104, 10);
    ADD_TEXT(5, 11, 48, 90, 255, 192, 192, 255);
    ADD_NODE20(5, 8, 13, 3);

    INIT_GROUP(6, 320, -12, 160, 16, 96, 104, 12);
    ADD_TEXT(6, 13, 48, 90, 192, 192, 255, 255);
    ADD_NODE20(6, 8, 13, 5);

    INIT_GROUP(7, 320, 240, 160, 120, 96, 104, 14);
    ADD_TEXT(7, 15, 48, 90, 255, 192, 192, 255);
    ADD_NODE20(7, 8, 13, 18);

    INIT_GROUP(8, -64, 240, 64, 120, 96, 104, 16);
    ADD_TEXT(8, 17, 48, 90, 255, 255, 192, 255);
    ADD_NODE20(8, 8, 13, 8);

    INIT_GROUP(9, 76, -162, 76, -162, 172, 162, 18);
    ADD_TEXT(9, 19, 86, 138, 192, 255, 192, 255);
    ADD_TEXT(9, 20, 86, 148, 192, 255, 192, 255);
    ADD_NODE20(9, 6, 14, 10);

    INIT_GROUP(10, 32, 144, 32, 91, 192, 62, 21);
    ADD_TEXT(10, 22, 96, 14, 0, 0, 0, 0);
    ADD_TEXT(10, 23, 96, 24, 0, 0, 0, 0);
    ADD_TEXT(10, 24, 96, 34, 0, 0, 0, 0);
    ADD_TEXT(10, 25, 96, 48, 0, 0, 0, 0);

    overlay101Reset(o101InitialEvents);

#undef ADD_TEXT
#undef ADD_NODE20
#undef ADD_NODE32
#undef INIT_GROUP
#undef INIT_GROUP0
}


/* ---- func_overlay_101_F000512C_18E094C (+0x512C) ---- */


/* This builder family stores every element through the array subscript of
 * its counter global; no local holds an element address or an element index.
 * L131: the subscript written on both sides of a call is ONE IR name, so it
 * is one range and both occurrences take the caller-saved colour the shipped
 * code uses, while the counter read becomes its own range on the
 * callee-saved register. The pre-call read lands in a ring temporary, which
 * a local can never be (L130: a local is a symbol, and a symbol is never a
 * ring temporary). The counter bump sits at the end of its group, because
 * the stores read the counter rather than a captured address.
 * L59 -- every per-element assignment group is ONE physical line. as1 minimises
 *   (start_time, -aftercycles, -latency, addr, lineno, list position); with a
 *   group's stores on separate lines `lineno` is the deciding key and orders
 *   them in source order, while the ROM emits each group reversed. Folding a
 *   group retires the key and the raw list order supplies the reversal.
 * The byte-length local is `u8`, not `s32`. Both uses already truncate to
 *   eight bits (the node field is `u8` and the opacity is a byte), so the
 *   declaration states what the code already guarantees. The callee's
 *   declared return type does not change the code. Reading the `u8`
 *   local already masks the call result, so the opacity expression has no
 *   second `& 0xFF`: ugen draws a ring temporary for each mask even though
 *   as1's peephole folds the pair into one instruction, and the extra draw
 *   puts each text row one ring position further out of phase. A no-op
 *   statement (L127) cannot fix that, because it consumes a temporary.
 * L146 -- statement orders are specific to this shape. `.kind = 4` sits
 *   between `.color3` and `.text` in each text row, as in the four 2,100-byte
 *   builders in this overlay. Frame 0x38. */
void func_overlay_101_F000512C_18E094C(void) {
    s32 index;
    u8 length;
    void *handle;
    Node20 *node20;
    Node24 *node24;
    Node32 *node32;

    D_0.m0.kind = 4; D_0.m0.width2E = 0x140; D_0.m0.height30 = 0xF0; D_0.m0.asset34 = o101WindowLabel01; D_0.m0.color32 = 0xFF; D_0.m0.color33 = 0xFF; D_0.m0.value26 = 0; D_0.m0.value28 = 0; D_0.m0.value2A = 0; D_0.m0.value2C = 0; D_0.m0.chainType = 0; D_0.m0.chain = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x93, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m0.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m0.chain; D_0.m0.chainType = 2; D_0.m0.chain = &D_340[o101Node32Counter_o101Reloc].m1; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m0.x42 = 0x20; D_0.m0.width44 = 0x18; D_0.m0.y46 = 0x5A; D_0.m0.height48 = 0x20; D_0.m0.value4A = 0x4C; D_0.m0.value4C = 0x54; D_0.m0.mode40 = 0; D_0.m0.color4E = 0xFF; D_0.m0.color4F = 0xFF; D_0.m0.childType = 0; D_0.m0.child = 0; D_0.m0.data50 = o101LabelPointers[26]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[2]; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 6; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0xE; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; handle = func_80036DD0(7); gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = handle; gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.m0.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.m0.child; D_0.m0.childType = 1; D_0.m0.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_0.m0.x5E = 0x20; D_0.m0.width60 = 0x40; D_0.m0.y62 = 0x20; D_0.m0.height64 = 0x78; D_0.m0.value66 = 0xC0; D_0.m0.value68 = 0x46; D_0.m0.mode5C = 0; D_0.m0.color6A = 0xFF; D_0.m0.color6B = 0xFF; D_0.m0.secondChildType = 0; D_0.m0.secondChild = 0; D_0.m0.data6C = o101LabelPointers[27]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[3]; o101OrderCounter = o101OrderCounter + 1;

#define ADD_TEXT_ROW(labelIndex, rowY)                                            \
    D_540[o101TextNodeCount].m1.x = 0x60; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(o101LabelPointers[(labelIndex)]); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = o101LabelPointers[(labelIndex)]; \
    D_540[o101TextNodeCount].m1.previousType = D_0.m0.secondChildType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m0.secondChild; \
    D_0.m0.secondChildType = 3; \
    D_0.m0.secondChild = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(28, 0x10);
    ADD_TEXT_ROW(29, 0x1E);
    ADD_TEXT_ROW(30, 0x28);
    ADD_TEXT_ROW(31, 0x36);

#undef ADD_TEXT_ROW

    overlay101Reset(o101SequenceCE0Events);
}


/* ---- func_overlay_101_F000571C_18E0F3C (+0x571C) ---- */



/* Mickey-local structural sibling: func_overlay_101_F00063F8_18E1C18. */
/* L59 -- the four non-macro assignment groups are ONE physical line each. as1
 *   minimises (start_time, -aftercycles, -latency, addr, lineno, ready-list
 *   position); with a group's stores on separate lines `lineno` decides and
 *   emits them in source order, while the ROM emits each group reversed.
 *   Folding retires the key and the raw ready-list order supplies the reversal.
 *
 * L145 -- no local holds an element address or an element index; each store
 *   is spelled through the array subscript of the counter global itself. A
 *   uopt live range is formed per IR name (L131), so `D_340[D_1CC].m1`
 *   written on both sides of a call is ONE range spanning the call and both
 *   occurrences take the caller-saved colour the shipped code uses; the
 *   counter load becomes its own range covering every element and takes the
 *   callee-saved register; and the pre-call counter read lands in a ring
 *   temporary rather than a coloured symbol, which is the free ring draw of
 *   L129. A local reaches none of the three, because a local is a symbol and
 *   a symbol is never a ring temporary (L130).
 *
 * The counter bump sits at the end of each group: the stores read the
 * counter rather than a captured address, so the bump cannot sit early.
 * Statement orders are specific to this shape (L146). */
void func_overlay_101_F000571C_18E0F3C(void) {
    s32 length;
    void *handle;

    D_0.m17.kind = 4; D_0.m17.width2E = 0x140; D_0.m17.height30 = 0xF0; D_0.m17.asset34 = o101WindowLabel02; D_0.m17.color32 = 0xFF; D_0.m17.color33 = 0xFF; D_0.m17.value26 = 0; D_0.m17.value28 = 0; D_0.m17.value2A = 0; D_0.m17.value2C = 0; D_0.m17.chainType = 0; D_0.m17.chain = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; o101OrderCounter += 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0x4E; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x92, 0); D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m17.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m17.chain; D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_0.m17.chainType = 2; D_0.m17.chain = &D_340[o101Node32Counter_o101Reloc].m1; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m17.x42 = 0x20; D_0.m17.width44 = 0x18; D_0.m17.y46 = 0x5A; D_0.m17.height48 = 0x20; D_0.m17.value4A = 0xCC; D_0.m17.value4C = 0x54; D_0.m17.mode40 = 0; D_0.m17.color4E = 0xFF; D_0.m17.color4F = 0xFF; D_0.m17.data50 = o101LabelPointers[32]; D_0.m17.childType = 0; D_0.m17.child = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[2]; o101OrderCounter += 1;

#define ADD_IMAGE_NODE(nodeX, imageScale, imageId)                            \
    D_340[o101Node32Counter_o101Reloc].m1.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m1.y = 0xE; \
    D_340[o101Node32Counter_o101Reloc].m1.scale = (imageScale); \
    D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; \
    D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m1.handle = handle; \
    D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m17.childType; \
    D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m17.child; \
    D_0.m17.childType = 2; \
    D_0.m17.child = &D_340[o101Node32Counter_o101Reloc].m1; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

    ADD_IMAGE_NODE(6, 0.8f, 0xA1);
    ADD_IMAGE_NODE(0x46, 0.8f, 0xA0);
    ADD_IMAGE_NODE(0x86, 0.8f, 0xA0);

#undef ADD_IMAGE_NODE

    D_0.m17.x5E = 0x20; D_0.m17.width60 = 0x40; D_0.m17.y62 = 0x60; D_0.m17.height64 = 0x78; D_0.m17.value66 = 0xC0; D_0.m17.value68 = 0x46; D_0.m17.mode5C = 0; D_0.m17.color6A = 0xFF; D_0.m17.color6B = 0xFF; D_0.m17.secondChildType = 0; D_0.m17.secondChild = 0; D_0.m17.data6C = o101LabelPointers[33]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[3]; o101OrderCounter += 1;

#define ADD_TEXT_ROW(field, rowY)                                            \
    D_540[o101TextNodeCount].m1.x = 0x60; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(field); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = (field); \
    D_540[o101TextNodeCount].m1.previousType = D_0.m17.secondChildType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m17.secondChild; \
    D_0.m17.secondChildType = 3; \
    D_0.m17.secondChild = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(o101LabelPointers[34], 0x10);
    ADD_TEXT_ROW(o101LabelPointers[35], 0x1E);
    ADD_TEXT_ROW(o101LabelPointers[36], 0x28);
    ADD_TEXT_ROW(o101LabelPointers[37], 0x36);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence10ECEvents);
}


/* ---- func_overlay_101_F0005E08_18E1628 (+0x5E08) ---- */


/* This builder family stores every element through the array subscript of
 * its counter global; no local holds an element address or an element index.
 * L131: the subscript written on both sides of a call is ONE IR name, so it
 * is one range and both occurrences take the caller-saved colour the shipped
 * code uses, while the counter read becomes its own range on the
 * callee-saved register. The pre-call read lands in a ring temporary, which
 * a local can never be (L130: a local is a symbol, and a symbol is never a
 * ring temporary). The counter bump sits at the end of its group, because
 * the stores read the counter rather than a captured address.
 * L59 -- every per-element assignment group is ONE physical line. as1 minimises
 *   (start_time, -aftercycles, -latency, addr, lineno, list position); with a
 *   group's stores on separate lines `lineno` is the deciding key and orders
 *   them in source order, while the ROM emits each group reversed. Folding a
 *   group retires the key and the raw list order supplies the reversal.
 * The byte-length local is `u8`, not `s32`. Both uses already truncate to
 *   eight bits (the node field is `u8` and the opacity is a byte), so the
 *   declaration states what the code already guarantees. The callee's
 *   declared return type does not change the code. Reading the `u8`
 *   local already masks the call result, so the opacity expression has no
 *   second `& 0xFF`: ugen draws a ring temporary for each mask even though
 *   as1's peephole folds the pair into one instruction, and the extra draw
 *   puts each text row one ring position further out of phase. A no-op
 *   statement (L127) cannot fix that, because it consumes a temporary.
 * L146 -- statement orders are specific to this shape. `.kind = 4` sits
 *   between `.color3` and `.text` in each text row, as in the four 2,100-byte
 *   builders in this overlay. Frame 0x38. */
void func_overlay_101_F0005E08_18E1628(void) {
    s32 index;
    u8 length;
    void *handle;
    Node20 *node20;
    Node24 *node24;
    Node32 *node32;

    D_0.m1.kind = 4; D_0.m1.width2E = 0x140; D_0.m1.height30 = 0xF0; D_0.m1.asset34 = o101WindowLabel03; D_0.m1.color32 = 0xFF; D_0.m1.color33 = 0xFF; D_0.m1.value26 = 0; D_0.m1.value28 = 0; D_0.m1.value2A = 0; D_0.m1.value2C = 0; D_0.m1.chainType = 0; D_0.m1.chain = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x93, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m1.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m1.chain; D_0.m1.chainType = 2; D_0.m1.chain = &D_340[o101Node32Counter_o101Reloc].m1; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m1.x42 = 0x20; D_0.m1.width44 = 0x18; D_0.m1.y46 = 0x5A; D_0.m1.height48 = 0x20; D_0.m1.value4A = 0x4C; D_0.m1.value4C = 0x54; D_0.m1.mode40 = 0; D_0.m1.color4E = 0xFF; D_0.m1.color4F = 0xFF; D_0.m1.childType = 0; D_0.m1.child = 0; D_0.m1.data50 = o101LabelPointers[38]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[2]; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 6; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0xE; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; handle = func_80036DD0(7); gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = handle; gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.m1.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.m1.child; D_0.m1.childType = 1; D_0.m1.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_0.m1.x5E = 0x20; D_0.m1.width60 = 0x40; D_0.m1.y62 = 0x20; D_0.m1.height64 = 0x78; D_0.m1.value66 = 0xC0; D_0.m1.value68 = 0x46; D_0.m1.mode5C = 0; D_0.m1.color6A = 0xFF; D_0.m1.color6B = 0xFF; D_0.m1.secondChildType = 0; D_0.m1.secondChild = 0; D_0.m1.data6C = o101LabelPointers[39]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[3]; o101OrderCounter = o101OrderCounter + 1;

#define ADD_TEXT_ROW(labelIndex, rowY)                                            \
    D_540[o101TextNodeCount].m1.x = 0x60; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(o101LabelPointers[(labelIndex)]); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = o101LabelPointers[(labelIndex)]; \
    D_540[o101TextNodeCount].m1.previousType = D_0.m1.secondChildType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m1.secondChild; \
    D_0.m1.secondChildType = 3; \
    D_0.m1.secondChild = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(40, 0x10);
    ADD_TEXT_ROW(41, 0x1E);
    ADD_TEXT_ROW(42, 0x28);
    ADD_TEXT_ROW(43, 0x36);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence1514Events);
}


/* ---- func_overlay_101_F00063F8_18E1C18 (+0x63F8) ---- */


/* This builder family stores every element through the array subscript of
 * its counter global; no local holds an element address or an element index.
 * L131: the subscript written on both sides of a call is ONE IR name, so it
 * is one range and both occurrences take the caller-saved colour the shipped
 * code uses, while the counter read becomes its own range on the
 * callee-saved register. The pre-call read lands in a ring temporary, which
 * a local can never be (L130: a local is a symbol, and a symbol is never a
 * ring temporary). The counter bump sits at the end of its group, because
 * the stores read the counter rather than a captured address.
 * L59 -- every per-element assignment group is ONE physical line. as1 minimises
 *   (start_time, -aftercycles, -latency, addr, lineno, list position); with a
 *   group's stores on separate lines `lineno` is the deciding key and orders
 *   them in source order, while the ROM emits each group reversed. Folding a
 *   group retires the key and the raw list order supplies the reversal.
 * The byte-length local is `u8`, not `s32`. Both uses already truncate to
 *   eight bits (the node field is `u8` and the opacity is a byte), so the
 *   declaration states what the code already guarantees. The callee is
 *   declared `s32` rather than `s8`; its return type does not change the code. Reading the `u8`
 *   local already masks the call result, so the opacity expression has no
 *   second `& 0xFF`: ugen draws a ring temporary for each mask even though
 *   as1's peephole folds the pair into one instruction, and the extra draw
 *   puts each text row one ring position further out of phase. A no-op
 *   statement (L127) cannot fix that, because it consumes a temporary.
 * L146 -- statement orders are specific to this shape. `.kind = 4` sits
 *   between `.color3` and `.text` in each text row, as in the four 2,100-byte
 *   builders in this overlay. Frame 0x38.
 * L114 is per procedure. In this procedure globalcolor assigns three t-bank
 *   colours (two webs to t0, one to t1) but not t5, the register the
 *   pre-call counter needs, so that value has to come from the ring; the
 *   direct counter read is what puts it there. */
void func_overlay_101_F00063F8_18E1C18(void) {
    s32 index;
    u8 length;
    void *handle;
    Node32 *node32;
    Node24 *node24;
    Node20 *node20;

    D_0.m2.kind = 4; D_0.m2.width2E = 0x140; D_0.m2.height30 = 0xF0; D_0.m2.asset34 = o101WindowLabel04; D_0.m2.color32 = 0xFF; D_0.m2.color33 = 0xFF; D_0.m2.value26 = 0; D_0.m2.value28 = 0; D_0.m2.value2A = 0; D_0.m2.value2C = 0; D_0.m2.chainType = 0; D_0.m2.chain = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0x4E; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x92, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m2.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m2.chain; D_0.m2.chainType = 2; D_0.m2.chain = &D_340[o101Node32Counter_o101Reloc].m1; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m2.x42 = 0x20; D_0.m2.width44 = 0x18; D_0.m2.y46 = 0x9A; D_0.m2.height48 = 0x20; D_0.m2.value4A = 0x4C; D_0.m2.value4C = 0x54; D_0.m2.mode40 = 0; D_0.m2.color4E = 0xFF; D_0.m2.color4F = 0xFF; D_0.m2.childType = 0; D_0.m2.child = 0; D_0.m2.data50 = o101LabelPointers[44]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[2]; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 6; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0xE; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; handle = func_80036DD0(7); gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = handle; gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.m2.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.m2.child; D_0.m2.childType = 1; D_0.m2.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_0.m2.x5E = 0x20; D_0.m2.width60 = 0x40; D_0.m2.y62 = 0x60; D_0.m2.height64 = 0x78; D_0.m2.value66 = 0xC0; D_0.m2.value68 = 0x46; D_0.m2.mode5C = 0; D_0.m2.color6A = 0xFF; D_0.m2.color6B = 0xFF; D_0.m2.secondChildType = 0; D_0.m2.secondChild = 0; D_0.m2.data6C = o101LabelPointers[45]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[3]; o101OrderCounter = o101OrderCounter + 1;

#define ADD_TEXT_ROW(labelIndex, rowY)                                            \
    D_540[o101TextNodeCount].m1.x = 0x60; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(o101LabelPointers[(labelIndex)]); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = o101LabelPointers[(labelIndex)]; \
    D_540[o101TextNodeCount].m1.previousType = D_0.m2.secondChildType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m2.secondChild; \
    D_0.m2.secondChildType = 3; \
    D_0.m2.secondChild = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(46, 0x10);
    ADD_TEXT_ROW(47, 0x1E);
    ADD_TEXT_ROW(48, 0x28);
    ADD_TEXT_ROW(49, 0x36);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence1920Events);
}


/* ---- func_overlay_101_F00069E8_18E2208 (+0x69E8) ---- */


/* Tier B: this function's runtime relocation records resolve ten sprite
 * loads to resident texLoadSprite, four screen loads to func_80036DD0,
 * seven local calls to overlay101ByteLength, and the final call to
 * overlay101Reset. The matched local callees establish their prototypes. */
/* The tail call is a SYMBOL relocation record, not a JUMP one: the shipped
 * word carries the 0xF0000000 addend rather than offset >> 2, so it must go
 * through the generated surface name even though the callee is defined in
 * this same overlay. Naming the in-module definition gives the same masked
 * words but builds a different ROM, by exactly this one word. */

/*
 * Mickey-local reconstruction from this overlay's extracted function and
 * the typed node builders immediately before and after it. The pinned DKR
 * v77/v80 and JFG overlay scans report no donor for overlay 101.
 *
 * L145. No local holds an element address or an element index; each store
 *   is spelled through the array subscript of the counter global itself. A
 *   uopt live range is formed per IR name (L131), so the subscript written on
 *   both sides of a call is ONE range spanning the call and both occurrences
 *   take the caller-saved colour the shipped code uses; the counter read
 *   becomes its own range and takes the callee-saved register; and the
 *   pre-call read lands in a ring temporary, which a local can never be
 *   (L130, a local is a symbol). The builder blocks are written through their
 *   macros, so every group is one physical line and as1's `lineno` tie-break
 *   is retired (L59, L132).
 * L146. Statement orders are specific to this shape. The first sprite node
 *   stores x before y, and the group header stores `mode` first, ahead of the
 *   geometry stores; a later `mode` mis-schedules groups 2, 4 and 5.
 *
 * Tier B identities: the runtime table resolves ten sprite loads to
 * texLoadSprite, four screen loads to func_80036DD0, seven local calls to
 * overlay101ByteLength and the tail call to overlay101Reset; ROM-exact
 * overlay101Cleanup and overlay101DrawSlots witness the order records, the
 * order list and count, and the two resource arrays with their counters.
 * 963 words, frame 0x50, 110 relocations.
 */
void func_overlay_101_F00069E8_18E2208(void) {
    register s32 commonY;
    s32 length;
    void *handle;

#define INIT_GROUP(group, px, pwidth, py, pheight, value0, value1, labelIndex) \
    D_0.el[1 + group].m16.mode = 0; \
    D_0.el[1 + group].m16.x = (px); \
    D_0.el[1 + group].m16.width = (pwidth); \
    D_0.el[1 + group].m16.y = (py); \
    D_0.el[1 + group].m16.height = (pheight); \
    D_0.el[1 + group].m16.value12 = (value0); \
    D_0.el[1 + group].m16.value14 = (value1); \
    D_0.el[1 + group].m16.color16 = 0xFF; \
    D_0.el[1 + group].m16.color17 = 0xFF; \
    D_0.el[1 + group].m16.childType = 0; \
    D_0.el[1 + group].m16.child = 0; \
    D_0.el[1 + group].m16.data18 = o101LabelPointers[(labelIndex)]; \
    gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1 + (group)]; \
    o101OrderCounter = o101OrderCounter + 1

#define ADD_NODE32(group, nodeX, nodeY, nodeScale, nodeValue, nodeColor, imageId) \
    D_340[o101Node32Counter_o101Reloc].m2.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m2.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m2.scale = (nodeScale); \
    D_340[o101Node32Counter_o101Reloc].m2.value10 = (nodeValue); \
    D_340[o101Node32Counter_o101Reloc].m2.color12 = (nodeColor); \
    D_340[o101Node32Counter_o101Reloc].m2.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m2.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m2.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m2.previousType = D_0.el[1 + group].m16.childType; \
    D_340[o101Node32Counter_o101Reloc].m2.previous = D_0.el[1 + group].m16.child; \
    D_340[o101Node32Counter_o101Reloc].m2.handle = handle; \
    D_0.el[1 + group].m16.childType = 2; \
    D_0.el[1 + group].m16.child = &D_340[o101Node32Counter_o101Reloc].m2; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

#define ADD_NODE20(group, nodeX, nodeY, imageId) \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = (nodeX); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].y = (nodeY); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; \
    handle = func_80036DD0(imageId); \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.el[1 + group].m16.childType; \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.el[1 + group].m16.child; \
    gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = handle; \
    D_0.el[1 + group].m16.childType = 1; \
    D_0.el[1 + group].m16.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; \
    o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1

#define ADD_TEXT(group, labelIndex, textX, textY) \
    D_540[o101TextNodeCount].m2.x = (textX); \
    D_540[o101TextNodeCount].m2.y = (textY); \
    length = overlay101ByteLength(o101LabelPointers[(labelIndex)]); \
    D_540[o101TextNodeCount].m2.length = (u8)length; \
    D_540[o101TextNodeCount].m2.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m2.mode = 2; \
    D_540[o101TextNodeCount].m2.color0 = 0xFF; \
    D_540[o101TextNodeCount].m2.color1 = 0xFF; \
    D_540[o101TextNodeCount].m2.color2 = 0xFF; \
    D_540[o101TextNodeCount].m2.color3 = 0xFF; \
    D_540[o101TextNodeCount].m2.kind = 4; \
    D_540[o101TextNodeCount].m2.text = o101LabelPointers[(labelIndex)]; \
    D_540[o101TextNodeCount].m2.previousType = D_0.el[1 + group].m16.childType; \
    D_540[o101TextNodeCount].m2.previous = D_0.el[1 + group].m16.child; \
    D_0.el[1 + group].m16.childType = 3; \
    D_0.el[1 + group].m16.child = &D_540[o101TextNodeCount].m2; \
    o101TextNodeCount = o101TextNodeCount + 1

#define INIT_GROUP0() \
    D_0.el[1 + 0].m16.mode = 4; \
    D_0.el[1 + 0].m16.value12 = 0x140; \
    D_0.el[1 + 0].m16.value14 = 0xF0; \
    D_0.el[1 + 0].m16.data18 = o101WindowLabel05; \
    D_0.el[1 + 0].m16.color16 = 0xFF; \
    D_0.el[1 + 0].m16.color17 = 0xFF; \
    D_0.el[1 + 0].m16.x = 0; \
    D_0.el[1 + 0].m16.width = 0; \
    D_0.el[1 + 0].m16.y = 0; \
    D_0.el[1 + 0].m16.height = 0; \
    D_0.el[1 + 0].m16.childType = 0; \
    D_0.el[1 + 0].m16.child = 0; \
    gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; \
    o101OrderCounter = o101OrderCounter + 1

    INIT_GROUP0();
    ADD_NODE32(0, 0xF2, 0x14E, 1.0f, 0, 0xFF, 0x91);
    commonY = 0x78;
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0xE38, 0, 0x96);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0x71C, 0, 0x96);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0, 0, 0x96);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0xE38, 0, 0x95);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0x71C, 0, 0x95);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0, 0, 0x95);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0xE38, 0, 0x94);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0x71C, 0, 0x94);
    ADD_NODE32(0, 0xA0, commonY, 5.0f, 0, 0, 0x94);

    INIT_GROUP(1, 0x20, 0x18, 0x30, 0x10, 0xE0, 0xC0, 50);
    ADD_NODE20(1, 0xC, 0xE, 0xD);
    ADD_TEXT(1, 51, 0x70, 0xA8);
    ADD_TEXT(1, 52, 0x70, 0xB2);

    INIT_GROUP(2, 0x20, 0x40, 0x62, 0x18, 0x7C, 0x84, 53);
    ADD_NODE20(2, 0x16, 0x1E, 0x10);

    INIT_GROUP(3, 0x20, 0x68, 0x40, 0xA0, 0xC0, 0x26, 54);
    ADD_TEXT(3, 55, 0x60, 0xE);
    ADD_TEXT(3, 56, 0x60, 0x18);

    INIT_GROUP(4, 0x20, 0x90, 0x2F, 0x10, 0xE2, 0xC0, 57);
    ADD_NODE20(4, 0xD, 0xE, 0x14);
    ADD_TEXT(4, 58, 0x71, 0xA8);
    ADD_TEXT(4, 59, 0x71, 0xB2);

    INIT_GROUP(5, 0x90, -0x50, 0x30, 0x30, 0xE0, 0x8C, 60);
    ADD_NODE20(5, 0xC, 0x12, 0xC);
    ADD_TEXT(5, 61, 0x70, 0x7B);

    overlay101Reset(o101Sequence1D2CEvents);

#undef ADD_TEXT
#undef ADD_NODE20
#undef ADD_NODE32
#undef INIT_GROUP
#undef INIT_GROUP0
}


/* ---- func_overlay_101_F00078F4_18E3114 (+0x78F4) ---- */


/* Ownership: the shared builder BSS (+0x0..+0xFD0) is defined by the F571C
 * TU; this consumer uses that owner for the root and node pools. */
/* No local holds an element address or an element index. All six store
 * groups -- the chain node, the eight image nodes and the three text rows --
 * are spelled through the array subscript of the counter global itself.
 *
 * A uopt live range is formed per IR name (L131), so `&D_340[D_1CC].m1` written
 * on both sides of a call is ONE range whose hull spans the call, and a
 * pointer or index LOCAL is a symbol, which is coloured from the procedure's
 * table or given a stack home and is never a ring temporary.
 * Writing `D_340[D_1CC].m1.field` gives, per element:
 *   - one range for the address expression, pre-call and post-call, so both
 *     occurrences take the one caller-saved colour the shipped code uses;
 *   - one range for the counter load, spanning all three rows, which takes
 *     the callee-saved register;
 *   - and the pre-call read of the counter lands in a ring temporary instead
 *     of a coloured symbol, which is the ring draw (L129) the shipped code
 *     makes. With index locals the ring runs one FIFO position behind from
 *     the head of the text region onward.
 *
 * Two statement orders are specific to this shape (L146; L59: each group is
 * one physical line, so as1's `lineno` tie is retired and the raw ready-list
 * order supplies the reversal):
 *   - the image node's post-call group stores the handle FIRST, ahead of
 *     the two old-link reads;
 *   - the second root header's nine geometry stores are width, height, mode,
 *     x, colour, colour, y, then the two values.
 *
 * All four siblings in this cluster share this shape. */
void func_overlay_101_F00078F4_18E3114(void) {
    void *handle;
    s32 length;
    s32 ownerIndex;

    D_0.m3.kind = 4; D_0.m3.width2E = 0x140; D_0.m3.height30 = 0xF0; D_0.m3.asset34 = o101WindowLabel06; D_0.m3.color32 = 0xFF; D_0.m3.color33 = 0xFF; D_0.m3.value26 = 0; D_0.m3.value28 = 0; D_0.m3.value2A = 0; D_0.m3.value2C = 0; D_0.m3.chainType = 0; D_0.m3.chain = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[1]; o101OrderCounter = ownerIndex + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0x4E; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x92, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m3.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m3.chain; D_0.m3.chain = &D_340[o101Node32Counter_o101Reloc].m1; D_0.m3.chainType = 2; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m3.width44 = 0x18; D_0.m3.height48 = 0x14; D_0.m3.mode40 = 0; D_0.m3.x42 = 0x20; D_0.m3.color4E = 0xFF; D_0.m3.color4F = 0xFF; D_0.m3.y46 = 0x20; D_0.m3.value4A = 0x100; D_0.m3.value4C = 0xB4; D_0.m3.data50 = o101LabelPointers[62]; D_0.m3.childType = 0; D_0.m3.child = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[2]; o101OrderCounter = ownerIndex + 1;

#define ADD_IMAGE_NODE(nodeX, nodeY, imageId) \
    D_340[o101Node32Counter_o101Reloc].m1.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m1.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; \
    D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m1.handle = handle; \
    D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m3.childType; \
    D_0.m3.childType = 2; \
    D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m3.child; \
    D_0.m3.child = &D_340[o101Node32Counter_o101Reloc].m1; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

    if (((D_800D3128 << 5) >> 28) & 1) {
        ADD_IMAGE_NODE(0x98, 0x2E, 0x97);
    } else {
        ADD_IMAGE_NODE(0x98, 0x2E, 0x98);
    }
    if (((D_800D3128 << 5) >> 28) & 2) {
        ADD_IMAGE_NODE(0xDA, 0x2E, 0x99);
    } else {
        ADD_IMAGE_NODE(0xDA, 0x2E, 0x9A);
    }
    if (((D_800D3128 << 5) >> 28) & 4) {
        ADD_IMAGE_NODE(0x98, 0x70, 0x9D);
    } else {
        ADD_IMAGE_NODE(0x98, 0x70, 0x9E);
    }
    if (((D_800D3128 << 5) >> 28) & 8) {
        ADD_IMAGE_NODE(0xDA, 0x70, 0x9B);
    } else {
        ADD_IMAGE_NODE(0xDA, 0x70, 0x9C);
    }

#undef ADD_IMAGE_NODE

#define ADD_TEXT_ROW(field, rowY) \
    D_540[o101TextNodeCount].m1.x = 0x80; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(field); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = (field); \
    D_540[o101TextNodeCount].m1.previousType = D_0.m3.childType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m3.child; \
    D_0.m3.childType = 3; \
    D_0.m3.child = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(o101LabelPointers[63], 0x92);
    ADD_TEXT_ROW(o101LabelPointers[64], 0x9C);
    ADD_TEXT_ROW(o101LabelPointers[65], 0xA6);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence2608Events);
}


/* ---- func_overlay_101_F0008128_18E3948 (+0x8128) ---- */


/* Ownership: the shared builder BSS (+0x0..+0xFD0) is defined by the F571C
 * TU; this consumer uses that owner for the root and node pools. */
/* No local holds an element address or an element index. All six store
 * groups -- the chain node, the eight image nodes and the three text rows --
 * are spelled through the array subscript of the counter global itself.
 *
 * A uopt live range is formed per IR name (L131), so `&D_340[D_1CC].m1` written
 * on both sides of a call is ONE range whose hull spans the call, and a
 * pointer or index LOCAL is a symbol, which is coloured from the procedure's
 * table or given a stack home and is never a ring temporary.
 * Writing `D_340[D_1CC].m1.field` gives, per element:
 *   - one range for the address expression, pre-call and post-call, so both
 *     occurrences take the one caller-saved colour the shipped code uses;
 *   - one range for the counter load, spanning all three rows, which takes
 *     the callee-saved register;
 *   - and the pre-call read of the counter lands in a ring temporary instead
 *     of a coloured symbol, which is the ring draw (L129) the shipped code
 *     makes. With index locals the ring runs one FIFO position behind from
 *     the head of the text region onward.
 *
 * Two statement orders are specific to this shape (L146; L59: each group is
 * one physical line, so as1's `lineno` tie is retired and the raw ready-list
 * order supplies the reversal):
 *   - the image node's post-call group stores the handle FIRST, ahead of
 *     the two old-link reads;
 *   - the second root header's nine geometry stores are width, height, mode,
 *     x, colour, colour, y, then the two values.
 *
 * All four siblings in this cluster share this shape. */
void func_overlay_101_F0008128_18E3948(void) {
    void *handle;
    s32 length;
    s32 ownerIndex;

    D_0.m4.kind = 4; D_0.m4.width2E = 0x140; D_0.m4.height30 = 0xF0; D_0.m4.asset34 = o101WindowLabel07; D_0.m4.color32 = 0xFF; D_0.m4.color33 = 0xFF; D_0.m4.value26 = 0; D_0.m4.value28 = 0; D_0.m4.value2A = 0; D_0.m4.value2C = 0; D_0.m4.chainType = 0; D_0.m4.chain = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[1]; o101OrderCounter = ownerIndex + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x93, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m4.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m4.chain; D_0.m4.chain = &D_340[o101Node32Counter_o101Reloc].m1; D_0.m4.chainType = 2; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m4.width44 = 0x18; D_0.m4.height48 = 0x14; D_0.m4.mode40 = 0; D_0.m4.x42 = 0x20; D_0.m4.color4E = 0xFF; D_0.m4.color4F = 0xFF; D_0.m4.y46 = 0x20; D_0.m4.value4A = 0x100; D_0.m4.value4C = 0xB4; D_0.m4.data50 = o101LabelPointers[62]; D_0.m4.childType = 0; D_0.m4.child = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[2]; o101OrderCounter = ownerIndex + 1;

#define ADD_IMAGE_NODE(nodeX, nodeY, imageId) \
    D_340[o101Node32Counter_o101Reloc].m1.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m1.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; \
    D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m1.handle = handle; \
    D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m4.childType; \
    D_0.m4.childType = 2; \
    D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m4.child; \
    D_0.m4.child = &D_340[o101Node32Counter_o101Reloc].m1; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

    if (((D_800D3128 << 5) >> 28) & 1) {
        ADD_IMAGE_NODE(0x26, 0x2E, 0x97);
    } else {
        ADD_IMAGE_NODE(0x26, 0x2E, 0x98);
    }
    if (((D_800D3128 << 5) >> 28) & 2) {
        ADD_IMAGE_NODE(0x68, 0x2E, 0x99);
    } else {
        ADD_IMAGE_NODE(0x68, 0x2E, 0x9A);
    }
    if (((D_800D3128 << 5) >> 28) & 4) {
        ADD_IMAGE_NODE(0x26, 0x70, 0x9D);
    } else {
        ADD_IMAGE_NODE(0x26, 0x70, 0x9E);
    }
    if (((D_800D3128 << 5) >> 28) & 8) {
        ADD_IMAGE_NODE(0x68, 0x70, 0x9B);
    } else {
        ADD_IMAGE_NODE(0x68, 0x70, 0x9C);
    }

#undef ADD_IMAGE_NODE

#define ADD_TEXT_ROW(field, rowY) \
    D_540[o101TextNodeCount].m1.x = 0x80; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(field); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = (field); \
    D_540[o101TextNodeCount].m1.previousType = D_0.m4.childType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m4.child; \
    D_0.m4.childType = 3; \
    D_0.m4.child = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(o101LabelPointers[66], 0x92);
    ADD_TEXT_ROW(o101LabelPointers[67], 0x9C);
    ADD_TEXT_ROW(o101LabelPointers[68], 0xA6);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence2934Events);
}


/* ---- func_overlay_101_F000895C_18E417C (+0x895C) ---- */


/* Ownership: the shared builder BSS (+0x0..+0xFD0) is defined by the F571C
 * TU; this consumer uses that owner for the root and node pools. */
/* No local holds an element address or an element index. All six store
 * groups -- the chain node, the eight image nodes and the three text rows --
 * are spelled through the array subscript of the counter global itself.
 *
 * A uopt live range is formed per IR name (L131), so `&D_340[D_1CC].m1` written
 * on both sides of a call is ONE range whose hull spans the call, and a
 * pointer or index LOCAL is a symbol, which is coloured from the procedure's
 * table or given a stack home and is never a ring temporary.
 * Writing `D_340[D_1CC].m1.field` gives, per element:
 *   - one range for the address expression, pre-call and post-call, so both
 *     occurrences take the one caller-saved colour the shipped code uses;
 *   - one range for the counter load, spanning all three rows, which takes
 *     the callee-saved register;
 *   - and the pre-call read of the counter lands in a ring temporary instead
 *     of a coloured symbol, which is the ring draw (L129) the shipped code
 *     makes. With index locals the ring runs one FIFO position behind from
 *     the head of the text region onward.
 *
 * Two statement orders are specific to this shape (L146; L59: each group is
 * one physical line, so as1's `lineno` tie is retired and the raw ready-list
 * order supplies the reversal):
 *   - the image node's post-call group stores the handle FIRST, ahead of
 *     the two old-link reads;
 *   - the second root header's nine geometry stores are width, height, mode,
 *     x, colour, colour, y, then the two values.
 *
 * All four siblings in this cluster share this shape. */
void func_overlay_101_F000895C_18E417C(void) {
    void *handle;
    s32 length;
    s32 ownerIndex;

    D_0.m5.kind = 4; D_0.m5.width2E = 0x140; D_0.m5.height30 = 0xF0; D_0.m5.asset34 = o101WindowLabel08; D_0.m5.color32 = 0xFF; D_0.m5.color33 = 0xFF; D_0.m5.value26 = 0; D_0.m5.value28 = 0; D_0.m5.value2A = 0; D_0.m5.value2C = 0; D_0.m5.chainType = 0; D_0.m5.chain = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[1]; o101OrderCounter = ownerIndex + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0x4E; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x92, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m5.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m5.chain; D_0.m5.chain = &D_340[o101Node32Counter_o101Reloc].m1; D_0.m5.chainType = 2; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m5.width44 = 0x18; D_0.m5.height48 = 0x14; D_0.m5.mode40 = 0; D_0.m5.x42 = 0x20; D_0.m5.color4E = 0xFF; D_0.m5.color4F = 0xFF; D_0.m5.y46 = 0x20; D_0.m5.value4A = 0x100; D_0.m5.value4C = 0xB4; D_0.m5.data50 = o101LabelPointers[62]; D_0.m5.childType = 0; D_0.m5.child = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[2]; o101OrderCounter = ownerIndex + 1;

#define ADD_IMAGE_NODE(nodeX, nodeY, imageId) \
    D_340[o101Node32Counter_o101Reloc].m1.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m1.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; \
    D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m1.handle = handle; \
    D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m5.childType; \
    D_0.m5.childType = 2; \
    D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m5.child; \
    D_0.m5.child = &D_340[o101Node32Counter_o101Reloc].m1; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

    if (((D_800D3128 << 5) >> 28) & 1) {
        ADD_IMAGE_NODE(0x98, 0x2E, 0x97);
    } else {
        ADD_IMAGE_NODE(0x98, 0x2E, 0x98);
    }
    if (((D_800D3128 << 5) >> 28) & 2) {
        ADD_IMAGE_NODE(0xDA, 0x2E, 0x99);
    } else {
        ADD_IMAGE_NODE(0xDA, 0x2E, 0x9A);
    }
    if (((D_800D3128 << 5) >> 28) & 4) {
        ADD_IMAGE_NODE(0x98, 0x70, 0x9D);
    } else {
        ADD_IMAGE_NODE(0x98, 0x70, 0x9E);
    }
    if (((D_800D3128 << 5) >> 28) & 8) {
        ADD_IMAGE_NODE(0xDA, 0x70, 0x9B);
    } else {
        ADD_IMAGE_NODE(0xDA, 0x70, 0x9C);
    }

#undef ADD_IMAGE_NODE

#define ADD_TEXT_ROW(field, rowY) \
    D_540[o101TextNodeCount].m1.x = 0x80; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(field); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = (field); \
    D_540[o101TextNodeCount].m1.previousType = D_0.m5.childType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m5.child; \
    D_0.m5.childType = 3; \
    D_0.m5.child = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(o101LabelPointers[69], 0x92);
    ADD_TEXT_ROW(o101LabelPointers[70], 0x9C);
    ADD_TEXT_ROW(o101LabelPointers[71], 0xA6);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence2C60Events);
}


/* ---- func_overlay_101_F0009190_18E49B0 (+0x9190) ---- */


/* Ownership: the shared builder BSS (+0x0..+0xFD0) is defined by the F571C
 * TU; this consumer uses that owner for the root and node pools. */
/* No local holds an element address or an element index. All six store
 * groups -- the chain node, the eight image nodes and the three text rows --
 * are spelled through the array subscript of the counter global itself.
 *
 * A uopt live range is formed per IR name (L131), so `&D_340[D_1CC].m1` written
 * on both sides of a call is ONE range whose hull spans the call, and a
 * pointer or index LOCAL is a symbol, which is coloured from the procedure's
 * table or given a stack home and is never a ring temporary.
 * Writing `D_340[D_1CC].m1.field` gives, per element:
 *   - one range for the address expression, pre-call and post-call, so both
 *     occurrences take the one caller-saved colour the shipped code uses;
 *   - one range for the counter load, spanning all three rows, which takes
 *     the callee-saved register;
 *   - and the pre-call read of the counter lands in a ring temporary instead
 *     of a coloured symbol, which is the ring draw (L129) the shipped code
 *     makes. With index locals the ring runs one FIFO position behind from
 *     the head of the text region onward.
 *
 * Two statement orders are specific to this shape (L146; L59: each group is
 * one physical line, so as1's `lineno` tie is retired and the raw ready-list
 * order supplies the reversal):
 *   - the image node's post-call group stores the handle FIRST, ahead of
 *     the two old-link reads;
 *   - the second root header's nine geometry stores are width, height, mode,
 *     x, colour, colour, y, then the two values.
 *
 * All four siblings in this cluster share this shape. */
void func_overlay_101_F0009190_18E49B0(void) {
    void *handle;
    s32 length;
    s32 ownerIndex;

    D_0.m6.kind = 4; D_0.m6.width2E = 0x140; D_0.m6.height30 = 0xF0; D_0.m6.asset34 = o101WindowLabel09; D_0.m6.color32 = 0xFF; D_0.m6.color33 = 0xFF; D_0.m6.value26 = 0; D_0.m6.value28 = 0; D_0.m6.value2A = 0; D_0.m6.value2C = 0; D_0.m6.chainType = 0; D_0.m6.chain = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[1]; o101OrderCounter = ownerIndex + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m1.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x93, 0); D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m6.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m6.chain; D_0.m6.chain = &D_340[o101Node32Counter_o101Reloc].m1; D_0.m6.chainType = 2; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m6.width44 = 0x18; D_0.m6.height48 = 0x14; D_0.m6.mode40 = 0; D_0.m6.x42 = 0x20; D_0.m6.color4E = 0xFF; D_0.m6.color4F = 0xFF; D_0.m6.y46 = 0x20; D_0.m6.value4A = 0x100; D_0.m6.value4C = 0xB4; D_0.m6.data50 = o101LabelPointers[62]; D_0.m6.childType = 0; D_0.m6.child = 0; ownerIndex = o101OrderCounter; gOverlay101Order[ownerIndex].m2 = &D_0.el[2]; o101OrderCounter = ownerIndex + 1;

#define ADD_IMAGE_NODE(nodeX, nodeY, imageId) \
    D_340[o101Node32Counter_o101Reloc].m1.x = (nodeX); \
    D_340[o101Node32Counter_o101Reloc].m1.y = (nodeY); \
    D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; \
    D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; \
    D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; \
    D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; \
    handle = texLoadSprite((imageId), 0); \
    D_340[o101Node32Counter_o101Reloc].m1.handle = handle; \
    D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m6.childType; \
    D_0.m6.childType = 2; \
    D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m6.child; \
    D_0.m6.child = &D_340[o101Node32Counter_o101Reloc].m1; \
    o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1

    if (((D_800D3128 << 5) >> 28) & 1) {
        ADD_IMAGE_NODE(0x26, 0x2E, 0x97);
    } else {
        ADD_IMAGE_NODE(0x26, 0x2E, 0x98);
    }
    if (((D_800D3128 << 5) >> 28) & 2) {
        ADD_IMAGE_NODE(0x68, 0x2E, 0x99);
    } else {
        ADD_IMAGE_NODE(0x68, 0x2E, 0x9A);
    }
    if (((D_800D3128 << 5) >> 28) & 4) {
        ADD_IMAGE_NODE(0x26, 0x70, 0x9D);
    } else {
        ADD_IMAGE_NODE(0x26, 0x70, 0x9E);
    }
    if (((D_800D3128 << 5) >> 28) & 8) {
        ADD_IMAGE_NODE(0x68, 0x70, 0x9B);
    } else {
        ADD_IMAGE_NODE(0x68, 0x70, 0x9C);
    }

#undef ADD_IMAGE_NODE

#define ADD_TEXT_ROW(field, rowY) \
    D_540[o101TextNodeCount].m1.x = 0x80; \
    D_540[o101TextNodeCount].m1.y = (rowY); \
    length = overlay101ByteLength(field); \
    D_540[o101TextNodeCount].m1.length = (u8)length; \
    D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); \
    D_540[o101TextNodeCount].m1.mode = 2; \
    D_540[o101TextNodeCount].m1.color0 = 0; \
    D_540[o101TextNodeCount].m1.color1 = 0; \
    D_540[o101TextNodeCount].m1.color2 = 0; \
    D_540[o101TextNodeCount].m1.color3 = 0; \
    D_540[o101TextNodeCount].m1.kind = 4; \
    D_540[o101TextNodeCount].m1.text = (field); \
    D_540[o101TextNodeCount].m1.previousType = D_0.m6.childType; \
    D_540[o101TextNodeCount].m1.previous = D_0.m6.child; \
    D_0.m6.childType = 3; \
    D_0.m6.child = &D_540[o101TextNodeCount].m1; \
    o101TextNodeCount = o101TextNodeCount + 1

    ADD_TEXT_ROW(o101LabelPointers[72], 0x92);
    ADD_TEXT_ROW(o101LabelPointers[73], 0x9C);
    ADD_TEXT_ROW(o101LabelPointers[74], 0xA6);

#undef ADD_TEXT_ROW

    overlay101Reset(o101Sequence2F8CEvents);
}


/* ---- overlay101BuildPresentationA (+0x99C4) ---- */
#define D_0 D_0.m7

/* Every call but the byte-length one is a SYMBOL relocation record, so
 * each callee is a placeholder. The sprite creator is the resident routine
 * the tail builders (overlay101TailA6BC/AB4C/C6E8) call with two arguments,
 * the compact creator the one overlay101TailC6E8 calls with (key, node),
 * and the closing call is overlay101Reset (overlay 101 +0x1BB4) with one
 * argument; the a1-a3 the shipped calls carry are leftovers. */

/* The body has the tail builders' form, decoded from the relocation table:
 * one symbol per object, one-name counter subscripts with each creator result
 * stored straight into its node, the calls at their real arities, and the
 * opacity read back from the stored length. overlay101Reset takes one
 * argument; the a1-a3 values at that call are left over from earlier calls.
 * The four presentation builders are one function with different constants.
 * The second root header stores data, childType, child, and node 24 stores
 * childType before child. */
void overlay101BuildPresentationA(void) {
    D_0.kind = 4; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel10; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m3.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m3.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m3.value10 = 0; D_340[o101Node32Counter_o101Reloc].m3.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m3.color13 = 0; D_340[o101Node32Counter_o101Reloc].m3.value18 = 0; D_340[o101Node32Counter_o101Reloc].m3.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m3.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m3.handle = texLoadSprite(0x91, NULL); D_340[o101Node32Counter_o101Reloc].m3.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m3.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m3; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.y46 = 0x50; D_0.value4A = 0xA0; D_0.value4C = 0xAE; D_0.width44 = 0x18; D_0.height48 = 0x18; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.data50 = o101LabelPointers[75]; D_0.childType = 0; D_0.child = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 0x10; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0x16; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = func_80036DD0(0x15, &gOverlay101Resources20[o101Node20Counter_o101Reloc]); gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.child; D_0.childType = 1; D_0.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_540[o101TextNodeCount].m3.x = 0x50; D_540[o101TextNodeCount].m3.y = 0x9C; D_540[o101TextNodeCount].m3.length = overlay101ByteLength(o101LabelPointers[76]); D_540[o101TextNodeCount].m3.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m3.length * (f32)(s32)1); D_540[o101TextNodeCount].m3.mode = 2; D_540[o101TextNodeCount].m3.color0 = 0xFF; D_540[o101TextNodeCount].m3.color1 = 0xC0; D_540[o101TextNodeCount].m3.color2 = 0xC0; D_540[o101TextNodeCount].m3.color3 = 0xFF; D_540[o101TextNodeCount].m3.kind = 4; D_540[o101TextNodeCount].m3.text = o101LabelPointers[76]; D_540[o101TextNodeCount].m3.previousType = D_0.childType; D_540[o101TextNodeCount].m3.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m3; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101PresentationAEvents);
}
#undef D_0

/* ---- overlay101BuildPresentationB (+0x9D04) ---- */
#define D_0 D_0.m8

/* Every call but the byte-length one is a SYMBOL relocation record, so
 * each callee is a placeholder. The sprite creator is the resident routine
 * the tail builders (overlay101TailA6BC/AB4C/C6E8) call with two arguments,
 * the compact creator the one overlay101TailC6E8 calls with (key, node),
 * and the closing call is overlay101Reset (overlay 101 +0x1BB4) with one
 * argument; the a1-a3 the shipped calls carry are leftovers. */

/* The body has the tail builders' form, decoded from the relocation table:
 * one symbol per object, one-name counter subscripts with each creator result
 * stored straight into its node, the calls at their real arities, and the
 * opacity read back from the stored length. overlay101Reset takes one
 * argument; the a1-a3 values at that call are left over from earlier calls.
 * The four presentation builders are one function with different constants.
 * The second root header stores data, childType, child, and node 24 stores
 * childType before child. */
void overlay101BuildPresentationB(void) {
    D_0.kind = 4; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel11; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m4.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m4.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m4.value10 = 0; D_340[o101Node32Counter_o101Reloc].m4.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m4.color13 = 0; D_340[o101Node32Counter_o101Reloc].m4.value18 = 0; D_340[o101Node32Counter_o101Reloc].m4.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m4.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m4.handle = texLoadSprite(0x91, NULL); D_340[o101Node32Counter_o101Reloc].m4.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m4.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m4; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.y46 = 0x50; D_0.value4A = 0xA0; D_0.value4C = 0xAE; D_0.width44 = 0x18; D_0.height48 = 0x18; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.data50 = o101LabelPointers[77]; D_0.childType = 0; D_0.child = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 0x10; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0x16; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = func_80036DD0(0x16, &gOverlay101Resources20[o101Node20Counter_o101Reloc]); gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.child; D_0.childType = 1; D_0.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_540[o101TextNodeCount].m4.x = 0x50; D_540[o101TextNodeCount].m4.y = 0x9C; D_540[o101TextNodeCount].m4.length = overlay101ByteLength(o101LabelPointers[78]); D_540[o101TextNodeCount].m4.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m4.length * (f32)(s32)1); D_540[o101TextNodeCount].m4.mode = 2; D_540[o101TextNodeCount].m4.color0 = 0xC0; D_540[o101TextNodeCount].m4.color1 = 0xFF; D_540[o101TextNodeCount].m4.color2 = 0xC0; D_540[o101TextNodeCount].m4.color3 = 0xFF; D_540[o101TextNodeCount].m4.kind = 4; D_540[o101TextNodeCount].m4.text = o101LabelPointers[78]; D_540[o101TextNodeCount].m4.previousType = D_0.childType; D_540[o101TextNodeCount].m4.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m4; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101PresentationBEvents);
}
#undef D_0

/* ---- overlay101BuildPresentationC (+0xA044) ---- */
#define D_0 D_0.m9

/* Every call but the byte-length one is a SYMBOL relocation record, so
 * each callee is a placeholder. The sprite creator is the resident routine
 * the tail builders (overlay101TailA6BC/AB4C/C6E8) call with two arguments,
 * the compact creator the one overlay101TailC6E8 calls with (key, node),
 * and the closing call is overlay101Reset (overlay 101 +0x1BB4) with one
 * argument; the a1-a3 the shipped calls carry are leftovers. */

/* The body has the tail builders' form, decoded from the relocation table:
 * one symbol per object, one-name counter subscripts with each creator result
 * stored straight into its node, the calls at their real arities, and the
 * opacity read back from the stored length. overlay101Reset takes one
 * argument; the a1-a3 values at that call are left over from earlier calls.
 * The four presentation builders are one function with different constants.
 * The second root header stores data, childType, child, and node 24 stores
 * childType before child. */
void overlay101BuildPresentationC(void) {
    D_0.kind = 4; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel12; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m5.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m5.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m5.value10 = 0; D_340[o101Node32Counter_o101Reloc].m5.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m5.color13 = 0; D_340[o101Node32Counter_o101Reloc].m5.value18 = 0; D_340[o101Node32Counter_o101Reloc].m5.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m5.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m5.handle = texLoadSprite(0x91, NULL); D_340[o101Node32Counter_o101Reloc].m5.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m5.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m5; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.y46 = 0x50; D_0.value4A = 0xA0; D_0.value4C = 0xAE; D_0.width44 = 0x18; D_0.height48 = 0x18; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.data50 = o101LabelPointers[79]; D_0.childType = 0; D_0.child = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 0x10; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0x16; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = func_80036DD0(0x17, &gOverlay101Resources20[o101Node20Counter_o101Reloc]); gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.child; D_0.childType = 1; D_0.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_540[o101TextNodeCount].m5.x = 0x50; D_540[o101TextNodeCount].m5.y = 0x9C; D_540[o101TextNodeCount].m5.length = overlay101ByteLength(o101LabelPointers[80]); D_540[o101TextNodeCount].m5.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m5.length * (f32)(s32)1); D_540[o101TextNodeCount].m5.mode = 2; D_540[o101TextNodeCount].m5.color0 = 0xC0; D_540[o101TextNodeCount].m5.color1 = 0xC0; D_540[o101TextNodeCount].m5.color2 = 0xFF; D_540[o101TextNodeCount].m5.color3 = 0xFF; D_540[o101TextNodeCount].m5.kind = 4; D_540[o101TextNodeCount].m5.text = o101LabelPointers[80]; D_540[o101TextNodeCount].m5.previousType = D_0.childType; D_540[o101TextNodeCount].m5.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m5; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101PresentationCEvents);
}
#undef D_0

/* ---- overlay101BuildPresentationD (+0xA384) ---- */
#define D_0 D_0.m10

/* Every call but the byte-length one is a SYMBOL relocation record, so
 * each callee is a placeholder. The sprite creator is the resident routine
 * the tail builders (overlay101TailA6BC/AB4C/C6E8) call with two arguments,
 * the compact creator the one overlay101TailC6E8 calls with (key, node),
 * and the closing call is overlay101Reset (overlay 101 +0x1BB4) with one
 * argument; the a1-a3 the shipped calls carry are leftovers. */

/* The body has the tail builders' form, decoded from the relocation table:
 * one symbol per object, one-name counter subscripts with each creator result
 * stored straight into its node, the calls at their real arities, and the
 * opacity read back from the stored length. overlay101Reset takes one
 * argument; the a1-a3 values at that call are left over from earlier calls.
 * The four presentation builders are one function with different constants.
 * The second root header stores data, childType, child, and node 24 stores
 * childType before child. */
void overlay101BuildPresentationD(void) {
    D_0.kind = 4; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel13; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m6.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m6.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m6.value10 = 0; D_340[o101Node32Counter_o101Reloc].m6.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m6.color13 = 0; D_340[o101Node32Counter_o101Reloc].m6.value18 = 0; D_340[o101Node32Counter_o101Reloc].m6.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m6.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m6.handle = texLoadSprite(0x91, NULL); D_340[o101Node32Counter_o101Reloc].m6.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m6.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m6; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.y46 = 0x50; D_0.value4A = 0xA0; D_0.value4C = 0xAE; D_0.width44 = 0x18; D_0.height48 = 0x18; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.data50 = o101LabelPointers[81]; D_0.childType = 0; D_0.child = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 0x10; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0x16; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = func_80036DD0(0x18, &gOverlay101Resources20[o101Node20Counter_o101Reloc]); gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.childType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.child; D_0.childType = 1; D_0.child = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

    D_540[o101TextNodeCount].m6.x = 0x50; D_540[o101TextNodeCount].m6.y = 0x9C; D_540[o101TextNodeCount].m6.length = overlay101ByteLength(o101LabelPointers[82]); D_540[o101TextNodeCount].m6.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m6.length * (f32)(s32)1); D_540[o101TextNodeCount].m6.mode = 2; D_540[o101TextNodeCount].m6.color0 = 0xFF; D_540[o101TextNodeCount].m6.color1 = 0xFF; D_540[o101TextNodeCount].m6.color2 = 0; D_540[o101TextNodeCount].m6.color3 = 0xFF; D_540[o101TextNodeCount].m6.kind = 4; D_540[o101TextNodeCount].m6.text = o101LabelPointers[82]; D_540[o101TextNodeCount].m6.previousType = D_0.childType; D_540[o101TextNodeCount].m6.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m6; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101PresentationDEvents);
}
#undef D_0

/* ---- overlay101TailA6BC (+0xA6BC) ---- */
#define D_0 D_0.m11
/* All three sprite nodes are created by one resident routine (one SYMBOL
 * target in the relocation table, the same one overlay101TailAB4C calls),
 * and it takes two arguments: the a2 the shipped calls carry is the node
 * count's leftover register, not an argument. The finalizer is a
 * same-module SYMBOL record, so it is a placeholder too. */

/* This has the shape of its sibling func_overlay_101_F000AB4C_18E636C: the
 * creator is called with its real two arguments, and the function takes
 * only `base` (the a2 value at the call is left over). The root header
 * stores kind, width2E, height30. There is no handle or length local: the
 * creator result is stored straight into the node and the opacity reads the
 * stored length back. Each declared local would hold a frame cell above the
 * base + 0xA2 spill; without them the frame is 0x38. */
void overlay101TailA6BC(s32 base) {
    D_0.kind = 4; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel14; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m7.x = 0xA0; D_340[o101Node32Counter_o101Reloc].m7.y = 0x78; D_340[o101Node32Counter_o101Reloc].m7.value10 = 0xE38; D_340[o101Node32Counter_o101Reloc].m7.color12 = 0; D_340[o101Node32Counter_o101Reloc].m7.color13 = 0; D_340[o101Node32Counter_o101Reloc].m7.value18 = 0; D_340[o101Node32Counter_o101Reloc].m7.scale = 5.0f; D_340[o101Node32Counter_o101Reloc].m7.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m7.handle = texLoadSprite(base + 0xA2, NULL); D_340[o101Node32Counter_o101Reloc].m7.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m7.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m7; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_340[o101Node32Counter_o101Reloc].m7.x = 0xA0; D_340[o101Node32Counter_o101Reloc].m7.y = 0x78; D_340[o101Node32Counter_o101Reloc].m7.value10 = 0x71C; D_340[o101Node32Counter_o101Reloc].m7.color12 = 0; D_340[o101Node32Counter_o101Reloc].m7.color13 = 0; D_340[o101Node32Counter_o101Reloc].m7.value18 = 0; D_340[o101Node32Counter_o101Reloc].m7.scale = 5.0f; D_340[o101Node32Counter_o101Reloc].m7.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m7.handle = texLoadSprite(base + 0xA2, NULL); D_340[o101Node32Counter_o101Reloc].m7.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m7.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m7; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_340[o101Node32Counter_o101Reloc].m7.x = 0xA0; D_340[o101Node32Counter_o101Reloc].m7.y = 0x78; D_340[o101Node32Counter_o101Reloc].m7.value10 = 0; D_340[o101Node32Counter_o101Reloc].m7.color12 = 0; D_340[o101Node32Counter_o101Reloc].m7.color13 = 0; D_340[o101Node32Counter_o101Reloc].m7.value18 = 0; D_340[o101Node32Counter_o101Reloc].m7.scale = 5.0f; D_340[o101Node32Counter_o101Reloc].m7.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m7.handle = texLoadSprite(base + 0xA2, NULL); D_340[o101Node32Counter_o101Reloc].m7.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m7.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m7; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.y46 = 0x3C; D_0.height48 = 0x50; D_0.value4A = 0xC8; D_0.value4C = 0x2A; D_0.width44 = 0x18; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.childType = 0; D_0.child = NULL; D_0.data50 = o101LabelPointers[83]; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    D_540[o101TextNodeCount].m7.x = 0x64; D_540[o101TextNodeCount].m7.y = 0x10; D_540[o101TextNodeCount].m7.length = overlay101ByteLength(o101LabelPointers[84]); D_540[o101TextNodeCount].m7.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m7.length * (f32)(s32)1); D_540[o101TextNodeCount].m7.mode = 2; D_540[o101TextNodeCount].m7.color0 = 0xFF; D_540[o101TextNodeCount].m7.color1 = 0xFF; D_540[o101TextNodeCount].m7.color2 = 0xFF; D_540[o101TextNodeCount].m7.color3 = 0xFF; D_540[o101TextNodeCount].m7.kind = 4; D_540[o101TextNodeCount].m7.text = o101LabelPointers[84]; D_540[o101TextNodeCount].m7.previousType = D_0.childType; D_540[o101TextNodeCount].m7.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m7; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m7.x = 0x64; D_540[o101TextNodeCount].m7.y = 0x1A; D_540[o101TextNodeCount].m7.length = overlay101ByteLength(o101LabelPointers[85]); D_540[o101TextNodeCount].m7.opacity = (s8)(s32)((f32)(u32)D_540[o101TextNodeCount].m7.length * (f32)(s32)1); D_540[o101TextNodeCount].m7.mode = 2; D_540[o101TextNodeCount].m7.color0 = 0xFF; D_540[o101TextNodeCount].m7.color1 = 0xFF; D_540[o101TextNodeCount].m7.color2 = 0xFF; D_540[o101TextNodeCount].m7.color3 = 0xFF; D_540[o101TextNodeCount].m7.kind = 4; D_540[o101TextNodeCount].m7.text = o101LabelPointers[85]; D_540[o101TextNodeCount].m7.previousType = D_0.childType; D_540[o101TextNodeCount].m7.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m7; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101TailA6BCEvents);
}
#undef D_0

/* ---- overlay101TailAB4C (+0xAB4C) ---- */
#define D_0 D_0.m12

/* All three sprite nodes are created by the same resident routine (one
 * SYMBOL target in the relocation table), and it takes two arguments: the
 * third register the shipped calls carry is a leftover, not an argument. */

/* One-name counter subscripts (L145/L131). The creator is called with its
 * real two arguments (the a2 value at the call is left over). value14 = 0.0f
 * on all three sprite nodes is ONE pool web, with only the scales split by
 * spelling (L103). The root header stores kind before width2E, and nodes 2
 * and 3 store value14 before value18. */
void func_overlay_101_F000AB4C_18E636C(void) {
    void *handle;
    u8 length;

    D_0.height30 = 0xF0; D_0.kind = 4; D_0.width2E = 0x140; D_0.asset34 = o101WindowLabel15; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m8.x = 0xF0; D_340[o101Node32Counter_o101Reloc].m8.y = 0x154; D_340[o101Node32Counter_o101Reloc].m8.value10 = 0; D_340[o101Node32Counter_o101Reloc].m8.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m8.color13 = 0; D_340[o101Node32Counter_o101Reloc].m8.value18 = 0; D_340[o101Node32Counter_o101Reloc].m8.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m8.value14 = 0.0f; handle = texLoadSprite(0x91, NULL); D_340[o101Node32Counter_o101Reloc].m8.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m8.previous = D_0.chain; D_340[o101Node32Counter_o101Reloc].m8.handle = handle; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m8; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_340[o101Node32Counter_o101Reloc].m8.x = 0x8C; D_340[o101Node32Counter_o101Reloc].m8.y = 0x88; D_340[o101Node32Counter_o101Reloc].m8.value10 = 0; D_340[o101Node32Counter_o101Reloc].m8.color12 = 0; D_340[o101Node32Counter_o101Reloc].m8.color13 = 0; D_340[o101Node32Counter_o101Reloc].m8.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m8.value18 = 0; D_340[o101Node32Counter_o101Reloc].m8.scale = 0.00f; handle = texLoadSprite(0xA8, NULL); D_340[o101Node32Counter_o101Reloc].m8.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m8.previous = D_0.chain; D_340[o101Node32Counter_o101Reloc].m8.handle = handle; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m8; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_340[o101Node32Counter_o101Reloc].m8.x = 0xB4; D_340[o101Node32Counter_o101Reloc].m8.y = 0x88; D_340[o101Node32Counter_o101Reloc].m8.value10 = 0; D_340[o101Node32Counter_o101Reloc].m8.color12 = 0; D_340[o101Node32Counter_o101Reloc].m8.color13 = 0; D_340[o101Node32Counter_o101Reloc].m8.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m8.value18 = 0; D_340[o101Node32Counter_o101Reloc].m8.scale = 0.000f; handle = texLoadSprite(0xA8, NULL); D_340[o101Node32Counter_o101Reloc].m8.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m8.previous = D_0.chain; D_340[o101Node32Counter_o101Reloc].m8.handle = handle; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m8; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.x42 = 0x20; D_0.width44 = 0x18; D_0.y46 = 0x28; D_0.height48 = 0x18; D_0.value4A = 0xF0; D_0.value4C = 0xAA; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.childType = 0; D_0.child = NULL; D_0.data50 = o101LabelPointers[86]; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x10; length = overlay101ByteLength(o101LabelPointers[87]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0x80; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[87]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x1E; length = overlay101ByteLength(o101LabelPointers[88]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[88]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x28; length = overlay101ByteLength(o101LabelPointers[89]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[89]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x36; length = overlay101ByteLength(o101LabelPointers[90]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[90]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x40; length = overlay101ByteLength(o101LabelPointers[91]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[91]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x4A; length = overlay101ByteLength(o101LabelPointers[92]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[92]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x54; length = overlay101ByteLength(o101LabelPointers[93]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[93]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x84; length = overlay101ByteLength(o101LabelPointers[94]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[94]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x8E; length = overlay101ByteLength(o101LabelPointers[95]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[95]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m8.x = 0x78; D_540[o101TextNodeCount].m8.y = 0x98; length = overlay101ByteLength(o101LabelPointers[96]); D_540[o101TextNodeCount].m8.length = (u8)length; D_540[o101TextNodeCount].m8.opacity = (s8)(s32)((f32)(u32)length * (f32)(s32)1); D_540[o101TextNodeCount].m8.mode = 2; D_540[o101TextNodeCount].m8.color0 = 0xFF; D_540[o101TextNodeCount].m8.color1 = 0xFF; D_540[o101TextNodeCount].m8.color2 = 0; D_540[o101TextNodeCount].m8.color3 = 0; D_540[o101TextNodeCount].m8.kind = 4; D_540[o101TextNodeCount].m8.text = o101LabelPointers[96]; D_540[o101TextNodeCount].m8.previousType = D_0.childType; D_540[o101TextNodeCount].m8.previous = D_0.child; D_0.childType = 3; D_0.child = &D_540[o101TextNodeCount].m8; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101TailAB4CEvents);
}
#undef D_0

/* ---- overlay101TailB544 (+0xB544) ---- */


/* Ownership: the shared builder BSS (+0x0..+0xFD0) is defined by the F571C TU;
 * this consumer uses that owner for the root and node pools. */
/* L145 -- no local holds an element address or an element index; every store
 *   is spelled through the array subscript of the counter global itself. A
 *   uopt live range is formed per IR name (L131), so the subscript written on
 *   both sides of the call is ONE range spanning it, and both occurrences take
 *   the caller-saved colour the shipped code uses; the counter read becomes
 *   its own range on the callee-saved register; and the pre-call read lands
 *   in a ring temporary, which a local can never be (L130). The bump sits at
 *   the end of its group, since the stores read the counter rather than a
 *   captured address.
 * L146 -- statement orders are specific to this shape. All four text rows and
 *   both root headers take the declared field order, one physical line each.
 *   The one order that differs from the declaration is in the sprite node,
 *   where color13 precedes value18 (2 words otherwise). */
void func_overlay_101_F000B544_18E6D64(void) {
    s32 length;
    void *handle;

    D_0.m13.kind = 4; D_0.m13.value26 = 0; D_0.m13.value28 = 0; D_0.m13.value2A = 0; D_0.m13.color32 = 0xFF; D_0.m13.color33 = 0xFF; D_0.m13.width2E = 0x140; D_0.m13.value2C = 0; D_0.m13.chainType = 0; D_0.m13.height30 = 0xF0; D_0.m13.asset34 = o101WindowLabel16; D_0.m13.chain = 0; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[1]; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m1.x = 0x108; D_340[o101Node32Counter_o101Reloc].m1.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m1.value10 = 0; D_340[o101Node32Counter_o101Reloc].m1.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m1.color13 = 0; D_340[o101Node32Counter_o101Reloc].m1.value18 = 0; D_340[o101Node32Counter_o101Reloc].m1.y = 0x154; D_340[o101Node32Counter_o101Reloc].m1.value14 = 0.0f; handle = texLoadSprite(0x91, 0); D_340[o101Node32Counter_o101Reloc].m1.previousType = D_0.m13.chainType; D_340[o101Node32Counter_o101Reloc].m1.previous = D_0.m13.chain; D_340[o101Node32Counter_o101Reloc].m1.handle = handle; D_0.m13.chainType = 2; D_0.m13.chain = &D_340[o101Node32Counter_o101Reloc].m1; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.m13.x42 = 0x20; D_0.m13.width44 = 0x18; D_0.m13.y46 = 0x1C; D_0.m13.height48 = 0x50; D_0.m13.value4A = 0xD8; D_0.m13.value4C = 0x42; D_0.m13.mode40 = 0; D_0.m13.color4E = 0xFF; D_0.m13.color4F = 0xFF; D_0.m13.childType = 0; D_0.m13.child = 0; D_0.m13.data50 = o101LabelPointers[97]; gOverlay101Order[o101OrderCounter].m2 = &D_0.el[2]; o101OrderCounter = o101OrderCounter + 1;

    D_540[o101TextNodeCount].m1.x = 0x6C; D_540[o101TextNodeCount].m1.y = 0x10; length = overlay101ByteLength(o101LabelPointers[98]); D_540[o101TextNodeCount].m1.length = (u8)length; D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(u32)0); D_540[o101TextNodeCount].m1.mode = 2; D_540[o101TextNodeCount].m1.color0 = 0xFF; D_540[o101TextNodeCount].m1.color1 = 0x80; D_540[o101TextNodeCount].m1.color2 = 0; D_540[o101TextNodeCount].m1.color3 = 0xFF; D_540[o101TextNodeCount].m1.kind = 4; D_540[o101TextNodeCount].m1.text = o101LabelPointers[98]; D_540[o101TextNodeCount].m1.previousType = D_0.m13.childType; D_540[o101TextNodeCount].m1.previous = D_0.m13.child; D_0.m13.childType = 3; D_0.m13.child = &D_540[o101TextNodeCount].m1; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m1.x = 0x6C; D_540[o101TextNodeCount].m1.y = 0x1E; length = overlay101ByteLength(o101LabelPointers[99]); D_540[o101TextNodeCount].m1.length = (u8)length; D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(u32)0); D_540[o101TextNodeCount].m1.mode = 2; D_540[o101TextNodeCount].m1.color0 = 0xFF; D_540[o101TextNodeCount].m1.color1 = 0xFF; D_540[o101TextNodeCount].m1.color2 = 0; D_540[o101TextNodeCount].m1.color3 = 0xFF; D_540[o101TextNodeCount].m1.kind = 4; D_540[o101TextNodeCount].m1.text = o101LabelPointers[99]; D_540[o101TextNodeCount].m1.previousType = D_0.m13.childType; D_540[o101TextNodeCount].m1.previous = D_0.m13.child; D_0.m13.childType = 3; D_0.m13.child = &D_540[o101TextNodeCount].m1; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m1.x = 0x6C; D_540[o101TextNodeCount].m1.y = 0x28; length = overlay101ByteLength(o101LabelPointers[100]); D_540[o101TextNodeCount].m1.length = (u8)length; D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(u32)0); D_540[o101TextNodeCount].m1.mode = 2; D_540[o101TextNodeCount].m1.color0 = 0xFF; D_540[o101TextNodeCount].m1.color1 = 0xFF; D_540[o101TextNodeCount].m1.color2 = 0; D_540[o101TextNodeCount].m1.color3 = 0xFF; D_540[o101TextNodeCount].m1.kind = 4; D_540[o101TextNodeCount].m1.text = o101LabelPointers[100]; D_540[o101TextNodeCount].m1.previousType = D_0.m13.childType; D_540[o101TextNodeCount].m1.previous = D_0.m13.child; D_0.m13.childType = 3; D_0.m13.child = &D_540[o101TextNodeCount].m1; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m1.x = 0x6C; D_540[o101TextNodeCount].m1.y = 0x32; length = overlay101ByteLength(o101LabelPointers[101]); D_540[o101TextNodeCount].m1.length = (u8)length; D_540[o101TextNodeCount].m1.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(u32)0); D_540[o101TextNodeCount].m1.mode = 2; D_540[o101TextNodeCount].m1.color0 = 0xFF; D_540[o101TextNodeCount].m1.color1 = 0xFF; D_540[o101TextNodeCount].m1.color2 = 0; D_540[o101TextNodeCount].m1.color3 = 0xFF; D_540[o101TextNodeCount].m1.kind = 4; D_540[o101TextNodeCount].m1.text = o101LabelPointers[101]; D_540[o101TextNodeCount].m1.previousType = D_0.m13.childType; D_540[o101TextNodeCount].m1.previous = D_0.m13.child; D_0.m13.childType = 3; D_0.m13.child = &D_540[o101TextNodeCount].m1; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101TailB544Events);
}


/* ---- overlay101TailBA34 (+0xBA34) ---- */
#define D_0 D_0.m14

/* The three creator calls and finalizer are packet-local opaque identities. */

/* Exact typed owner for overlay 101 +0xBA34..+0xC144. */
/* Two carrier choices and one constant decide the frame and the first stores.
 * L145, PARTIALLY, and the boundary matters. The sprite nodes and the text rows
 *   spell their stores through the array subscript of the counter global
 *   itself, so the subscript written on both sides of a call is ONE IR name
 *   (L131) and the pre-call read lands in a ring temporary a local can never
 *   be (L130). Their counter has ONE name. The three root headers do not: this
 *   reconstruction models the shipped relocation identity by giving the order
 *   counter two names (gO101TailBA34OrderCountCall0 for the first header,
 *   o101OrderCounter for the others), so the headers keep the `orderIndex`
 *   local; spelling them through the counter directly adds 8 bytes.
 *   THE TEST IS WHETHER BOTH SIDES OF THE CALL CAN BE SPELLED THE SAME.
 * L144 -- there is no `scale` carrier. A `register volatile f32` local pins a
 *   home and re-loads it at every use, adding loads and a whole extra frame
 *   slot. The multiplier is the `(f32)(s32)1` literal written in place, as in
 *   the rest of this overlay's builders, which makes the frame exact.
 * L146 -- the first root header stores kind ahead of width2E. */
void func_overlay_101_F000BA34_18E7254(s32 variant) {
    void *handle;
    s32 length;
    s32 orderIndex;

    orderIndex = gO101TailBA34OrderCountCall0; D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.kind = 4; D_0.asset34 = o101WindowLabel17; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[orderIndex].m2 = &D_0.chainType; gO101TailBA34OrderCountCall0 = orderIndex + 1;

    D_340[o101Node32Counter_o101Reloc].m9.x = 0x4E; D_340[o101Node32Counter_o101Reloc].m9.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m9.value10 = 0; D_340[o101Node32Counter_o101Reloc].m9.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m9.color13 = 0; D_340[o101Node32Counter_o101Reloc].m9.value18 = 0; D_340[o101Node32Counter_o101Reloc].m9.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m9.value14 = 0.0f; handle = texLoadSprite(0x92, NULL, &gO101TailBA34OrderCountCall0); D_340[o101Node32Counter_o101Reloc].m9.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m9.previous = D_0.chain; D_340[o101Node32Counter_o101Reloc].m9.handle = handle; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m9; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    orderIndex = o101OrderCounter; D_0.x42 = 0x20; D_0.width44 = 0x18; D_0.y46 = 0x8C; D_0.height48 = 0x18; D_0.value4A = 0x5B; D_0.value4C = 0x63; D_0.mode40 = 0; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.childType = 0; D_0.child = NULL; D_0.data50 = o101LabelPointers[102]; gOverlay101Order[orderIndex].m2 = &D_0.childType; o101OrderCounter = orderIndex + 1;

    if (variant == 0) {
        D_340[o101Node32Counter_o101Reloc].m9.x = 6; D_340[o101Node32Counter_o101Reloc].m9.y = 12; D_340[o101Node32Counter_o101Reloc].m9.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m9.value10 = 0; D_340[o101Node32Counter_o101Reloc].m9.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m9.color13 = 0; D_340[o101Node32Counter_o101Reloc].m9.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m9.value18 = 0; handle = texLoadSprite(0xA0, NULL, &o101OrderCounter); D_340[o101Node32Counter_o101Reloc].m9.previousType = D_0.childType; D_340[o101Node32Counter_o101Reloc].m9.previous = D_0.child; D_340[o101Node32Counter_o101Reloc].m9.handle = handle; D_0.childType = 2; D_0.child = &D_340[o101Node32Counter_o101Reloc].m9; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;
    } else {
        D_340[o101Node32Counter_o101Reloc].m9.x = 6; D_340[o101Node32Counter_o101Reloc].m9.y = 12; D_340[o101Node32Counter_o101Reloc].m9.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m9.value10 = 0; D_340[o101Node32Counter_o101Reloc].m9.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m9.color13 = 0; D_340[o101Node32Counter_o101Reloc].m9.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m9.value18 = 0; handle = texLoadSprite(0x9F, NULL, &o101OrderCounter); D_340[o101Node32Counter_o101Reloc].m9.previousType = D_0.childType; D_340[o101Node32Counter_o101Reloc].m9.previous = D_0.child; D_340[o101Node32Counter_o101Reloc].m9.handle = handle; D_0.childType = 2; D_0.child = &D_340[o101Node32Counter_o101Reloc].m9; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;
    }

    orderIndex = o101OrderCounter; D_0.x5E = 0x20; D_0.width60 = 0x40; D_0.y62 = 0x5A; D_0.height64 = 0x7E; D_0.value66 = 0xCC; D_0.value68 = 0x4A; D_0.mode5C = 0; D_0.color6A = 0xFF; D_0.color6B = 0xFF; D_0.tertiaryType = 0; D_0.tertiary = NULL; D_0.data6C = o101LabelPointers[33]; gOverlay101Order[orderIndex].m2 = &D_0.tertiaryType; o101OrderCounter = orderIndex + 1;

    D_540[o101TextNodeCount].m9.x = 0x66; D_540[o101TextNodeCount].m9.y = 0x10; length = overlay101ByteLength(o101LabelPointers[103]); D_540[o101TextNodeCount].m9.length = (u8)length; D_540[o101TextNodeCount].m9.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m9.mode = 2; D_540[o101TextNodeCount].m9.color0 = 0; D_540[o101TextNodeCount].m9.color1 = 0; D_540[o101TextNodeCount].m9.color2 = 0; D_540[o101TextNodeCount].m9.color3 = 0; D_540[o101TextNodeCount].m9.kind = 4; D_540[o101TextNodeCount].m9.text = o101LabelPointers[103]; D_540[o101TextNodeCount].m9.previousType = D_0.tertiaryType; D_540[o101TextNodeCount].m9.previous = D_0.tertiary; D_0.tertiaryType = 3; D_0.tertiary = &D_540[o101TextNodeCount].m9; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m9.x = 0x66; D_540[o101TextNodeCount].m9.y = 0x1E; length = overlay101ByteLength(o101LabelPointers[104]); D_540[o101TextNodeCount].m9.length = (u8)length; D_540[o101TextNodeCount].m9.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m9.mode = 2; D_540[o101TextNodeCount].m9.color0 = 0; D_540[o101TextNodeCount].m9.color1 = 0; D_540[o101TextNodeCount].m9.color2 = 0; D_540[o101TextNodeCount].m9.color3 = 0; D_540[o101TextNodeCount].m9.kind = 4; D_540[o101TextNodeCount].m9.text = o101LabelPointers[104]; D_540[o101TextNodeCount].m9.previousType = D_0.tertiaryType; D_540[o101TextNodeCount].m9.previous = D_0.tertiary; D_0.tertiaryType = 3; D_0.tertiary = &D_540[o101TextNodeCount].m9; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m9.x = 0x66; D_540[o101TextNodeCount].m9.y = 0x28; length = overlay101ByteLength(o101LabelPointers[105]); D_540[o101TextNodeCount].m9.length = (u8)length; D_540[o101TextNodeCount].m9.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m9.mode = 2; D_540[o101TextNodeCount].m9.color0 = 0; D_540[o101TextNodeCount].m9.color1 = 0; D_540[o101TextNodeCount].m9.color2 = 0; D_540[o101TextNodeCount].m9.color3 = 0; D_540[o101TextNodeCount].m9.kind = 4; D_540[o101TextNodeCount].m9.text = o101LabelPointers[105]; D_540[o101TextNodeCount].m9.previousType = D_0.tertiaryType; D_540[o101TextNodeCount].m9.previous = D_0.tertiary; D_0.tertiaryType = 3; D_0.tertiary = &D_540[o101TextNodeCount].m9; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m9.x = 0x66; D_540[o101TextNodeCount].m9.y = 0x32; length = overlay101ByteLength(o101LabelPointers[106]); D_540[o101TextNodeCount].m9.length = (u8)length; D_540[o101TextNodeCount].m9.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m9.mode = 2; D_540[o101TextNodeCount].m9.color0 = 0; D_540[o101TextNodeCount].m9.color1 = 0; D_540[o101TextNodeCount].m9.color2 = 0; D_540[o101TextNodeCount].m9.color3 = 0; D_540[o101TextNodeCount].m9.kind = 4; D_540[o101TextNodeCount].m9.text = o101LabelPointers[106]; D_540[o101TextNodeCount].m9.previousType = D_0.tertiaryType; D_540[o101TextNodeCount].m9.previous = D_0.tertiary; D_0.tertiaryType = 3; D_0.tertiary = &D_540[o101TextNodeCount].m9; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m9.x = 0x66; D_540[o101TextNodeCount].m9.y = 0x3C; length = overlay101ByteLength(o101LabelPointers[107]); D_540[o101TextNodeCount].m9.length = (u8)length; D_540[o101TextNodeCount].m9.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m9.mode = 2; D_540[o101TextNodeCount].m9.color0 = 0; D_540[o101TextNodeCount].m9.color1 = 0; D_540[o101TextNodeCount].m9.color2 = 0; D_540[o101TextNodeCount].m9.color3 = 0; D_540[o101TextNodeCount].m9.kind = 4; D_540[o101TextNodeCount].m9.text = o101LabelPointers[107]; D_540[o101TextNodeCount].m9.previousType = D_0.tertiaryType; D_540[o101TextNodeCount].m9.previous = D_0.tertiary; D_0.tertiaryType = 3; D_0.tertiary = &D_540[o101TextNodeCount].m9; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101TailBA34Events);
}
#undef D_0

/* ---- overlay101TailC144 (+0xC144) ---- */
#define D_0 D_0.m15

/* Mickey-local reconstruction; pinned DKR v77/v80 and JFG scans are negative. */
/* L145 -- no local holds an element address or an element index (no node,
 *   order-index or order-count pointer locals); every store is spelled
 *   through the array subscript of the counter global itself. A uopt live
 *   range is formed per IR name (L131), so the subscript written on both
 *   sides of the call is ONE range spanning it and both occurrences take the
 *   caller-saved colour the shipped code uses; the counter read becomes its
 *   own range on the callee-saved register; and the pre-call read lands in a
 *   ring temporary, which a local can never be, because a local is a symbol
 *   (L130). The counter bump sits at the end of its group, since the stores
 *   read the counter rather than a captured address.
 * L146 -- statement orders are specific to this shape. The text row stores
 *   `mode` first and `text` second, the second root header takes the
 *   declared field order, and every group is one physical line. */
void func_overlay_101_F000C144_18E7964(void) {
    void *handle;
    s32 length;

    D_0.width2E = 0x140; D_0.height30 = 0xF0; D_0.asset34 = o101WindowLabel18; D_0.kind = 4; D_0.color32 = 0xFF; D_0.color33 = 0xFF; D_0.value26 = 0; D_0.value28 = 0; D_0.value2A = 0; D_0.value2C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0.chainType; o101OrderCounter = o101OrderCounter + 1;

    D_340[o101Node32Counter_o101Reloc].m10.x = 0xF2; D_340[o101Node32Counter_o101Reloc].m10.y = 0x14E; D_340[o101Node32Counter_o101Reloc].m10.value10 = 0; D_340[o101Node32Counter_o101Reloc].m10.color12 = 0xFF; D_340[o101Node32Counter_o101Reloc].m10.color13 = 0; D_340[o101Node32Counter_o101Reloc].m10.value18 = 0; D_340[o101Node32Counter_o101Reloc].m10.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m10.value14 = 0.0f; handle = texLoadSprite(0x93, 0); D_340[o101Node32Counter_o101Reloc].m10.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m10.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m10; D_340[o101Node32Counter_o101Reloc].m10.handle = handle; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

    D_0.height48 = 0x51; D_0.value4A = 0xCC; D_0.value4C = 0x4E; D_0.width44 = 0x18; D_0.x42 = 0x20; D_0.y46 = 0x20; D_0.color4E = 0xFF; D_0.color4F = 0xFF; D_0.mode40 = 0; D_0.childType = 0; D_0.child = NULL; D_0.data50 = o101LabelPointers[33]; gOverlay101Order[o101OrderCounter].m2 = &D_0.childType; o101OrderCounter = o101OrderCounter + 1;

    D_540[o101TextNodeCount].m10.x = 0x66; D_540[o101TextNodeCount].m10.y = 0x10; length = overlay101ByteLength(o101LabelPointers[108]); D_540[o101TextNodeCount].m10.length = (u8)length; D_540[o101TextNodeCount].m10.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m10.mode = 2; D_540[o101TextNodeCount].m10.text = o101LabelPointers[108]; D_540[o101TextNodeCount].m10.color0 = 0; D_540[o101TextNodeCount].m10.color1 = 0; D_540[o101TextNodeCount].m10.color2 = 0; D_540[o101TextNodeCount].m10.color3 = 0; D_540[o101TextNodeCount].m10.kind = 4; D_540[o101TextNodeCount].m10.previousType = D_0.childType; D_540[o101TextNodeCount].m10.previous = D_0.child; D_0.child = &D_540[o101TextNodeCount].m10; D_0.childType = 3; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m10.x = 0x66; D_540[o101TextNodeCount].m10.y = 0x1E; length = overlay101ByteLength(o101LabelPointers[109]); D_540[o101TextNodeCount].m10.length = (u8)length; D_540[o101TextNodeCount].m10.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m10.mode = 2; D_540[o101TextNodeCount].m10.text = o101LabelPointers[109]; D_540[o101TextNodeCount].m10.color0 = 0; D_540[o101TextNodeCount].m10.color1 = 0; D_540[o101TextNodeCount].m10.color2 = 0; D_540[o101TextNodeCount].m10.color3 = 0; D_540[o101TextNodeCount].m10.kind = 4; D_540[o101TextNodeCount].m10.previousType = D_0.childType; D_540[o101TextNodeCount].m10.previous = D_0.child; D_0.child = &D_540[o101TextNodeCount].m10; D_0.childType = 3; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m10.x = 0x66; D_540[o101TextNodeCount].m10.y = 0x28; length = overlay101ByteLength(o101LabelPointers[110]); D_540[o101TextNodeCount].m10.length = (u8)length; D_540[o101TextNodeCount].m10.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m10.mode = 2; D_540[o101TextNodeCount].m10.text = o101LabelPointers[110]; D_540[o101TextNodeCount].m10.color0 = 0; D_540[o101TextNodeCount].m10.color1 = 0; D_540[o101TextNodeCount].m10.color2 = 0; D_540[o101TextNodeCount].m10.color3 = 0; D_540[o101TextNodeCount].m10.kind = 4; D_540[o101TextNodeCount].m10.previousType = D_0.childType; D_540[o101TextNodeCount].m10.previous = D_0.child; D_0.child = &D_540[o101TextNodeCount].m10; D_0.childType = 3; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m10.x = 0x66; D_540[o101TextNodeCount].m10.y = 0x36; length = overlay101ByteLength(o101LabelPointers[111]); D_540[o101TextNodeCount].m10.length = (u8)length; D_540[o101TextNodeCount].m10.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m10.mode = 2; D_540[o101TextNodeCount].m10.text = o101LabelPointers[111]; D_540[o101TextNodeCount].m10.color0 = 0; D_540[o101TextNodeCount].m10.color1 = 0; D_540[o101TextNodeCount].m10.color2 = 0; D_540[o101TextNodeCount].m10.color3 = 0; D_540[o101TextNodeCount].m10.kind = 4; D_540[o101TextNodeCount].m10.previousType = D_0.childType; D_540[o101TextNodeCount].m10.previous = D_0.child; D_0.child = &D_540[o101TextNodeCount].m10; D_0.childType = 3; o101TextNodeCount = o101TextNodeCount + 1;

    D_540[o101TextNodeCount].m10.x = 0x66; D_540[o101TextNodeCount].m10.y = 0x40; length = overlay101ByteLength(o101LabelPointers[112]); D_540[o101TextNodeCount].m10.length = (u8)length; D_540[o101TextNodeCount].m10.opacity = (s8)(s32)((f32)(u32)(length & 0xFF) * (f32)(s32)1); D_540[o101TextNodeCount].m10.mode = 2; D_540[o101TextNodeCount].m10.text = o101LabelPointers[112]; D_540[o101TextNodeCount].m10.color0 = 0; D_540[o101TextNodeCount].m10.color1 = 0; D_540[o101TextNodeCount].m10.color2 = 0; D_540[o101TextNodeCount].m10.color3 = 0; D_540[o101TextNodeCount].m10.kind = 4; D_540[o101TextNodeCount].m10.previousType = D_0.childType; D_540[o101TextNodeCount].m10.previous = D_0.child; D_0.child = &D_540[o101TextNodeCount].m10; D_0.childType = 3; o101TextNodeCount = o101TextNodeCount + 1;

    overlay101Reset(o101TailC144Events);
}
#undef D_0

/* ---- overlay101TailC6E8 (+0xC6E8) ---- */
#define D_0 D_0.m16

/* This has the form of its siblings func_overlay_101_F000AB4C_18E636C and
 * overlay101TailA6BC, decoded from the relocation table: the selector is the
 * queue's first byte (one symbol), the queue shift is a plain indexed for
 * loop whose own guard is the second count test, every node row is a
 * one-name counter subscript with the creator result stored straight into
 * the node, and the sprite creators take two arguments (the a2/a3 the
 * shipped calls carry are the root and order-count addresses left over).
 * There is no separate inner count test; it adds 8 bytes. */
void func_overlay_101_F000C6E8_18E7F08(void) {
    u8 selector;
    s32 i;

    if (levelGetNumber() == 0x12) {
        overlay101Reset(NULL);
    } else {
        selector = D_8007BF3C[0];
        if (D_8007BF44 > 0) {
            D_8007BF44--;
            for (i = 0; i < D_8007BF44; i++) {
                D_8007BF3C[i] = D_8007BF3C[i + 1];
            }
        }

        switch (selector) {
            case 0:  func_overlay_101_F0003A58_18DF278(); break;
            case 1:  func_overlay_101_F000512C_18E094C(); break;
            case 2:  func_overlay_101_F000571C_18E0F3C(); break;
            case 3:  func_overlay_101_F0005E08_18E1628(); break;
            case 4:  func_overlay_101_F00063F8_18E1C18(); break;
            case 5:  func_overlay_101_F00069E8_18E2208(); break;
            case 6:  func_overlay_101_F00078F4_18E3114(); break;
            case 7:  func_overlay_101_F0008128_18E3948(); break;
            case 8:  func_overlay_101_F000895C_18E417C(); break;
            case 9:  func_overlay_101_F0009190_18E49B0(); break;
            case 10: overlay101BuildPresentationA(); break;
            case 11: overlay101BuildPresentationC(); break;
            case 12: overlay101BuildPresentationB(); break;
            case 13: overlay101BuildPresentationD(); break;
            case 14: overlay101TailA6BC(0); break;
            case 15: overlay101TailA6BC(1); break;
            case 16: overlay101TailA6BC(2); break;
            case 17: overlay101TailA6BC(3); break;
            case 18: overlay101TailA6BC(4); break;
            case 19: overlay101TailA6BC(5); break;
            case 20: func_overlay_101_F000AB4C_18E636C(); break;
            case 21: func_overlay_101_F000B544_18E6D64(); break;
            case 22: func_overlay_101_F000BA34_18E7254(0); break;
            case 23: func_overlay_101_F000BA34_18E7254(1); break;
            case 24: func_overlay_101_F000C144_18E7964(); break;
            default: overlay101Reset(NULL); break;
        }

        if (o101Events != 0) {
            D_0.kind = 2; D_0.x = -0x20; D_0.y = -0x18; D_0.width = 0x180; D_0.height = 0x120; D_0.asset = gO101TailC6E8AssetDF0_o101Reloc; D_0.color0 = 0xFF; D_0.color1 = 0xFF; D_0.value0A = 0; D_0.value0C = 0; D_0.chainType = 0; D_0.chain = NULL; gOverlay101Order[o101OrderCounter].m2 = &D_0; o101OrderCounter = o101OrderCounter + 1;

            D_340[o101Node32Counter_o101Reloc].m11.x = 0x35; D_340[o101Node32Counter_o101Reloc].m11.y = 0xE0; D_340[o101Node32Counter_o101Reloc].m11.value10 = 0; D_340[o101Node32Counter_o101Reloc].m11.color0 = 0xFF; D_340[o101Node32Counter_o101Reloc].m11.color1 = 0; D_340[o101Node32Counter_o101Reloc].m11.value18 = 0; D_340[o101Node32Counter_o101Reloc].m11.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m11.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m11.handle = texLoadSprite(0x8F, NULL); D_340[o101Node32Counter_o101Reloc].m11.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m11.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m11; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

            D_340[o101Node32Counter_o101Reloc].m11.x = 0xC0; D_340[o101Node32Counter_o101Reloc].m11.y = 0xE0; D_340[o101Node32Counter_o101Reloc].m11.value10 = 0; D_340[o101Node32Counter_o101Reloc].m11.color0 = 0xFF; D_340[o101Node32Counter_o101Reloc].m11.color1 = 0; D_340[o101Node32Counter_o101Reloc].m11.value18 = 0; D_340[o101Node32Counter_o101Reloc].m11.scale = 1.0f; D_340[o101Node32Counter_o101Reloc].m11.value14 = 0.0f; D_340[o101Node32Counter_o101Reloc].m11.handle = texLoadSprite(0x90, NULL); D_340[o101Node32Counter_o101Reloc].m11.previousType = D_0.chainType; D_340[o101Node32Counter_o101Reloc].m11.previous = D_0.chain; D_0.chainType = 2; D_0.chain = &D_340[o101Node32Counter_o101Reloc].m11; o101Node32Counter_o101Reloc = o101Node32Counter_o101Reloc + 1;

            gOverlay101Resources20[o101Node20Counter_o101Reloc].x = 0x20; gOverlay101Resources20[o101Node20Counter_o101Reloc].y = 0x18; gOverlay101Resources20[o101Node20Counter_o101Reloc].scale = 1.0f; gOverlay101Resources20[o101Node20Counter_o101Reloc].handle = func_80036DD0(1, &gOverlay101Resources20[o101Node20Counter_o101Reloc]); gOverlay101Resources20[o101Node20Counter_o101Reloc].previousType = D_0.chainType; gOverlay101Resources20[o101Node20Counter_o101Reloc].previous = D_0.chain; D_0.chainType = 1; D_0.chain = &gOverlay101Resources20[o101Node20Counter_o101Reloc]; o101Node20Counter_o101Reloc = o101Node20Counter_o101Reloc + 1;

            o101Backdrop[0].texture = texLoadTexture(0x5F1);
            o101Panel[0].texture = texLoadTexture(0x5F2);
        }

        o101ClockTexture = texLoadTexture(0x58);
        o101ClockTicks = mathRnd(0, 0x278D00);
    }

    o101PresentationDone = 0;
    amTunePlay(0x27);
    func_800015F8();
}
#undef D_0

void overlay101UpdatePresentation(void *context, void *data, void *vertices,
                                  s32 step) {
    s32 state;

    if (o101Events != 0) {
        overlay101DispatchActive(step);
        overlay101DispatchEvents(step);
        overlay101UpdateChains(step);
        overlay101DrawSlots(context, data, vertices);
        func_8002FB34(
            context, o101Backdrop, (f32)gOverlay101GlobalX,
            (f32)gOverlay101GlobalY, 1.0f, 1.0f, -2, 3);
        state = o101PresentationDone;
    } else {
        state = o101PresentationDone;
        if (state == 0) {
            o101EventClock += step;
            if (o101EventClock >= 0xD3) {
                overlay101Initialize();
                o101EventClock = 0;
                state = o101PresentationDone;
            }
        }
    }

    if (state == 0) {
        if (D_8007BF58 != 0) {
            if (joyGetPressed(0) & 0x9000) {
                overlay101Initialize();
                o101PresentationDone = 1;
            }
        } else if ((joyGetButtons(0) & 0x820) == 0x820) {
            overlay101Initialize();
            o101PresentationDone = 1;
        }
    }
}

void overlay101Cleanup(void) {
    s32 count;
    Node20 *resource20;
    O101Elem_D_340 *resource32;
    O101Elem_D_0 *order;

    if (o101Backdrop[0].texture != NULL) {
        texFreeTexture(o101Backdrop[0].texture);
        o101Backdrop[0].texture = NULL;
    }
    if (o101Panel[0].texture != NULL) {
        texFreeTexture(o101Panel[0].texture);
        o101Panel[0].texture = NULL;
    }

    count = o101Node20Counter_o101Reloc;
    resource20 = &gOverlay101Resources20[0];
    if (count--) {
        do {
            if (resource20->handle != NULL) {
                mmFree(resource20->handle);
                resource20->handle = NULL;
            }
            resource20++;
        } while (count--);
    }

    o101Node20Counter_o101Reloc = 0;
    count = o101Node32Counter_o101Reloc;
    resource32 = &D_340[0];
    if (count--) {
        do {
            if (resource32->m12.resource != NULL) {
                texFreeSprite(resource32->m12.resource);
                resource32->m12.resource = NULL;
            }
            resource32++;
        } while (count--);
    }
    o101Node32Counter_o101Reloc = 0;

    count = o101OrderCounter;
    order = &D_0.el[0];
    if (count--) {
        do {
            order->m17.first = NULL;
            order->m17.second = NULL;
            order++;
        } while (count--);
    }
    o101OrderCounter = 0;

    if (o101ClockTexture != NULL) {
        texFreeTexture(o101ClockTexture);
        o101ClockTexture = NULL;
    }
}

/* ---- overlay101ByteLength (+0xCEA8) ---- */
/* This byte-string loop has no exact counterpart in the pinned DKR objects. */
s32 overlay101ByteLength(u8 *text) {
    s32 length = 0;
    u8 value = *text++;

    if (value != 0) {
        do {
            value = *text;
            length++;
            text++;
        } while (value != 0);
    }
    return length;
}
