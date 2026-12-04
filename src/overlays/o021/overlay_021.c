#include "overlays/overlay_021.h"

/*
 * Overlay 21: one translation unit in ROM order (ADR 0006); both functions
 * are ORT exports. Plane registration and plane-side priority selection are
 * reconstructed from Mickey's call and field evidence. The module compiles
 * under the overlay flag set
 * (-Wab,-r4300_mul), which reproduces the shipped FP schedule.
 */

void overlay21RegisterPlane(Overlay21Object *object, Overlay21Init *init) {
    Overlay21Plane *plane;
    f32 value;
    s32 count;

    object->angle0 = init->angle0 << 8;
    object->angle1 = init->angle1 << 8;
    object->unused4 = 0;
    plane = object->plane;
    plane->id = object->id;
    value = Sinf(object->angle0);
    plane->normalX = Cosf(object->angle1) * value;
    plane->normalY = -Sinf(object->angle1);
    value = Cosf(object->angle0);
    plane->normalZ = Cosf(object->angle1) * value;
    plane->distance = -((plane->normalX * object->x) +
                        (plane->normalY * object->y) +
                        (plane->normalZ * object->z));
    plane->lowerPriority = init->lowerPriority;
    plane->upperPriority = init->upperPriority;
    count = gOverlay21ObjectCount;
    gOverlay21Objects[count] = object;
    gOverlay21ObjectCount = count + 1;
}

/*
 * Applies plane `planeId`'s priorities to the entries. When the camera is on
 * the plane's positive side, an entry on the negative side is capped at the
 * lower priority; otherwise, when the plane has an upper priority, an entry on
 * the positive side is capped at that.
 *
 * `selected` holds the plane test in its own variable, which keeps the object
 * count in a0 rather than v1. Testing `plane->id == planeId` directly differs
 * in 10 words.
 */
void overlay21ApplyPriorities(s32 planeId, s32 entryCount, Overlay21PriorityEntry **entries) {
    Overlay21Position *reference;
    Overlay21Plane *plane;
    Overlay21PriorityEntry *entry;
    Overlay21PriorityEntry **cursor;
    int selected;
    Overlay21Position *position;
    f32 distance;
    f32 normalX;
    f32 normalY;
    f32 normalZ;
    f32 planeDistance;
    s32 planeIndex;
    s32 entryIndex;

    reference = camGetPtr();
    for (planeIndex = 0; planeIndex < gOverlay21ObjectCount; planeIndex++) {
        plane = gOverlay21Objects[planeIndex]->plane;
        selected = plane->id == planeId;
        if (selected) {
            normalX = plane->normalX;
            normalY = plane->normalY;
            normalZ = plane->normalZ;
            planeDistance = plane->distance;
            cursor = entries;
            distance = reference->x * normalX + reference->y * normalY + reference->z * normalZ + planeDistance;
            if (distance > 0.0f) {
                if (entryCount != 0) {
                    entryIndex = entryCount - 1;
                    do {
                        entry = *cursor++;
                        position = entry->position;
                        distance = position->x * normalX + position->y * normalY + position->z * normalZ + planeDistance;
                        if (distance < 0.0f && plane->lowerPriority < entry->priority) {
                            entry->priority = plane->lowerPriority;
                        }
                    } while (entryIndex--);
                }
            } else if (plane->upperPriority >= 0) {
                if (entryCount != 0) {
                    entryIndex = entryCount - 1;
                    do {
                        entry = *cursor++;
                        position = entry->position;
                        distance = position->x * normalX + position->y * normalY + position->z * normalZ + planeDistance;
                        if (distance > 0.0f && plane->upperPriority < entry->priority) {
                            entry->priority = plane->upperPriority;
                        }
                    } while (entryIndex--);
                }
            }
        }
    }
}
