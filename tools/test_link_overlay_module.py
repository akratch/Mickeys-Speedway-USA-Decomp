#!/usr/bin/env python3
"""Synthetic module links distinguish exported calls from private jumps."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

import link_overlay_module as tool
import runlink_pack as rp
from runlink.synth import ElfBuilder, FUNC, GLOBAL, LOCAL, words

ROOT = Path(__file__).resolve().parent.parent
LD = ROOT / "tools/binutils/mips64-elf-ld"
OBJCOPY = ROOT / "tools/binutils/mips64-elf-objcopy"


def fixture(*, import_collision=False):
    # Three synthetic calls: external, same-module export, private helper.
    # The HI/LO pair addresses .rodata; two data words take local/exported
    # function addresses. This fixture contains no retail-derived bytes.
    obj = ElfBuilder().section(".text", words(
        0x0C000000, 0x0C000000, 0x0C000000, 0, 0, 0x3C010000, 0x24210000, 0))
    obj.section(".data", bytes(16)).section(".rodata", struct.pack(">f", 1.25) + bytes(12))
    obj.section(".bss", nobits=16)
    obj.sym("entry", 0, 12, GLOBAL, FUNC, ".text")
    obj.sym("exported", 12, 4, GLOBAL, FUNC, ".text")
    obj.sym("helper", 16, 4, LOCAL, FUNC, ".text")
    obj.sym("external")
    if import_collision:
        obj.sym(tool.IMPORT_PREFIX + "external", 16, 4, LOCAL, FUNC, ".text")
    for offset, name in ((0, "external"), (4, "exported"), (8, "helper")):
        obj.rel(".text", offset, rp.R_MIPS_26, name)
    obj.rel(".text", 20, rp.R_MIPS_HI16, ("section", ".rodata"))
    obj.rel(".text", 24, rp.R_MIPS_LO16, ("section", ".rodata"))
    obj.rel(".data", 0, rp.R_MIPS_32, "helper")
    obj.rel(".data", 4, rp.R_MIPS_32, "exported")
    data = bytearray(obj.build())
    shoff = struct.unpack_from(">I", data, 32)[0]
    for index, flags in ((2, 3), (3, 2)):
        struct.pack_into(">I", data, shoff + index * 40 + 8, flags)
    return bytes(data)


def local_fixture(*, provider=False, missing_first=False, addend=0, bad_type=False):
    obj = ElfBuilder().section(".data", bytes(8) if provider else words(addend, 0))
    if provider:
        obj.sym("first", 0, 0, GLOBAL, FUNC if bad_type else 1, ".data")
        obj.sym("second", 4, 0, GLOBAL, 1, ".data")
    else:
        obj.sym("first").sym("second")
        if not missing_first:
            obj.rel(".data", 0, rp.R_MIPS_32, "first")
        obj.rel(".data", 4, rp.R_MIPS_32, "second")
    data = bytearray(obj.build())
    elf = rp.Elf("synthetic", data)
    section = elf.section(".data")
    struct.pack_into(">I", data, struct.unpack_from(">I", data, 32)[0] + section["index"] * 40 + 8, 3)
    return bytes(data)


def aggregate_fixture(*, missing=False, tail=0, root_size=15, extra=False):
    obj = ElfBuilder().section(".data", words(0, 0, 37, tail))
    obj.sym("aggregate",0,root_size,GLOBAL,1,".data").sym("first").sym("second")
    if extra:obj.sym("extra",12,1,GLOBAL,1,".data")
    if not missing:obj.rel(".data",0,rp.R_MIPS_32,"first")
    obj.rel(".data",4,rp.R_MIPS_32,"second")
    data=bytearray(obj.build());elf=rp.Elf("fixture",data)
    struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(".data")["index"]*40+8,3)
    return bytes(data)


def objects_fixture(*, missing=False, extra=False, overlap=False, tail=0):
    obj=ElfBuilder().section(".data",words(0,0,37,tail))
    obj.sym("pointers",0,8,GLOBAL,1,".data").sym("columns",4 if overlap else 8,4,GLOBAL,1,".data")
    obj.sym("first",type=1).sym("second",type=1)
    if not missing:obj.rel(".data",0,rp.R_MIPS_32,"first")
    obj.rel(".data",4,rp.R_MIPS_32,"second")
    if extra:obj.sym("",4,0,LOCAL,1,".data")
    data=bytearray(obj.build());elf=rp.Elf("fixture",data)
    struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(".data")["index"]*40+8,3)
    return bytes(data)


def readonly_fixture():
    obj=ElfBuilder().section(".rodata",b"one\0two\0")
    obj.sym("first",0,0,GLOBAL,1,".rodata").sym("second",4,0,GLOBAL,1,".rodata")
    data=bytearray(obj.build());elf=rp.Elf("provider",data)
    struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(".rodata")["index"]*40+8,2)
    return bytes(data)


def pointer_scalars_fixture(*, missing=False, extra=False, overlap=False, suffix=0, reorder=False, scalar_rel=False):
    obj = ElfBuilder().section('.data', bytes(20+suffix))
    obj.sym('pointers',0,8,GLOBAL,1,'.data')
    for index,name in enumerate(('one','two','three')):
        obj.sym(name,7 if overlap and index==0 else 8+index*4,4,GLOBAL,1,'.data')
    obj.sym('first',type=1).sym('second',type=1)
    sites = [(4,'second'),(0,'first')] if reorder else [(0,'first'),(4,'second')]
    for offset,name in sites:
        if not (missing and offset==0):obj.rel('.data',offset,rp.R_MIPS_32,name)
    if scalar_rel:obj.rel('.data',8,rp.R_MIPS_32,'first')
    if extra:obj.sym('',4,0,LOCAL,1,'.data')
    data=bytearray(obj.build());elf=rp.Elf('fixture',data)
    struct.pack_into('>I',data,struct.unpack_from('>I',data,32)[0]+elf.section('.data')['index']*40+8,3)
    return bytes(data)


class BindingTests(unittest.TestCase):
    def test_pointer_scalar_shape_is_complete_and_defaults_refuse(self):
        shape=tool.pointer_scalar_shape(rp.Elf('good',pointer_scalars_fixture()))
        self.assertEqual([x['size'] for x in shape['objects']],[8,4,4,4])
        for kwargs in ({'missing':True},{'extra':True},{'overlap':True},{'suffix':4},
                       {'reorder':True},{'scalar_rel':True}):
            with self.subTest(kwargs=kwargs),self.assertRaises(tool.LinkError):
                tool.pointer_scalar_shape(rp.Elf('bad',pointer_scalars_fixture(**kwargs)))
        with tempfile.TemporaryDirectory() as directory:
            raw=rp.Elf('good',pointer_scalars_fixture())
            providers=[rp.Elf('a',local_fixture()),rp.Elf('b',local_fixture())]
            with self.assertRaisesRegex(tool.LinkError,'complete sized aggregate'):
                tool.grouped_local_bindings(raw,providers,rp.OrtNames([],{}),Path(directory),LD,[])
            with self.assertRaises(tool.LinkError):
                tool.grouped_local_bindings(raw,providers,rp.OrtNames([],{}),Path(directory),LD,[],mixed=True,owner_profile=tool.POINTER_SCALAR_PROFILE)

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_explicit_readonly_provider_preserves_real_root_extent_and_scalar_payload(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/"raw.o";provider=root/"provider.o";output=root/"out.o"
            raw.write_bytes(aggregate_fixture());provider.write_bytes(readonly_fixture())
            with self.assertRaises(tool.LinkError):
                tool.local_data_bindings(rp.Elf(raw),rp.Elf(provider),rp.OrtNames([],{}))
            receipt=tool.link(raw,output,rp.OrtNames([],{}),root/"module",ld=LD,objcopy=OBJCOPY,
                rebind=ROOT/"tools/rebind_elf_relocations.py",local_ro_origin=provider,local_data_aggregate=True)
            self.assertEqual(rp.Elf(output).bytes_of(".data"),words(0,4,37,0))
            self.assertEqual(next(s.size for s in rp.Elf(output).symbols if s.name=="aggregate"),15)
            self.assertEqual(receipt["local_data_provider"]["aggregate"]["input_allocation"],16)
            self.assertEqual(receipt["local_data_provider"]["input_section"],".rodata")
            self.assertEqual(raw.read_bytes(),aggregate_fixture())
            self.assertEqual(provider.read_bytes(),readonly_fixture())

    def test_mixed_profile_rejects_nonzero_multiple_tail_extra_definition_and_bad_flags(self):
        for kwargs in ({"tail":1},{"root_size":14},{"extra":True}):
            with self.subTest(kwargs=kwargs),self.assertRaises(tool.LinkError):
                tool.local_data_bindings(rp.Elf("bad",aggregate_fixture(**kwargs)),
                    rp.Elf("provider",readonly_fixture()),rp.OrtNames([],{}),aggregate=True)
        data=bytearray(readonly_fixture());elf=rp.Elf("bad",data)
        struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(".rodata")["index"]*40+8,3)
        with self.assertRaises(tool.LinkError):
            tool.local_data_bindings(rp.Elf("raw",aggregate_fixture()),rp.Elf("bad",data),rp.OrtNames([],{}),aggregate=True)

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_explicit_mixed_group_retains_root_and_resolves_actual_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); raw=root/"raw.o"; a=root/"a.o"; b=root/"b.o"; output=root/"out.o"
            raw.write_bytes(aggregate_fixture())
            def storage(name, payload, symbol):
                obj=ElfBuilder().section(name,payload).sym(symbol,0,0,GLOBAL,1,name)
                data=bytearray(obj.build()); elf=rp.Elf("fixture",data)
                struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(name)["index"]*40+8,2 if name==".rodata" else 3)
                return bytes(data)
            a.write_bytes(storage(".rodata",b"one\0"+bytes(12),"first"))
            b.write_bytes(storage(".data",b"two\0"+bytes(12),"second"))
            receipt=tool.link(raw,output,rp.OrtNames([],{}),root/"module",ld=LD,objcopy=OBJCOPY,
                rebind=ROOT/"tools/rebind_elf_relocations.py",local_ro_mixed_group=[a,b])
            self.assertEqual(rp.Elf(output).bytes_of(".data"),words(0,16,37,0))
            self.assertEqual(next(s.size for s in rp.Elf(output).symbols if s.name=="aggregate"),15)
            group=receipt["local_data_group"]
            self.assertEqual(group["profile"],"mixed-storage-v1")
            self.assertEqual([x["input_section"] for x in group["inputs"]],[".rodata",".data"])
            self.assertEqual(raw.read_bytes(),aggregate_fixture())
            with self.assertRaises(tool.LinkError):
                tool.link(raw,output,rp.OrtNames([],{}),root/"wrong",ld=LD,objcopy=OBJCOPY,
                    rebind=ROOT/"tools/rebind_elf_relocations.py",local_ro_mixed_group=[b,a])
            b.write_bytes(storage(".data",b"two\0yyyy","wrong"))
            with self.assertRaisesRegex(tool.LinkError,"unique actual named base"):
                tool.link(raw,output,rp.OrtNames([],{}),root/"missing",ld=LD,objcopy=OBJCOPY,
                    rebind=ROOT/"tools/rebind_elf_relocations.py",local_ro_mixed_group=[a,b])

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_two_real_objects_need_explicit_profile_and_keep_actual_extents(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/"raw.o";a=root/"a.o";b=root/"b.o";output=root/"out.o"
            raw.write_bytes(objects_fixture())
            for path,section,name in ((a,".rodata","first"),(b,".data","second")):
                obj=ElfBuilder().section(section,bytes(16)).sym(name,0,0,GLOBAL,1,section)
                data=bytearray(obj.build());elf=rp.Elf("fixture",data)
                struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+elf.section(section)["index"]*40+8,2 if section==".rodata" else 3)
                path.write_bytes(data)
            with self.assertRaises(tool.LinkError):
                tool.local_aggregate_shape(rp.Elf(raw))
            receipt=tool.link(raw,output,rp.OrtNames([],{}),root/"module",ld=LD,objcopy=OBJCOPY,
                rebind=ROOT/"tools/rebind_elf_relocations.py",local_ro_mixed_group=[a,b],local_data_objects=True)
            self.assertEqual(rp.Elf(output).bytes_of(".data"),words(0,16,37,0))
            shape=receipt["local_data_group"]["objects"]
            self.assertEqual(shape["compiler_object_end"],12)
            self.assertEqual([(x["offset"],x["size"]) for x in shape["objects"]],[(0,8),(8,4)])
            self.assertEqual(shape["input_allocation"],16)
            self.assertEqual(raw.read_bytes(),objects_fixture())

    def test_two_object_missing_zero_record_unnamed_extra_overlap_and_suffix_refuse(self):
        for kwargs in ({"missing":True},{"extra":True},{"overlap":True},{"tail":1}):
            with self.subTest(kwargs=kwargs),self.assertRaises(tool.LinkError):
                tool.local_objects_shape(rp.Elf("bad",objects_fixture(**kwargs)))
        with self.assertRaisesRegex(tool.LinkError,"two adjacent genuine GLOBAL definitions"):
            tool.local_objects_shape(rp.Elf("unnamed-inside-owner",objects_fixture(extra=True)))
        good=rp.Elf("good",objects_fixture());missing=rp.Elf("missing",objects_fixture(missing=True))
        self.assertEqual(good.bytes_of(".data"),missing.bytes_of(".data"))

    def test_unknown_external_is_refused_without_editing_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "raw.o"
            path.write_bytes(fixture())
            with self.assertRaisesRegex(tool.LinkError, "no runtime export: external"):
                tool.binding_plan(rp.Elf(path), rp.OrtNames(["exported"], {}))
            self.assertEqual(fixture(), path.read_bytes())

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_export_bindings_preserve_private_targets_and_section_bases(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw, output = root / "raw.o", root / "configured.o"
            raw.write_bytes(fixture())
            exports = rp.OrtNames(["exported", "external"], {})
            receipt = tool.link(raw, output, exports, root / "module", ld=LD,
                                objcopy=OBJCOPY, rebind=ROOT / "tools/rebind_elf_relocations.py")
            result = rp.Elf(output)
            text, data = result.bytes_of(".text"), result.bytes_of(".data")
            self.assertEqual([0, 0, 4], [rp.u32(text, offset) & 0x3FFFFFF for offset in (0, 4, 8)])
            self.assertEqual((16, 0), (rp.u32(data, 0), rp.u32(data, 4)))
            self.assertEqual((0, 0), (rp.u32(text, 20) & 0xFFFF, rp.u32(text, 24) & 0xFFFF))
            self.assertEqual(16, result.size(".data"))
            self.assertEqual(16, result.size(".rodata"))
            self.assertEqual(16, result.size(".bss"))
            self.assertEqual(1, struct.unpack_from(">H", result.data, 16)[0])
            self.assertFalse(any(result.rels(section) for section in tool.SECTIONS[:-1]))
            self.assertEqual({"external": 1}, receipt["external_exports"])
            self.assertEqual(2, len(receipt["local_exports"]))
            localized = (root / "module/localized.elf").read_bytes()
            permitted = set(range(16, 18)) | set(range(24, 32)) | set(range(42, 46))
            self.assertEqual(len(localized), len(result.data))
            self.assertTrue(all(i in permitted for i, pair in enumerate(zip(localized, result.data))
                                if pair[0] != pair[1]))
            self.assertEqual(fixture(), raw.read_bytes())
            self.assertTrue(any(s.name == "exported" and s.value == 12 and s.bind == GLOBAL
                                for s in result.symbols))
            self.assertFalse(any(s.name == "external" for s in result.symbols))
            self.assertTrue(any(s.name == tool.IMPORT_PREFIX + "external"
                                and s.bind == LOCAL and s.shndx == rp.SHN_ABS and s.value == 0
                                for s in result.symbols))
            ordinary = rp.Elf(root / "module/module.elf")
            self.assertTrue(any(s.name == "external" and s.bind == GLOBAL
                                for s in ordinary.symbols))

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_local_provider_named_bases_link_normally_and_remain_private_bindings(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw, provider, output = root / "raw.o", root / "provider.o", root / "configured.o"
            raw.write_bytes(local_fixture())
            provider.write_bytes(local_fixture(provider=True))
            receipt = tool.link(raw, output, rp.OrtNames([], {}), root / "module", ld=LD,
                objcopy=OBJCOPY, rebind=ROOT / "tools/rebind_elf_relocations.py",
                local_ro_origin=provider)
            result = rp.Elf(output)
            self.assertEqual((0, 4), struct.unpack(">II", result.bytes_of(".data")))
            self.assertEqual({"first": 0, "second": 4}, receipt["local_data_provider"]["bindings"])
            self.assertEqual(local_fixture(), raw.read_bytes())
            self.assertEqual(local_fixture(provider=True), provider.read_bytes())
            self.assertFalse(any(s.name in ("first", "second") for s in result.symbols))
            self.assertTrue(any(s.name == tool.IMPORT_PREFIX + "second" and s.value == 4
                                and s.bind == LOCAL for s in result.symbols))

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_group_uses_actual_ordered_definitions_and_preserves_scalar_words(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def writable(builder):
                data = bytearray(builder.build())
                section = rp.Elf("fixture", data).section(".data")
                struct.pack_into(">I", data, struct.unpack_from(">I", data, 32)[0] + section["index"] * 40 + 8, 3)
                return bytes(data)
            first, second = root / "first.o", root / "second.o"
            first.write_bytes(writable(ElfBuilder().section(".data", words(17, 19, 0, 0))
                              .sym("a", 0, 0, GLOBAL, 1, ".data")))
            second.write_bytes(writable(ElfBuilder().section(".data", words(23, 29, 0, 0))
                               .sym("b", 4, 0, GLOBAL, 1, ".data")))
            raw, output = root / "raw.o", root / "out.o"
            raw.write_bytes(writable(ElfBuilder().section(".data", words(0, 0, 37, 41))
                .sym("aggregate", 0, 16, GLOBAL, 1, ".data").sym("a").sym("b")
                .rel(".data", 0, rp.R_MIPS_32, "a").rel(".data", 4, rp.R_MIPS_32, "b")))
            receipt = tool.link(raw, output, rp.OrtNames([], {}), root / "module", ld=LD,
                objcopy=OBJCOPY, rebind=ROOT / "tools/rebind_elf_relocations.py",
                local_ro_group=[first, second])
            self.assertEqual(words(0, 20, 37, 41), rp.Elf(output).bytes_of(".data"))
            self.assertEqual({"a": 0, "b": 20}, receipt["local_data_group"]["bindings"])
            self.assertEqual([str(first.resolve()), str(second.resolve())],
                             [p["input"] for p in receipt["local_data_group"]["inputs"]])
            with self.assertRaisesRegex(tool.LinkError, "complete sized aggregate"):
                tool.grouped_local_bindings(rp.Elf("bad", local_fixture()),
                    [rp.Elf(first), rp.Elf(second)], rp.OrtNames([], {}), root, LD, [])
            with self.assertRaisesRegex(tool.LinkError, "distinct ordered"):
                tool.grouped_local_bindings(rp.Elf(raw), [rp.Elf(first), rp.Elf(first)],
                    rp.OrtNames([], {}), root, LD, [])
            first.write_bytes(writable(ElfBuilder().section(".data", words(17, 19, 0, 0))
                .sym("a", 0, 20, GLOBAL, 1, ".data")))
            with self.assertRaisesRegex(tool.LinkError, "bounded original provider"):
                tool.grouped_local_bindings(rp.Elf(raw), [rp.Elf(first), rp.Elf(second)],
                    rp.OrtNames([], {}), root, LD, [])

    def test_local_provider_refuses_missing_zero_pointer_addend_and_function_base(self):
        exports = rp.OrtNames([], {})
        provider = rp.Elf("provider", local_fixture(provider=True))
        good = rp.Elf("raw", local_fixture())
        for raw in (local_fixture(missing_first=True), local_fixture(addend=1)):
            with self.assertRaises(tool.LinkError):
                tool.local_data_bindings(rp.Elf("bad", raw), provider, exports)
        with self.assertRaisesRegex(tool.LinkError, "provider base"):
            tool.local_data_bindings(good, rp.Elf("bad", local_fixture(provider=True, bad_type=True)), exports)

    @unittest.skipUnless(LD.is_file() and OBJCOPY.is_file(), "needs MIPS binutils")
    def test_changed_loaded_local_provider_refuses_before_configured_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw, provider, output = root / "raw.o", root / "provider.o", root / "configured.o"
            raw.write_bytes(local_fixture())
            provider.write_bytes(local_fixture(provider=True))
            ordinary_run = tool.run
            def mutate_after_link(argv, commands=None):
                result = ordinary_run(argv, commands)
                if str(argv[0]) == str(LD):
                    data = bytearray(provider.read_bytes())
                    data[rp.Elf(provider).section(".data")["offset"]] ^= 1
                    provider.write_bytes(data)
                return result
            with mock.patch.object(tool, "run", side_effect=mutate_after_link), \
                    self.assertRaisesRegex(tool.LinkError, "provider changed"):
                tool.link(raw, output, rp.OrtNames([], {}), root / "module", ld=LD,
                    objcopy=OBJCOPY, rebind=ROOT / "tools/rebind_elf_relocations.py",
                    local_ro_origin=provider)
            self.assertFalse(output.exists())

    def test_local_provider_requires_the_ordinary_zero_based_raw_namespace(self):
        provider = bytearray(local_fixture(provider=True))
        section = rp.Elf("provider", provider).section(".data")
        shoff = struct.unpack_from(">I", provider, 32)[0]
        struct.pack_into(">I", provider, shoff + section["index"] * 40 + 12, 0x100)
        with self.assertRaisesRegex(tool.LinkError, "complete writable"):
            tool.local_data_bindings(rp.Elf("raw", local_fixture()),
                                    rp.Elf("bad", provider), rp.OrtNames([], {}))

    def test_import_namespace_collision_is_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw.o"
            original = fixture(import_collision=True)
            raw.write_bytes(original)
            with self.assertRaisesRegex(tool.LinkError, "import binding collides"):
                tool.link(raw, root / "configured.o", rp.OrtNames(["exported", "external"], {}),
                          root / "module", ld=LD, objcopy=OBJCOPY,
                          rebind=ROOT / "tools/rebind_elf_relocations.py")
            self.assertEqual(original, raw.read_bytes())


def callback_fixture(*, missing=False, displaced=False, addend=0, extra=False, wrong_type=False, reorder=False):
    payload=bytearray(32)
    struct.pack_into('>H',payload,8,33);struct.pack_into('>H',payload,20,1)
    struct.pack_into('>I',payload,0,addend)
    obj=ElfBuilder().section('.data',payload).sym('rows',0,18,GLOBAL,1,'.data')
    obj.sym('test',type=1 if wrong_type else FUNC).sym('update',type=FUNC)
    if extra:obj.sym('',12,0,LOCAL,1,'.data')
    sites=[(4,'update'),(0,'test')] if reorder else [(0,'test'),(4,'update')]
    for offset,name in sites:
        if not (missing and offset==0):obj.rel('.data',8 if displaced and offset==0 else offset,rp.R_MIPS_32,name)
    data=bytearray(obj.build());elf=rp.Elf('fixture',data)
    struct.pack_into('>I',data,struct.unpack_from('>I',data,32)[0]+elf.section('.data')['index']*40+8,3)
    return bytes(data)


class CallbackDataShapeTests(unittest.TestCase):
    @unittest.skipUnless(LD.is_file(), "configured MIPS linker is required")
    def test_callback_text_projection_accepts_ido_gp_tables(self):
        builder = ElfBuilder().section(".text", words(0x03E00008, 0))
        builder.section(".bss", nobits=16).section(".gptab.bss", bytes(16))
        builder.section(".data", bytes(16)).section(".gptab.data", bytes(16))
        builder.sym("callback", 0, 8, GLOBAL, FUNC, ".text")
        data = bytearray(builder.build())
        section = rp.Elf("fixture", data).section(".gptab.bss")
        header = struct.unpack_from(">I", data, 32)[0] + 40 * section["index"]
        struct.pack_into(">II", data, header + 4, 0x70000003, 0)
        data_gp = rp.Elf("fixture", data).section(".gptab.data")
        data_gp_header = struct.unpack_from(">I", data, 32)[0] + 40 * data_gp["index"]
        struct.pack_into(">II", data, data_gp_header + 4, 0x70000003, 0)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / "build/src/overlays/o001/test.c.o"
            path.parent.mkdir(parents=True)
            path.write_bytes(data)
            provider = rp.Elf(path)
            with mock.patch.object(tool.Path, "cwd", return_value=root):
                projected = tool.callback_text_group([provider], root, LD, [])
                self.assertEqual(projected.bytes_of(".text"), provider.bytes_of(".text"))
                self.assertEqual(projected.size(".bss"), 16)
                self.assertIsNone(projected.section(".gptab.bss"))
                self.assertEqual(projected.bytes_of(".data"), provider.bytes_of(".data"))
                self.assertIsNone(projected.section(".gptab.data"))
                struct.pack_into(">I", data, header + 4, 1)
                path.write_bytes(data)
                with self.assertRaisesRegex(tool.LinkError, "unsupported TEXT/allocated sections"):
                    tool.callback_text_group([rp.Elf(path)], root, LD, [])
                builder.section(".other_gp_table", bytes(16))
                duplicate = bytearray(builder.build())
                elf = rp.Elf("fixture", duplicate)
                shoff = struct.unpack_from(">I", duplicate, 32)[0]
                first = shoff + 40 * elf.section(".gptab.bss")["index"]
                second = shoff + 40 * elf.section(".other_gp_table")["index"]
                struct.pack_into(">II", duplicate, first + 4, 0x70000003, 0)
                struct.pack_into(">III", duplicate, second,
                                 struct.unpack_from(">I", duplicate, first)[0], 1, 0)
                path.write_bytes(duplicate)
                with self.assertRaisesRegex(tool.LinkError, "unsupported TEXT/allocated sections"):
                    tool.callback_text_group([rp.Elf(path)], root, LD, [])

    def facts(self):
        import proof_provenance as p
        from test_proof_provenance import CallbackSourceTests
        return p.callback_data_facts(CallbackSourceTests.source.encode(),['-32'],ROOT)

    def test_original_symbol_underreport_is_not_patched_and_missing_zero_pointer_refuses(self):
        raw=rp.Elf('raw',callback_fixture());facts=self.facts()
        shape=tool.callback_data_shape(raw,facts)
        self.assertEqual((shape['reported_symbol_extent'],shape['logical_c_extent'],shape['input_allocation']),(18,24,32))
        self.assertEqual(raw.symbols[2].size,18)
        for options in ({'missing':True},{'displaced':True},{'addend':1},{'extra':True},
                        {'wrong_type':True},{'reorder':True}):
            with self.subTest(options=options),self.assertRaises(tool.LinkError):
                tool.callback_data_shape(rp.Elf('bad',callback_fixture(**options)),facts)
        # NULL drops a real offset-zero reference while all original bytes stay equal.
        self.assertEqual(raw.bytes_of('.data'),rp.Elf('null',callback_fixture(missing=True)).bytes_of('.data'))

    def test_loaded_helper_identity_checked_on_inprocess_shape_entry(self):
        raw=rp.Elf('raw',callback_fixture())
        with mock.patch.object(tool,'_LOADED_MODULE','0'*64),self.assertRaisesRegex(tool.LinkError,'loaded callback'):
            tool.callback_data_shape(raw,self.facts())

    def test_only_internal_layout_capture_can_produce_header_only_view(self):
        import proof_provenance as p
        import json,hashlib
        raw=rp.Elf('raw',callback_fixture());facts=self.facts()
        cap=p.CallbackCapture(raw,hashlib.sha256(raw.data).hexdigest(),p._static_parsed_surface(raw),
            json.dumps(facts),ROOT,(),lambda:True,p._CALLBACK_SEAL)
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'effective.o'
            view=tool.callback_effective_input(raw,cap,output)
            self.assertEqual(view.size('.data'),24)
            self.assertEqual(view.symbols,raw.symbols)
            self.assertEqual(view.bytes_of('.data'),raw.bytes_of('.data')[:24])
            before=bytearray(raw.data);shoff=struct.unpack_from('>I',before,32)[0]
            struct.pack_into('>I',before,shoff+raw.section('.data')['index']*40+20,24)
            self.assertEqual(view.data,bytes(before))
            # The production CLI and imported helper have distinct dataclass namespaces.
            import dataclasses
            Other = dataclasses.make_dataclass('CliSymbol',list(vars(raw.symbols[0])))
            raw.symbols = [Other(**vars(s)) for s in raw.symbols]
            same = tool.callback_effective_input(raw,cap,output)
            self.assertEqual([vars(s) for s in same.symbols],[vars(s) for s in raw.symbols])
            with self.assertRaises(tool.LinkError):tool.callback_effective_input(raw,{},output)
            import dataclasses
            view.symbols[2]=dataclasses.replace(view.symbols[2],size=24)
            with self.assertRaises(tool.LinkError):view.callback_view_current()



class OwnRoProjectionTests(unittest.TestCase):
    @staticmethod
    def fixture(root, *, addend=0):
        import hashlib
        import json
        import proof_provenance as pp
        image = ElfBuilder().section('.text', words(0x3c010000, 0x24210000 | addend,
                                                     0x3c020000, 0x24420000))
        image.section('.rodata', words(1, 7))
        image.sym('first', 0, 4, GLOBAL, rp.STT_OBJECT, '.rodata')
        image.sym('second', 4, 4, GLOBAL, rp.STT_OBJECT, '.rodata')
        for offset, name in ((0, 'first'), (8, 'second')):
            image.rel('.text', offset, rp.R_MIPS_HI16, name)
            image.rel('.text', offset+4, rp.R_MIPS_LO16, name)
        data = bytearray(image.build()); raw = rp.Elf('fixture', data)
        struct.pack_into('>I', data, struct.unpack_from('>I', data, 32)[0]
                         + raw.section('.rodata')['index']*40+8, 2)
        path = root/'raw.o'; path.write_bytes(data); raw = rp.Elf(path)
        facts = [dict(name='first', count=1, values=[1]), dict(name='second', count=1, values=[7])]
        capture = pp.OwnRoCapture(raw, pp._static_parsed_surface(raw), json.dumps(facts),
            ((path, hashlib.sha256(raw.data).hexdigest()),), lambda: True, root, pp._OWN_RO_SEAL)
        graph = {'modules': [dict(overlay=7, text_ownership=[dict(type='c', source='sample',
            offset='0x0', size='0x10', end_offset='0x10')], data_rodata_ownership=[dict(
            type='c', source='sample', section='.rodata', offset='0x0', size='0x8', end_offset='0x8')])]}
        return raw, capture, graph

    def test_source_capture_and_complete_graph_are_required(self):
        import copy
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); raw, capture, graph = self.fixture(root)
            plan = tool.own_ro_prefix_plan(raw, capture, 'src/sample.c', graph)
            self.assertEqual((plan['origin'], plan['extent'], len(plan['sites'])), (16, 8, 4))
            with self.assertRaises(tool.LinkError):
                tool.own_ro_prefix_plan(raw, {'extent': 8}, 'src/sample.c', graph)
            changed = copy.deepcopy(graph)
            changed['modules'][0]['data_rodata_ownership'][0]['offset'] = '0x4'
            with self.assertRaises(tool.LinkError):
                tool.own_ro_prefix_plan(raw, capture, 'src/sample.c', changed)
            raw, capture, graph = self.fixture(root, addend=4)
            with self.assertRaisesRegex(tool.LinkError, 'addend escapes'):
                tool.own_ro_prefix_plan(raw, capture, 'src/sample.c', graph)

    @unittest.skipUnless(OBJCOPY.is_file(), 'requires the ordinary object metadata tool')
    def test_projection_retains_real_allocated_roots_and_rejects_changed_loaded_file(self):
        import proof_provenance as pp
        import source_module_link_proof as proof
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); raw, capture, graph = self.fixture(root)
            # The minimal builder omits section-symbol names; use the ordinary
            # metadata tool's canonical synthetic baseline before observing it.
            import dataclasses
            import hashlib
            canonical = root/'canonical.o'
            tool.run([OBJCOPY, raw.path, canonical])
            raw.path.write_bytes(canonical.read_bytes()); raw = rp.Elf(raw.path)
            capture = dataclasses.replace(capture, original=raw,
                surface=pp._static_parsed_surface(raw),
                held=((raw.path, hashlib.sha256(raw.data).hexdigest()),))
            output = root/'output.o'
            tool.project_own_ro_prefix(raw.path, output, capture, 'src/sample.c', graph, root/'projection',
                objcopy=OBJCOPY, rebind=ROOT/'tools/rebind_elf_relocations.py')
            projected = rp.Elf(output)
            self.assertEqual(proof.allocated(raw), proof.allocated(projected))
            for name in ('first', 'second'):
                definitions = [s for s in projected.symbols if s.name == name]
                self.assertEqual([(s.bind, s.type, s.section, s.size) for s in definitions],
                                 [(GLOBAL, rp.STT_OBJECT, '.rodata', 4)])
            output.unlink(); original_loader = rp.Elf
            class ChangedAfterLoad(original_loader):
                def __init__(self, path, *args, **kwargs):
                    super().__init__(path, *args, **kwargs)
                    if Path(path).name == 'bindings.o':
                        Path(path).write_bytes(self.data+b'changed observation')
            with mock.patch.object(rp, 'Elf', ChangedAfterLoad), self.assertRaises(tool.LinkError):
                tool.project_own_ro_prefix(raw.path, output, capture, 'src/sample.c', graph,
                    root/'changed-projection', objcopy=OBJCOPY, rebind=ROOT/'tools/rebind_elf_relocations.py')
            self.assertFalse(output.exists())

    def test_wrapper_publishes_only_validated_buffer_and_recovers(self):
        import hashlib
        import json
        from types import SimpleNamespace
        import proof_provenance as pp
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root/'src/sample.c'; source.parent.mkdir()
            source.write_text('const long values[]={1};')
            raw = root/'build/src/sample.c.o'; raw.parent.mkdir(parents=True)
            raw.write_bytes(b'original'); (root/'config').mkdir()
            (root/'config/overlays.us.json').write_text('{}')
            projected = b'synthetic validated projection'
            def project(*args, **kwargs):
                Path(args[1]).write_bytes(projected)
                return dict(configured_sha256=hashlib.sha256(projected).hexdigest())
            def changed(*args, **kwargs):
                receipt = project(*args, **kwargs)
                Path(args[1]).write_bytes(b'substituted after projection')
                return receipt
            capture = SimpleNamespace(current=lambda: True, directory=root/'capture')
            with mock.patch.object(Path, 'cwd', return_value=root), \
                 mock.patch.object(rp, 'metadata_implementations'), \
                 mock.patch.object(pp, 'capture_own_ro_prefix', return_value=capture):
                with mock.patch.object(tool, 'project_own_ro_prefix', side_effect=changed), \
                     self.assertRaisesRegex(tool.LinkError, 'wrapper projection'):
                    tool.own_ro_prefix(raw, raw, source, root/'negative')
                self.assertEqual(raw.read_bytes(), b'original')
                self.assertFalse((root/'negative/receipt.json').exists())
                with mock.patch.object(tool, 'project_own_ro_prefix', side_effect=project):
                    tool.own_ro_prefix(raw, raw, source, root/'recovery')
                self.assertEqual(raw.read_bytes(), projected)


if __name__ == "__main__":
    unittest.main()
