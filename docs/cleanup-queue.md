# Source review queue

These functions match the ROM byte for byte, but their C keeps a form a
reviewer would question: an empty block or condition, an identity operation, an
unused declaration that holds a stack slot, or statements laid out for the
scheduler. Each form steers IDO's register allocation or scheduling to the
retail output, and each is explained by a comment at the point of use. The
functions count as matched. Replacing the forms with natural C that compiles to
the same bytes is quality work, not a correctness gap.

[ADR 0017](adr/0017-causal-exploration-and-risk-proportional-validation.md)
admitted these forms. It never permits adding an inert operation to bring a
non-exact candidate closer, and trading one inert form for another is not a
fix.

## Working an entry

- Edit only the function, plus the overlay's own header for an overlay
  function. Keep physical source lines: IDO output can depend on them.
- Compare the function's bytes in a direct compile with the object's own flags
  first ([matching workflow](compiler/matching-workflow.md)). Then run
  `gmake -j8`, `gmake verify`, `gmake check-overlay-syms` for an overlay, and
  `gmake promotion-proof SYMBOL=<name>`.
- The last column records what removing the form measured and which rewrites
  have already failed. Do not repeat them without a new idea; add what you
  measure.
- Remove the row when the function has no questionable form left, and rewrite
  the comment at the point of use to explain the code as it is.

Rule identifiers such as L99 are defined in the
[compiler notes](compiler/README.md).

## Resident code

