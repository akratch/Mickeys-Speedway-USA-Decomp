#include "overlays/overlay1_path_modes.h"

extern s32 overlay1ModeIsOne(void);
extern s32 overlay1ModeIsTwo(void);
extern s32 overlay1ModeIsThree(void);
extern void overlay1ChoosePath(f32 *x, f32 *z);
extern void overlay1SubmitGlobals(f32 *x, f32 *z);
extern void overlay1SubmitAll(f32 *x, f32 *z);
extern s32 overlay1AngleBetweenSamples(f32 x, f32 z);
extern s32 overlay1RelativeAngleA(f32 x, f32 z);
extern s32 overlay1RelativeAngleB(f32 x, f32 z);

O1PhysicsPathMode gO1PhysicsPaths[4] = {
    {NULL, NULL, NULL, 1},
    {overlay1ModeIsOne, overlay1ChoosePath, overlay1AngleBetweenSamples, 1},
    {overlay1ModeIsTwo, overlay1SubmitGlobals, overlay1RelativeAngleA, 1},
    {overlay1ModeIsThree, overlay1SubmitAll, overlay1RelativeAngleB, 1},
};
