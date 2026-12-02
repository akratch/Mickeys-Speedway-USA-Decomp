# Overlay 70: one module TU under the overlay flag set (-Wab,-r4300_mul). Its
# .text is the module's full 0x730 bytes, trailing pad included, so no trim,
# and resident calls are renamed by the generated surface rebinds.
#
# The matching link keeps the stored addends at the listed table and
# counter sites. The runtime counter records use O001's shared export.
# The compiler object keeps the references used to derive those records.
$(BUILD_DIR)/$(SRC_DIR)/overlays/o070/overlay_070.c.o: CFLAGS += -Wab,-r4300_mul
$(BUILD_DIR)/$(SRC_DIR)/overlays/o070/overlay_070.c.o: \
	$(TOOLS_DIR)/filter_elf_relocations.py
$(BUILD_DIR)/$(SRC_DIR)/overlays/o070/overlay_070.c.o: POSTPROCESS = \
	$(HOST_PYTHON) $(TOOLS_DIR)/filter_elf_relocations.py $@ .text \
		0x078:5:gOverlay70FloatTableReloc \
		0x094:6:gOverlay70FloatTableReloc \
		0x098:5:gOverlay70VerticalStepReloc \
		0x0ac:6:gOverlay70VerticalStepReloc \
		0x09c:5:gOverlay70AngleReloc \
		0x0bc:6:gOverlay70AngleReloc \
		0x5E8:5:gOverlay1UnfinishedCount \
		0x5F8:6:gOverlay1UnfinishedCount \
		0x5FC:5:gOverlay1UnfinishedCount \
		0x604:6:gOverlay1UnfinishedCount \
		0x674:5:gOverlay1UnfinishedCount \
		0x678:6:gOverlay1UnfinishedCount \
		0x6C4:5:gOverlay1UnfinishedCount \
		0x70C:6:gOverlay1UnfinishedCount
