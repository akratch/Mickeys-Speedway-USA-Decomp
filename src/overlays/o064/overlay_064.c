#include "overlays/overlay_064.h"

/*
 * The source shape decides the registers and the 0x70 frame:
 *
 * - Every outer loop is `while (n--)`; the target keeps a dead copy of the
 *   old counter after each test. One counter, k, counts all of them (both
 *   noise loops, both smoothing passes, the copy and the rows), so the
 *   post-decrement temporary does not meet `distance` and takes a3. k is
 *   declared first because its home is the first local slot. j counts the
 *   inner loops. `select` is never used; its declaration holds a frame cell.
 * - The buffer select byte and the initialised flag are function-scope
 *   statics (the TU's 16-byte .data, select at 0 and the flag at 4). uopt
 *   promotes a file-scope or extern scalar into a register across the
 *   function and re-inserts its load at both noise-loop exits. It does not
 *   promote a function static, so the entry test and the `^= 1` read it
 *   plainly.
 * - The noise loops: k is assigned width - 6 once before the branch. The
 *   distance magnitude is held in `value`, so `distance` carries only the
 *   clamp limit and the even-row offset (a3 in all three loops). The clamp
 *   limit is written into `distance` before the call, so it is computed
 *   first and saved in that local's own cell. The noise value is
 *   `*out + mathRnd(...)`, the shipped add order.
 * - The smoothing sums are held in i (v0). The first is one expression
 *   shifted in place, centre texel first and the row below's centre last.
 *   The second reads through pointer expressions rather than negative
 *   subscripts, which puts `out` in a2, and takes the two side texels
 *   before the centre. Both passes store and then step `in`.
 * - The pixel rows: `pixels` walks the rows and `dst` is the row base copied
 *   at each row top. The even rows store at dst + (distance << 1) + (j << 1),
 *   so j is the only induction variable, and step `in` after the product.
 *   The texel's high nibble is named (temp), which takes its register ahead
 *   of lo; both row kinds assign lo before the nibble and keep the product
 *   in lo. `value = lo` after the product stops uopt forwarding
 *   value + 0x34 into the hi clamp.
 * - The row stride is read through a copy: `i = width` before the row loop
 *   and `dst + (i << 1)` after the even rows. uopt numbers an expression
 *   when it is first hashed: reading (codeimage, source order) first, then
 *   the unroller's new copies, then copy propagation. `width << 1` written
 *   directly is numbered at reading, between the even loop's `j + 1` and the
 *   unroller's `j + 2`, and spilltemps serves slots in that order, so it
 *   takes 0x1C. Reached by propagating the copy, it is numbered after
 *   `j + 2` and shares 0x18 with `width >> 1` as shipped.
 * - `k |= 0` at the top of the row loop is deleted by as1 and puts k in t5
 *   and width in ra. `lo |= temp * 0` is a use of the nibble that lengthens
 *   its web, which lowers its save estimate and keeps the nibble out of a3.
 *
 * ADR 0017: k |= 0 and lo |= temp * 0 are initialized integer identities,
 * retained for exact allocation; cleaner forms remain in docs/cleanup-queue.md.
 */

void func_overlay_064_F0000000_18C3B28(s32 index, O64Image *image, s32 unused)
{
    s32 k;
    u8 select;
    s32 width;
    s32 height;
    s32 temp;
    s32 i;
    s32 j;
    s32 value;
    s32 hi;
    u8 *out;
    u8 *in;
    u8 *dst;
    u16 *pixels;
    u8 *src;
    static u8 sBufferSelect = 0;
    static s32 sInitialized = 0;
    s32 lo;
    s32 distance;

    width = image->width;
    height = image->height;
    if (sBufferSelect) {
        src = D_800D60B0[index];
    } else {
        src = D_800D60C0[index];
    }

    k = width - 6;
    out = src + (height - 6) * width + 3;
    if (!sInitialized) {
        while (k--) {
            value = (width >> 1) - k - 3;
            if (value <= 0) {
                value = -value;
            }
            *out++ = mathRnd(0, 0xFF - (value << 4));
        }
        sInitialized = 1;
    } else {
        while (k--) {
            value = (width >> 1) - k - 3;
            if (value <= 0) {
                value = -value;
            }
            distance = 0xFF - (value << 4);
            value = *out + mathRnd(-0x60, 0x60);
            if (value > distance) {
                value = distance;
            }
            if (value < 0) {
                value = 0;
            }
            *out++ = value;
        }
    }

    sBufferSelect ^= 1;
    if (sBufferSelect) {
        dst = D_800D60B0[index];
    } else {
        dst = D_800D60C0[index];
    }

    in = src;
    out = dst;
    k = height - 6;
    while (k--) {
        *out++ = 0;
        in++;
        j = width - 2;
        while (j--) {
            i = in[0] * 2 + in[width - 1] + in[width + 1] + in[width] * 4;
            i >>= 3;
            if (i < 0xAA) {
                i--;
            }
            if (i < 0) {
                i = 0;
            }
            *out++ = i;
            in++;
        }
        *out++ = 0;
        in++;
    }

    out += width;
    in += width;
    k = 5;
    while (k--) {
        *out++ = 0;
        in++;
        j = width - 2;
        while (j--) {
            i = (*(in - 1 - width) + *(in + 1 - width) + *(in - width)) >> 2;
            if (i < 0xAA) {
                i--;
            }
            if (i < 0) {
                i = 0;
            }
            *out++ = i;
            in++;
        }
        *out++ = 0;
        in++;
    }

    out = dst + (height - 6) * width;
    in = out - width;
    k = width;
    while (k--) {
        *out++ = *in++;
    }

    in = dst;
    pixels = image->pixels;
    i = width;
    k = height;
    while (k--) {
        k |= 0;
        dst = (u8 *)pixels;
        if (k & 1) {
            j = width;
            while (j--) {
                value = *in++;
                lo = value;
                temp = value >> 4;
                hi = value + 0x34;
                if (temp) {
                    lo *= temp;
                    value = lo;
                }
                if (hi >= 0x100) {
                    hi = 0xFF;
                }
                if (lo >= 0x100) {
                    lo = 0xFF;
                }
                lo |= temp * 0;
                *pixels++ = (hi << 8) | lo;
            }
        } else {
            for (j = 0; j < width; j++) {
                if (j & 2) {
                    distance = -2;
                } else {
                    distance = 2;
                }
                pixels = (u16 *)(dst + (distance << 1) + (j << 1));
                value = *in;
                lo = value;
                temp = value >> 4;
                hi = value + 0x34;
                if (temp) {
                    lo *= temp;
                    value = lo;
                }
                in++;
                if (hi >= 0x100) {
                    hi = 0xFF;
                }
                if (lo >= 0x100) {
                    lo = 0xFF;
                }
                *pixels = (hi << 8) | lo;
            }
            pixels = (u16 *)(dst + (i << 1));
        }
    }
}
/* Preserve source-line positions of the retired assembly fallback.











 */
