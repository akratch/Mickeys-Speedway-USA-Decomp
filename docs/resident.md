# The resident segment

This page is a guide to the resident `main` segment of *Mickey's Speedway USA*
(US): the code and data that stay in memory for the whole run. It says where
each translation unit (TU) lives, what it does, which public decompilation it
shares lineage with, and which source decisions a reader needs to know before
changing it. It is written for a contributor who needs to find their way
around `src/main/`. Naming policy, evidence tiers and the libultra map are in
[the module map](modules.md). The overlay format and loader are in
[the overlay system](overlays.md).

All ROM offsets are into the US baserom. In the resident segment,
`VRAM = ROM + 0x7FFFF400`.

## Layout

| ROM | VRAM | Contents |
|---|---|---|
| `0x1000`–`0x1050` | `0x80000400` | `entrypoint`, the reset target (splat segment `entry`) |
| `0x1050`–`0x5E6B0` | `0x80000450` | Game code, with a few libultra objects inside it |
| `0x5E6B0`–`0x6B1A0` | `0x8005DAB0` | libultra `n_audio`, with three game maths TUs interleaved |
| `0x6B1A0`–`0x6F3E0` | `0x8006A5A0` | libultra Transfer Pak, Rumble Pak and Controller Pak code |
| `0x6F3E0`–`0x6F420` | `0x8006E7E0` | Padding |
| `0x6F420`–`0x76D10` | `0x8006E820` | The libultra corridor |
| `0x76D10`–`0x76E60` | `0x80076110` | Unidentified, kept as `bin` |
| `0x76E60`–`0x81590` | `0x80076260` | `.data` |
| `0x81590`–`0x86640` | `0x80080990` | `.rodata` |
| none | `0x80085A40`–`0x800D8750` | `.bss`, `0x52D10` bytes |

The ROM supplies bytes only up to the start of BSS:
`0x80085A40 - 0x80000400 + 0x1000 = 0x86640`. The libultra rows are described
in the module map. `mickey.us.yaml` is the authority for every boundary on this
page.

### Boot

`entrypoint` zeroes BSS, sets the stack pointer to `0x800CEA20` and jumps to
`mainproc` at `0x800211A0` (ROM `0x21DA0`). It is hand-written assembly,
byte-identical to Diddy Kong Racing's `hasm/entrypoint.s`.

`src/main/boot.c` holds the first three game functions. `mainproc` initializes
the OS and starts the idle thread, `thread1_main`. That thread calls
`diCpuTraceInit`, starts `mainThread` (thread 3, priority 10) and drops to idle
priority. `mainproc` and `thread1_main` are DKR's bodies. `bootCheckStack` is
Mickey's shorter stack-check variant.

`mainThread` calls `mainInitGame`, which brings the subsystems up in this
order:

