/*
 * PROVENANCE: N64 SDK libultra source as published in the permitted Jet Force
 * Gemini decompilation. Its built whole-TU object is byte-identical to Mickey;
 * see symbol_addrs.us.txt and docs/modules.md, "Borrowed names and their disclosure".
 */

#include "PR/os_internal.h"
#include "PRinternal/osint.h"

OSPri osGetThreadPri(OSThread* thread) {
    if (thread == NULL) {
        thread = __osRunningThread;
    }

    return thread->priority;
}
