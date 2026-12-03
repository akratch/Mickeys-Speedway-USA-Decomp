"""Exercise resident array source and ELF evidence with authored fixtures."""

import copy
import dataclasses
import hashlib
import pathlib
import struct
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

import proof_provenance as provenance
import resident_array_proof as arrays


class ResidentArraySourceTests(unittest.TestCase):
    ROOT = pathlib.Path(__file__).resolve().parents[1]
    SOURCE = (
        b"extern void *cache[180]; void read_cache(void **out) { *out = cache[6]; }"
    )

    def facts(self, cpp=None, *, definition=False, flags=("-32",)):
        return arrays.resident_array_source(
            cpp or self.SOURCE, flags, self.ROOT, "cache", definition=definition
        )

    def test_plain_complete_owner_and_sized_or_unsized_consumer(self):
        self.assertEqual(self.facts(), (180, "void *", ("read_cache", 6)))
        self.assertEqual(
            self.facts(self.SOURCE.replace(b"[180]", b"[]")), (None, "void *", ("read_cache", 6))
        )
        self.assertEqual(
            self.facts(b"extern void *cache[]; void *cache[180];", definition=True),
            (180, "void *", None),
        )

    def test_counted_loop_uses_the_complete_aggregate_type_and_bound(self):
        types = b'typedef struct Link { struct Link *next; } Link; typedef struct Cell { Link *link; int flags; } Cell; '
        loop = b'void reset(void) { int i; for (i=0; i<4; i++) cache[i].flags=0; }'
        source = types + b'extern Cell cache[4]; ' + loop
        bound, signature, use = self.facts(source)
        self.assertEqual((bound, use), (4, arrays.CountedArrayAccess("reset")))
        self.assertEqual(self.facts(types+b'Cell cache[4];', definition=True), (4, signature, None))
        for before, after in ((b'i<4', b'i<5'), (b'i=0', b'i=1'),
                              (b'cache[i]', b'cache[i+1]'), (b'flags=0', b'flags=i++'),
                              (b'i++)', b'i++, i++)'), (b'cache[4]', b'cache[]'),
                              (b'int i; for', b'int i; hold_index(&i); for')):
            with self.subTest(after=after), self.assertRaises(provenance.MetadataProofError):
                self.facts(source.replace(before, after, 1))

    def test_resident_byte_cell_requires_unsigned_byte_storage(self):
        inputs = ("-32",), self.ROOT, {"mode"}
        owner = provenance.resident_cell_declarations(
            b"typedef unsigned char u8; u8 mode;", *inputs, definition=True
        )
        self.assertEqual(owner, {"mode": ("primitive", ("char", "unsigned"))})
        self.assertEqual(owner, provenance.resident_cell_declarations(
            b"extern unsigned char mode;", *inputs, definition=False
        ))
        for source, initialized in ((b"signed char mode;", False), (b"unsigned char mode=0;", True)):
            with self.assertRaises(provenance.MetadataProofError):
                provenance.resident_cell_declarations(source, *inputs, definition=True, initialized=initialized)

    def test_unsigned_long_word_mask_requires_the_evaluated_if_condition(self):
        ctype = b"typedef unsigned long u32; extern u32 cache[4]; "
        body = b"void check(int ready) { if (ready) { if ((cache[0] & 0x9000) != 0 && ready) ready = 0; } }"
        self.assertEqual(self.facts(ctype + body), (4, "unsigned long", ("check", 0)))
        self.assertEqual(
            self.facts(b"#pragma weak alias = check\n" + ctype + body),
            (4, "unsigned long", ("check", 0)),
        )
        self.assertEqual(
            self.facts(ctype + b"unsigned long int cache[4];", definition=True),
            (4, "unsigned long", None),
        )
        for before, after in (
            (b"unsigned long", b"unsigned int"),
            (b"unsigned long", b"const unsigned long"),
            (b"cache[0]", b"cache[4]"),
            (b"0x9000", b"0x0"),
            (b"(cache[0] & 0x9000) != 0 && ready", b"ready && (cache[0] & 0x9000) != 0"),
            (b"if ((cache[0] & 0x9000) != 0 && ready)", b"while (cache[0] & 0x9000)"),
        ):
            with self.subTest(after=after), self.assertRaises(provenance.MetadataProofError):
                self.facts((ctype + body).replace(before, after))
        for pragma in (b"#pragma weak alias = cache\n", b"#pragma weak cache = alias\n"):
            with self.subTest(pragma=pragma), self.assertRaises(provenance.MetadataProofError):
                self.facts(pragma + ctype + body)

    def test_parameter_index_reads_require_unshadowed_signed_o32_parameter(self):
        source = (
            b"typedef signed long Index; extern void *cache[4]; "
            b"void read_cache(Index index) { void *value; "
            b"if (index == 0) { value = cache[index]; } else { value = cache[index]; } }"
        )
        self.assertEqual(self.facts(source), (4, "void *", arrays.IndexedArrayReads("read_cache", 2)))
        for malformed in (
            source.replace(b"signed long", b"unsigned long"),
            source.replace(b"else {", b"else { Index index = 0;"),
            source.replace(b"cache[index]", b"cache[index + 1]"),
            source.replace(b"value = cache[index]", b"cache[index] = value"),
        ):
            with self.subTest(malformed=malformed), self.assertRaises(provenance.MetadataProofError):
                self.facts(malformed)

    def test_declared_bounds_types_and_definition_role_fail_closed(self):
        cases = [
            b"void *cache[0];",
            b"void *cache[];",
            b"void *cache[180] = {0};",
            b"static void *cache[180];",
            b"const void *cache[180];",
            b"void *const cache[180];",
            b"void *cache[90][2];",
            b"int *cache[180];",
            b"void **cache;",
            b"void *cache[180]; void *cache[180];",
            b"extern void *cache[1]; void *cache[180];",
            b"void *cache[180]; void f(void) {void *cache[180];}",
            b"void *cache[180]; void f(void) {sizeof(cache);}",
            b"void *cache[0x20000000];",
            b"#pragma unsupported\nvoid *cache[180];",
            b"void *cache[90+90];",
        ]
        for cpp in cases:
            with (
                self.subTest(cpp=cpp),
                self.assertRaises(provenance.MetadataProofError),
            ):
                self.facts(cpp, definition=True)
        with self.assertRaises(provenance.MetadataProofError):
            self.facts(flags=("-n32",))
        with self.assertRaises(provenance.MetadataProofError):
            self.facts(self.SOURCE.replace(b"extern ", b""))

    def test_only_one_evaluated_direct_RHS_subscript_is_admitted(self):
        expressions = [
            b"sizeof(cache[6])",
            b"&cache[6]",
            b"cache[180]",
            b"cache[-1]",
            b"cache[1+5]",
            b"cache[index]",
            b"((void **)cache)[6]",
            b"(void *)cache[6]",
        ]
        cases = [self.SOURCE.replace(b"cache[6]", x) for x in expressions]
        cases += [
            self.SOURCE.replace(b"*out = cache[6];", x)
            for x in (
                b"cache[6] = *out;",
                b"if (0) *out = cache[6];",
                b"{*out = cache[6];}",
                b"*out = cache[6]; *out = cache[7];",
                b"*out += cache[6];",
                b"while(0) *out = cache[6];",
            )
        ]
        for cpp in cases:
            with (
                self.subTest(cpp=cpp),
                self.assertRaises(provenance.MetadataProofError),
            ):
                self.facts(cpp)

    def image(
        self,
        *,
        index=6,
        low_op=35,
        branch=False,
        predecessor=0,
        size=720,
        wrong_register=False,
    ):
        import runlink_pack as rp
        from runlink.synth import ElfBuilder, words

        prefix = [(4 << 26) | 2] if branch else [predecessor]
        code = prefix + [
            (15 << 26) | (8 << 16),
            (low_op << 26)
            | ((9 if wrong_register else 8) << 21)
            | (2 << 16)
            | (index * 4),
            0,
        ]
        builder = (
            ElfBuilder()
            .section(".text", words(*code))
            .sym("read_cache", 0, len(code) * 4, section=".text")
        )
        builder.sym("cache", size=size, type=1).rel(".text", 4, 5, "cache").rel(
            ".text", 8, 6, "cache"
        )
        return rp.Elf("synthetic-array", builder.build())

    def test_pair_proves_full_owner_index_not_a_four_byte_cell(self):
        image = self.image()
        pair = arrays.resident_array_pair(image, image, "cache", ("read_cache", 6), 180)
        self.assertEqual(pair[-1], 24)
        self.assertEqual(pair[:4], (0, 1, 4, 8))
        unsized = self.image(size=0)
        arrays.resident_array_pair(unsized, unsized, "cache", ("read_cache", 6), 180)

    def test_counted_loop_end_must_form_an_address_at_the_proved_extent(self):
        import runlink_pack as rp
        from runlink.synth import ElfBuilder, words

        def image(last_op, end):
            setup = words(15 << 26 | 8 << 16, 9 << 26 | 8 << 21 | 8 << 16,
                          15 << 26 | 9 << 16, last_op << 26 | 9 << 21 | 9 << 16 | end)
            builder = (ElfBuilder().section(".text", setup)
                       .sym("reset", 0, len(setup), section=".text").sym("cache", size=32, type=1))
            for site, kind in ((0, 5), (4, 6), (8, 5), (12, 6)):
                builder.rel(".text", site, kind, "cache")
            return rp.Elf("counted-array", builder.build())

        fact = arrays.CountedArrayAccess("reset")
        exact = image(9, 32)
        pairs = arrays.resident_array_pair(exact, exact, "cache", fact, 4, size=32)
        self.assertEqual([pair[-1] for pair in pairs], [0, 32])
        for bad in (image(35, 32), image(9, 28), image(9, 36)):
            with self.assertRaises(provenance.MetadataProofError):
                arrays.resident_array_pair(bad, bad, "cache", fact, 4, size=32)

    def test_pair_rejects_wrong_index_width_store_register_delay_entry_and_identity(
        self,
    ):
        cases = [
            self.image(index=5),
            self.image(low_op=33),
            self.image(low_op=43),
            self.image(wrong_register=True),
            self.image(predecessor=3 << 26),
            self.image(size=4),
        ]
        # A later backward branch enters the low word without repeating setup.
        entering = self.image()
        data = bytearray(entering.data)
        text = entering.section(".text")["offset"]
        struct.pack_into(">I", data, text + 12, (4 << 26) | 0xFFFE)
        cases.append(__import__("runlink_pack").Elf("entry", bytes(data)))
        for image in cases:
            with (
                self.subTest(image=image.path),
                self.assertRaises(provenance.MetadataProofError),
            ):
                arrays.resident_array_pair(
                    image, image, "cache", ("read_cache", 6), 180
                )
        image = self.image()
        for fact, count in [
            (("missing", 6), 180),
            (("read_cache", 7), 180),
            (("read_cache", 6), 6),
        ]:
            with self.assertRaises(provenance.MetadataProofError):
                arrays.resident_array_pair(image, image, "cache", fact, count)

    def geometry(self):
        import runlink_pack as rp
        from runlink.synth import ElfBuilder

        original = rp.Elf(
            "owner",
            ElfBuilder()
            .section(".bss", nobits=736)
            .sym("cache", 8, 720, type=rp.STT_OBJECT, section=".bss")
            .build(),
        )
        configured = rp.Elf("configured", original.data)
        prefix = rp.Elf(
            "prefix",
            ElfBuilder()
            .section(".main_bss", nobits=1024, addr=0x80001000)
            .sym("cache", 8, 720, type=rp.STT_OBJECT, section=".main_bss")
            .build(),
        )
        item = rp.MapInput(
            ".main_bss", ".bss", 0x80001000, 736, "build/src/main/provider.c.o"
        )
        return {"elf": prefix, "map": [item]}, original, configured, item

    def test_full_array_geometry_rejects_fake_slot_size_type_alignment_and_overlap(
        self,
    ):
        import runlink_pack as rp

        context, original, configured, item = self.geometry()
        self.assertEqual(
            arrays.edited_array_geometry(
                context, "cache", original, configured, item, 180
            ),
            0x80001008,
        )
        for image in (original, configured, context["elf"]):
            row = next(s for s in image.symbols if s.name == "cache")
            at = image.symbols.index(row)
            for change in (
                {"size": 4},
                {"size": 0},
                {"type": rp.STT_FUNC},
                {"shndx": rp.SHN_ABS},
                {"shndx": rp.SHN_COMMON},
            ):
                image.symbols[at] = dataclasses.replace(row, **change)
                try:
                    with self.subTest(change=change), self.assertRaises(rp.PackError):
                        arrays.edited_array_geometry(
                            context, "cache", original, configured, item, 180
                        )
                finally:
                    image.symbols[at] = row
        for field, value in [("align", 2), ("type", 1), ("flags", 2), ("size", 720)]:
            section = original.section(".bss")
            before = section[field]
            section[field] = value
            try:
                with self.subTest(field=field), self.assertRaises(rp.PackError):
                    arrays.edited_array_geometry(
                        context, "cache", original, configured, item, 180
                    )
            finally:
                section[field] = before
        context["map"].append(
            dataclasses.replace(item, file="retained.o", addr=item.addr + 16, size=16)
        )
        with self.assertRaises(rp.PackError):
            arrays.edited_array_geometry(
                context, "cache", original, configured, item, 180
            )
        context["map"].pop()
        for change in (
            {"file": "build/asm/proxy.o"},
            {"insec": ".data"},
            {"size": 720},
            {"addr": item.addr + 4},
        ):
            moved = dataclasses.replace(item, **change)
            context["map"] = [moved]
            with self.subTest(change=change), self.assertRaises(rp.PackError):
                arrays.edited_array_geometry(
                    context, "cache", original, configured, moved, 180
                )
        context["map"] = [item]
        symbol = next(s for s in original.symbols if s.name == "cache")
        original.symbols.append(
            dataclasses.replace(symbol, name="overlap", value=12, size=4)
        )
        with self.assertRaises(rp.PackError):
            arrays.edited_array_geometry(
                context, "cache", original, configured, item, 180
            )

    def test_array_read_packs_two_records_with_a_held_provider(self):
        import runlink_pack as rp
        from proof_artifacts import capture_artifacts, operation
        from runlink.synth import ElfBuilder
        from runlink_metadata_link import edited_array_readback

        provider, original, configured, item = self.geometry()
        provider.update(
            root=self.ROOT,
            prefix_capture=mock.Mock(spec=provenance.EditedPrefixCapture),
        )
        current, _register = arrays.edited_array_registry(provider)
        image = self.image()
        linked = rp.Elf(
            "linked-consumer",
            ElfBuilder()
            .section(".text", image.bytes_of(".text"))
            .sym("read_cache", 0, image.size(".text"), section=".text")
            .build(),
        )
        selection = {
            1: {"entries": dict(init=None, resume=None), "exports": [], "kinds": {}}
        }
        exports = rp.OrtNames(["cache"], {})
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            cpp = root / "consumer.i"
            cpp.write_bytes(self.SOURCE)
            consumer = rp.edited_prepare_object(image, linked)
            consumer.update(
                compiler=image, compiler_flags=["-32"], effective_cpp=(self.SOURCE, cpp)
            )

            def consumer_current():
                rp.edited_require(
                    cpp.read_bytes() == self.SOURCE, "consumer CPP changed"
                )

            consumer["capture_current"] = consumer_current
            provider_cpp = b"void *cache[180];"
            provider_inputs = {"recipe": "synthetic"}

            @capture_artifacts
            def capture(context, contributor, *, _artifacts):
                self.assertIs(context, provider)
                self.assertEqual(contributor, item)
                output = _artifacts.directory(root) / "provider.i"
                output.write_bytes(provider_cpp)
                capture_paths.append(output)
                held = _artifacts.hold(lambda: provider_inputs.copy())
                holds = {output: hashlib.sha256(provider_cpp).hexdigest()}
                return (
                    original,
                    configured,
                    provider_cpp,
                    ("-32",),
                    held,
                    {"inputs": provider_inputs},
                    holds,
                )

            capture_paths = []
            with (
                operation(),
                mock.patch.object(
                    arrays, "edited_resident_source_capture", side_effect=capture
                ),
            ):
                provider_cpp = b"unsigned long cache[180];"
                with self.assertRaisesRegex(rp.PackError, "element types disagree"):
                    rp.edited_module_records(1, {1: consumer}, selection, exports, provider)
                self.assertEqual(current(), ())
                provider_cpp = b"void *cache[180];"
                result = rp.edited_module_records(
                    1, {1: consumer}, selection, exports, provider
                )
                self.assertEqual(len(capture_paths), 2)
                self.assertEqual(
                    [(row["offset"], row["full"]) for row in result["joins"]],
                    [(4, ("res", 0x80001020)), (8, ("res", 0x80001020))],
                )
                self.assertEqual(
                    [record.site for record in result["module"].table1], [4, 8]
                )
                (witness,) = current()
                self.assertEqual((witness.size, witness.pair[-1]), (720, 24))

                def final_image(size):
                    final = (
                        ElfBuilder()
                        .section(".main_bss", nobits=1024, addr=0x80001000)
                        .sym(
                            "cache",
                            witness.address,
                            size,
                            type=rp.STT_OBJECT,
                            section=".main_bss",
                        )
                    )
                    return rp.Elf("linked-provider", final.build())

                edited_array_readback(final_image(720), [item], current)
                with self.assertRaisesRegex(
                    rp.PackError, "final allocated resident array differs"
                ):
                    edited_array_readback(final_image(4), [item], current)
                self.assertTrue(capture_paths[0].is_file())
                remembered = consumer["effective_cpp"]
                consumer["effective_cpp"] = (self.SOURCE, cpp)
                with self.assertRaisesRegex(
                    rp.PackError, "consumer/callback/origin replaced"
                ):
                    current()
                consumer["effective_cpp"] = remembered
                current()
            self.assertFalse(capture_paths[0].exists())
            with self.assertRaisesRegex(
                RuntimeError, "proof capture has been released"
            ):
                current()

    def test_scalar_import_refuses_unheld_cached_cpp(self):
        import runlink_pack as rp

        image = self.image(index=0, size=4)
        consumer = {
            "compiler": image,
            "cell_cpp": (b"extern unsigned short *cache;", "forged.i"),
        }
        rel = image.rels(".text")[0]
        with self.assertRaisesRegex(rp.PackError, "lacks held effective CPP capture"):
            rp.edited_resident_cell({}, "cache", consumer, ".text", rel, 0)

    def test_array_audit_receipt_is_held_across_actual_publication(self):
        import runlink_pack as rp
        import runlink_metadata_link as ml
        import check_editable_layout as pilot

        witness = SimpleNamespace(
            name="cache",
            address=0x80001000,
            size=720,
            item=SimpleNamespace(file="provider.o"),
        )
        expected = {
            "name": witness.name,
            "address": witness.address,
            "size": 720,
            "input": "provider.o",
        }
        receipt = {"provider_arrays": [dict(expected)]}
        guard = ml.edited_array_receipt_guard(receipt, lambda: (witness,))
        with tempfile.TemporaryDirectory() as temporary:
            directory = pathlib.Path(temporary)
            (directory / "artifact").write_text("authored test product")
            artifacts = pilot.artifact_hashes(directory)
            pilot.publish_receipt(directory, receipt, artifacts)
            guard()
            audit = receipt["provider_arrays"]
            receipt["provider_arrays"] = copy.deepcopy(audit)
            with self.assertRaises(rp.PackError):
                guard()
            receipt["provider_arrays"] = audit
            guard()
            for key, value in [
                ("name", "foreign"),
                ("size", 4),
                ("address", 0),
                ("input", "retained.o"),
            ]:
                before = audit[0][key]
                audit[0][key] = value
                try:
                    pilot.publish_receipt(directory, receipt, artifacts)
                    with self.subTest(key=key), self.assertRaises(rp.PackError):
                        guard()
                finally:
                    audit[0][key] = before
                guard()
        bad = {"provider_arrays": [dict(expected, size=4)]}
        with self.assertRaises(rp.PackError):
            ml.edited_array_receipt_guard(bad, lambda: (witness,))

    def test_poisoned_provider_audit_cache_cannot_bypass_fresh_capture(self):
        import runlink_pack as rp

        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            source = root / "src/main/provider.c"
            source.parent.mkdir(parents=True)
            source.write_text("void *first[2]; int *second[2];")
            configured = root / "build/src/main/provider.c.o"
            configured.parent.mkdir(parents=True)
            configured.write_bytes(b"authored test placeholder; never loaded")
            item = rp.MapInput(
                ".main_bss", ".bss", 0x80001000, 16, "build/src/main/provider.c.o"
            )
            context = {
                "root": root,
                "prefix_capture": object(),
                "cell_captures": {
                    item.file: (
                        "old original",
                        "old configured",
                        b"void *second[2];",
                        "old flags",
                        "old receipt",
                    )
                },
            }
            with mock.patch.object(
                provenance,
                "capture_edited_provider_raw",
                side_effect=provenance.MetadataProofError("fresh capture required"),
            ) as capture:
                with self.assertRaisesRegex(
                    provenance.MetadataProofError, "fresh capture required"
                ):
                    rp.edited_resident_source_capture(context, item)
            capture.assert_called_once_with(
                root, source, configured, context["prefix_capture"], initialized=False
            )

    def test_provider_capture_files_are_live_checks_only(self):
        import compile_recipe as batch
        import proof_artifacts
        import runlink_pack as rp

        context, original, _configured, item = self.geometry()
        provider_cpp = b"void *cache[180];"
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            source = root / "src/main/provider.c"
            configured = root / item.file
            source.parent.mkdir(parents=True)
            configured.parent.mkdir(parents=True)
            source.write_bytes(b"/* Reference: asm/old/path.s. */\n" + provider_cpp)
            configured.write_bytes(original.data)
            context.update(root=root, prefix_capture=object(), loaded={}, holds={})
            inputs = {
                "command": "fixture-compile",
                "postprocess": "fixture-replay",
                "source": rp.edited_sha(source),
                "dependencies": {},
            }

            @proof_artifacts.capture_artifacts
            def capture(root_path, source_path, configured_path, prefix, *, initialized, _artifacts):
                self.assertFalse(initialized)
                raw = _artifacts.directory(root_path) / "raw.o"
                raw.write_bytes(original.data)
                digest = rp.edited_sha(configured_path)
                current = _artifacts.hold(lambda: inputs.copy())
                return (
                    raw,
                    (),
                    {
                        "inputs": inputs,
                        "raw_sha256": digest,
                        "configured_sha256": digest,
                    },
                    current,
                )

            def replay(raw, _command, _target, output, _root, **_kwargs):
                output.write_bytes(raw.read_bytes())

            with (
                proof_artifacts.operation(),
                mock.patch.object(
                    provenance, "capture_edited_provider_raw", side_effect=capture
                ),
                mock.patch.object(provenance, "replay_metadata", side_effect=replay),
                mock.patch.object(provenance, "_literal_flags", return_value=["-32"]),
                mock.patch.object(batch, "compiler_arguments", return_value=("-32",)),
                mock.patch.object(
                    proof_artifacts,
                    "run_owned",
                    return_value=SimpleNamespace(returncode=0, stdout=provider_cpp),
                ),
            ):
                *_, live = rp.edited_resident_source_capture(context, item)
                durable = context["holds"]
                self.assertEqual(set(durable), {source, configured})
                temporary_files = live.keys() - durable.keys()
                self.assertEqual(
                    {file.name for file in temporary_files},
                    {"raw.o", "raw.i", "provider-replayed.o"},
                )
                self.assertTrue(
                    all(
                        file.is_file() and rp.edited_sha(file) == live[file]
                        for file in temporary_files
                    )
                )
            self.assertTrue(
                all(rp.edited_sha(file) == digest for file, digest in durable.items())
            )
            self.assertTrue(all(not file.exists() for file in temporary_files))

    def test_array_helper_is_a_held_input_and_rejects_a_stale_loaded_implementation(
        self,
    ):
        inputs = provenance.literal_profile_inputs(self.ROOT)
        self.assertEqual(
            inputs["tools/resident_array_proof.py"],
            hashlib.sha256(
                (self.ROOT / "tools/resident_array_proof.py").read_bytes()
            ).hexdigest(),
        )
        with mock.patch.object(arrays, "_LOADED", "0" * 64):
            with self.assertRaises(provenance.MetadataProofError):
                self.facts()
            image = self.image()
            with self.assertRaises(provenance.MetadataProofError):
                arrays.resident_array_pair(
                    image, image, "cache", ("read_cache", 6), 180
                )


if __name__ == "__main__":
    unittest.main()
