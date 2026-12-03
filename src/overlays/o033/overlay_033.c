#include "overlays/overlay_033.h"

/*
 * Overlay 33: one translation unit in ROM order (ADR 0006). All six
 * functions are ORT exports.
 */

/*
 * `original = allocation;` is hoisted above the null test inside `if (1) { }`.
 * The hoist puts the copy in the branch delay slot, and the region boundary
 * (L97) stops uopt deleting the matching move at the join.
 */
void overlay33InitializeBuffers(void) {
    s32 width;
    s32 height;
    volatile s32 unused;
    s32 status;
    s32 allocation;
    s32 original;

    status = 0;
    if (gOverlay33Initialized[0x3790] == 0) {
        D_8007A3EC = 0;
        D_800D1C38 = 0;
        D_800D1C34 = 2;
        gOverlay33Allocation = 0;
        viGetCurrentSize(&width, &height);
        allocation = mmAlloc((width * height * 4) + 0x40,
                                             0x87);
        gOverlay33Allocation = allocation;
        if (1) { original = allocation; }
        if (allocation != 0) {
            if (original & 0x3F) {
                allocation = (original & ~0x3F) + 0x40;
            } else {
                allocation = original;
            }
            D_800D1C28[0] = (void *)allocation;
            D_800D1C28[1] =
                (void *)((s32)allocation + (width * height * 2));
            gOverlay33ActiveBuffer =
                D_800D1C28[D_800D1C38];
            if (osRecvMesg(&D_800D2CD0,
                                                &status, 0) == 0) {
                do {
                } while (osRecvMesg(
                             &D_800D2CD0, &status, 0) == 0);
            }
            gOverlay33Initialized[0x3790] = 1;
        } else {
            overlay33ReleaseGlobal_o033Reloc();
        }
    }
}

/* DKR v77/v80 has the generic optional-release idiom, but no exact donor. */
void overlay33ReleaseGlobal(void) {
    if (gOverlay33Handle != 0) {
        mmFree((void *)gOverlay33Handle);
        gOverlay33Handle = 0;
    }
}

/* Pinned DKR scans found only generic zero-argument wrappers. */
void overlay33CallA(void) {
    overlay33CallReloc();
}

/* Mickey-local reconstruction using the reviewed SDK macro subset below.
 *
 * The fog block is the SDK's `gSPFogPosition` shape: the `gMoveWd` packet
 * word is written before the range is read back, and each half of the packed
 * word goes through `_SHIFTL`.  `_SHIFTL(q, 16, 16)` is `(q & 0xFFFF) << 16`;
 * uopt drops the mask as redundant under the shift but keeps the masked value
 * as its own web, which is the register-to-register copy the target spends
 * ahead of the second divide. */
void overlay33BuildDisplayList(void) {
    Overlay33Locals locals;

    viGetCurrentSize((s32 *)&locals.width, (s32 *)&locals.height);
    locals.cursor = (Gfx *)&D_8[D_800D1C38 * 0xC00];
    locals.other = (Gfx *)&D_1808[D_800D1C38 * 0xC00];

    rsp_segment(&locals.cursor, 0, 0);
    rsp_segment(&locals.cursor, 1,
                            D_800D1C28[D_800D1C38]);
    rsp_segment(&locals.cursor, 2, D_800D2FAC);
    rcpInitSp(&locals.cursor);
    rcpInitDpNoSize(&locals.cursor);

    gSPClearGeometryMode(locals.cursor++, 1);
    gDPSetColorImage(locals.cursor++, G_IM_FMT_RGBA, G_IM_SIZ_16b,
                     locals.width,
                     (u32)D_800D1C28[D_800D1C38] +
                         0x80000000U);
    gDPSetScissor(locals.cursor++, 0, 0, 0, locals.width, locals.height);
    gMoveWd(locals.cursor++, 2, 0, 0);
    gDPSetFillColor(locals.cursor++, 0);
    gDPSetCycleType(locals.cursor++, G_CYC_FILL);
    gDPFillRectangle(locals.cursor++, 0, 0, locals.width - 1,
                     locals.height - 1);
    gDPPipeSync(locals.cursor++);

    texDPInit(&locals.cursor);
    gMoveWd(locals.cursor++, 2, 0, 0);
    gSPClearGeometryMode(locals.cursor++, 0x1000);
    gDPSetBlendColor(locals.cursor++, 0, 0, 0, 0x64);
    gDPSetPrimColor(locals.cursor++, 0, 0, 0xFF, 0xFF, 0xFF, 0xFF);
    gDPSetEnvColor(locals.cursor++, 0xFF, 0xFF, 0xFF, 0);
    gDPPipeSync(locals.cursor++);

    camSetNo(0);
    camSetView(&locals.cursor, &locals.other);
    gDPPipeSync(locals.cursor++);

    trackGetFog(0, &locals.low, &locals.high, &locals.unused,
                           &locals.red, &locals.green, &locals.blue,
                           &locals.alpha);
    gDPSetFogColor(locals.cursor++, locals.red, locals.green, locals.blue,
                   0xFF);

    {
        Gfx *fog = locals.cursor++;
        s32 range;

        fog->words.w0 = 0xBC000008;
        range = locals.high - locals.low;
        fog->words.w1 = _SHIFTL(128000 / range, 16, 16) |
                        _SHIFTL(((500 - locals.low) * 256) / range, 0, 16);
        sprSetTextureFilter(0);
    }
    gMoveWd(locals.cursor++, 10, 0, 0);
    gDPFullSync(locals.cursor++);
    gSPEndDisplayList(locals.cursor++);

    gOverlay33DisplayLists[D_800D1C38] = locals.cursor;
    sprSetTextureFilter(1);
}

/* Matched 2026-09-17. 39/39 words, frame 0x18, 18 relocs.
 * Non-volatile `g ^= 1` then `refs[g]` keeps the buffer-index address as one
 * coloured web through both regions and forwards the xor into the subscript.
 * `volatile` on the index forced a post-store reload. The build-list call is
 * a same-overlay SYMBOL reloc, so it goes through the Reloc placeholder. */
void overlay33PresentAndSwap(void) {
    s32 index;

    overlay33BuildDisplayList_o033Reloc();
    index = D_800D1C38;
    rcpFast3d(&((u8 (*)[0xC00])D_8)[index][0],
              gOverlay33DisplayLists[index], 4,
              D_800D1C28[index]);
    D_800D1C38 ^= 1;
    gOverlay33ActiveBuffer = D_800D1C28[D_800D1C38];
    D_8007A3EC = 1;
}

/* Pinned DKR scans found only generic zero-argument wrappers. */
void overlay33CallB(void) {
    overlay33CallReloc();
}
