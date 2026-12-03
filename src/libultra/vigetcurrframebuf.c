/*
 * PROVENANCE: N64 SDK libultra source as published in the permitted Jet Force
 * Gemini decompilation. Its built whole-TU object is byte-identical to Mickey;
 * see symbol_addrs.us.txt and docs/modules.md, "Borrowed names and their disclosure".
 */

#include "PR/os_internal.h"
#include "PR/ultraerror.h"
#include "PRinternal/viint.h"

void* osViGetCurrentFramebuffer(void) {
    register u32 saveMask;
    void* framep;

#ifdef _DEBUG
    if (!__osViDevMgr.active) {
        __osError(ERR_OSVIGETCURRENTFRAMEBUFFER, 0);
        return NULL;
    }
#endif

    saveMask = __osDisableInt();
    framep = __osViCurr->framep;
    __osRestoreInt(saveMask);
    return framep;
}
