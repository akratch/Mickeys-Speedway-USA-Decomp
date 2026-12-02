#include "overlays/overlay_101.h"

/* Tier B: the text builders advance one counter. Both texture lists have
 * one loaded node and a null sentinel. Dispatch and reset share the event
 * pointer, index and clock, and the update path reads the same done flag.
 * Tier A: the nine definitions preserve their DATA locations and extent. */
typedef char O101StatePointerWidth[(sizeof(void *) == 4) ? 1 : -1];
typedef char O101StateTextureNodeSize[(sizeof(RcpTextureNode) == 16) ? 1 : -1];

s32 o101TextNodeCount = 0;
RcpTextureNode o101Backdrop[2] = {{NULL, NULL, 0, 0, 0}, {NULL, NULL, 0, 0, 0}};
RcpTextureNode o101Panel[2] = {{NULL, NULL, 0, 0, 0}, {NULL, NULL, 0, 0, 0}};
s32 o101PresentationTicks = 0;
s32 o101PresentationDone = 0;
s32 o101ActiveEntryCount = 0;
Overlay101Event *o101Events = NULL;
s32 o101EventIndex = 0;
s32 o101EventClock = 0;
