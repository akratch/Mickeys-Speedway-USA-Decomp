#ifndef _OS_MESSAGE_H_
#define _OS_MESSAGE_H_

/*
 * libultra's message queues.
 *
 * The field order and offsets are an ABI fact about the ROM, not a choice:
 * `__osPiAccessQueue` at 0x800D84E0 is 0x18 bytes wide (the next object,
 * `piAccessBuf`, starts at 0x800D84F8), and osCreateMesgQueue is called with
 * (queue, buffer, 1) at ROM 0x72754.
 *
 * PROVENANCE: names and layout follow the N64 SDK header as published in
 * public decomp trees (JFG's `include/PR/os_message.h`), a permitted source
 * under docs/CLEANROOM.md; see docs/modules.md, "Borrowed names and their disclosure".
 */

#include "PR/ultratypes.h"
#include "PR/os_internal.h"

typedef void *OSMesg;

typedef struct OSMesgQueue_s {
    OSThread *mtqueue;   /* threads blocked receiving on an empty mailbox */
    OSThread *fullqueue; /* threads blocked sending on a full mailbox */
    s32 validCount;      /* messages currently held */
    s32 first;           /* index of the oldest valid message */
    s32 msgCount;        /* capacity of `msg` */
    OSMesg *msg;         /* the caller's message buffer */
} OSMesgQueue;

#define OS_MESG_NOBLOCK 0
#define OS_MESG_BLOCK   1

#define OS_EVENT_COUNTER 3
#define OS_EVENT_VI      7

#define MQ_GET_COUNT(mq) ((mq)->validCount)
#define MQ_IS_EMPTY(mq)  (MQ_GET_COUNT(mq) == 0)
#define MQ_IS_FULL(mq)   (MQ_GET_COUNT(mq) >= (mq)->msgCount)

void osCreateMesgQueue(OSMesgQueue *mq, OSMesg *msg, s32 count);
s32 osSendMesg(OSMesgQueue *mq, OSMesg msg, s32 flag);
s32 osJamMesg(OSMesgQueue *mq, OSMesg msg, s32 flag);
s32 osRecvMesg(OSMesgQueue *mq, OSMesg *msg, s32 flag);
void osSetEventMesg(s32 event, OSMesgQueue *mq, OSMesg msg);

#endif /* _OS_MESSAGE_H_ */