| Function | File | Form | Removing it |
|---|---|---|---|
| `animseqFreeGroup` | `src/main/anim.c` | `(pathIndex ^ 0)` loop test; three cursor setups packed on the `do {` line | Every plain loop (`for`, `while`, `<=`, `s16`/`u16` index, pre-increment) turns the `slti` into a `bne` against 0x100 held in a saved register, +2 words. Splitting the packed line reorders two relocations. |
| `func_80051364` | `src/main/anim.c` | two `duration ^= 0U` copies | Without the first, `a0` and `v1` swap (9 words). Without the second, 223 words differ, or 9 if `adjustedRate` rereads the duration field. |
| `func_80023598` | `src/main/camera.c` | single-execution region at the display-list join | 117 words differ without it. |
| `func_8001D2A0` | `src/main/charControl.c` | global self-assignment after the overlay call | IDO then shares `&D_800CB300` across the camera-count call, +1 word. `+=`, `&D_800CB300[i]` and a cast do not help. |
| `diRcpMoveWd` | `src/main/diRcp.c` | duplicated empty `command` read and the `command = index` store in the `G_MW_FOG` case | Either removed merges the six empty cases into the exit (-12 words). A dead `name` local per case also merges them and adds strings to `.rodata`. Guarding the final print on `command` does not reproduce. |
| `func_800580F0` | `src/main/flash_58C10.c` | three single-call `do {} while (0)` wrappers; unused `OSPfs *pfs` and an `(OSPfs *)(s32)` cast | Removing any wrapper keeps `&D_800D7830` in `s0`: 2 words fewer, frame 0x38. |
| `func_8004B1DC` | `src/main/font.c` | empty duplicated colour-global test; redundant `u8` width mask | Without the test `s3` and `s4` swap (25 words); without the mask 30 words differ. |
| `func_8004C690` | `src/main/font.c` | OR-zero copy-loop increment; unused `unused1`, `unused2` | 67 words differ without the increment form. |
| `func_80036DD0` | `src/main/frontend_37680.c` | all-ones mask on a compressed address | Declaring `compressedAddr` as `u8 *` without the mask gives the right instructions, but the frame grows 8 bytes and two instructions swap. Mask-free `u32` forms are one instruction longer. |
| `func_80037414` | `src/main/frontend_37D50.c` | `savedInTicks` copy of the duration | Dropping the copy shrinks the frame 8 bytes: the target gives it its own slot. Re-spelling the duration expression differs in 171 words. Sixteen three-argument `TrapDanglingJump` spellings failed earlier. |
| `func_80038190` | `src/main/frontend_37D50.c` | cursor and loop-index OR-zero probes | All five are needed. `row += 4`, `row * 0x280` and `<` loops differ in 20 to 155 words. |
| `wakeAllocate` | `src/main/fx.c` | empty region, two XOR-zero copies, four dead tail products | Removing the region: 12 words. The tail products: 14. Either XOR copy: about 320. Moving the constant assignments does not help. |
| `mmFreeTick` | `src/main/memory.c` | empty `D_800D21B0 < 0xC000` guard in the low-memory branch | JFG's version re-reads free RAM there and calls a module Mickey does not link. Any second reference to `D_800D21B0` after the call reproduces the target, but only as a dead read; no live use exists. |
| `freeFrontEndItem` | `src/main/menu.c` | four `(void *)(s32)` destructor-argument casts | Without them the cache word loads straight into `a0`. The casts do not establish an original integer-valued resource API. |
| `func_8003A754` | `src/main/menu_3B1A0.c` | empty record/base inequality test | The inner counter takes `v0` (20 words). Returning `base` does not reproduce. |
| `func_8000590C` | `src/main/objects.c` | dead `aligned` pointer reused as the `unk48` nested integer | Any dead `s32` local takes `s1` where the target has `a0` (3 words). A new local grows the frame (37 words); reusing `offset` gives 14. |
| `func_80006B04` | `src/main/objects.c` | empty `do {} while (0)` before the `slots` read-back; `volatile s32 packetId` parameter | No region-free spelling reproduces the `t1`/`t2` split, including block scope, reading `slots` in the count test or at declaration, and nine other orders. An empty `if (count != 0) {}` is exact but just as inert. |
| `func_8000BB84` | `src/main/objects.c` | empty constant-true region before reflection scaling | The scale needs a block boundary: without it the function is 3 words longer. A separate or block-scoped scale local misses. |
| `runlinkEnsureJumpIsValid` | `src/main/runlink.c` | empty `overlayCount` test and two `if (1) {}` blocks | None can be removed alone. |
| `__scHandleRSP` | `src/main/sched.c` | `do {} while (0)` in the not-yielded branch | The task-flags test is compiled code (`flags & 7` and a branch). Removing the region leaves a 2-word store-order difference that line placement does not fix. |
| `func_8001B798` | `src/main/spranim.c` | unreachable floating seed guarded by an unused parameter, comparison carriers, distance clears, dead radius read, single-execution region | Removing any one form alone misses by 6 to 164 words. The guarded condition is compiled code (9 words). |
| `effectboxControl` | `src/main/spranim.c` | one-statement region around the owner-pointer store | Removing the region, the `object`/`hit` copy or restructuring the test misses by 47 to 50 words. |
| `func_80035E88` | `src/main/textures_354C8.c` | empty texture-pointer test, inherited from the donor | Every temporary after the first call moves down one register (21 words). Recasting `dlist` or re-spelling the store or test does not help. |
| `sprDPset` | `src/main/textures_354C8.c` | empty `frameIndex` and `tableFlags` tests; unused `s32 pad` | Without `if (frameIndex)`: 429 words, +3. Without `if (tableFlags)`: `v0`/`v1` swap. Struct copies and an `upper` pointer local do not help. |
| `texDPTextureX` | `src/main/textures_354C8.c` | dead settings-word read | The two shifted `tableFlags` values swap `v0` and `v1` (5 words). Pointer, struct-copy, temporary and store-order spellings do not help. |
| `func_80010654` | `src/main/track.c` | redundant unsigned-halfword mask | The temporaries shift (7 words). `(u16)`, `(u32)`, `(s32)`, `*entry`, `planes + edge` and `s32`/`u32` `edge` fail. |
| `func_80010B4C` | `src/main/track.c` | `bit = bit \| 0` in the retry loop | `s6` and `s7` swap. Initializer and declaration orders and a `for` loop do not help. |
| `func_80011980` | `src/main/track.c` | two pointer OR-zero identities and two short-circuited zero guards | Removing the identities or the second guard misses by over 200 words; the first guard alone, by 18. |
| `func_80011CDC` | `src/main/track.c` | one-statement record-address region | Without it, or with `for`/`while` loops, the function is 347 words against 342. |
| `func_8000E5EC` | `src/main/track.c` | dead `resultCount = segmentCount` inside the camera-segment product | A plain multiply differs in 12 words. Using `resultCount` as a real segment-count carrier gets to 9. The store into `j` matches but is just as dead. |
| `trackChangeFog` | `src/main/track.c` | empty `if (1)` block | x, z and the radius take different float registers (14 words). Operand order, a `for` loop and DKR's index assignment do not help. |
| `func_8005830C` | `src/main/vehicle_sounds.c` | empty camera-pointer test | `cameras` and the 0x54 stride constant swap `s6` and `s7` (6 words). |

## Overlay code

