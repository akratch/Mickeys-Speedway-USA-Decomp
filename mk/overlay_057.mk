# Overlay 57 rules, split out of mk/overlays.mk on 2026-10-02 to keep it under
# the clean-room 256 KiB tracked-file limit.
#
# One module TU under the overlay flag set; its .text is the module's full
# 0x6AB0 bytes, trailing pad included, so no trim, and resident calls are
# renamed by the generated surface rebinds. -woff 835: several resident
# callees are deliberately unprototyped (overlay_057.h). The retail recipe
# preserves the addends that runlink reads at load time.
#
# - .rodata: retain the initializer's fifteen-entry switch table, two blend
#   literals and the dispatch's twenty-one-entry table at data +0x5AC..+0x644.
#   Source-proved compiler end alignment removes only the final eight bytes.
#   The original section supplies the loader's rodata-relative 0x6C anchor;
#   the runtime table owns the thirty-six R32 records on its text targets.
# - .bss: C owns the allocation. The compiler's section-symbol references
#   already carry BSS-relative offsets. Leave those offsets as compiled in
#   the matching link. The raw object still supplies the runtime records.
# - DATA references to other C inputs use DATA-relative aliases in the
#   matching link. The raw object names the actual definitions.
$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay_057.c.o: CFLAGS += -Wab,-r4300_mul -woff 835
$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay_057.c.o: \
	$(TOOLS_DIR)/trim_elf_section.py \
	$(TOOLS_DIR)/externalize_elf_section.py \
	$(TOOLS_DIR)/filter_elf_relocations.py $(TOOLS_DIR)/runlink_pack.py