1. `osCreateScheduler`, with the VI mode chosen from `osTvType`.
2. `RevealReturnAddresses` (see [the allocator](#allocator)).
3. `mmInit`, then the rzip work buffer (`func_8004D750`).
4. A scheduler client for the main thread.
5. `viInit`, `piInit`, `rcpInit` and `runlinkInit`, each followed by a
   `mainPreNMI` check.
6. A function in overlay 18 is called, then overlay 18 is freed.

The per-frame loop is `func_80026FB4` in `src/main/main.c`. It has the role of
DKR's `main_game_loop`.

## Which source modules are resident

Some resident and overlay code calls `diRcpTrace(dl, file, line)`, which
records a display-list checkpoint (see [debug facilities](#debug-facilities)).
The `file` arguments are source paths. Where each path is referenced from shows
where that source module's code ended up.

| Path | Copies | Referenced from | Conclusion |
|---|---|---|---|
| `main/main.c` | 6, `0x80081B0C`–`0x80081B48` | `func_80026FB4`, `func_80027FB8` | Resident |
| `track/track.c` | 14, `0x80081540`–`0x80081610` | `func_8000BDB4`, `func_8000E920` | At least partly resident |
| `front/front.c` | 2, `0x800826C0`, `0x800826D0` | `frontUpdate` | At least partly resident |
| `clone` | 2, in overlay 43's image | overlay 43 only | Overlay-only |

These are source-file names. They are not overlay boundaries: nothing says one
source module maps to one overlay. The scheduler agrees about `clone`:
`SC_TASK_CLONE` is one of the seven task types in `include/game/sched.h`.

## Debug facilities

The retail build keeps Rare's debug code. It is the reason so much of the
segment can be identified from strings.

- **Display-list trace** (`diRcpTrace.c`). `diRcpTraceInit` allocates two
  buffers of 100 twelve-byte entries. Each frame, `diRcpTraceReset` swaps
  buffers, and `diRcpTrace` appends (display-list pointer, file, line).
  `diRcpTraceGetInfo` finds the checkpoints on either side of a display-list
  address in the previous frame's buffer.
- **Display-list disassembler** (`diRcp.c`). `diRcpPrintDL` prints a GBI
  display list with every `G_*` command and `RM_*` render mode spelled out.
- **CPU monitor** (`diCpu.c`). It handles exceptions and watchpoints and
  prints a register dump. It calls `runlinkGetAddressInfo` to turn a faulting
  address into an overlay module and offset.
- **Formatted text** (`diprint.c`). `sprintf`, `vsprintf`, `strcpy`, `memset`
  and the `diPrintf` on-screen text system.
- **Debug panel** (`func_800293D0` in `main.c`). It draws a small panel of
  values read from player 0's object.

The version, build date and host strings are described in the module map.

## Translation-unit map

Each row is one or more splat subsegments. "asm" marks hand-written assembly
that stays assembly; the proof for each routine is in
[verified assembly](VERIFIED_ASSEMBLY.md) and `verified_asm.us.txt`.
"Lineage" names the public decompilation whose source file has the same
function order or bodies. JFG is Jet Force Gemini and DKR is Diddy Kong Racing.
A shared lineage does not mean the whole object is byte-identical.

| ROM | Source | Contents | Lineage |
|---|---|---|---|
| `0x1050`–`0x2340` | `audio_manager_1050.c` | Music, ambient and sound-effect API | JFG `audio_manager_1050.c` |
| `0x2340`–`0x3100` | `audiomgr.c`, `amAudioMgrSetScheduleMode.c`, `audiomgr_30E0.c` | Audio thread, DMA and frame handling | JFG `audiomgr.c` |
| `0x3100`–`0x45F0` | `audio_manager_36D0.c` | Positional (XYZ) sound | JFG `audio_manager_36D0.c` |
| `0x45F0`–`0x4F40` | `audio_manager_4C50.c` | Vibrato oscillators | JFG `audio_manager_4C50.c` |
| `0x4F40`–`0xC950` | `objects.c` | Object tables, spawning, per-frame update and draw | JFG and DKR `objects.c` |
| `0xC950`–`0x16140` | `track.c` | Track rendering, sky, lights, collision queries, fog | JFG `track.c` |
| `0x16140`–`0x16A90` | asm `main/trackasm` | Polygon list and compare-mask routines | JFG `hasm/trackasm.s`, shorter revision |
| `0x16A90`–`0x18FF0` | `shadows.c` | Shadow buffers and projection | JFG `shadows.c` |
| `0x18FF0`–`0x19310` | asm `main/shadows_fp*` | Shadow geometry helpers | JFG `shadows_214A0.c` |
| `0x19310`–`0x1AE60` | `lights.c` | Light objects and object lighting | JFG `lights.c` |
| `0x1AE60`–`0x1BE50` | asm `main/lights2` | Lighting pipeline, starfield, CPU line, rain draw | JFG `hasm/lights2.s` |
| `0x1BE50`–`0x1BEA0` | `camlight.c` | Camera-light API, stubbed out | JFG `camlight.c` |
| `0x1BEA0`–`0x1C790` | `spranim.c` | Sprite animation and trigger objects | JFG `spranim.c` |
| `0x1C790`–`0x20020` | `charControl.c` | Player movement and control | JFG `charControl.c` |
| `0x20020`–`0x21DA0` | `models.c` | Model loading and instances | JFG `models.c` |
| `0x21DA0`–`0x21EE0` | `boot.c` | `mainproc`, threads | DKR `main.c` |
| `0x21EE0`–`0x25C20` | `camera.c` | Cameras, viewports, projection, matrices, shake | JFG `camera.c` |
| `0x25C20`–`0x263F0` | `joy.c` | Controllers | JFG `joy.c` |
| `0x263F0`–`0x27760` | `level.c` | Level metadata and lifecycle | JFG `level.c` |
| `0x27760`–`0x2A250` | `main.c` | Game state, main loop, level changes | JFG `main.c` |
| `0x2A250`–`0x2B650` | asm `main/math_util` | Matrix, vector and trig library | JFG `hasm/ido/math_util.s` |
| `0x2B650`–`0x2BCD0` | asm `main/matrix`, `main/math_matrix`, `main/matrix_2BC40` | Matrix construction | JFG `hasm/math_matrix.s` |
| `0x2BCD0`–`0x2C8C0` | `memory.c` | Heap allocator | JFG `memory.c` |
| `0x2C8C0`–`0x2ECA0` | `saves.c` | Rumble, EEPROM saves, Controller Pak files | JFG `saves.c` |
| `0x2ECA0`–`0x2F0D0` | `pi.c` | Asset table and cartridge DMA | JFG `pi.c` |
| `0x2F0D0`–`0x2F400` | `screen.c` | Compressed full-screen images | JFG `screen.c` |
| `0x2F400`–`0x30CD0` | `rcpFast3d.c` | RCP tasks and screen clears | JFG `rcpFast3d.c` |
| `0x30CD0`–`0x323A0` | `sched.c` | Game scheduler | JFG `sched.c` |
| `0x323A0`–`0x323E0` | `rsp_segment.c` | Segment-table display-list helper | DKR `set_rsp_segment.c` |
| `0x323E0`–`0x33FA0` | `runlink.c` | Runtime overlay linker | JFG `runLink.c` |
| `0x33FA0`–`0x34180` | asm `main/trapDanglingJump` | Overlay call trampoline | JFG `hasm/ido/trapDanglingJump.s` |
| `0x34180`–`0x34E60` | `gameVi.c` | Video modes and framebuffers | JFG `gameVi.c` |
| `0x34E60`–`0x37680` | `textures_34E60.c`, `texEnableModes.c`, `textures_35024.c`, `texLoadTextureAddr.c`, `textures_354C8.c`, `initColourCycle.c` | Textures and sprites | JFG `textures.c` |
| `0x37680`–`0x37D50` | `frontend_37680.c` | Colour cycles, screen load and draw | JFG `textures.c`, `screen.c` |
| `0x37D50`–`0x39350` | `frontend_37D50.c` | Front-end backdrop and transitions | Mickey only |
| `0x39350`–`0x3B1A0` | `menu.c` | Front-end modes, resources and settings | JFG `menu.c` |
| `0x3B1A0`–`0x3B480` | `menu_3B1A0.c` | Track names, character codes | Mickey only |
| `0x3B480`–`0x3D5F0` | `weather.c`, asm `main/weather_snow_asm`, `weather_tail.c` | Snow and rain | JFG and DKR `weather.c` |
| `0x3D5F0`–`0x43470` | `particles.c` | Particle system | JFG `particles.c` |
| `0x43470`–`0x45760` | `diprint.c` | Formatting and debug text | JFG `diprint.c`, DKR `printf.c` |
| `0x45760`–`0x459C0` | `diRcpTrace.c` | Display-list trace | JFG `diRcpTrace.c` |
| `0x459C0`–`0x465B0` | `diRcp.c` | Display-list disassembler | JFG `diRcp.c` |
| `0x465B0`–`0x47A60` | `diCpu.c` | CPU exception and debug monitor | JFG `diCpu.c` |
| `0x47A60`–`0x47A70` | `get_stack_pointer.c` | `stack_pointer` | JFG `diCpuTraceCurrentStack` |
| `0x47A70`–`0x4BC40` | `fx.c` | Cones, wakes, ripples, screen effects | JFG `fx.c` |
| `0x4BC40`–`0x4E1E0` | `font.c` | Fonts and text windows | JFG `font.c` |
| `0x4E1E0`–`0x4EA60` | `gzip.c` | PI manager start, rzip front end, Huffman tables | DKR `gzip.c` |
| `0x4EA60`–`0x4F4E0` | asm `main/gzip_asm` | Inflate core | DKR `hasm/gzip_asm.s` |
| `0x4F4E0`–`0x4FC30` | `block_4F4E0.c` | Dialogue and subtitle text | DKR `game_text.c`, JFG `subtitles.c` |
| `0x4FC30`–`0x505E0` | asm `libultra/exceptasm` | Exception handler | libultra |
| `0x505E0`–`0x506D0` | `libultra/createthread.c` | `osCreateThread` | libultra |
| `0x506D0`–`0x50820` | `block_506D0.c` | Perspective matrix | libultra `guPerspectiveF` variant |
| `0x50820`–`0x50C00` | asm `main/refractOutputAssembler` | Refraction output | JFG `hasm/refractOutputAssembler.s` |
| `0x50C00`–`0x58570` | `anim.c` | Path animation, collision response, `fmvInit` | JFG `anim.c`, `hit.c`, `fmv.c` |
| `0x58570`–`0x58C10` | `flash_58570.c`, `libultra/osFlashClearStatus.c`, `flash_5885C.c` | Flash library | libultra |
| `0x58C10`–`0x58E50` | `flash_58C10.c` | Transfer Pak helpers | Mickey only |
| `0x58E50`–`0x59B90` | `vehicle_sounds.c` | Racer engine sounds | Mickey only |
| `0x59B90`–`0x59BF0` | `osBootRamTest.c` | CIC 6105 RAM test words | JFG `osBootRamTest.c` |
| `0x59BF0`–`0x59DB0` | asm `main/conv_mult_matrix` | Float-to-fixed matrix list conversion | JFG `conv_mult_matrix`, shorter revision |
| `0x59DB0`–`0x5B300` | asm `main/gen_anim_data` | Animation-frame decoder | JFG `gen_anim_data` role |
| `0x5B300`–`0x5C310` | `models_5B300.c` | Model animation and matrices | JFG `models.c`, `camera.c` |
| `0x5C310`–`0x5E6B0` | `gsSnd.c` | Rare sound player | JFG `gsSnd.c` |
| `0x69240`–`0x69440` | `math_atan.c` | `atan2f` | JFG `math_atan.c` |
| `0x6AC10`–`0x6ACF0` | `math_acosf.c` | `acosf` | JFG `math_acosf.c` |
| `0x6AF90`–`0x6B1A0` | `math_arc.c` | Arc-sine and arc-cosine tables | JFG `math_arc.c` |

Source files are under `src/main/` unless the path says otherwise. Asm entries
are generated by splat into `asm/` and are not tracked.

### Data and BSS

Most of `.data` and `.rodata` is still owned by anonymous yaml blocks. A TU
owns its own data only where the yaml carves a range for it, for example
`main/sched` `.data` at ROM `0x7B260` and `main/font` `.rodata` at `0x849F8`.
The carved ranges include the switch jump tables and literal pools those TUs
emit.

Ten files hold only data or BSS. Each is linked at its own address in the yaml,
apart from the code that uses it:

| File | Holds |
|---|---|
| `object_loader_state.c` | Object-loader state words at `0x800C9470` |
| `menu_cursors.c` | Four front-end pointer cells at `0x800D3140` |
| `menu_buttons.c` | Two four-word button arrays at `0x800D3170` |
| `menu_resources.c` | The front-end resource cache at `0x800D31C8` |
| `fx_texture_buffers.c` | Four effect texture slots, two buffers each, at `0x800D60B0` |
| `font_state.c` | Font, dialogue-element and window state at `0x800D60E0` |
| `font_scratch.c` | Font string scratch pointers at `0x800D6640` |
| `motion_blur_enable.c` | The motion-blur enable flag, `D_8007A20C` |
| `motion_blur_pending.c` | The motion-blur pending flag, `D_8007A410` |
| `fxTextureCallbacks.c` | The four-slot procedural-texture callback table |

## Building resident code

The Makefile compiles `src/main/*.c` with IDO 5.3 at `-O2 -mips2 -32`. The
project default is `-mips1`. Game code is `-mips2` because the ROM uses a loaded
register in the very next instruction, which IDO allows only from MIPS II. At
`-mips1` the assembler inserts load-delay `nop`s the ROM does not have.

Per-file deviations, each forced by a function that does not match otherwise:

| Flags | Files |
|---|---|
| adds `-Wab,-r4300_mul` | `objects`, `track`, `shadows`, `lights`, `spranim`, `charControl`, `camera`, `rcpFast3d`, `frontend_37D50`, `particles`, `diprint`, `fx`, `block_506D0`, `anim`, `vehicle_sounds`, `models_5B300`, `audio_manager_36D0`, `audio_manager_4C50` |
| `-g -mips2 -32 -Wab,-r4300_mul` | `math_atan`, `math_acosf`, `math_arc` |
| `-g -mips2 -32` | `gsSnd` |
| adds `-Wo,-loopunroll,0` | `saves` |
| `-dollar -mips1 -32 -Wab,-r4300_mul`, direct `cc` | `get_stack_pointer` |

`-Wab,-r4300_mul` makes the assembler separate adjacent multiplies for the
VR4300 hazard. It is set per TU on measurement: some function in the TU matches
only with it. Bare `-g` reproduces `gsSnd`'s duplicated epilogues, which
`-O2` does not. The three maths objects are byte-identical to JFG's, which JFG
builds with bare `-g`; at `-O2`, `atan2f` comes out at the wrong size. The
reason for each rule is in a comment next to it in the `Makefile`. Background
is in [flags and phases](compiler/flags-and-phases.md).

Some objects have a `POSTPROCESS` step. These steps trim IDO's section padding
back to a measured end, rename or weaken data symbols, or add or rebind
relocation records. None of them changes an instruction word
([ADR 0002](adr/0002-no-post-compile-instruction-editing.md)). The textures
unit is the clearest case: `textures_34E60`, `textures_35024` and
`textures_354C8` are 4-byte-aligned slices of one original object, and IDO
pads each standalone `.text` to 16 bytes, so the padding is trimmed.

### Calls into overlays

Resident C calls overlay functions by their export names, declared in
`include/game/overlay_exports.h`. After compilation, `tools/trap_names.py`
renames those undefined references to `TrapDanglingJump`, which is what the
shipped `jal` targets. At run time the trampoline looks the call site up in
the main relocation table, loads the overlay if needed and jumps to the real
function. The mechanism and the generated list of trapped names are described
in [the overlay system](overlays.md).

## Subsystems

### Audio

Four TUs form Rare's audio manager on top of libultra `n_audio`.

- `audio_manager_1050.c` is the public API: tunes (`amTunePlay`,
  `amTuneSetFade`, `amTuneSetVolume`, channel masks), ambient sequences,
  ditties and sound effects (`amSndPlay`, `amSndSetVol`, `amSndSetPan`).
  `amAudioTick` runs the fades and the delayed-sound queue each frame.
- `audiomgr.c` is the audio thread and its DMA callback
  (`audioManager_DMAInitProc`). The two small files that follow it,
  `amAudioMgrSetScheduleMode.c` and `audiomgr_30E0.c`, are later functions of
  the same unit, split at measured function boundaries.
- `audio_manager_36D0.c` places sounds in 3D: `amSndPlayXYZ`,
  `amSndSetXYZ`, `amCalcSfxStereo` and the per-level audio map
  (`amPlayAudioMap`). `audspat_jingle_off` keeps its tier-A reference name
  although JFG calls the same routine `amAmbientPause`; the module map explains
  that choice.
- `audio_manager_4C50.c` holds the vibrato oscillators (`amVibratoInit`,
  `amUpdateOsc`, `_depth2Cents`).

`gsSnd.c` is Rare's sound player (`gsSndpNew`, `gsSndpStop`, volume and
priority control). Its whole `.text` is byte-identical to JFG's built
`gsSnd.c.o` under relocation masking.

`vehicle_sounds.c` keeps two positional sounds on each active racer and
updates their position, volume and pitch from speed and camera distance.
`func_80058EF4` computes a natural logarithm by series; the updater scales it by
1200/ln 2 to turn a pitch ratio into cents. The file name is descriptive; no
public decompilation has this unit.

### Objects

`objects.c` is the object system. Its main entry points are:

- `func_80004C28`, which loads one object-table section from ROM into a new
  `0x3000`-byte heap and adjusts its records for the current game options;
- `func_8000590C`, which spawns one object from a spawn packet;
- `func_8000784C`, the per-frame update pass, which updates each active
  object, defers four object classes to a bounded pending list and finishes
  with the lighting and audio passes;
- `func_80009F74`, which picks an object's distance tier and calls its
  renderer;
- `GetRomlistInfo`, which returns a level romlist's address and size.

Several bodies are adapted from DKR's `objects.c`; each carries its own
`PROVENANCE` note.

### Track

`track.c` is one TU from the update, draw and sky routines through texture
scrolling, track lights, spatial queries and fog. `func_8000BDB4` draws the
track. The `trackLight*` functions manage a pool of `TrackLight` records.
The `trackSetFog`, `trackGetFog`, `trackChangeFog` and `trackFadeFog` family
controls fog. The BSP and bounding-box queries (`func_8000F82C` to
`func_8000FEEC`) follow DKR's `traverse_segments_bsp_tree` and
`get_inside_segment_count_*` routines.

`main/trackasm` holds four hand-written routines used by the track code:
`trackMakePolylist`, `getXZCompareMask`, `getYCompareMask` and `trackLightAsm`.
They are shorter revisions of JFG's `trackasm.s` and stay assembly.

### Shadows and lights

`shadows.c` allocates and switches the shadow buffers (`shadowInitBuffers`,
`shadowChangeBuffer`) and generates shadow geometry (`shadowGenerate`). The four
routines that follow it, `shadowBoxPolyOverlap`, `shadowBoundingBox`,
`func_80018544` and `func_80018654`, use odd single-precision FP registers and
stay assembly. In JFG they are the `shadows_214A0.c` unit.

`lights.c` manages light objects: `setupLights`, `addObjectLight`,
`changeLightColour`, `lightUpdateLights`, and per-object lighting
(`lightInitObjectLighting`, `lightSetObjectLight`). `main/lights2` is JFG's
whole hand-written `lights2.s`: the lighting pipeline plus `starfieldFastMove`,
`cpuLine` and `rainFastDraw`.

`camlight.c` keeps JFG's eight `camlight*` entry points in JFG's order, but
each one is an empty stub in Mickey.

### Sprite animation and player control

`spranim.c` holds the control routines for sprite-animation, texture-scroll,
effect-box and range-trigger objects.

`charControl.c` moves the player characters. It reads the joypad
(`controlReadJoypad`), updates orientation and velocity (`dAngle`,
`controlFSUvels`), resolves ground collision, requests rumble
(`controlSetRumble`) and keeps a saved start position
(`controlSetPlayerSetup`). Its single-precision literal pool is kept as
`GLOBAL_ASM` read-only cells between the functions, in owning-function order.
Written as C literals, the constants would be emitted after all of the TU's
`GLOBAL_ASM` cells, at the wrong addresses.

### Models and animation

`models.c` loads and frees models (`modLoadModel`, `modFreeModel`), builds
their display lists (`makeModelGfx`) and suspends and resumes model textures.

`models_5B300.c` loads animation tables and reference-counted animations, and
builds model matrices (`func_8005AF14`). `camConvertMatrixList` appends a
matrix list to a conversion queue. `func_8005A770` runs `main/conv_mult_matrix`,
a hand-written float-to-fixed conversion, over the queue and clears it.
`main/gen_anim_data` is a hand-written decoder for the animation-frame
bitstream.

`anim.c` is one source subsegment with three parts in JFG's order: path
animation sequences (`animseq*`), collision response in the style of JFG's
`hit.c`, and `fmvInit`. No internal object boundary has been proved, so it stays
one file.

### Game state, levels and controllers

`main.c` holds the game state machine: `mainInitGame`, the frame loop
`func_80026FB4`, `mainChangeLevel`, game-window sizing and `mainPreNMI`.

`level.c` returns level metadata (`levelGetName`,
`levelGetTune`, `levelGetScreenMode`), runs `levelInit` and `levelFreeAll`, and
animates level colour cycles. Compared with JFG it lacks
`levelGetWorldRegions` and four trailing flag accessors.

`joy.c` reads the controllers (`joyInit`, `joyRead`), maps buttons per player,
clamps the analogue stick and holds the CIC security helper
(`joySetSecurity`, `arithmeticFunction`).

### Camera

`camera.c` manages six cameras: mode, field of view and zoom, split-screen
viewports (`camSetUserView`, `camGetWindowLimits`), projection setup
(`camSetProjMtx`, `camStandardPersp`, `camStandardOrtho`), sprite and model
matrices (`camDoSprite`, `camPushModelMtx`), point projection
(`camProjectPoint`, `camReversePoint`) and screen shake (`camStartShake`,
`camTick`). `-Wab,-r4300_mul` is fixed by `camGetProjZ`'s dot product.

### Maths

`main/math_util` is JFG's hand-written `math_util.s` in JFG's order, plus two
routines JFG lacks (`func_800299E8`, `func_8002A414`). It holds the matrix,
vector, interpolation and trigonometry helpers (`mtxf_mul`, `mathOneFloatRPY`,
`pointListRPY`, `Arctanf`).

`main/matrix` and `main/math_matrix` are the routines of JFG's hand-written
`math_matrix.s`. The first is a shorter revision of
`matrix_SCL_RPY_XYZ`; the other four are byte-identical. `main/matrix_2BC40`
(`func_8002B040`) is libultra's `guMtxXFMF` with the translation terms removed
by hand.

`math_atan.c`, `math_acosf.c` and `math_arc.c` sit among the `n_audio` objects
and are built with bare `-g`. `block_506D0.c` holds `func_8004FAD0`, a variant
of libultra's `guPerspectiveF` that uses Mickey's angle helpers. Its declared
locals size the frame; read the comment in the source before removing any.

### Allocator

`memory.c` is the heap. `include/game/memory.h` defines the pool and slot
records.

- `mmInit` makes the main pool from the end of BSS (`0x800D8750`) up to
  `0x80400000`, or `0x80600000` when the `mmExtended` flag is set, with
  `0x640` slot records.
- There are four pool records: main, object and two unused.
  `mmAllocRegion` carves a sub-pool out of the main pool.
- `mmAlloc` and `mmAlloc2` allocate from the main pool. `mmAllocR` allocates
  from a given pool. `mmAllocAtAddr` allocates at a fixed address.
- `mmFree` frees at once when the delay is zero. Otherwise it queues the
  address with the current delay (`mmSetDelay`; `mmInit` sets 2). The queue
  holds 256 entries. `mmFreeTick` counts the delays down each frame. When free
  memory falls below `0x14000` it first calls `ReleaseUnusedLinkSlots` in
  `runlink.c`.
- `align16`, `align8` and `align4` round addresses up.

Every allocation carries a colour tag. If no explicit tag is set, `mmAlloc`
tags the block with the calling overlay module and offset from
`runlinkGetAddressInfo`. The caller's address comes from a local initialized to
the sentinel `0x666`. `RevealReturnAddresses` in `main.c` runs once at boot. It
walks a five-entry function table ending at `D_8007A244`. In each function's
first 64 instructions it rewrites the first ADDIU whose immediate is `0x666`
into a move from `$ra` to the same register. The `0x666` locals in `mmAlloc`,
`mmAlloc2`, `mmAllocAtAddr` and `mmFree` are these sentinels. They look dead
in C but the game patches them at run time, so they must stay.

### Saves, cartridge DMA and RCP

`saves.c` starts and stops rumble (`rumbleStart`, `rumbleTick`), reads and
writes EEPROM save records with checksums (`packCalculateGameChecksum`), and
wraps the Controller Pak file API (`packOpen`, `packDirectory`,
`packReadFile`, `packWriteFile`). `font_codes_to_string` and
`string_to_font_codes` convert between strings and font codes. The
`-Wo,-loopunroll,0` flag is set because the target's slot-reset loop is not
unrolled.

`pi.c` reads the asset table (`piInit`) and loads assets from cartridge:
`piRomLoad`, `piRomLoadCompressed`, `piRomLoadSection` and the raw `romCopy`.
Asset formats are in [asset loading](asset-loading.md).

`screen.c` loads and draws compressed full-screen images (`screenLoad`,
`screenDraw`).

`rcpFast3d.c` builds the graphics task (`rcpFast3d`), waits for the RDP and
clears the colour and depth buffers (`rcpClearScreen`, `rcpClearZBuffer`).
`rcpInit` creates the RCP message queues.

`sched.c` is Rare's scheduler: `osCreateScheduler`, client registration,
the retrace, RSP and RDP handlers and task dispatch (`__scHandleRetrace`,
`__scExec`, `__scSchedule`). `osScGetTaskType` returns the name of each of the
seven task types listed in `include/game/sched.h`. `osScGetCmdQ` and
`osScGetInterruptQ` are named on a two-word argument recorded in the module
map.

### Runtime linker

`runlink.c` loads overlays, applies their relocations and resolves exported
symbols: `runlinkDownloadCode`, `ProcessRelocationEntry`, `runlinkFreeCode`,
suspend and resume, and `runlinkGetAddressInfo`. The struct layouts are in
`include/game/runlink.h`. The source header lists where Mickey differs from
JFG, including the corrected `MipsInstruction` field order. `TrapDanglingJump`
is the trampoline described above. The format and tables are in
[the overlay system](overlays.md).

### Video

`gameVi.c` owns the VI and the framebuffers. `viInit` creates the VI message
queue and scheduler client, allocates the first framebuffer and sets mode 0.
`viChangeMode` reallocates the framebuffers and the depth buffer for the new
resolution, then resets frame pacing and timing. `viGetOsViMode` maps a video
mode index to its `OSViMode`. `viFrameSync` and `fb_swap` pace and swap
frames. Other functions hold triple buffering (`viSetTrippleBuffer`), the
widescreen adjustment and screen-size queries. The function order is JFG's `gameVi.c`.

### Textures and colour cycles

`0x34E60`–`0x37680` is the textures unit, split into six files at function
boundaries: initialization and mode flags, texture loading and freeing
(`texLoadTexture`, `texFreeTexture`), sprites (`texLoadSprite`,
`texAnimateSprite`) and texture state for display lists (`texDPTextureX`).

`frontend_37680.c` holds the colour-cycle and mix-cycle animators
(`updateColourCycle`, `updateMixCycle`) and a second pair of screen-image
routines, `func_80036DD0` and `func_80036F08`, shaped like `screenLoad` and
`screenDraw`.

### Front end

`frontend_37D50.c` is Mickey's own front-end backdrop and transition code. It
fills a 17×17 vertex grid (`func_800371BC`) that `func_800378A4` shades, and
runs the fade state machine (`func_800376CC`). JFG's `menu.c` has no
counterpart.

`menu.c` is the front end proper: `initFront`, the mode switch
(`frontSetMode`, `frontUpdate`), resource lists (`loadFrontEndList`,
`freeFrontEndList`), rectangle and object drawing, and the settings accessors
for language, screen mode, widescreen, stereo, volumes and two-player split.
Settings live in packed bit fields; the getters and setters must preserve the
neighbouring bits.

`menu_3B1A0.c` looks up a track name from its key (`func_8003A5A0`, which
returns the `"UNKNOWN TRACK"` string when no key matches). It also maps
characters to the game's 29-symbol code: `A`–`Z` are 0–25, then `?`, `!` and
`*`.

### Weather

`weather.c` sets up and runs snow and rain: `setupWeather`, `changeWeather`,
`doWeather`, `snow_render`, and the rain routines (`rain_update`,
`rain_render_splashes`, `rain_lightning`, `rain_sound`). `weather_clip_planes`
keeps its tier-A DKR name. `snow_update` and `snow_vertices` are hand-written
and live in `main/weather_snow_asm`, between the two C files.
`weather_tail.c` holds the two functions after them.

### Particles and effects

`particles.c` holds the particle system: triggers (`partInitTrigger`,
`partUpdateTriggers`), emitters, the per-type movement routines (adapted from
DKR's `move_particle_*`), `partUpdateParticles` and `partDraw`.
`reset_particles` is byte-identical to DKR's. Mickey has two more 12-byte state
setters than JFG before `partUpdateTriggers`.

`fx.c` starts at JFG's `fxFreeCone`; Mickey lacks JFG's earlier level-effect
functions. It holds cone effects (`fxAllocateCone`, `fxDrawCone`), wakes
and ripples (`wakeSetupRipple`, `wakeDraw`), queued screen effects
(`fxQueueScreenEffect`) and CPU-generated textures (`fxGenerateTextures`).
The procedural-texture callbacks are the table in `fxTextureCallbacks.c`.
Its first slot is an overlay 64 function.

### Fonts and text

`font.c` draws text and dialogue windows: `fontPrintXY`, `fontStringWidth`,
the `fontWindow*` family and `fontCreateDisplayList`. The boundary is set by
JFG's first `font.c` function at `0x4BC40` and the separate PI-manager code at
`0x4E1E0`.

`block_4F4E0.c` initializes dialogue text and shows timed subtitles
(`func_8004E9F8`, `func_8004EC60`, `func_8004EED0`), following DKR's
`game_text.c` and JFG's `subtitles.c`.

### Decompression

`gzip.c` starts with `func_8004D5E0`, a copy of libultra's
`osCreatePiManager`. The rest is the rzip front end: `func_8004D750`
allocates the work buffer, `func_8004D7E0` decompresses through
`gzip_inflate_block`, and `func_8004D840` is DKR's `huft_build`.
`main/gzip_asm` is DKR's whole hand-written inflate core.

### Flash, Transfer Pak and boot checks

`flash_58570.c`, `libultra/osFlashClearStatus.c` and `flash_5885C.c` are the
libultra flash library (`osFlashInit`, `osFlashReadArray`). The original object
ends at `0x58C10`. Its final alignment word at `0x58C0C` is a four-byte asm
subsegment because the split C objects cannot emit it.

Despite its name, `flash_58C10.c` is game code for the Transfer Pak: it checks
the connector, reads the cartridge ID (`func_80058240` returns it) and queues
reads and writes.

`osBootRamTest.c` checks and clears the two test words the CIC 6105 writes near
the end of RDRAM.

## Hand-written assembly

These resident subsegments are hand-written in the original and stay assembly.
Each routine's proof is in [verified assembly](VERIFIED_ASSEMBLY.md).

| Subsegment | Routines |
|---|---|
| `entrypoint` | Reset entry |
| `main/trackasm` | `trackMakePolylist`, `getXZCompareMask`, `getYCompareMask`, `trackLightAsm` |
| `main/shadows_fp`, `_19144`, `_19254` | `shadowBoxPolyOverlap`, `shadowBoundingBox`, `func_80018544`, `func_80018654` |
| `main/lights2` | Nine lighting and drawing routines |
| `main/math_util` | The maths library |
| `main/matrix`, `main/math_matrix`, `main/matrix_2BC40` | Matrix construction |
| `main/trapDanglingJump` | `TrapDanglingJump` |
| `main/weather_snow_asm` | `snow_update`, `snow_vertices` |
| `main/gzip_asm` | The five `gzip_inflate_*` routines |
| `libultra/exceptasm` | Exception handler and thread dispatcher |
| `main/refractOutputAssembler` | `refractOutputAssembler` |
| `main/conv_mult_matrix` | Matrix-list conversion |
| `main/gen_anim_data` | Animation-frame decoder and its helpers |

## Source conventions

- A name taken from another decompilation is adopted only under the rules in
  [the module map](modules.md). Otherwise the address label `func_<VRAM>`
  stays. JFG address placeholders are never imported.
- Every adapted body or layout carries a `PROVENANCE` comment at the point of
  use ([clean-room policy](CLEANROOM.md)).
- Many functions match only with a particular source shape: a declaration
  order, a statement on the same line as a loop, a re-read field, an unused
  local. Most are explained in a comment above the function. Do not tidy them
  without running `gmake verify`. Forms a reviewer would question are listed in
  [the source review queue](cleanup-queue.md).

## Open items

- `0x76D10`–`0x76E60` is unidentified and kept as `bin`. It calls into a
  non-resident address, so it is not plain resident text.
- Some resident functions keep address labels because no evidence supports a
  better name. The count is in [the roadmap](ROADMAP.md).
- Several source-file headers still describe the initial split, for example
  saying that functions remain `GLOBAL_ASM`. All resident C is matched; the
  only `GLOBAL_ASM` left in `src/main/` is `charControl.c`'s literal cells.

The working records behind this document, including the per-function match
ledgers, the reference-scan rankings and the boundary censuses, are in
`matching-complete:docs/resident.md`.