| Function | File | Form | Removing it |
|---|---|---|---|
| `overlay1FindType5ByKey` | `o001/overlay_001.c` | single-pass `do {} while (0)`; `(*record).key` | The region keeps the cursor in `a0` and the record in `v1` (L97). `(*record).key` reaches cfe as a different tree from `record->key` and loads the key byte first. |
| `overlay1AllocateRecord` | `o001/overlay_001_tail.c` | `& 0xFFFF` on a `u16` flags read | The mask sets the temporary-FIFO phase (L65). |
| `overlay1ConsumeNearbyPending` | `o001/overlay_001_tail.c` | empty object-pointer test before the state read | 12 words. Moving the load inside a null check: 40 words, four more instructions. |
| `overlay1FindBestRecord` | `o001/overlay_001_tail.c` | dead `value = 0`; packed countdown/group line | The dead store reserves the `a1` pool colour; the packed line emits the group load before the countdown. Variants differ in 12 to 18 words. |
| `overlay1StartTimerCallbacks` | `o001/overlay_001_tail.c` | empty `if (entry->mask) {}` after the callback | Not yet measured alone. |
| `overlay1UpdateAimedTransient` | `o001/overlay_001_tail.c` | `if (1)` region and an alias swap | Removing the region: 72 words; the alias swap: 46. The null-spawn branch reloads a stack slot written only on success and mode 13 uses it as a pointer; which callers can fail allocation in that mode is unestablished. |
| `overlay1UpdateCountdown` | `o001/overlay_001_tail.c` | impossible empty pointer/mask condition; packed statement line | `mode = 0x78` must be a live web loaded early in `a1`, and the condition supplies that use. Natural forms differ in 10 to 19 words. |
| `overlay1UpdateObjectPhysics` | `o001/overlay_001_tail.c` | two empty call-result tests | Without the `func_800299E8` test, two loads swap after the call (4 words); without the predicate test, 11. |
| `overlay1UpdateValueCache` | `o001/overlay_001_tail.c` | `return remaining * 0` | The counter takes `v0` instead of `a2` (15 words at best). `return 0`, declaration orders, a result variable, loop forms, an else branch and flipped or `>` tests fail. |
| `overlay3FindClosestObject` | `o003/overlay_003.c` | unused `pad` | Holds the 0x78 frame. |
| `overlay3SelectScoredObject` | `o003/overlay_003.c` | unused `Overlay3Object **cursor` | Holds the 0x80 frame: one pointer declaration fewer gives 0x78 and 7 words differ. An unused `f32` is eliminated and does not hold it. |
| `overlay7FillValues` | `o007/overlay_007.c` | empty duplicated `!value` condition | Two caller-saved temporaries swap (4 words). `return remaining + 1` is 1 word off; twelve counter types and orders differ in 4 to 9. |
| `func_overlay_008_F0001000_185ED58` | `o008/overlay_008.c` | empty test of an unused parameter | Without it IDO stores the parameter to its home slot, which the target does not do (99 words). cfe does not accept an unnamed parameter. |
| `func_overlay_008_F0001294_185EFEC` | `o008/overlay_008.c` | single-execution regions; dead `update = 0.0f` | Without the store, the index takes `v0` instead of `v1` (3 words); without the regions, 7. Five other rewrites give 3. |
| `overlay8ScaleOutputs` | `o008/overlay_008.c` | empty `if (!index) {}` | Keeps the index in `a1`. |
| `func_overlay_012_F00000C4_186D344` | `o012/overlay_012.c` | `while (1)`/`continue` loop with an empty `!i` test | Plain `for` and `do`/`while` loops unroll to 63 words. Pointer-end, `!= 64` and pre-increment loops differ in 8 to 18; `while (1)` without the test, 3. |
| `overlay13DrawActive` | `o013/overlay_013.c` | unused pointers `pad0`, `pad1` | Hold the frame. |
| `func_overlay_014_F00009F4_18702CC` | `o014/overlay_014.c` | `if (1)` around the relocation loop; unused `s32 pad` | The region preserves the pool allocation; `pad` holds the frame. |
| `overlay17DrawStrip` | `o017/overlay_017.c` | `\| 0` on the strip-packet cursor in the packet macro | `start + segment` lands in `a2` instead of `a1` (3 words). An address or command local does not help. |
| `overlay19BuildAdjacency` | `o019/overlay_019.c` | packed `frame.spanIndex++; frame.spanOffset += ...` line | Splitting it changes the delay-slot order (L59). |
| `overlay21ApplyPriorities` | `o021/overlay_021.c` | `selected` comparison temporary | Testing directly moves the count from `a0` to `v1` (10 words); a `continue` grows the function. |
| `func_overlay_022_F0000D30_1878E38` | `o022/overlay_022.c` | empty `if (i)` after the compact; loop-local `node` carrier | Without the test, 55 words. `break`, while-index and found-cursor forms differ in 55 to 68, some 19 words longer. |
| `overlay33InitializeBuffers` | `o033/overlay_033.c` | unused `unused` local; `if (1) { original = allocation; }` | Not yet measured alone. |
| `func_overlay_045_F0001158_188D5B0` | `o045/overlay_045.c` | empty FP/integer comparisons; operand carriers; packed triangle stores | Removing either comparison changes the size. Unpacking the triangle line costs 2 words. `vertex2 = thirdVertexIndex = 2` is exact but still stores locals nothing reads. |
| `func_overlay_057_F0000954_18A454C` | `o057/overlay_057.c` | empty read of `O57_config0954.field08`; redundant `& 0xFFFF` on it | Removing both leaves the `field08` load in `v0` instead of `t6` (5 words). Casts, shifts and a pointer local fail. |
| `func_overlay_058_F000138C_18B0574` | `o058/overlay_058.c` | `i &= 0` after case 12's first call; `(0xFF - (i = 0))` resets in cases 1, 12 and 13; unused `portraitX` | Each is zero instructions and decides one allocator or pass-order fact named at its point of use and in `matching-complete:docs/history/WHALE.md`. |
| `overlay59PrepareEntry` | `o059/overlay_059.c` | all-ones masks on the texture-load value | Plain copies, reusing `value` as the carrier and re-reads differ in 9 words. |
| `func_overlay_061_F0001648_18C0A10` | `o061/overlay_061.c` | one-iteration `do {} while (0)` around the copy block | The boundary right after the limit test matters (14 words). Loop, guard, word-count local and ternary forms fail. |
| `overlay63Initialize` | `o063/overlay_063.c` | zero-XOR sentinel comparison | A direct `!= -1` is 1 word off: operand order (L67) and a doubled load. Ten re-spellings fail. |
| `func_overlay_064_F0000000_18C3B28` | `o064/overlay_064.c` | `lo \|= temp * 0`; unused `select` declaration | Removing `select` changes the frame homes, and no declaration order recovers them. |
| `func_overlay_066_F00004E0_18C6948` | `o066/overlay_066.c` | two `width * 0` expressions; unused `pad`, `pad2` | The folds are documented at the point of use. Not yet attempted. |
| `overlay68CheckKind` | `o068/overlay_068.c` | `currentKind ^ 0` comparison; `volatile const s8 *loopMapping` | The XOR keeps the copy-propagated sentinel first on the map-loop back edge (L67); a direct comparison is 1 word off. Nine re-spellings fail. |
| `overlay68UpdateAnimation` | `o068/overlay_068.c` | narrowed index self-assignment before interpolation; unused `unused2` and other frame cells | `index = state->keyframeIndex` is exact but is also a dead store. |
| `func_overlay_073_F0000000_18CAAC0` | `o073/overlay_073.c` | multiply-by-zero state store | `state->mode = preserveState` is 1 word off (stores `a2`, not zero); a plain zero is 8 off. Declaration orders and a split index fail. |
| `func_overlay_079_F0001290_18CE230` | `o079/overlay_079.c` | constant-true region; redundant `& 0xFF` on a `u8` | Without the region, `v1` replaces `v0` at both linked-state stores (4 words). |
| `overlay82Update` | `o082/overlay_082.c` | packed store line | Splitting it is a 2-word scheduling difference. |
| `overlay89UpdateStateAndParticles` | `o089/overlay_089.c` | two empty `do {} while (0)` statements | They add four blocks so the particle-address web's split cost reaches its save (L56). Switch and if/else forms leave 120 words. Earlier: one region (+3 words), `goto done` variants (+3 each), an early return with the tail duplicated (+8), `while (0)`, `for (; 0;)`. |
| `func_overlay_092_F0000308_18D6228` | `o092/overlay_092.c` | union self-copy `x.bits = x.bits` | The copy stops uopt promoting `x` into `f12` between the calls; without it 137 words differ. Seven re-spellings fail. |
| `overlay99BuildHeightGrid` | `o099/overlay_099.c` | empty `unused != 0` test on the second parameter | IDO homes an unreferenced named parameter, one store the target lacks. `(void)unused;` does not stop it; changing the signature changes the ABI. |
