#ifndef OVERLAY_009_H
#define OVERLAY_009_H

#include "PR/ultratypes.h"
#include "game/math.h"

/* Tier B: the shared parameter pointer's actual readers authenticate these
 * field widths and offsets. Tier D: this is a bounded serialized storage
 * view, not a recovered original declaration.
 * unknown18 preserves four unread initialized bytes; their interpretation
 * and semantics are unknown. They are neither a float claim nor padding. */
typedef struct Overlay9ParameterState {
    f32 inputX;
    f32 inputY;
    f32 throttle;
    f32 position;
    f32 acceleration;
    f32 turnRate;
    u8 unknown18[4];
    f32 magnitude;
    s16 angle20;
    s16 angle22;
    f32 velocity;
    s16 angle28;
    s16 angle2A;
    f32 bobOffset;
} Overlay9ParameterState;

typedef struct O9Angle {
    u8 pad000[4];
    s16 angle;
} O9Angle;

typedef struct O9OutputRecord {
    s16 angle;
    s16 pitch;
    s16 yaw;
    u8 pad6[6];
    f32 x;
    f32 y;
    f32 z;
} O9OutputRecord;

typedef struct O9InputControl {
    u8 pad000[4];
    f32 lean;
    u8 pad008[0xB4];
    void *handle;
    u8 pad0C0[0x30];
    s16 angle;
    u8 pad0F2[0x16];
    s16 angleStep;
    u8 pad10A[0x312];
    u32 flags;
    u8 pad420[8];
    s32 inputY;
    s32 inputX;
} O9InputControl;

typedef struct O9IntegrateOutput {
    u8 pad000[0xC];
    f32 x;
    u8 pad010[4];
    f32 z;
    u8 pad018[4];
    f32 dx;
    f32 zero;
    f32 dz;
} O9IntegrateOutput;

typedef struct O9IntegrateControl {
    u8 pad000[4];
    f32 scaleX;
    f32 scaleZ;
    u8 pad00C[0x2C];
    f32 originX;
    u8 pad03C[4];
    f32 originZ;
    u8 pad044[0x30];
    f32 dirX;
    f32 dirY;
    f32 dirZ;
    f32 speedLimit;
    f32 velocity;
    f32 acceleration;
    u8 pad08C[0x64];
    s16 angle;
    u8 pad0F2[0x8F];
    u8 active;
    u8 pad182[0x2B6];
    s32 mode;
} O9IntegrateControl;

typedef struct O9Point {
    u8 pad000[0xC];
    f32 x;
    f32 y;
    f32 z;
} O9Point;

typedef struct O9Hit {
    f32 height;
} O9Hit;

typedef struct O9MotionResult {
    s16 angle;
    s16 targetAngle;
    s16 bank;
    u8 pad006[6];
    f32 x;
    f32 y;
    f32 z;
    u8 pad018[12];
    f32 smoothX;
    f32 smoothY;
} O9MotionResult;

typedef struct O9MotionState {
    s8 mode;
    u8 pad001[3];
    f32 input;
    u8 pad008[12];
    f32 axisX;
    f32 axisY;
    f32 axisZ;
    u8 pad020[188];
    s16 angle;
    u8 pad0DE[10];
    f32 tilt;
    f32 speed;
    s16 angleTarget;
    u8 pad0F2[16];
    s16 direction;
    u8 pad104[4];
    s16 speedScale;
    u8 pad10A[790];
    s32 flags;
} O9MotionState;

typedef struct O9MotionOwner {
    u8 pad000[4];
    s16 bankLimit;
    u8 pad006[6];
    f32 x;
    f32 y;
    f32 z;
    u8 pad018[76];
    O9MotionState *state;
} O9MotionOwner;

/* Tier D: field widths and offsets from func_overlay_009_F0000000_1866678's
 * loads and stores. */
typedef struct O9Entry {
    void *data;
    u8 pad04[4];
    s16 count;
    s16 index;
    void *items[1];
} O9Entry;

typedef struct O9Model {
    u8 pad00[0x1E];
    s8 flags[1];
} O9Model;

/* The controlled object's state block as the per-frame update reads it. */
typedef struct O9ControlState {
    s8 controller;
    u8 pad001[3];
    f32 analogX;
    f32 analogY;
    u8 pad00C[0x50];
    f32 downZ;
    f32 downX;
    f32 downY;
    f32 groundHeight;
    f32 groundClearance;
    u8 pad070[0x48];
    void *soundHandle;
    u8 pad0BC[0x34];
    s16 angle;
    u8 pad0F2[0x7A];
    u8 mode;
    u8 pad16D;
    s8 soundDelay;
    u8 pad16F[0x17];
    s8 unk186;
    u8 pad187[0x31];
    s16 packets[0xC8];
    u8 pad348;
    u8 unk349;
    u8 pad34A[0xE2];
    s32 inputX;
} O9ControlState;

/* The controlled object as the per-frame update reads it. */
typedef struct O9Object {
    s16 angle;
    s16 pitch;
    s16 yaw;
    u8 pad06[6];
    f32 x;
    f32 y;
    f32 z;
    u8 pad18[0x28];
    O9Model *model;
    u8 pad44[0xC];
    void *unk50;
    u8 pad54[0x10];
    O9ControlState *state;
    O9Entry **entries;
    u8 pad6C[0x14];
    s32 unk80;
    u8 pad84[0xF];
    u8 modelIndex;
} O9Object;

extern f32 D_58;
extern f32 D_70;
extern f32 D_78;
extern f32 D_7C;
extern Overlay9ParameterState gOverlay9ParameterState;
extern f32 gOverlay9CameraTargetX[16];
extern f32 gOverlay9CameraTargetY[16];
extern s16 gOverlay9CameraAngles[4];
extern u8 gOverlay9CameraCycles[4];
extern f32 D_800CB304;

extern void controlReadJoypad(void *, s8);
extern void controlFSUvels(void *, void *);
extern void mathOneFloatYPR(s16 *, f32 *);
extern s32 func_8001357C(f32, f32, void *, s32, s32);
/* Overlay 9 +0x540 runtime SYMBOL proxies: resident mathDiffAngle/func_8002A8C0. */
extern s32 mathDiffAngle(s32, s32);
extern void func_8005AF14(void *, void *, void *);
extern void lightObject(void *, void *, void *, void *);
extern void func_8001D960(void *, void *, void *, void *, s32);
extern void amSndStopXYZ(void *);
/* Mickey resident call boundaries and the spatial-audio ABI are authenticated. */
extern void amSndPlayXYZ(u16, f32, f32, f32, u8, void **);
extern void partUpdateTriggers(void *, s32);
extern s32 mathRnd(s32, s32);
extern void amSndSetXYZ(void *, f32, f32, f32);
extern void amSndSetPitchXYZ(void *, u8);
extern void func_80008128(void *, f32, f32, f32);
extern void func_8001DD70(O9IntegrateOutput *, O9IntegrateControl *, f32);
extern s32 func_8001398C(f32, f32, s32, O9Hit ***);
extern void camSetFOV(f32, s32);
extern s32 camGetMode(void);

void func_overlay_009_F0000000_1866678(O9Object *object, s32 steps);
void func_overlay_009_F00010B4_186772C(O9MotionResult *, O9MotionOwner *, f32);

#endif