$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay_057.c.o: POSTPROCESS = \
	$(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .rodata 0x98 --compiler-end-padding && \
	$(HOST_PYTHON) $(TOOLS_DIR)/externalize_elf_section.py $@ .rodata \
		sha256:37586b7bbc15e9a7597ad11751411fbfea75cdc79761005a9446ee88296cb78b 0x6C keep && \
	$(OBJCOPY) --remove-section=.rel.rodata $@ && \
	$(HOST_PYTHON) $(TOOLS_DIR)/filter_elf_relocations.py $@ .text --section-relative-bss && \
	$(OBJCOPY) \
		--redefine-sym o57DetailAvailable=o57DetailAvailable_o057Reloc \
		--redefine-sym o57DetailColours=o57DetailColours_o057Reloc \
		--redefine-sym o57FrontEndObjectGroup=o57FrontEndObjectGroup_o057Reloc \
		--redefine-sym o57FrontEndResourceGroup=o57FrontEndResourceGroup_o057Reloc \
		--redefine-sym o57GridAnimationFlags=o57GridAnimationFlags_o057Reloc \
		--redefine-sym o57GridTextureFrame=o57GridTextureFrame_o057Reloc \
		--redefine-sym o57InitialSpawnPositions=o57InitialSpawnPositions_o057Reloc \
		--redefine-sym o57LeftDescriptorResources=o57LeftDescriptorResources_o057Reloc \
		--redefine-sym o57ModeChoice=o57ModeChoice_o057Reloc \
		--redefine-sym o57ModeTextureSlots=o57ModeTextureSlots_o057Reloc \
		--redefine-sym o57OptionFieldMasks=o57OptionFieldMasks_o057Reloc \
		--redefine-sym o57OptionFieldShifts=o57OptionFieldShifts_o057Reloc \
		--redefine-sym o57PanelAnimationFlags=o57PanelAnimationFlags_o057Reloc \
		--redefine-sym o57PanelPosition=o57PanelPosition_o057Reloc \
		--redefine-sym o57PanelTextureFrame=o57PanelTextureFrame_o057Reloc \
		--redefine-sym o57PrimaryNodeArguments=o57PrimaryNodeArguments_o057Reloc \
		--redefine-sym o57PrimaryPathIds=o57PrimaryPathIds_o057Reloc \
		--redefine-sym o57PrimarySelection=o57PrimarySelection_o057Reloc \
		--redefine-sym o57PulseAlpha=o57PulseAlpha_o057Reloc \
		--redefine-sym o57PulseAlphaStep=o57PulseAlphaStep_o057Reloc \
		--redefine-sym o57RightDescriptorResources=o57RightDescriptorResources_o057Reloc \
		--redefine-sym o57SecondaryPathIds=o57SecondaryPathIds_o057Reloc \
		--redefine-sym o57SecondarySelection=o57SecondarySelection_o057Reloc \
		--redefine-sym o57SelectionChanging=o57SelectionChanging_o057Reloc \
		--redefine-sym o57SelectionNodeArguments=o57SelectionNodeArguments_o057Reloc \
		--redefine-sym o57TextureRows=o57TextureRows_o057Reloc \
		--redefine-sym o57TitleAnimationFlags=o57TitleAnimationFlags_o057Reloc \
		--redefine-sym o57TitleTextureFrame=o57TitleTextureFrame_o057Reloc \
		--redefine-sym o57TransitionComplete=o57TransitionComplete_o057Reloc \
		--redefine-sym o57BadgeSprites=o57BadgeSprites_o057Reloc \
		--redefine-sym o57CaptionSprites=o57CaptionSprites_o057Reloc \
		--redefine-sym o57LeftPanelSprites=o57LeftPanelSprites_o057Reloc \
		--redefine-sym o57MirroredMenuSprites=o57MirroredMenuSprites_o057Reloc \
		--redefine-sym o57RightPanelSprites=o57RightPanelSprites_o057Reloc \
		--redefine-sym o57StatusValueSprites=o57StatusValueSprites_o057Reloc \
		--redefine-sym o57GridTriangleRecords=o57GridTriangleRecords_o057Reloc \
		--redefine-sym o57FourRowPanelRectangles=o57FourRowPanelRectangles_o057Reloc \
		--redefine-sym o57ThreeRowPanelRectangles=o57ThreeRowPanelRectangles_o057Reloc \
		--redefine-sym o57CompactModeValues=o57CompactModeValues_o057Reloc \
		--redefine-sym o57ExpandedModeValues=o57ExpandedModeValues_o057Reloc \
		--redefine-sym o57AlwaysEnabledLabels=o57AlwaysEnabledLabels_o057Reloc \
		--redefine-sym o57FirstUnlockLabels=o57FirstUnlockLabels_o057Reloc \
		--redefine-sym o57SecondUnlockLabels=o57SecondUnlockLabels_o057Reloc \
		--redefine-sym o57TailSquaredDistanceLimit=o57TailSquaredDistanceLimit_o057Reloc \
		--redefine-sym o57TransitionSquaredDistanceLimit=o57TransitionSquaredDistanceLimit_o057Reloc \
		--redefine-sym o57SelectionThreshold=o57SelectionThreshold_o057Reloc \
		--redefine-sym o57NodeUpdateScale=o57NodeUpdateScale_o057Reloc \
		--redefine-sym o57AmateurLabel=o57AmateurLabel_o057Reloc \
		--redefine-sym o57IntermediateLabel=o57IntermediateLabel_o057Reloc \
		--redefine-sym o57ProfessionalLabel=o57ProfessionalLabel_o057Reloc \
		--redefine-sym o57MirroredLabel=o57MirroredLabel_o057Reloc \
		--redefine-sym o57TransitionDelay=o57TransitionDelay_o057Reloc $@

# Independently bounded mutable state objects. The unknown intervening word
# remains retained data; only source-proved compiler end alignment is removed.
O57_SELECTION_FLAG := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57SelectionFlag.c.o
O57_TRANSITION_STATE := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57TransitionState.c.o
$(O57_SELECTION_FLAG) $(O57_TRANSITION_STATE): $(TOOLS_DIR)/trim_elf_section.py
$(O57_SELECTION_FLAG): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x4 --compiler-end-padding
$(O57_TRANSITION_STATE): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x18 --compiler-end-padding
$(O57_SELECTION_FLAG) $(O57_TRANSITION_STATE): private PLAIN_DATA_PROOF = 1
$(O57_SELECTION_FLAG) $(O57_TRANSITION_STATE): private PLAIN_DATA_RUNTIME_ROLE = data

# Complete resource/ID family; actual sized objects end at 0xFC. Only its
# independently proved four-byte compiler end alignment is excluded.
O57_PATH_RESOURCES := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57PathResources.c.o
$(O57_PATH_RESOURCES): $(TOOLS_DIR)/trim_elf_section.py
$(O57_PATH_RESOURCES): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0xFC --compiler-end-padding
$(O57_PATH_RESOURCES): private PLAIN_DATA_PROOF = 1
$(O57_PATH_RESOURCES): private PLAIN_DATA_RUNTIME_ROLE = data

# Selector and colour inputs retain their complete compiler-defined objects.
# The unlock-label input includes the alignment between its slot and label arrays.
O57_DETAIL_COLOURS := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57DetailColours.c.o
O57_UNLOCK_LABELS := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57UnlockLabels.c.o
O57_MODE_TABLES := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57ModeTables.c.o
$(O57_DETAIL_COLOURS) $(O57_UNLOCK_LABELS) $(O57_MODE_TABLES): $(TOOLS_DIR)/trim_elf_section.py
$(O57_DETAIL_COLOURS): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x18 --compiler-end-padding
$(O57_UNLOCK_LABELS): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x1C --compiler-end-padding
$(O57_MODE_TABLES): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x24 --compiler-end-padding
$(O57_DETAIL_COLOURS) $(O57_UNLOCK_LABELS) $(O57_MODE_TABLES): private PLAIN_DATA_PROOF = 1
$(O57_DETAIL_COLOURS) $(O57_UNLOCK_LABELS) $(O57_MODE_TABLES): private PLAIN_DATA_RUNTIME_ROLE = data

# Complete literal family: retain original raw48/sizes0 and prove end44 from
# genuine source/CPP arrays. Its loader RO base is the actual readonly input.
O57_RESULT_LABELS := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57ResultLabels.c.o
$(O57_RESULT_LABELS): $(TOOLS_DIR)/trim_elf_section.py $(TOOLS_DIR)/proof_provenance.py $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57MenuLabels.c.o
$(O57_RESULT_LABELS): private POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x2C --literal-array-end src/overlays/o057/overlay57ResultLabels.c
$(O57_RESULT_LABELS): private PLAIN_DATA_PROOF = 1
$(O57_RESULT_LABELS): private PLAIN_DATA_RUNTIME_ROLE = ro-member
$(O57_RESULT_LABELS): private PLAIN_DATA_RO_ORIGIN_OBJECT = build/src/overlays/o057/overlay57MenuLabels.c.o
$(O57_RESULT_LABELS): private PLAIN_DATA_RO_ORIGIN_SECTION = .rodata

# Genuine ten-entry character order. Only source-derived compiler end
# alignment is removed; the original32-byte compiler object stays in proof.
O57_CHARACTER_ORDER := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57CharacterOrder.c.o
$(O57_CHARACTER_ORDER): $(TOOLS_DIR)/trim_elf_section.py
$(O57_CHARACTER_ORDER): POSTPROCESS = $(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x14 --compiler-end-padding
$(O57_CHARACTER_ORDER): private PLAIN_DATA_PROOF = 1
$(O57_CHARACTER_ORDER): private PLAIN_DATA_RUNTIME_ROLE = data

# Two genuine source objects retain all48 compiler bytes: pointer24, columns22
# and independently proved two-byte section alignment. Providers retain their
# real readonly storage and declared literal effective extent/runtime origin.
MODULE_LINKED_DATA_SOURCES += overlays/o057/overlay57ResultLayout
O57_RESULT_LAYOUT := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57ResultLayout.c.o
O57_RESULT_LAYOUT_PROVIDERS := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57MenuLabels.c.o $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57ResultLabels.c.o
$(O57_RESULT_LAYOUT): $(O57_RESULT_LAYOUT_PROVIDERS)
$(O57_RESULT_LAYOUT): private LOCAL_DATA_OBJECTS = 1
$(O57_RESULT_LAYOUT): private LOCAL_RO_MIXED_PROVIDER_GROUP = $(O57_RESULT_LAYOUT_PROVIDERS)

# Ordinary initialized inputs used by the overlay recipes above.
O57_DATA_INPUTS := \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57GridTriangles.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57PanelSprites.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57DetailSprites.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57AnimationState.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57MenuTables.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57TextureRows.c.o \
	$(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57DisplayResources.c.o
$(O57_DATA_INPUTS): private PLAIN_DATA_PROOF = 1
$(O57_DATA_INPUTS): private PLAIN_DATA_RUNTIME_ROLE = data

# The final scalar inputs follow the menu strings and compiler readonly pool.
# Their runtime base is the start of the same readonly region.
O57_RESPONSE_PARAMETERS := $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57ResponseParameters.c.o
$(O57_RESPONSE_PARAMETERS): $(BUILD_DIR)/$(SRC_DIR)/overlays/o057/overlay57MenuLabels.c.o
$(O57_RESPONSE_PARAMETERS): private PLAIN_DATA_PROOF = 1
$(O57_RESPONSE_PARAMETERS): private PLAIN_DATA_RUNTIME_ROLE = ro-member
$(O57_RESPONSE_PARAMETERS): private PLAIN_DATA_RO_ORIGIN_OBJECT = build/src/overlays/o057/overlay57MenuLabels.c.o
$(O57_RESPONSE_PARAMETERS): private PLAIN_DATA_RO_ORIGIN_SECTION = .rodata
