#!/usr/bin/env python3
"""tools/runlink_pack.py against a synthetic tree.

Every fixture is built here: big-endian ELF32 objects, a linked "ELF", a link
map, an atlas, and a ROM image whose tables were written by hand from the
format rules (not by the packer's own encoders). No build and no baserom.
"""

from __future__ import annotations

import collections
import contextlib
import hashlib
import io
import json
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import overlay_tables as ot  # noqa: E402
import runlink_pack as rp  # noqa: E402

R32, R26, HI16, LO16 = 2, 4, 5, 6
LOCAL, GLOBAL = 0, 1
NOTYPE, OBJECT, FUNC = 0, 1, 2


class PointerScalarCanonicalTests(unittest.TestCase):
    def test_new_source_witness_late_failure_invalidates_old_resolver(self):
        import proof_provenance as pp
        import link_overlay_module as link
        from test_link_overlay_module import pointer_scalars_fixture
        root=Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(dir=root/'build') as directory:
            cpp=Path(directory)/'source.i'
            source=('typedef unsigned char u8; typedef long s32; extern u8 first[]; extern u8 second[]; '
                'u8 *pointers[2]={first,second}; s32 one=0; s32 two=0; s32 three=0;')
            cpp.write_text(source);raw=rp.Elf('source',pointer_scalars_fixture())
            capture=pp.PointerScalarCapture(cpp.read_bytes(),('-32',),cpp,
                hashlib.sha256(raw.data).hexdigest(),pp._POINTER_SCALAR_SEAL)
            witness=pp.pointer_scalar_witness(raw,capture,root)
            inventory={}
            world=SimpleNamespace(_guarded_data_objects=inventory,_objects={},_defs={},need_raw=False,
                by_name={},layout=rp.ResidentLayout(0,0,0,0),data_import_inputs={},
                data_import_contexts=[(True,lambda:witness.current(raw))])
            resolver=rp.Resolver(world,rp.OrtNames([],{}));resolver._ort_inventory=inventory
            resolver._name_cache[('cached',101)]=rp.Target('ident','cached','old',ident=('ov',101,4))
            self.assertEqual(resolver.resolve_name('cached',101).kind,'ident')
            cpp.write_text(source.replace('first,second','second,first'))
            with self.assertRaises(pp.MetadataProofError):rp.check_data_import_holds(world)
            self.assertIsNone(world._objects);self.assertIsNone(world._defs)
            with self.assertRaises(rp.PackError):resolver.resolve_name('cached',101)
            cpp.write_text(source);world._guarded_data_objects={}
            self.assertEqual(resolver.resolve_name('cached',101).kind,'placeholder')

    def test_canonical_owner_join_and_unsealed_witness_refuse(self):
        import dataclasses
        import proof_provenance as pp
        import link_overlay_module as link
        from test_link_overlay_module import pointer_scalars_fixture
        root=Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory(dir=root/'build') as directory:
            cpp=Path(directory)/'source.i'
            cpp.write_text('typedef unsigned char u8; typedef long s32; extern u8 first[]; extern u8 second[]; '
                'u8 *pointers[2]={first,second}; s32 one=0; s32 two=0; s32 three=0;')
            raw=rp.Elf('source',pointer_scalars_fixture())
            capture=pp.PointerScalarCapture(cpp.read_bytes(),('-32',),cpp,
                hashlib.sha256(raw.data).hexdigest(),pp._POINTER_SCALAR_SEAL)
            raw.pointer_scalar_witness=pp.pointer_scalar_witness(raw,capture,root)
            raw.local_ro_pointer_scalars=link.pointer_scalar_shape(raw)
            raw.local_ro_provider='build/src/overlays/o101/provider.c.o'
            raw.local_ro_providers=(raw.local_ro_provider,'build/src/overlays/o101/tail.c.o')
            start=64
            finals={s.name:[dataclasses.replace(s,value=rp.OVERLAY_VMA+start+s.value,
                section='.overlay_101',shndx=1)] for s in raw.symbols if s.section=='.data' and s.type==1}
            world=SimpleNamespace(by_name=finals)
            configured=SimpleNamespace(rels=lambda section:[])
            with mock.patch.object(rp,'data_import_input',return_value=(configured,start)):
                saved=finals['one'][0];finals['one']=[dataclasses.replace(saved,size=8)]
                with self.assertRaisesRegex(rp.PackError,'unique actual final'):
                    rp.validate_cross_input_local(world,rp.OrtNames([],{}),101,{},'source',raw)
                finals['one']=[saved]
                raw.pointer_scalar_witness=SimpleNamespace(current=lambda observed:True)
                with self.assertRaisesRegex(rp.PackError,'exclusive current witness'):
                    rp.validate_cross_input_local(world,rp.OrtNames([],{}),101,{},'source',raw)


class ObjBuilder:
    """A minimal big-endian ELF32 file: sections, symbols, REL relocations."""

    def __init__(self):
        self.sections = []      # (name, type, addr, bytes)
        self.symbols = []       # (name, value, size, bind, type, section)
        self.relocs = collections.defaultdict(list)

    def section(self, name, data=b"", addr=0, nobits=None):
        if nobits is not None:
            self.sections.append((name, 8, addr, nobits))
        else:
            self.sections.append((name, 1, addr, bytes(data)))
        return self

    def sym(self, name, value=0, size=0, bind=GLOBAL, type=FUNC, section="UND"):
        self.symbols.append((name, value, size, bind, type, section))
        return self

    def rel(self, target, offset, rtype, symbol):
        """`symbol` is a symbol name or ("section", name)."""
        self.relocs[target].append((offset, rtype, symbol))
        return self

    def build(self):
        user = [s[0] for s in self.sections]
        rel_targets = [t for t in user if t in self.relocs]
        names = [""] + user + [".rel" + t for t in rel_targets] + [".symtab", ".strtab", ".shstrtab"]
        shstr = b"\0"
        name_off = {}
        for n in names[1:]:
            name_off[n] = len(shstr)
            shstr += n.encode() + b"\0"
        strtab = b"\0"
        str_off = {}

        def sname(n):
            nonlocal strtab
            if n not in str_off:
                str_off[n] = len(strtab)
                strtab += n.encode() + b"\0"
            return str_off[n]

        def shndx(sec):
            if sec == "UND":
                return 0
            if sec == "ABS":
                return 0xFFF1
            if sec == "COMMON":
                return 0xFFF2
            return 1 + user.index(sec)

        syms = [(0, 0, 0, 0, 0, 0)]
        sec_sym = {}
        for i, n in enumerate(user):
            sec_sym[n] = len(syms)
            syms.append((0, 0, 0, (LOCAL << 4) | 3, 0, 1 + i))
        index = {}
        ordered = [s for s in self.symbols if s[3] == LOCAL] + [s for s in self.symbols if s[3] != LOCAL]
        first_global = len(syms) + sum(1 for s in self.symbols if s[3] == LOCAL)
        for name, value, size, bind, typ, sec in ordered:
            index[name] = len(syms)
            syms.append((sname(name), value, size, (bind << 4) | typ, 0, shndx(sec)))
        symtab = b"".join(struct.pack(">IIIBBH", *s) for s in syms)
        rel_blobs = []
        for t in rel_targets:
            b = b""
            for off, rtype, symbol in self.relocs[t]:
                si = sec_sym[symbol[1]] if isinstance(symbol, tuple) else index[symbol]
                b += struct.pack(">II", off, (si << 8) | rtype)
            rel_blobs.append(b)
        out = bytearray(52)
        headers = [(0,) * 10]

        def place(blob):
            while len(out) % 4:
                out.append(0)
            off = len(out)
            out.extend(blob)
            return off

        for name, typ, addr, data in self.sections:
            if typ == 8:
                headers.append((name_off[name], 8, 3, addr, len(out), data, 0, 0, 16, 0))
            else:
                headers.append((name_off[name], 1, 6, addr, place(data), len(data), 0, 0, 16, 0))
        symtab_index = len(names) - 3
        for t, blob in zip(rel_targets, rel_blobs):
            headers.append((name_off[".rel" + t], 9, 0, 0, place(blob), len(blob),
                            symtab_index, 1 + user.index(t), 4, 8))
        headers.append((name_off[".symtab"], 2, 0, 0, place(symtab), len(symtab),
                        symtab_index + 1, first_global, 4, 16))
        headers.append((name_off[".strtab"], 3, 0, 0, place(strtab), len(strtab), 0, 0, 1, 0))
        headers.append((name_off[".shstrtab"], 3, 0, 0, place(shstr), len(shstr), 0, 0, 1, 0))
        while len(out) % 4:
            out.append(0)
        shoff = len(out)
        for h in headers:
            out.extend(struct.pack(">10I", *h))
        struct.pack_into(">4sBBBB8xHHIIIIIHHHHHH", out, 0, b"\x7fELF", 1, 2, 1, 0, 1, 8, 1, 0, 0,
                         shoff, 0, 52, 0, 0, 40, len(headers), len(headers) - 1)
        return bytes(out)


def words(*ws):
    return b"".join(struct.pack(">I", w & 0xFFFFFFFF) for w in ws)


def jal(field=0):
    return 0x0C000000 | field


def lui(hi):
    return 0x3C010000 | (hi & 0xFFFF)


def addiu(lo):
    return 0x24210000 | (lo & 0xFFFF)


def record(symidx, site, rtype, op):
    return struct.pack(">II", symidx, (site << 8) | (rtype << 4) | op)


TB, DB, BB, BE = 0x80000450, 0x80001000, 0x80002000, 0x80003000
RES = {"resFunc": 0x80000500, "resFunc2": 0x80000550, "resFunY": 0x80000580, "resData": 0x80001010,
       "TrapDanglingJump": 0x80000600, "resFirst": TB}
TS, DS, BSS = 0x40, 0x10, 0x20


class Tree:
    """One synthetic checkout: module 1 has two objects, everything else is empty.

    The shipped tables below are what the measured rules say Rare's converter
    writes for these objects; the test is that the packer derives them."""

    def __init__(self, root: Path):
        self.root = root
        self.write_objects()
        self.write_resident()
        self.write_atlas()
        self.write_rom()
        self.write_linked()
        self.write_registry()

    def p(self, rel):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    # -- overlay 1's raw objects

    def write_objects(self, resident_callee="resFunc"):
        a_text = words(jal(), lui(0), addiu(0x10), jal(), jal(), lui(0), addiu(4), jal())
        a = (ObjBuilder()
             .section(".text", a_text).section(".rodata", words(4, 8)).section(".bss", nobits=BSS)
             .sym("a_func", 0, 0x20, GLOBAL, FUNC, ".text")
             .rel(".text", 0x00, R26, resident_callee)
             .rel(".text", 0x04, HI16, ("section", ".bss"))
             .rel(".text", 0x08, LO16, ("section", ".bss"))
             .rel(".text", 0x0C, R26, "b_exported")
             .rel(".text", 0x10, R26, "b_static")
             .rel(".text", 0x14, HI16, "resData")
             .rel(".text", 0x18, LO16, "resData")
             .rel(".text", 0x1C, R26, "D_123")
             .rel(".rodata", 0x0, R32, ("section", ".text"))
             .rel(".rodata", 0x4, R32, ("section", ".text")))
        for n in (resident_callee, "b_exported", "b_static", "resData", "D_123"):
            a.sym(n)
        b = (ObjBuilder()
             .section(".text", words(jal(), *([0] * 7)))
             .sym("b_exported", 0, 0x10, GLOBAL, FUNC, ".text")
             .sym("b_static", 0x10, 0x10, GLOBAL, FUNC, ".text")
             .sym("a_func")
             .rel(".text", 0x00, R26, "a_func"))
        self.p("build/runlink_raw/src/overlays/o001/a.c.o").write_bytes(a.build())
        self.p("build/runlink_raw/src/overlays/o001/b.c.o").write_bytes(b.build())

    # -- resident objects the main table comes from

    def write_resident(self):
        r_text = words(0, 0, jal(), 0)
        r = (ObjBuilder().section(".text", r_text).sym("TrapDanglingJump")
             .rel(".text", 0x8, R26, "TrapDanglingJump"))
        r_bytes = r.build()
        self.p("build/src/main/r.c.o").write_bytes(r_bytes)
        sidecar = {"format": 1, "literal": [], "sites": [{"name": "b_exported", "offset": 8}],
                   "text_sha256": hashlib.sha256(r_text).hexdigest()}
        self.p("build/src/main/r.c.o.trapsites").write_text(json.dumps(sidecar))
        s = (ObjBuilder().section(".text", words(lui(0), addiu(0))).sym("D_800D2DC4")
             .rel(".text", 0, HI16, "D_800D2DC4").rel(".text", 4, LO16, "D_800D2DC4"))
        self.p("build/asm/main/s.s.o").write_bytes(s.build())
        d = (ObjBuilder().section(".data", words(0, 0)).sym("TrapDanglingJump")
             .rel(".data", 0, R32, "TrapDanglingJump"))
        self.p("build/asm/data/d.data.s.o").write_bytes(d.build())
        rt = (ObjBuilder().section(".text", words(lui(0), addiu(0), lui(0), addiu(0)))
              .sym("TrapDanglingJump").sym("D_800D2DC4")
              .rel(".text", 0, HI16, "TrapDanglingJump").rel(".text", 4, LO16, "TrapDanglingJump")
              .rel(".text", 8, HI16, "D_800D2DC4").rel(".text", 12, LO16, "D_800D2DC4"))
        self.p("build/src/main/runlink.c.o").write_bytes(rt.build())

    def write_atlas(self):
        mods = []
        for ov in range(1, ot.HEADER_COUNT + 1):
            m = {"overlay": ov, "rom": {"start": "0x%X" % (ot.MODULES_BASE + (0 if ov == 1 else 0xB0))},
                 "sections": {"text": {"size": "0x%X" % (TS if ov == 1 else 0)}},
                 "bss_size": "0x%X" % (BSS if ov == 1 else 0), "text_ownership": [],
                 "data_rodata_ownership": []}
            if ov == 1:
                m["text_ownership"] = [
                    {"offset": "0x0", "end_offset": "0x20", "size": "0x20", "type": "c",
                     "source": "overlays/o001/a"},
                    {"offset": "0x20", "end_offset": "0x40", "size": "0x20", "type": "c",
                     "source": "overlays/o001/b"}]
                m["data_rodata_ownership"] = [
                    {"offset": "0x0", "end_offset": "0x8", "size": "0x8", "type": "c",
                     "section": ".rodata", "source": "overlays/o001/a"}]
            mods.append(m)
        self.p("config/overlays.us.json").write_text(json.dumps({"modules": mods}))

    # -- the shipped ROM, by hand

    def write_rom(self):
        text = words(jal(), lui(0), addiu(0x18), jal(), jal(0x30 >> 2), lui(0), addiu(4), jal(),
                     jal(0), *([0] * 7))
        data = words(4, 8, 0, 0)
        self.image_prefix = text + data
        t1 = (record(0, 0x00, R26, 0) + record(1, 0x14, HI16, 0) + record(1, 0x18, LO16, 0)
              + record(3, 0x1C, R26, 0))
        t2 = (record(TS + DS, 0x04, HI16, 1) + record(TS + DS, 0x08, LO16, 1)
              + record(2, 0x0C, R26, 0) + record(2, 0x10, R26, 2) + record(2, 0x20, R26, 2)
              + record(0, 0x40, R32, 1) + record(0, 0x44, R32, 1) + record(2, 0x48, R32, 0))
        self.t1, self.t2 = t1, t2
        image = text + data + t1 + t2
        rom = bytearray(ot.MODULES_BASE + len(image) + 0x100)
        main = [(2, 0x80000708 - TB, (R26 << 4) | 0), (1, 0x80000800 - TB, (HI16 << 4) | 0),
                (1, 0x80000804 - TB, (LO16 << 4) | 0), (2, 0x20, (R32 << 4) | 3)]
        struct.pack_into(">I", rom, ot.RELOC_TABLE_BASE, len(main))
        for i, (row, off, flags) in enumerate(main):
            struct.pack_into(">II", rom, ot.RELOC_TABLE_BASE + 4 + 8 * i, row, (off << 8) | flags)
        ort = [(0, 0xB0), (0xFFD, 0x10), (1, 0x20), (0, 0x100)] + [(0, 0)] * (ot.ROM_TABLE_COUNT - 4)
        for i, (sel, off) in enumerate(ort):
            struct.pack_into(">I", rom, ot.ROM_TABLE_BASE + 4 * i, (sel << 20) | off)
        for ov in range(1, ot.HEADER_COUNT + 1):
            h = (0, 0, TS, DS, BSS, len(t1), len(t2), -1, 0x30) if ov == 1 else \
                (0, len(image), 0, 0, 0, 0, 0, -1, -1)
            struct.pack_into(">iiiiiHHii", rom, ot.HEADER_TABLE_BASE + 32 * (ov - 1), *h)
        rom[ot.MODULES_BASE:ot.MODULES_BASE + len(image)] = image
        self.rom = bytes(rom)
        self.p("baseroms/mickey.us.z64").write_bytes(self.rom)

    # -- the linked ELF and its map

    def write_linked(self):
        main = bytearray(BB - TB)
        e = ObjBuilder()
        e.section(".main", bytes(main), TB).section(".main_bss", addr=BB, nobits=BE - BB)
        e.section(".overlay_001", self.image_prefix + b"\0" * 0x60, rp.OVERLAY_VMA)
        e.sym("main_TEXT_START", TB, 0, GLOBAL, NOTYPE, ".main")
        e.sym("runlinkCodeEnd", DB, 0, GLOBAL, NOTYPE, ".main")
        e.sym("main_BSS_START", BB, 0, GLOBAL, NOTYPE, ".main_bss")
        e.sym("main_BSS_END", BE, 0, GLOBAL, NOTYPE, ".main_bss")
        for n, a in RES.items():
            e.sym(n, a, 0x10, GLOBAL, OBJECT if a >= DB else FUNC, ".main")
        e.sym("overlay_001_TEXT_SIZE", TS, 0, GLOBAL, NOTYPE, "ABS")
        for n, off in (("a_func", 0), ("b_exported", 0x20), ("b_static", 0x30)):
            e.sym(n, rp.OVERLAY_VMA + off, 0x10, GLOBAL, FUNC, ".overlay_001")
        e.sym("func_overlay_001_F0000020_184C400", rp.OVERLAY_VMA + 0x20, 0, GLOBAL, FUNC, ".overlay_001")
        self.p("build/mickey.us.elf").write_bytes(e.build())
        lines = ["Archive member included", "", "Linker script and memory map", "",
                 ".main           0x%08x     0x%x" % (TB, BB - TB),
                 " .text          0x%08x       0x10 build/src/main/r.c.o" % 0x80000700,
                 " .text          0x%08x        0x8 build/asm/main/s.s.o" % 0x80000800,
                 " .text          0x%08x       0x10 build/src/main/runlink.c.o" % 0x80000900,
                 " .data          0x%08x        0x8 build/asm/data/d.data.s.o" % (DB + 0x20),
                 "                0x%08x                main_TEXT_END = ." % 0x80000910,
                 "",
                 ".overlay_001    0xf0000000       0xb0 load address 0x0184c3e0",
                 " .text          0xf0000000       0x20 build/src/overlays/o001/a.c.o",
                 " .text          0xf0000020       0x20 build/src/overlays/o001/b.c.o",
                 " .data          0xf0000040       0x10 build/assets/overlays/o001/overlay_001_data_rodata.bin.o",
                 " .data          0xf0000050       0x20 build/assets/overlays/o001/overlay_001_reloc1.bin.o",
                 " .data          0xf0000070       0x40 build/assets/overlays/o001/overlay_001_reloc2.bin.o",
                 ""]
        self.p("build/mickey.us.map").write_text("\n".join(lines) + "\n")

    def write_registry(self):
        # Authored synthetic ABI, independent of the synthetic ROM/ELF decoder.
        names = ['resFunc', 'resData', 'b_exported', 'resFunc2', 'resFirst', 'func_80000450']
        names += [f'func_80000450_ort{i}' for i in range(6, ot.ROM_TABLE_COUNT)]
        self.p('src/overlays/o001/b.c').write_text('void b_exported(void) {}\nvoid b_static(void) {}\n')
        document = {'schema': 'mickey-source-module-abi-v1', 'default_selected': [1],
            'compatibility': {'exports': [{'row': i, 'name': name} for i, name in enumerate(names) if i != 2],
                              'entries': []},
            'modules': [{'module': 1, 'source': 'src/overlays/o001/b.c', 'build': 'registered',
                         'exports': [{'row': 2, 'name': 'b_exported', 'kind': 'function'}],
                         'entries': {'init': None, 'resume': 'b_static'}}]}
        self.p('config/runlink-edited.us.json').write_text(json.dumps(document))

    def args(self, *extra):
        return ["--root", str(self.root)] + list(extra)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = rp.main(argv)
    return status, out.getvalue() + err.getvalue()


class MetadataEmitterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tree = Tree(Path(self.tmp.name))
        self.assertEqual(run(self.tree.args("ort", "--write"))[0], 0)
        self.assertEqual(run(self.tree.args("compare", "--write-residuals"))[0], 0)
        self.out = self.tree.root / "build/runlink/metadata"

    def emit(self):
        return run(self.tree.args("emit-metadata"))

    def test_exact_bins_and_named_borrowing_are_reproducible(self):
        status, log = self.emit()
        self.assertEqual(status, 0, log)
        marker = self.out / "manifest.json"
        manifest_bytes = marker.read_bytes()
        manifest = json.loads(manifest_bytes)
        self.assertEqual(manifest["metadata_files"], 5)
        expected = {
            "main_reloc_table.bin": self.tree.rom[ot.RELOC_TABLE_BASE:ot.ROM_TABLE_BASE],
            "overlay_rom_table.bin": self.tree.rom[ot.ROM_TABLE_BASE:ot.HEADER_TABLE_BASE],
            "overlay_header_table.bin": self.tree.rom[ot.HEADER_TABLE_BASE:ot.MODULES_BASE],
            "overlays/o001/overlay_001_reloc1.bin": self.tree.t1,
            "overlays/o001/overlay_001_reloc2.bin": self.tree.t2,
        }
        self.assertEqual(set(manifest["files"]), set(expected))
        for name, data in expected.items():
            self.assertEqual((self.out / name).read_bytes(), data)
            self.assertEqual(manifest["files"][name], {
                "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        ledger = (self.out / "borrowing.json").read_bytes()
        self.assertEqual(manifest["borrowing"]["sha256"], hashlib.sha256(ledger).hexdigest())
        borrowing = json.loads(ledger)["borrowed"]
        self.assertIn([1, "D_123", 1], borrowing["placeholder"]["entries"])
        self.assertEqual(borrowing["hybrid-data"]["modules"], {"1": ["0x48"]})
        self.assertFalse(manifest["proof"]["source_only"])
        self.assertFalse(manifest["proof"]["relayout"])
        for name in ("build/src/main/r.c.o.trapsites", "build/asm/data/d.data.s.o",
                     "build/runlink_raw/src/overlays/o001/a.c.o"):
            self.assertIn(name, manifest["inputs"])
        self.assertEqual(self.emit()[0], 0)
        self.assertEqual(marker.read_bytes(), manifest_bytes)

    def test_patched_equality_alone_never_emits(self):
        proof = {"raw_equal": False, "raw_differing_bytes": 4,
                 "patched_equal": True, "order_breaks": [], "region": [0, 1]}
        with mock.patch.object(rp, "region_proof", return_value=proof):
            status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("exact unpatched region", log)
        self.assertFalse(self.out.exists())

    def test_listed_callee_difference_is_still_refused(self):
        obj = self.tree.root / "build/runlink_raw/src/overlays/o001/a.c.o"
        obj.write_bytes(obj.read_bytes().replace(b"resFunc\0", b"resFunY\0"))
        self.assertEqual(run(self.tree.args("compare", "--write-residuals"))[0], 0)
        status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("zero differences", log)
        self.assertFalse(self.out.exists())

    def test_stale_borrowing_is_refused(self):
        path = self.tree.root / "config/runlink-residuals.us.json"
        ledger = json.loads(path.read_text())
        ledger["borrowed"].pop("placeholder")
        path.write_text(json.dumps(ledger))
        status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("borrowing ledger is stale", log)
        self.assertFalse(self.out.exists())

    def test_ledger_payload_is_required_for_check_and_emission(self):
        path = self.tree.root / "config/runlink-residuals.us.json"
        canonical = json.loads(path.read_text())
        path.write_text(json.dumps(canonical, sort_keys=True))
        self.assertEqual(run(self.tree.args("compare", "--check"))[0], 0)

        for change in ("count", "duplicate", "schema", "duplicate-key"):
            with self.subTest(change=change):
                ledger = json.loads(json.dumps(canonical))
                placeholder = ledger["borrowed"]["placeholder"]
                if change == "count":
                    placeholder["count"] += 1
                elif change == "duplicate":
                    placeholder["entries"].append(placeholder["entries"][0])
                elif change == "schema":
                    ledger["schema"] = True
                content = json.dumps(ledger)
                if change == "duplicate-key":
                    content = '{"schema": 1, ' + content[1:]
                path.write_text(content)
                status, log = run(self.tree.args("compare", "--check"))
                self.assertNotEqual(status, 0, log)
                status, log = self.emit()
                self.assertEqual(status, 2, log)
                self.assertFalse(self.out.exists())

    def test_input_change_during_packing_is_refused(self):
        pack = rp.pack_all
        def changed(world, ort):
            result = pack(world, ort)
            path = self.tree.root / "config/runlink-ort.us.txt"
            path.write_text(path.read_text() + "\n# changed during generation\n")
            return result
        with mock.patch.object(rp, "pack_all", side_effect=changed):
            status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("inputs changed", log)
        self.assertFalse(self.out.exists())

    def test_missing_resident_input_is_refused(self):
        (self.tree.root / "build/asm/data/d.data.s.o").unlink()
        status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("resident input is missing", log)
        self.assertFalse(self.out.exists())

    def test_failed_publication_leaves_no_completion_marker_and_can_retry(self):
        self.assertEqual(self.emit()[0], 0)
        replace = rp.os.replace
        def fail(source, target):
            if Path(target).name == "overlay_rom_table.bin":
                raise OSError("synthetic publication failure")
            replace(source, target)
        with mock.patch.object(rp.os, "replace", side_effect=fail):
            status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertFalse((self.out / "manifest.json").exists())
        self.assertEqual(self.emit()[0], 0)

    def test_late_private_capture_or_optin_change_cannot_publish_a_manifest(self):
        load = rp.load_and_pack
        replace = rp.os.replace
        for case in ("fresh", "replayed", "optin"):
            with self.subTest(case=case):
                self.assertEqual(self.emit()[0], 0)
                private = self.tree.root / "build" / (case + ".private")
                private.write_bytes(b"captured observation")
                selected = {"two-object-input"}
                def loaded(args):
                    paths, world, packed = load(args)
                    world.data_import_contexts = getattr(world, "data_import_contexts", [])
                    if case == "optin":
                        world._local_prefix_objects = set(selected)
                        world.data_import_contexts.append((set(selected), lambda: set(selected)))
                    else:
                        expected = hashlib.sha256(private.read_bytes()).hexdigest()
                        world.data_import_contexts.append((expected,
                            lambda: hashlib.sha256(private.read_bytes()).hexdigest()))
                    return paths, world, packed
                def changed(source, target):
                    replace(source, target)
                    if Path(target).name == "main_reloc_table.bin":
                        if case == "optin": selected.clear()
                        else: private.write_bytes(b"changed before marker publication")
                with mock.patch.object(rp, "load_and_pack", side_effect=loaded), \
                        mock.patch.object(rp.os, "replace", side_effect=changed):
                    status, log = self.emit()
                self.assertEqual(status, 2, log)
                self.assertIn("held data-only capture context changed", log)
                self.assertFalse((self.out / "manifest.json").exists())
                self.assertEqual(self.emit()[0], 0)

    def test_unrelated_output_is_preserved(self):
        self.out.mkdir(parents=True)
        path = self.out / "keep.txt"
        path.write_text("unrelated")
        status, log = self.emit()
        self.assertEqual(status, 2, log)
        self.assertIn("unexpected file", log)
        self.assertEqual(path.read_text(), "unrelated")
        self.assertFalse((self.out / "manifest.json").exists())


class CompoundFrontendTests(unittest.TestCase):
    def setUp(self):
        from runlink import codec, config
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tree = Tree(Path(self.tmp.name))
        self.assertEqual(run(self.tree.args('ort', '--write'))[0], 0)
        self.assertEqual(run(self.tree.args('compare', '--write-residuals'))[0], 0)
        document = {'name': 'compound-synthetic', 'rom': 'baseroms/mickey.us.z64',
            'tables': {'main_table': ot.RELOC_TABLE_BASE,
                       'main_table_block': ot.ROM_TABLE_BASE - ot.RELOC_TABLE_BASE,
                       'ort': ot.ROM_TABLE_BASE, 'ort_count': ot.ROM_TABLE_COUNT,
                       'headers': ot.HEADER_TABLE_BASE, 'module_count': ot.HEADER_COUNT,
                       'modules': ot.MODULES_BASE},
            'resident': {'text': TB, 'data': DB, 'bss': BB, 'end': BE,
                         'trap_address': RES['TrapDanglingJump']},
            'names': {'list': 'config/runlink-ort.us.txt'}, 'build': {'adapter': 'msu'}}
        path = self.tree.p('config/compound-test.json')
        path.write_text(json.dumps(document))
        self.cfg = config.load(path, root=self.tree.root)
        self.rom = self.tree.rom
        self.shipped = codec.decode(self.rom, self.cfg)

    def compound(self, check=None):
        from runlink.adapters import msu
        from runlink.__main__ import _check_tables
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = msu._compound_checks(self.cfg, self.rom, self.shipped,
                                          check or _check_tables, lambda: None)
        return result, output.getvalue()

    def test_same_checks_one_guard_and_independent_kit_records(self):
        from runlink import codec
        from runlink.adapters import msu
        from runlink.__main__ import _check_tables
        generate = msu._generate_world
        products = []
        def observe(*args):
            result = generate(*args)
            products.append(result)
            return result
        with mock.patch.object(rp, 'guard_data_module_imports', wraps=rp.guard_data_module_imports) as guard:
            with mock.patch.object(msu, '_generate_world', side_effect=observe):
                status, output = self.compound()
            self.assertEqual(guard.call_count, 1)
        self.assertEqual(status, 0, output)
        self.assertEqual(output.count('PASS compound '), 4)
        self.assertEqual(len(products), 1)
        self.assertIn('regions are byte-identical', output)
        with mock.patch.object(rp, 'guard_data_module_imports', wraps=rp.guard_data_module_imports) as guard:
            self.assertEqual(run(self.tree.args('compare', '--check'))[0], 0)
            self.assertEqual(run(self.tree.args('region'))[0], 0)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(_check_tables(self.cfg, self.rom, self.shipped), 0)
                with mock.patch.object(msu, '_generate_world', side_effect=observe):
                    self.assertTrue(msu.parity(self.cfg, self.rom, self.shipped)[0])
            self.assertEqual(guard.call_count, 4)
        self.assertEqual(codec.encode_region(products[0][-1], self.cfg),
                         codec.encode_region(products[1][-1], self.cfg))
        self.assertEqual(products[0][-2], products[1][-2])
        self.assertIsNot(products[0][3], products[1][3])
        self.assertIsNot(products[0][3][0].table1[0], products[1][3][0].table1[0])

    def test_late_input_parsed_inventory_and_product_mutations_fail_closed(self):
        import dataclasses
        from runlink.adapters import msu
        compare = rp._compare_loaded
        cases = ('raw-file', 'map-file', 'registry-file', 'symbol-index', 'map-row',
                 'placement', 'ort-map', 'context-membership', 'core-record', 'resolver-cache')
        for case in cases:
            with self.subTest(case=case):
                saved = []
                captured = []
                def change(args, paths, world, packed):
                    result = compare(args, paths, world, packed)
                    captured.append((world, packed.resolver))
                    obj = world.objects(1)[0]
                    if case.endswith('-file'):
                        path = {'raw-file': obj.path, 'map-file': paths['map'],
                                'registry-file': self.tree.root/'config/runlink-edited.us.json'}[case]
                        saved.append((path, path.read_bytes()))
                        path.write_bytes(path.read_bytes() + b'changed')
                    elif case == 'symbol-index':
                        obj.elf.symbols[1] = dataclasses.replace(obj.elf.symbols[1], index=999)
                    elif case == 'map-row':
                        world.map[0] = dataclasses.replace(world.map[0], size=4)
                    elif case == 'placement':
                        obj.placement['.rodata'] = (123, 'borrowed')
                    elif case == 'ort-map':
                        packed.resolver.ort.by_name['resFunc'] = 1
                    elif case == 'context-membership':
                        world.data_import_contexts = [(True, lambda: True)]
                    elif case == 'core-record':
                        packed.modules[1].table1[0].symidx = 1
                    elif case == 'resolver-cache':
                        packed.resolver._name_cache[('res', TB)] = 'changed diagnostic identity'
                    return result
                try:
                    with mock.patch.object(rp, '_compare_loaded', side_effect=change):
                        with self.assertRaises((rp.PackError, ValueError)):
                            self.compound()
                    world, resolver = captured[0]
                    self.assertIsNone(world._guarded_data_objects)
                    with self.assertRaises(rp.PackError):
                        resolver.ort_identity(0)
                finally:
                    for path, data in saved:
                        path.write_bytes(data)
                self.assertEqual(self.compound()[0], 0)

    def test_private_witness_and_detached_context_value_changes_refuse(self):
        pack = rp.pack_all
        compare = rp._compare_loaded
        for case in ('private-witness', 'paired-context-change'):
            with self.subTest(case=case):
                path = self.tree.p('build/private-source.i')
                path.write_text('original source')
                original = hashlib.sha256(path.read_bytes()).hexdigest()
                selected = {'source-profile'}
                captured = []
                def with_context(world, ort):
                    packed = pack(world, ort)
                    world.data_import_contexts = ([(original, lambda: hashlib.sha256(path.read_bytes()).hexdigest())]
                        if case == 'private-witness' else [(set(selected), lambda: set(selected))])
                    captured.append(world)
                    return packed
                def changed(*args):
                    result = compare(*args)
                    if case == 'private-witness':
                        path.write_text('changed private source')
                    else:
                        selected.clear()
                        captured[0].data_import_contexts[0][0].clear()
                    return result
                with mock.patch.object(rp, 'pack_all', side_effect=with_context), \
                     mock.patch.object(rp, '_compare_loaded', side_effect=changed):
                    with self.assertRaises(rp.PackError):
                        self.compound()
                self.assertIsNone(captured[0]._guarded_data_objects)

    def test_check_failure_stops_before_later_checks_and_fresh_retry_recovers(self):
        from runlink.adapters import msu
        captured = []
        compare = rp._compare_loaded
        def fail(args, paths, world, packed):
            captured.append(world)
            self.assertEqual(compare(args, paths, world, packed), 0)
            return 1
        with mock.patch.object(rp, '_compare_loaded', side_effect=fail), \
             mock.patch.object(msu, '_generate_world') as later:
            with self.assertRaisesRegex(rp.PackError, 'compound compare failed'):
                self.compound()
            later.assert_not_called()
        self.assertIsNone(captured[0]._guarded_data_objects)
        self.assertEqual(self.compound()[0], 0)

    def test_kit_encoder_disagreement_cannot_change_or_seed_core(self):
        import dataclasses
        from runlink.adapters import msu
        build = msu.rules.build_module
        def wrong(*args):
            module = build(*args)
            if module.table1:
                generated = module.table1[0]
                generated.rec = dataclasses.replace(generated.rec, symidx=generated.rec.symidx + 1)
            return module
        with mock.patch.object(msu.rules, 'build_module', side_effect=wrong):
            with self.assertRaisesRegex(rp.PackError, 'compound kit-parity failed'):
                self.compound()
        self.assertEqual(self.compound()[0], 0)

    def test_repeated_independent_kit_generation_is_order_stable(self):
        from runlink import codec
        from runlink.adapters import msu
        with contextlib.redirect_stdout(io.StringIO()):
            _, first_world, first_ort, _, _, residuals, kit_first = msu.generate(
                self.cfg, self.rom, self.shipped)
            core_second = rp.pack_all(first_world, first_ort)
            _, world, ort = msu.world_for(self.cfg)
            core_first = rp.pack_all(world, ort)
            a = msu._generate_world(self.cfg, self.rom, self.shipped, rp, world, ort)
            b = msu._generate_world(self.cfg, self.rom, self.shipped, rp, world, ort)
        self.assertEqual(rp.metadata_artifacts(core_first, world),
                         rp.metadata_artifacts(core_second, first_world))
        self.assertEqual(core_first.borrowed, core_second.borrowed)
        self.assertEqual(codec.encode_region(kit_first, self.cfg), codec.encode_region(a[-1], self.cfg))
        self.assertEqual(codec.encode_region(a[-1], self.cfg), codec.encode_region(b[-1], self.cfg))
        self.assertEqual(residuals, a[-2])
        self.assertEqual(a[-2], b[-2])
        self.assertIsNot(a[3], b[3])
        self.assertIsNot(a[3][0].table1[0], b[3][0].table1[0])

    def test_effective_view_buffer_and_late_kit_product_mutations_refuse(self):
        from runlink.adapters import msu
        pack = rp.pack_all
        compare = rp._compare_loaded
        def prepared(world, ort):
            result = pack(world, ort)
            obj = world.objects(1)[0]
            original = obj.elf
            obj.elf = rp.Elf(original.path, original.data)
            obj.elf.compiler_original = original
            return result
        def mutate(args, paths, world, packed):
            result = compare(args, paths, world, packed)
            obj = world.objects(1)[0]
            # A nonallocated header byte leaves the parsed ALLOC surface equal.
            changed = bytearray(obj.elf.data)
            changed[9] ^= 1
            obj.elf.data = bytes(changed)
            return result
        with mock.patch.object(rp, 'pack_all', side_effect=prepared), \
             mock.patch.object(rp, '_compare_loaded', side_effect=mutate):
            with self.assertRaisesRegex(rp.PackError, 'loaded raw observation'):
                self.compound()
        parity = msu._parity_results
        def changed_kit(*args):
            result = parity(*args)
            args[-1].modules[0].table1.clear()
            return result
        with mock.patch.object(msu, '_parity_results', side_effect=changed_kit):
            with self.assertRaisesRegex(rp.PackError, 'kit product'):
                self.compound()

    def test_mutation_during_late_context_check_cannot_revalidate_inventory(self):
        pack = rp.pack_all
        armed = []
        captured = []
        def with_context(world, ort):
            result = pack(world, ort)
            def witness():
                if armed:
                    world.objects(1)[0].placement['.rodata'] = (123, 'borrowed')
                return True
            world.data_import_contexts = [(True, witness)]
            captured.append(world)
            return result
        def check(*args):
            from runlink.__main__ import _check_tables
            result = _check_tables(*args)
            armed.append(True)
            return result
        with mock.patch.object(rp, 'pack_all', side_effect=with_context), \
             mock.patch.object(rp, 'guard_data_module_imports', wraps=rp.guard_data_module_imports) as guard:
            with self.assertRaisesRegex(rp.PackError, 'producer inventory changed'):
                self.compound(check)
            self.assertEqual(guard.call_count, 1)
        self.assertIsNone(captured[0]._guarded_data_objects)

    def test_both_legacy_make_targets_execute_one_compound_prerequisite(self):
        import subprocess
        source = (Path(__file__).resolve().parent.parent/'Makefile').read_text()
        # Execute the real target graph with harmless recipe drivers, without
        # compiling a game or reproducing Make's scheduling in Python.
        fragment = source.split('.PHONY: check-runlink-build\n', 1)[1].split('\nrunlink-residuals:', 1)[0]
        path = self.tree.p('checks.mk')
        path.write_text('RUNLINK_PACK = echo ORT\nPYTHON = echo KIT\nTOOLS_DIR = tools\n'
                        'QUIET_ELF_BUILD = :\n.PHONY: check-runlink-build runlink-raw\n'
                        + fragment + '\nrunlink-raw:\n\t@:\n')
        result = subprocess.run(['gmake', '--no-print-directory', '-s', '-f', str(path),
                                 'check-runlink-tables', 'check-runlink-kit'],
                                text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines().count('KIT tools/runlink check-build'), 1)
        self.assertEqual(result.stdout.splitlines().count('ORT ort --check'), 1)


class SyntheticTreeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tree = Tree(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def pack(self):
        status, out = run(self.tree.args("ort", "--write"))
        self.assertEqual(status, 0, out)
        paths = rp.resolve_paths(type("A", (), {"root": str(self.tree.root), **{k: None for k in rp.DEFAULTS}})())
        world = rp.World(paths)
        ort = rp.OrtNames.load(paths["ort"])
        return world, rp.pack_all(world, ort)

    def test_late_pack_hold_failure_invalidates_warm_names_until_fresh_validation(self):
        for case in ("raw", "optin"):
            with self.subTest(case=case):
                world, initial = self.pack()
                ort = rp.OrtNames.load(world.paths["ort"])
                held = self.tree.root / "build/runlink_raw/src/overlays/o001/a.c.o"
                original = held.read_bytes()
                selected = {"two-object-input"}
                pack_main = rp.pack_main
                resolvers = []
                def changed_after_main(current, resolver):
                    result = pack_main(current, resolver)
                    resolver.resolve_name(ort.rows[0]); resolver.ort_identity(0); resolver.rows_by_ident()
                    resolvers.append(resolver)
                    if case == "raw":
                        rp.hold_data_import_inputs(current, {held: hashlib.sha256(original).hexdigest()})
                        held.write_bytes(original + b"changed after source reads")
                    else:
                        current._local_prefix_objects = set(selected)
                        current.data_import_contexts = getattr(current, "data_import_contexts", [])
                        current.data_import_contexts.append((set(selected), lambda: set(selected)))
                        selected.clear()
                    return result
                with mock.patch.object(rp, "pack_main", side_effect=changed_after_main):
                    with self.assertRaisesRegex(rp.PackError, "held data-only"):
                        rp.pack_all(world, ort)
                for attribute in ("_guarded_data_objects", "_objects", "_defs"):
                    self.assertIsNone(getattr(world, attribute))
                self.assertFalse(world._local_prefix_objects)
                self.assertFalse(world.data_import_providers)
                old_resolver = resolvers[0]
                for lookup in (lambda: old_resolver.resolve_name(ort.rows[0]),
                               lambda: old_resolver.ort_identity(0), old_resolver.rows_by_ident):
                    with self.assertRaisesRegex(rp.PackError, "inventory is unavailable"):
                        lookup()
                held.write_bytes(original)
                selected.add("two-object-input")
                restored = rp.pack_all(world, ort)
                self.assertEqual(rp.compare_all(restored, world), [])
                self.assertEqual(old_resolver.ort_identity(0), restored.resolver.ort_identity(0))

    def test_plain_writable_data_runtime_role_uses_actual_source_origin(self):
        world, _packed = self.pack()
        world.shipped.rodata_base = lambda ov: 0x48
        provider = rp.ObjRef(1, Path("raw/values.c.o"), "overlays/o001/values", 0, 0, "c",
            rp.Elf("values", ObjBuilder().section(".data", bytes(8)).build()),
            {".data": (0x48, "link")}, {}, "ro-origin")
        objects = world.objects(1) + [provider]
        world.objects = lambda ov: objects if ov == 1 else []
        target = rp.Target("section", "value", "overlay-definition", obj=provider,
                           secname=".data", value=4, named=True)
        rel = rp.CReloc(objects[0], ".text", 0, HI16, None, 0, target)
        resolver = SimpleNamespace(target_base=lambda t: ("ov", 1, 0x4C),
            export_row=lambda t, base: None, ort=SimpleNamespace(entries={}))
        provider.runtime_role = "data"
        module = rp.pack_module(world, resolver, 1, [rel])
        self.assertEqual(module.table2[0].symidx, 0x40)
        self.assertEqual(module.borrowed["rodata-base"], [[1]])
        provider.runtime_origin = 0x44
        with mock.patch.object(world.shipped, "rodata_base", side_effect=AssertionError("shipped RO base read")):
            for role, expected in (("ro-member", 0x44), ("ro-origin", 0x48)):
                provider.runtime_role = role
                module = rp.pack_module(world, resolver, 1, [rel])
                self.assertEqual(module.rodata_base, expected)
                self.assertEqual(module.table2[0].symidx, expected)
                self.assertEqual(module.table2[0].full, ("ov", 1, 0x4C))
                self.assertNotIn("rodata-base", module.borrowed)
            member = rp.ObjRef(1, provider.path, "overlays/o001/member", 0, 0, "c", provider.elf,
                               {".data": (0x50, "link")}, {}, "ro-member", 0x44)
            objects.append(member)
            with self.assertRaisesRegex(rp.PackError, "RO origin lacks a unique placement"):
                rp.pack_module(world, resolver, 1, [rel])
            provider.runtime_role = "data"
            provider.placement[".data"] = (0x40, "link")
            with self.assertRaisesRegex(rp.PackError, "ordinary DATA conflicts"):
                rp.validate_plain_roles({1: objects})
            with self.assertRaisesRegex(rp.PackError, "ordinary DATA conflicts"):
                rp.pack_module(world, resolver, 1, [rel])
            provider.runtime_role = "ro-origin"
            provider.placement[".data"] = (0x48, "link")
        with self.assertRaisesRegex(rp.PackError, "duplicate ordinary data RO"):
            rp.validate_plain_roles({1: [provider, provider]})
        other = rp.ObjRef(1, provider.path, "overlays/o001/other", 0, 0, "c", provider.elf,
                          {".data": (0x48, "link")}, {}, "data")
        with self.assertRaisesRegex(rp.PackError, "DATA conflicts"):
            rp.validate_plain_roles({1: [provider, other]})

    def test_ort_names_preserve_authored_rows_and_duplicate_identity_names(self):
        world, packed = self.pack()
        rows = rp.OrtNames.load(self.tree.root / "config/runlink-ort.us.txt").rows
        self.assertEqual(rows[:5], ["resFunc", "resData", "b_exported", "resFunc2", "resFirst"])
        self.assertEqual(rows[5], "func_80000450")
        self.assertEqual(rows[6], "func_80000450_ort6")
        status, out = run(self.tree.args("ort", "--check"))
        self.assertEqual(status, 0, out)

    def test_module_tables_reproduce_the_hand_written_ones(self):
        world, packed = self.pack()
        pm = packed.modules[1]
        self.assertEqual(pm.reloc_bytes(1), self.tree.t1)
        self.assertEqual(pm.reloc_bytes(2), self.tree.t2)
        prov = {r.site: r.provenance for r in pm.table1 + pm.table2}
        self.assertEqual(prov[0x1C], "placeholder")
        self.assertEqual(prov[0x48], "hybrid-data")
        self.assertEqual(prov[0x10], "object")
        self.assertEqual(packed.ort_words[:4], [0xB0, (0xFFD << 20) | 0x10, (1 << 20) | 0x20, 0x100])

    def test_borrowings_are_recorded(self):
        world, packed = self.pack()
        b = packed.borrowed
        self.assertEqual(b["placeholder"], [[1, "D_123", 1]])
        self.assertEqual(b["hybrid-data"], [[1, "0x48"]])
        self.assertEqual(b["placement"], [[1, "a", ".bss", "0x58", 2]])
        self.assertEqual(sorted(x[2] for x in b["main-placeholder"]), ["R_MIPS_32", "R_MIPS_HI16", "R_MIPS_LO16"])
        # Equal raw/atlas sums do not prove ownership: this fixture discards
        # the raw BSS and has no linked BSS input at all.
        self.assertEqual(b["bss-size"], [[1]])
        self.assertNotIn("rodata-base", b)

    def callback(self, name="b_exported"):
        import trap_names as tn
        path = self.tree.p("build/src/main/callbacks.c.o")
        blob = bytearray((ObjBuilder().section(".data", words(0, 0))
                          .sym("callbacks", 0, 8, GLOBAL, OBJECT, ".data")
                          .sym(name).rel(".data", 0, R32, name)).build())
        elf = rp.Elf(path, data=bytes(blob))
        # The fixture builder defaults to executable sections. A resident
        # callback really lives in writable, nonexecutable data.
        header = rp.u32(blob, 32) + 40 * elf.section(".data")["index"]
        struct.pack_into(">I", blob, header + 8, 3)
        renamed, receipt = tn.rename_object(bytes(blob), {name})
        path.write_bytes(renamed)
        Path(str(path) + ".trapsites").write_text(json.dumps(receipt))
        map_path = self.tree.p("build/mickey.us.map")
        map_path.write_text(map_path.read_text().replace("build/asm/data/d.data.s.o",
                                                       "build/src/main/callbacks.c.o"))
        return path

    def test_named_resident_callback_uses_real_definition_and_retires_only_r32_borrow(self):
        self.callback()
        world, packed = self.pack()
        self.assertEqual(rp.compare_all(packed, world), [])
        data = [e for e in packed.main if e.op == rp.OP_DATA]
        self.assertEqual([(e.row, e.name, e.provenance) for e in data], [(2, "b_exported", "object")])
        self.assertEqual(sorted(e[2] for e in packed.borrowed["main-placeholder"]),
                         ["R_MIPS_HI16", "R_MIPS_LO16"])
        path = self.tree.root / "build/src/main/callbacks.c.o.trapsites"
        self.assertIn(path.resolve(), rp.metadata_input_paths(world.paths, world))

    def test_resident_callback_refuses_missing_stale_and_spelling_only_identity(self):
        path = self.callback()
        sidecar = Path(str(path) + ".trapsites")
        saved = sidecar.read_bytes()
        sidecar.unlink()
        with self.assertRaisesRegex(rp.PackError, "lacks a fresh named sidecar"):
            self.pack()
        sidecar.write_bytes(saved)
        original = path.read_bytes()
        path.write_bytes(original + b"changed")
        with self.assertRaisesRegex(rp.PackError, "stale callback"):
            self.pack()
        # A generated spelling encodes the right coordinates but has no raw
        # definition. Callback identity must not fall back to those digits.
        self.callback("func_overlay_001_F0000020_BAD")
        with self.assertRaisesRegex(rp.PackError, "lacks an actual source function"):
            self.pack()

    def test_callback_target_change_is_visible_even_with_identical_raw_data(self):
        self.callback()
        world, _packed = self.pack()
        ort = rp.OrtNames.load(world.paths["ort"])
        self.callback("b_static")
        fresh = rp.World(world.paths)
        rows = list(ort.rows)
        rows[5] = "b_static"  # Deliberately export a second actual provider.
        exports = rp.OrtNames(rows, ort.entries)
        entries, _borrowed, problems = rp.pack_main(fresh, rp.Resolver(fresh, exports))
        self.assertEqual(problems, [])
        self.assertEqual([(e.row, e.name) for e in entries if e.op == rp.OP_DATA], [(5, "b_static")])

    def test_callback_null_rebuild_cannot_keep_an_old_receipt(self):
        path = self.callback()
        original = rp.Elf(path)
        blob = bytearray(path.read_bytes())
        # Removing R32 leaves the all-zero .data payload untouched.
        relsec = original.section(".rel.data")
        struct.pack_into(">I", blob, rp.u32(blob, 32) + relsec["index"] * 40 + 20, 0)
        path.write_bytes(blob)
        with self.assertRaisesRegex(rp.PackError, "stale callback"):
            self.pack()
        sidecar = Path(str(path) + ".trapsites")
        receipt = json.loads(sidecar.read_text())
        receipt["object_sha256"] = hashlib.sha256(blob).hexdigest()
        sidecar.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(rp.PackError, "relocation inventory differs"):
            self.pack()


    def test_compare_is_clean_and_region_is_identical(self):
        world, packed = self.pack()
        self.assertEqual(rp.compare_all(packed, world), [])
        proof = rp.region_proof(packed, world, [])
        self.assertTrue(proof["raw_equal"], proof)
        status, out = run(self.tree.args("compare", "--write-residuals"))
        self.assertEqual(status, 0, out)
        status, out = run(self.tree.args("compare", "--check"))
        self.assertEqual(status, 0, out)
        status, out = run(self.tree.args("region"))
        self.assertEqual(status, 0, out)
        self.assertIn("identical", out)

    def test_main_table_excludes_the_runtime_and_names_trap_callees(self):
        world, packed = self.pack()
        got = [(e.row, e.offset, e.type, e.op, e.provenance) for e in packed.main]
        self.assertEqual(got, [(2, 0x2B8, R26, 0, "object"), (1, 0x3B0, HI16, 0, "placeholder"),
                               (1, 0x3B4, LO16, 0, "placeholder"), (2, 0x20, R32, 3, "placeholder")])

    def test_a_wrong_callee_is_classified_and_ratchets(self):
        status, out = run(self.tree.args("ort", "--write"))
        run(self.tree.args("compare", "--write-residuals"))
        # The source now calls resFunY where the shipped record targets resFunc.
        a = self.tree.root / "build/runlink_raw/src/overlays/o001/a.c.o"
        a.write_bytes(a.read_bytes().replace(b"resFunc\0", b"resFunY\0"))
        status, out = run(self.tree.args("compare", "--check", "--verbose"))
        self.assertEqual(status, 1, out)
        self.assertIn("NEW    diff callee 1 0x0", out)
        status, out = run(self.tree.args("region"))
        self.assertEqual(status, 0, out)
        status, out = run(self.tree.args("compare", "--write-residuals"))
        self.assertEqual(status, 0, out)
        status, out = run(self.tree.args("compare", "--check"))
        self.assertEqual(status, 0, out)
        man = json.loads((self.tree.root / "config/runlink-residuals.us.json").read_text())
        self.assertEqual(man["differences"]["callee"]["entries"][0][:3], [1, "0x0", "SYMBOL resFunc"])
        # Fixing it makes the manifest stale: the gate fails until it ratchets down.
        a.write_bytes(a.read_bytes().replace(b"resFunY\0", b"resFunc\0"))
        status, out = run(self.tree.args("compare", "--check"))
        self.assertEqual(status, 1, out)
        self.assertIn("GONE   diff callee 1 0x0", out)

    def test_a_different_callee_at_a_listed_site_fails(self):
        self.assertEqual(run(self.tree.args("ort", "--write"))[0], 0)
        self.tree.write_objects("resFunY")
        self.assertEqual(run(self.tree.args("compare", "--write-residuals"))[0], 0)
        self.tree.write_objects("resFunc2")
        status, log = run(self.tree.args("compare", "--check"))
        self.assertEqual(status, 1, log)
        self.assertIn("ledger payload differs", log)

    def test_order_differences_are_classified(self):
        world, packed = self.pack()
        pm = packed.modules[1]
        pm.table1[1], pm.table1[2] = pm.table1[2], pm.table1[1]
        residuals = rp.compare_all(packed, world)
        cats = collections.Counter(r.category for r in residuals)
        self.assertEqual(cats["order"], 1, cats)
        self.assertFalse(rp.region_proof(packed, world, [])["patched_equal"])
        self.assertTrue(rp.region_proof(packed, world, residuals)["patched_equal"])

    def test_missing_raw_objects_exit_2(self):
        (self.tree.root / "build/runlink_raw/src/overlays/o001/b.c.o").unlink()
        run(self.tree.args("ort", "--write"))
        status, out = run(self.tree.args("compare"))
        self.assertEqual(status, 2, out)
        self.assertIn("gmake runlink-raw", out)


class LinkedBssTests(unittest.TestCase):
    def fixture(self):
        raw = (ObjBuilder().section(".text", words(lui(0), addiu(0), *([0] * 14)))
               .section(".data", bytes(0x10))
               .section(".bss", nobits=0x20))
        obj = rp.ObjRef(1, Path("raw/a.c.o"), "overlays/o001/a", 0, 0x40, "c",
                        rp.Elf("raw/a.c.o", raw.build()))
        output = ObjBuilder().section(".overlay_001_bss", addr=rp.OVERLAY_VMA + 0x50,
                                      nobits=0x20)
        info = dict(text_size=0x40, data_size=0x10, prefix=0x50, bss_vma=rp.OVERLAY_VMA + 0x50,
                    linked_bss=0x20, atlas_bss=0x20, inputs=[
                        rp.MapInput(".overlay_001", ".text", rp.OVERLAY_VMA,
                                    0x40, "build/src/overlays/o001/a.c.o"),
                        rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + 0x40,
                                    0x10, "build/src/overlays/o001/a.c.o")], bss_inputs=[
                        rp.MapInput(".overlay_001_bss", ".bss", rp.OVERLAY_VMA + 0x50,
                                    0x20, "build/src/overlays/o001/a.c.o")])
        world = SimpleNamespace(module_info={1: info}, elf=rp.Elf("linked", output.build()),
            amods={1: {}}, objects=lambda ov: [obj],
            # Deliberately contradictory shipped-site evidence cannot supply
            # the map-proved source placement.
            expected_cache=lambda ov: {(0, HI16): {"full": ("ov", 1, 0x58)}})
        target = rp.Target("section", "section", "section", obj=obj, secname=".bss")
        relocs = {1: [rp.CReloc(obj, ".text", 0, HI16, None, 0, target)]}
        return world, obj, relocs

    def test_actual_input_map_places_complete_and_interior_source_bss(self):
        for interior in (False, True):
            with self.subTest(interior=interior):
                world, obj, relocs = self.fixture()
                expected = 0x60 if interior else 0x50
                if interior:
                    info = world.module_info[1]
                    info["linked_bss"] = info["atlas_bss"] = 0x30
                    world.elf.section(".overlay_001_bss")["size"] = 0x30
                    info["bss_inputs"] = [
                        rp.MapInput(".overlay_001_bss", ".bss", rp.OVERLAY_VMA + 0x50,
                                    0x10, "build/src/overlays/o001/b.c.o"),
                        rp.MapInput(".overlay_001_bss", ".bss", rp.OVERLAY_VMA + 0x60,
                                    0x20, "build/src/overlays/o001/a.c.o")]
                borrowed = rp.place_sections(world, None, relocs)
                self.assertEqual(obj.placement[".bss"], (expected, "link"))
                self.assertNotIn("placement", borrowed)

    def test_header_uses_complete_source_allocation_and_can_outgrow_atlas(self):
        for atlas_size in (0, 0x10, 0x20, 0x40):
            with self.subTest(atlas_size=atlas_size):
                world, obj, _relocs = self.fixture()
                world.module_info[1]["atlas_bss"] = atlas_size
                self.assertEqual(rp.header_bss(world, 1), (0x20, True))
                # Exercise the serialized-header producer as well as its helper.
                world.shipped = SimpleNamespace(modules={})
                world.module_image_prefix = lambda ov: bytes(0x50)
                resolver = SimpleNamespace(ort=SimpleNamespace(entries={}))
                packed = rp.pack_module(world, resolver, 1, [])
                self.assertEqual(packed.bss_size, 0x20)
                self.assertNotIn("bss-size", packed.borrowed)

    def test_header_requires_all_body_and_bss_contributors(self):
        cases = ("discarded", "trimmed", "duplicate", "overlap", "wrong-producer",
                 "gap", "trailing-reserve", "initialized", "executable", "wrong-boundary",
                 "wrong-extent", "blob-body", "trimmed-body", "body-gap", "missing-body",
                 "duplicate-object", "extra-raw-bss", "common", "other-nobits")
        for case in cases:
            with self.subTest(case=case):
                world, obj, _relocs = self.fixture()
                info = world.module_info[1]
                item = info["bss_inputs"][0]
                output = world.elf.section(".overlay_001_bss")
                if case == "discarded":
                    info["bss_inputs"] = []
                elif case == "trimmed":
                    info["bss_inputs"] = [rp.MapInput(item.outsec, item.insec, item.addr, 0x10, item.file)]
                elif case == "duplicate":
                    info["bss_inputs"] *= 2
                elif case == "overlap":
                    info["bss_inputs"].append(rp.MapInput(item.outsec, item.insec, item.addr,
                                                        item.size, "build/src/overlays/o001/b.c.o"))
                elif case == "wrong-producer":
                    info["bss_inputs"] = [rp.MapInput(item.outsec, item.insec, item.addr,
                                                     item.size, "build/asm/reserve.s.o")]
                elif case in ("gap", "trailing-reserve"):
                    output["size"] = info["linked_bss"] = 0x30
                    if case == "gap":
                        info["bss_inputs"] = [rp.MapInput(item.outsec, item.insec, item.addr + 0x10,
                                                         item.size, item.file)]
                elif case == "initialized":
                    output["type"] = 1
                elif case == "executable":
                    output["flags"] |= 4
                elif case == "wrong-boundary":
                    output["addr"] = info["bss_vma"] = rp.OVERLAY_VMA + 0xB0
                elif case == "wrong-extent":
                    info["linked_bss"] = 0x40
                elif case in ("blob-body", "trimmed-body", "body-gap", "missing-body"):
                    body = info["inputs"][1]
                    if case == "missing-body":
                        info["inputs"].pop()
                    else:
                        info["inputs"][1] = rp.MapInput(body.outsec, body.insec,
                            body.addr + (0x10 if case == "body-gap" else 0),
                            8 if case == "trimmed-body" else body.size,
                            "build/assets/retained.bin.o" if case == "blob-body" else body.file)
                elif case == "duplicate-object":
                    world.objects = lambda ov: [obj, obj]
                elif case == "extra-raw-bss":
                    extra = rp.ObjRef(1, Path("raw/b.c.o"), "overlays/o001/b", 0, 0, "c", obj.elf)
                    world.objects = lambda ov: [obj, extra]
                elif case == "common":
                    obj.elf = rp.Elf("common", (ObjBuilder().sym("reserve", 4, 8, GLOBAL,
                                                                  OBJECT, "COMMON")).build())
                elif case == "other-nobits":
                    obj.elf.sections.append(dict(name=".sbss", size=8, flags=3, type=8))
                self.assertEqual(rp.header_bss(world, 1), (0x20, False))

    def test_header_allows_only_actual_input_alignment_between_owners(self):
        world, obj, _relocs = self.fixture()
        extra = rp.ObjRef(1, Path("raw/b.c.o"), "overlays/o001/b", 0x40, 0, "c",
                         rp.Elf("raw/b.c.o", ObjBuilder().section(".bss", nobits=0x10).build()))
        extra.elf.section(".bss")["align"] = 0x20
        world.objects = lambda ov: [obj, extra]
        info = world.module_info[1]
        info["linked_bss"] = 0x40
        world.elf.section(".overlay_001_bss")["size"] = 0x40
        info["bss_inputs"].append(rp.MapInput(".overlay_001_bss", ".bss",
            rp.OVERLAY_VMA + 0x80, 0x10, "build/src/overlays/o001/b.c.o"))
        self.assertEqual(rp.header_bss(world, 1), (0x40, True))

    def test_header_accepts_contiguous_inputs_under_recorded_subalignment(self):
        world, obj, _relocs = self.fixture()
        raw = (ObjBuilder().section(".text", bytes(0x44)).section(".data", bytes(0x10))
               .section(".bss", nobits=0x20))
        obj.elf = rp.Elf("raw/a.c.o", raw.build())
        info = world.module_info[1]
        info["inputs"][0] = replace(info["inputs"][0], size=0x44)
        info["inputs"][1] = replace(info["inputs"][1], addr=rp.OVERLAY_VMA + 0x44)
        info["bss_inputs"][0] = replace(info["bss_inputs"][0], addr=rp.OVERLAY_VMA + 0x54)
        info["text_size"], info["prefix"], info["atlas_bss"] = 0x44, 0x54, 0x80
        info["bss_vma"] = world.elf.section(".overlay_001_bss")["addr"] = rp.OVERLAY_VMA + 0x54
        self.assertEqual(rp.header_bss(world, 1), (0x80, False))
        world._overlay_subalignments = {".overlay_001": 4}
        self.assertEqual(rp.header_bss(world, 1), (0x80, False))
        world._overlay_subalignments[".overlay_001_bss"] = 4
        self.assertEqual(rp.header_bss(world, 1), (0x20, True))

        world._overlay_subalignments[".overlay_001"] = 8
        self.assertEqual(rp.header_bss(world, 1), (0x80, False))
        world._overlay_subalignments[".overlay_001"] = 4
        info["inputs"][1] = replace(info["inputs"][1], addr=rp.OVERLAY_VMA + 0x48, size=0xC)
        obj.elf.section(".data")["size"] = 0xC
        self.assertEqual(rp.header_bss(world, 1), (0x80, False))

        item = replace(info["inputs"][1], addr=rp.OVERLAY_VMA + 0x50)
        self.assertFalse(rp.header_input_starts(rp.OVERLAY_VMA + 0x44, item, 16, world._overlay_subalignments))
        item = replace(item, addr=rp.OVERLAY_VMA + 0x48)
        self.assertTrue(rp.header_input_starts(rp.OVERLAY_VMA + 0x45, item, 16, world._overlay_subalignments))

    def test_zero_bss_has_no_reserve_or_unaccounted_producer(self):
        world, obj, _relocs = self.fixture()
        info = world.module_info[1]
        obj.elf.section(".bss")["size"] = 0
        info["atlas_bss"] = info["linked_bss"] = 0
        info["bss_inputs"] = []
        output = world.elf.section(".overlay_001_bss")
        output["size"], output["type"], output["flags"] = 0, 1, 1
        self.assertEqual(rp.header_bss(world, 1), (0, True))
        info["atlas_bss"] = 0x20
        self.assertEqual(rp.header_bss(world, 1), (0x20, False))
        info["atlas_bss"] = 0
        info["linked_bss"] = 0x10
        self.assertEqual(rp.header_bss(world, 1), (0, False))

    def test_unproved_legacy_bss_keeps_its_named_borrowing(self):
        cases = ("discarded", "trimmed", "duplicate", "overlap", "wrong-producer",
                 "tables-before-bss", "wrong-extent", "initialized", "executable")
        for case in cases:
            with self.subTest(case=case):
                world, obj, relocs = self.fixture()
                info = world.module_info[1]
                item = info["bss_inputs"][0]
                output = world.elf.section(".overlay_001_bss")
                if case == "discarded":
                    info["bss_inputs"] = []
                elif case == "trimmed":
                    info["bss_inputs"] = [rp.MapInput(item.outsec, item.insec, item.addr, 0x10, item.file)]
                elif case == "duplicate":
                    info["bss_inputs"] *= 2
                elif case == "overlap":
                    info["bss_inputs"].append(rp.MapInput(item.outsec, item.insec, item.addr,
                                                        item.size, "build/src/overlays/o001/b.c.o"))
                elif case == "wrong-producer":
                    info["bss_inputs"] = [rp.MapInput(item.outsec, item.insec, item.addr,
                                                     item.size, "build/src/overlays/o001/b.c.o")]
                elif case == "tables-before-bss":
                    output["addr"] = info["bss_vma"] = rp.OVERLAY_VMA + 0xB0
                elif case == "wrong-extent":
                    info["linked_bss"] = 0x40
                elif case == "initialized":
                    output["type"] = 1
                elif case == "executable":
                    output["flags"] |= 4
                borrowed = rp.place_sections(world, None, relocs)
                self.assertEqual(obj.placement[".bss"], (0x58, "borrowed"))
                self.assertEqual(borrowed["placement"], [[1, "a", ".bss", "0x58", 1]])


class DataOnlyImportGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = {"build": self.root / "build", "raw": self.root / "raw"}
        self.source = "overlays/o001/pointers"
        self.provider = "overlays/o001/values"
        for source in (self.source, self.provider):
            path = self.root / "src" / (source + ".c")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("/* synthetic C input */\n")
        self.row = dict(type="c", canonical=True, section=".data", source=self.source,
                        offset="0x0", size="0x8", end_offset="0x8")
        provider_row = dict(type="c", canonical=True, section=".data", source=self.provider,
                            offset="0x8", size="0x8", end_offset="0x10")
        self.exports = rp.OrtNames(["first", "second"], {})
        self.provider_compile = mock.patch.object(rp, "reproduce_data_provider",
            side_effect=lambda world, source: rp.Elf(world.paths["raw"] / "src" / (source + ".c.o")))
        self.provider_mock = self.provider_compile.start()
        self.addCleanup(self.provider_compile.stop)
        self.provider_bytes = struct.pack(">ff", 1.0, 2.0)
        self.write(self.paths["raw"] / "src" / (self.provider + ".c.o"), self.provider_object())
        self.write(self.paths["build"] / "src" / (self.provider + ".c.o"), self.provider_object())
        configured = ObjBuilder().section(".data", bytes(8)).sym(
            "pointers", 0, 8, GLOBAL, OBJECT, ".data")
        self.write(self.paths["build"] / "src" / (self.source + ".c.o"), configured)
        linked = (ObjBuilder().section(".overlay_001", bytes(24) + self.provider_bytes,
                                      addr=rp.OVERLAY_VMA)
                  .sym("first", rp.OVERLAY_VMA + 24, 4, GLOBAL, OBJECT, ".overlay_001")
                  .sym("second", rp.OVERLAY_VMA + 28, 4, GLOBAL, OBJECT, ".overlay_001"))
        for name, value in (("main_TEXT_START", 0x80000400), ("runlinkCodeEnd", 0x80001000),
                            ("main_BSS_START", 0x80002000), ("main_BSS_END", 0x80003000)):
            linked.sym(name, value, 0, GLOBAL, NOTYPE, "ABS")
        self.linked = rp.Elf("linked", linked.build())
        items = [rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + 16, 8,
                             "build/src/" + self.source + ".c.o"),
                 rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + 24, 8,
                             "build/src/" + self.provider + ".c.o")]
        expected = {(16 + 4 * i, R32): dict(op=rp.OP_SYMBOL, symbol_index=i,
                    full=("ov", 1, 24 + 4 * i), table=2) for i in range(2)}
        self.world = SimpleNamespace(paths=self.paths, elf=self.linked, map=items,
            module_info={1: dict(text_size=16, inputs=items)},
            amods={1: dict(data_rodata_ownership=[self.row, provider_row])},
            by_name={s.name: [s] for s in self.linked.symbols if s.name},
            expected_cache=lambda _ov: expected)

    def provider_object(self):
        return (ObjBuilder().section(".data", self.provider_bytes)
                .sym("first", 0, 4, GLOBAL, OBJECT, ".data")
                .sym("second", 4, 4, GLOBAL, OBJECT, ".data"))

    def write(self, path, builder):
        data = bytearray(builder.build())
        elf = rp.Elf("fixture", data)
        shoff = struct.unpack_from(">I", data, 0x20)[0]
        for section in elf.sections:
            if section["name"] == ".data":
                struct.pack_into(">I", data, shoff + section["index"] * 40 + 8, 3)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return rp.Elf(path)

    def raw(self, swapped=False, local=False):
        builder = (ObjBuilder().section(".data", bytes(8))
                   .sym("first").sym("second"))
        names = ["second", "first"] if swapped else ["first", "second"]
        for i, name in enumerate(names):
            builder.rel(".data", i * 4, R32, ("section", ".data") if local else name)
        return self.write(self.paths["raw"] / "src" / (self.source + ".c.o"), builder)

    def test_complete_pointer_input_uses_qualified_raw_definitions(self):
        self.assertEqual(rp.validate_data_imports(
            self.world, self.exports, 1, self.row, self.source, self.raw()), 2)

    def test_authenticated_data_sources_and_providers_enter_metadata_dependencies(self):
        rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())
        self.world.objects = lambda _ov: []
        self.world.paths.update({name: self.root / name for name in
                                 ("atlas", "ort", "residuals", "rom", "elf", "map")})
        inputs = rp.metadata_input_paths(self.world.paths, self.world)
        for source in (self.source, self.provider):
            self.assertIn(self.paths["raw"] / "src" / (source + ".c.o"), inputs)
            self.assertIn(self.root / "src" / (source + ".c"), inputs)

    def test_swapped_same_width_targets_are_refused_despite_equal_zero_payload(self):
        correct, swapped = self.raw(), self.raw(swapped=True)
        self.assertEqual(correct.bytes_of(".data"), swapped.bytes_of(".data"))
        with self.assertRaisesRegex(rp.PackError, "source/runtime identity mismatch"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, swapped)

    def test_missing_actual_provider_definition_is_refused(self):
        self.world.by_name.pop("first")
        with self.assertRaisesRegex((rp.PackError, RuntimeError), "canonical definition"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())

    def test_stale_provider_raw_bytes_and_duplicate_map_input_are_refused(self):
        self.provider_bytes = struct.pack(">ff", 9.0, 2.0)
        self.write(self.paths["raw"] / "src" / (self.provider + ".c.o"), self.provider_object())
        with self.assertRaisesRegex(rp.PackError, "raw/configured initialized bytes differ"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())
        self.world.map.append(self.world.map[0])
        with self.assertRaisesRegex(rp.PackError, "duplicate final source input"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())

    def test_distinct_export_names_share_one_bound_provider_compile(self):
        self.assertEqual(rp.validate_data_imports(
            self.world, self.exports, 1, self.row, self.source, self.raw()), 2)
        self.provider_mock.assert_called_once_with(self.world, self.provider)

    def test_changed_provider_source_with_old_objects_is_freshly_compiled_and_refused(self):
        import proof_provenance as provenance
        self.provider_compile.stop()
        self.world.paths.update(elf=self.root / "linked.elf", map=self.root / "linked.map")
        source = self.root / "src" / (self.provider + ".c")
        source.write_text("float renamed = 1.0f, second = 2.0f;\n")
        fresh = self.write(self.root / "fresh-provider.o", ObjBuilder().section(
            ".data", self.provider_bytes).sym("renamed", 0, 4, GLOBAL, OBJECT, ".data").sym(
                "second", 4, 4, GLOBAL, OBJECT, ".data"))
        def capture(_root, current_source, *_arguments):
            self.assertEqual(current_source.read_text(), source.read_text())
            return fresh.path, [], {"raw_sha256": rp.hashlib.sha256(fresh.data).hexdigest()}, lambda: {}
        with mock.patch.object(provenance, "capture_data_provider_raw", side_effect=capture) as compiler:
            with self.assertRaisesRegex(rp.PackError, "stale ordinary raw"):
                rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())
            compiler.assert_called_once()

    def test_fresh_compile_refuses_stale_raw_targets_with_identical_pointer_bytes(self):
        ordinary = self.raw()
        fresh = self.raw(swapped=True)
        self.assertEqual(ordinary.bytes_of(".data"), fresh.bytes_of(".data"))
        rp.validate_fresh_data_input(ordinary, ordinary)
        with self.assertRaisesRegex(rp.PackError, "stale ordinary raw"):
            rp.validate_fresh_data_input(ordinary, fresh)

    def test_assembly_fallback_is_not_a_genuine_data_c_input(self):
        (self.root / "src" / (self.source + ".c")).write_text(
            '#pragma GLOBAL_ASM("ignored.s")\n')
        with self.assertRaisesRegex(rp.PackError, "assembly fallback"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, self.raw())

    def test_same_input_local_case_is_not_silently_accepted(self):
        with self.assertRaisesRegex(rp.PackError, "LOCAL prefix lacks one complete sized owner"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source,
                                     self.raw(local=True))

    def local_prefix(self, *, missing_first=False, target_addend=16,
                     owner_size=32, target_section=False):
        self.world.data_import_inputs = {}  # each call constructs a fresh fixture
        payload = words(1, 2, 3, 0, 4, 5, 6, target_addend)
        self.row.update(size="0x20", end_offset="0x20")
        builder = ObjBuilder().section(".data", payload).sym(
            "frames", 0, owner_size, GLOBAL, OBJECT, ".data")
        if not missing_first:
            builder.rel(".data", 12, R32, ("section", ".data") if target_section else "frames")
        builder.rel(".data", 28, R32, "frames")
        raw = self.write(self.paths["raw"] / "src" / (self.source + ".c.o"), builder)
        self.write(self.paths["build"] / "src" / (self.source + ".c.o"),
                   ObjBuilder().section(".data", payload).sym(
                       "frames", 0, owner_size, GLOBAL, OBJECT, ".data"))
        linked = rp.Elf("linked", ObjBuilder().section(".overlay_001", bytes(16) + payload,
            addr=rp.OVERLAY_VMA).sym("frames", rp.OVERLAY_VMA + 16, owner_size,
                                    GLOBAL, OBJECT, ".overlay_001").build())
        item = rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + 16, 32,
                           "build/src/" + self.source + ".c.o")
        self.world.elf = linked
        self.world.by_name = {"frames": [s for s in linked.symbols if s.name == "frames"]}
        self.world.map = self.world.module_info[1]["inputs"] = [item]
        self.local_expected = {(16 + site, R32): dict(op=rp.OP_LOCAL, symbol_index=16,
            full=("ov", 1, 16 + addend), table=2, position=i)
            for i, (site, addend) in enumerate(((12, 0), (28, 16)))}
        self.world.expected_cache = lambda _ov: self.local_expected
        return raw

    def test_local_prefix_uses_real_owner_and_runtime_data_base(self):
        raw = self.local_prefix()
        self.assertEqual(rp.validate_data_imports(
            self.world, self.exports, 1, self.row, self.source, raw), 2)
        self.provider_mock.assert_not_called()

    def test_single_owner_still_ignores_unrelated_local_names_but_two_owner_does_not(self):
        import dataclasses
        raw = self.local_prefix()
        actual = self.world.by_name["frames"][0]
        self.world.by_name["frames"].append(dataclasses.replace(actual, bind=LOCAL,
            section=".overlay_002", value=rp.OVERLAY_VMA + 100))
        self.assertEqual(rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw), 2)
        raw = self.local_prefix_objects()
        actual = self.world.by_name["frames"][0]
        self.world.by_name["frames"].append(dataclasses.replace(actual, bind=LOCAL,
            section=".overlay_002", value=rp.OVERLAY_VMA + 100))
        with self.assertRaisesRegex(rp.PackError, "unique final owner"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_local_first_pointer_to_null_loses_identity_despite_identical_payload(self):
        correct = self.local_prefix()
        missing = self.local_prefix(missing_first=True)
        self.assertEqual(correct.bytes_of(".data"), missing.bytes_of(".data"))
        with self.assertRaisesRegex(rp.PackError, "missing or extra runtime records"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, missing)
        with self.assertRaisesRegex(rp.PackError, "stale ordinary raw"):
            rp.validate_fresh_data_input(correct, missing)

    def test_local_target_cannot_escape_or_use_unproved_section_interior(self):
        for arguments in ({"target_addend": 32}, {"target_section": True}):
            with self.subTest(arguments=arguments):
                raw = self.local_prefix(**arguments)
                with self.assertRaisesRegex(rp.PackError, "unsupported data-only LOCAL"):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_local_pointer_site_must_be_word_aligned(self):
        raw = self.local_prefix()
        rels = raw.rels(".data")
        with mock.patch.object(raw, "rels", side_effect=lambda section:
                [rp.Rel(13, R32, rels[0].sym), rels[1]] if section == ".data" else []):
            with self.assertRaisesRegex(rp.PackError, "unsupported data-only LOCAL"):
                rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_local_owner_must_cover_the_complete_input_and_be_unique_in_final(self):
        raw = self.local_prefix(owner_size=16)
        with self.assertRaisesRegex(rp.PackError, "one complete sized owner"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)
        raw = self.local_prefix()
        self.world.by_name["frames"] *= 2
        with self.assertRaisesRegex(rp.PackError, "unique final owner"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_local_runtime_role_and_targets_are_independently_checked(self):
        for change in ({"symbol_index": 32}, {"op": rp.OP_SYMBOL},
                       {"table": 1}, {"full": ("ov", 1, 17)}):
            with self.subTest(change=change):
                raw = self.local_prefix()
                self.local_expected[(28, R32)].update(change)
                with self.assertRaisesRegex(rp.PackError, "LOCAL source/runtime identity mismatch"):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_local_runtime_record_order_is_not_discarded(self):
        raw = self.local_prefix()
        self.local_expected[(28, R32)]["position"] = 2
        with self.assertRaisesRegex(rp.PackError, "runtime order differs"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def local_prefix_objects(self, *, missing=(), target="frames", extras=(),
                             frame_size=1440, group_start=1440, group_size=320):
        """Two real synthetic arrays; original record order is retained."""
        payload = b"".join(words(i + 1, 0, 0, 0, 0, 0, 0, 0, 36*i) for i in range(40))
        payload += b"".join(words(1, 32 + 36*i) for i in range(40))
        builder = (ObjBuilder().section(".data", payload)
            .sym("frames", 0, frame_size, GLOBAL, OBJECT, ".data")
            .sym("groups", group_start, group_size, GLOBAL, OBJECT, ".data"))
        if target == "foreign":
            builder.sym("foreign", type=OBJECT)
        for name, value, size, bind in extras:
            builder.sym(name, value, size, bind, OBJECT, ".data")
        pairs = [(32 + 36*i, 36*i) for i in range(40)]
        pairs += [(1444 + 8*i, 32 + 36*i) for i in range(40)]
        for site, _addend in pairs:
            if site not in missing:
                builder.rel(".data", site, R32, ("section", ".data") if target == "section" else target)
        raw = self.write(self.paths["raw"] / "src" / (self.source + ".c.o"), builder)
        configured = (ObjBuilder().section(".data", payload)
            .sym("frames", 0, frame_size, GLOBAL, OBJECT, ".data")
            .sym("groups", group_start, group_size, GLOBAL, OBJECT, ".data"))
        self.write(self.paths["build"] / "src" / (self.source + ".c.o"), configured)
        self.row.update(size=hex(len(payload)), end_offset=hex(len(payload)))
        final = (ObjBuilder().section(".overlay_001", bytes(16) + payload, rp.OVERLAY_VMA)
            .sym("frames", rp.OVERLAY_VMA + 16, frame_size, GLOBAL, OBJECT, ".overlay_001")
            .sym("groups", rp.OVERLAY_VMA + 16 + group_start, group_size, GLOBAL, OBJECT, ".overlay_001"))
        self.world.elf = rp.Elf("linked", final.build())
        self.world.by_name = {s.name: [s] for s in self.world.elf.symbols if s.name}
        item = rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + 16, len(payload),
                           "build/src/" + self.source + ".c.o")
        self.world.map = self.world.module_info[1]["inputs"] = [item]
        self.world.data_import_inputs = {}
        self.world._local_prefix_objects = {"build/src/" + self.source + ".c.o"}
        self.local_expected = {(16 + site, R32): dict(op=rp.OP_LOCAL, symbol_index=16,
            full=("ov", 1, 16 + addend), table=2, position=index)
            for index, (site, addend) in enumerate(pairs)}
        self.world.expected_cache = lambda _ov: self.local_expected
        return raw

    def test_two_prefix_objects_keep_all_eighty_original_source_identities(self):
        raw = self.local_prefix_objects()
        self.assertEqual(rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw), 80)
        self.world._local_prefix_objects.clear()
        with self.assertRaisesRegex(rp.PackError, "one complete sized owner"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)
        self.world._local_prefix_objects.add("build/src/" + self.source + ".c.o")
        self.assertEqual(rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw), 80)

    def test_two_prefix_objects_missing_old_zero_or_group_pointer_never_backfills(self):
        correct = self.local_prefix_objects()
        for site in (32, 1444):
            with self.subTest(site=site):
                raw = self.local_prefix_objects(missing=(site,))
                self.assertEqual(raw.bytes_of(".data"), correct.bytes_of(".data"))
                with self.assertRaisesRegex(rp.PackError, "missing or extra runtime records"):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)
        raw = self.local_prefix_objects(missing=tuple(range(1444, 1760, 8)))
        with self.assertRaisesRegex(rp.PackError, "both owners"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_two_prefix_objects_refuse_nonoriginal_targets_and_owner_competitors(self):
        cases = ({"target": "groups"}, {"target": "section"}, {"target": "foreign"},
                 {"frame_size": 1436}, {"group_start": 1436}, {"group_size": 316},
                 {"extras": (("extra", 0, 0, LOCAL),)}, {"extras": (("", 0, 0, LOCAL),)},
                 {"extras": (("frames", 0, 1440, GLOBAL),)})
        for arguments in cases:
            with self.subTest(arguments=arguments):
                raw = self.local_prefix_objects(**arguments)
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_two_prefix_objects_refuse_bad_site_target_extent_type_and_order(self):
        import dataclasses
        for case in ("boundary-site", "boundary-target", "owner-end", "wrong-type", "duplicate", "order"):
            with self.subTest(case=case):
                raw = self.local_prefix_objects()
                original = raw.rels
                rels = original(".data")
                if case == "boundary-site": rels[0] = dataclasses.replace(rels[0], offset=1438)
                if case == "wrong-type": rels[0] = dataclasses.replace(rels[0], type=R26)
                if case == "duplicate": rels[1] = rels[0]
                if case == "order": rels[0], rels[1] = rels[1], rels[0]
                if case in ("boundary-target", "owner-end"):
                    payload = bytearray(raw.data)
                    struct.pack_into(">I", payload, raw.section(".data")["offset"] + 32,
                                     1438 if case == "boundary-target" else 1440)
                    raw = rp.Elf(raw.path, bytes(payload))
                else:
                    raw.rels = lambda section: rels if section == ".data" else original(section)
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def test_two_prefix_objects_join_each_final_definition_and_whole_map(self):
        import dataclasses
        for name in ("frames", "groups"):
            for field, value in (("type", FUNC), ("size", 4), ("value", rp.OVERLAY_VMA),
                                 ("section", "ABS"), ("bind", LOCAL), ("duplicate", None)):
                with self.subTest(name=name, field=field):
                    raw = self.local_prefix_objects()
                    symbol = self.world.by_name[name][0]
                    self.world.by_name[name] = ([symbol, symbol] if field == "duplicate" else
                        [dataclasses.replace(symbol, **{field: value})])
                    with self.assertRaisesRegex(rp.PackError, "unique final owner"):
                        rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)
        raw = self.local_prefix_objects()
        self.world.map.append(self.world.map[0])
        with self.assertRaisesRegex(rp.PackError, "duplicate final source input"):
            rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)


    def local_inputs(self):
        self.exports = rp.OrtNames([], {})
        self.row.update(offset="0x4", end_offset="0xC")
        provider_row = self.world.amods[1]["data_rodata_ownership"][1]
        provider_row.update(offset="0xC", end_offset="0x14")
        for index, item in enumerate(self.world.map):
            self.world.map[index] = rp.MapInput(item.outsec, item.insec, item.addr + 4,
                                               item.size, item.file)
        self.provider_bytes = b"one\0two\0"
        provider = ObjBuilder().section(".data", self.provider_bytes).sym(
            "first", 0, 0, GLOBAL, OBJECT, ".data").sym("second", 4, 0, GLOBAL, OBJECT, ".data")
        for group in ("raw", "build"):
            self.write(self.paths[group] / "src" / (self.provider + ".c.o"), provider)
        configured = struct.pack(">II", 0, 4)
        self.write(self.paths["build"] / "src" / (self.source + ".c.o"),
                   ObjBuilder().section(".data", configured))
        linked = ObjBuilder().section(".overlay_001", bytes(20) + configured + self.provider_bytes,
                                      addr=rp.OVERLAY_VMA)
        for symbol in self.linked.symbols:
            if symbol.name.startswith("main_") or symbol.name == "runlinkCodeEnd":
                linked.sym(symbol.name, symbol.value, 0, GLOBAL, NOTYPE, "ABS")
        linked.sym("first", rp.OVERLAY_VMA + 28, 0, GLOBAL, OBJECT, ".overlay_001")
        linked.sym("second", rp.OVERLAY_VMA + 32, 0, GLOBAL, OBJECT, ".overlay_001")
        self.world.elf = rp.Elf("linked", linked.build())
        self.world.by_name = {x.name: [x] for x in self.world.elf.symbols if x.name}
        expected = {(20 + i * 4, R32): dict(op=rp.OP_LOCAL, symbol_index=28,
            full=("ov", 1, 28 + i * 4), table=2, position=i) for i in range(2)}
        self.world.expected_cache = lambda _ov: expected
        raw = self.raw()
        raw.local_ro_provider = "build/src/" + self.provider + ".c.o"
        return raw, expected

    def test_cross_input_named_bases_use_actual_provider_not_data_section_spelling(self):
        raw, _expected = self.local_inputs()
        self.assertEqual(rp.validate_data_imports(
            self.world, self.exports, 1, self.row, self.source, raw), 2)
        self.assertEqual(raw.data_local_identities, {"first": (1, 28), "second": (1, 32)})
        rp.check_data_import_holds(self.world)
        provider = self.root / "src" / (self.provider + ".c")
        provider.write_text("changed after successful validation\n")
        with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
            rp.check_data_import_holds(self.world)

    def test_cross_input_missing_zero_word_role_provider_and_addend_refuse(self):
        for case in ("null", "role", "provider", "addend"):
            with self.subTest(case=case):
                self.setUp()
                raw, expected = self.local_inputs()
                if case == "null":
                    old = raw.bytes_of(".data")
                    raw = self.write(self.root / "null.o", ObjBuilder().section(".data", bytes(8))
                        .sym("second").rel(".data", 4, R32, "second"))
                    raw.local_ro_provider = "build/src/" + self.provider + ".c.o"
                    self.assertEqual(old, raw.bytes_of(".data"))
                elif case == "role":
                    expected[(20, R32)]["symbol_index"] = 16
                elif case == "provider":
                    raw.local_ro_provider = "build/src/overlays/o001/wrong.c.o"
                else:
                    raw = self.write(self.root / "addend.o", ObjBuilder().section(".data", words(1, 0))
                        .sym("first").sym("second").rel(".data", 0, R32, "first")
                        .rel(".data", 4, R32, "second"))
                    raw.local_ro_provider = "build/src/" + self.provider + ".c.o"
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)

    def readonly_aggregate_inputs(self, missing=False):
        import link_overlay_module as link
        from test_link_overlay_module import aggregate_fixture, readonly_fixture
        self.local_inputs()
        self.row.update(size="0x10",end_offset="0x14")
        provider_row=self.world.amods[1]["data_rodata_ownership"][1]
        provider_row.update(section=".rodata",offset="0x14",end_offset="0x1C")
        for group in ("raw","build"):
            path=self.paths[group]/"src"/(self.provider+".c.o")
            path.write_bytes(readonly_fixture())
        raw_path=self.paths["raw"]/"src"/(self.source+".c.o")
        raw_path.write_bytes(aggregate_fixture(missing=missing))
        raw=rp.Elf(raw_path)
        configured=words(0,4,37,0)
        self.write(self.paths["build"]/"src"/(self.source+".c.o"),
            ObjBuilder().section(".data",configured).sym("aggregate",0,15,GLOBAL,OBJECT,".data"))
        linked=ObjBuilder().section(".overlay_001",bytes(20)+configured+self.provider_bytes,addr=rp.OVERLAY_VMA)
        for symbol in self.linked.symbols:
            if symbol.name.startswith("main_") or symbol.name=="runlinkCodeEnd":
                linked.sym(symbol.name,symbol.value,0,GLOBAL,NOTYPE,"ABS")
        linked.sym("aggregate",rp.OVERLAY_VMA+20,15,GLOBAL,OBJECT,".overlay_001")
        linked.sym("first",rp.OVERLAY_VMA+36,0,GLOBAL,OBJECT,".overlay_001")
        linked.sym("second",rp.OVERLAY_VMA+40,0,GLOBAL,OBJECT,".overlay_001")
        self.world.elf=rp.Elf("linked",linked.build())
        self.world.by_name={s.name:[s] for s in self.world.elf.symbols if s.name}
        self.world.map[:]=[rp.MapInput(".overlay_001",".data",rp.OVERLAY_VMA+20,16,"build/src/"+self.source+".c.o"),
                          rp.MapInput(".overlay_001",".rodata",rp.OVERLAY_VMA+36,8,"build/src/"+self.provider+".c.o")]
        expected={(20+4*i,R32):dict(op=rp.OP_LOCAL,symbol_index=36,full=("ov",1,36+4*i),table=2,position=i) for i in range(2)}
        self.world.expected_cache=lambda _ov:expected
        raw.local_ro_provider="build/src/"+self.provider+".c.o"
        raw.local_ro_aggregate=link.local_aggregate_shape(raw)
        return raw,expected

    def test_readonly_aggregate_actual_provider_and_root_spans_are_separate(self):
        raw,_expected=self.readonly_aggregate_inputs()
        self.assertEqual(rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw),2)
        self.assertEqual(raw.local_ro_aggregate["root_symbol_extent"],15)
        self.assertEqual(raw.local_ro_aggregate["input_allocation"],16)
        self.assertEqual(raw.data_local_identities,{"first":(1,36),"second":(1,40)})
        rp.check_data_import_holds(self.world)

    def test_readonly_aggregate_lost_zero_word_role_map_and_same_bytes_target_refuse(self):
        for case in ("null","role","map","target"):
            with self.subTest(case=case):
                self.setUp();raw,expected=self.readonly_aggregate_inputs(missing=case=="null")
                if case=="null":
                    from test_link_overlay_module import aggregate_fixture
                    self.assertEqual(raw.bytes_of(".data"),rp.Elf("original",aggregate_fixture()).bytes_of(".data"))
                elif case=="role":expected[(20,R32)]["symbol_index"]=16
                elif case=="map":self.world.map.append(self.world.map[-1])
                else:
                    rels=raw.rels(".data")
                    with mock.patch.object(raw,"rels",side_effect=lambda section:[rp.Rel(0,R32,rels[1].sym),rp.Rel(4,R32,rels[0].sym)] if section==".data" else []):
                        with self.assertRaises(rp.PackError):
                            rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw)
                    continue
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw)

    def grouped_inputs(self, missing_first=False):
        self.local_inputs()
        other = "overlays/o001/tail"
        path = self.root / "src" / (other + ".c")
        path.write_text("/* genuine synthetic provider source */\n")
        self.row.update(size="0xC", end_offset="0x10")
        rows = self.world.amods[1]["data_rodata_ownership"]
        rows[1].update(offset="0x10", end_offset="0x18")
        rows.append(dict(type="c", canonical=True, section=".data", source=other,
                         offset="0x18", size="0x8", end_offset="0x20"))
        for group in ("raw", "build"):
            self.write(self.paths[group] / "src" / (self.provider + ".c.o"),
                ObjBuilder().section(".data", b"one\0xxxx")
                .sym("first", 0, 0, GLOBAL, OBJECT, ".data"))
            self.write(self.paths[group] / "src" / (other + ".c.o"),
                ObjBuilder().section(".data", b"two\0yyyy")
                .sym("second", 0, 0, GLOBAL, OBJECT, ".data"))
        raw_builder = (ObjBuilder().section(".data", words(0, 0, 37))
            .sym("aggregate", 0, 12, GLOBAL, OBJECT, ".data").sym("first").sym("second"))
        if not missing_first:
            raw_builder.rel(".data", 0, R32, "first")
        raw_builder.rel(".data", 4, R32, "second")
        raw = self.write(self.paths["raw"] / "src" / (self.source + ".c.o"), raw_builder)
        self.write(self.paths["build"] / "src" / (self.source + ".c.o"),
            ObjBuilder().section(".data", words(0, 8, 37))
            .sym("aggregate", 0, 12, GLOBAL, OBJECT, ".data"))
        old = self.world.elf
        linked = ObjBuilder().section(".overlay_001", bytes(20) + words(0, 8, 37)
            + b"one\0xxxxtwo\0yyyy", addr=rp.OVERLAY_VMA)
        for symbol in old.symbols:
            if symbol.name.startswith("main_") or symbol.name == "runlinkCodeEnd":
                linked.sym(symbol.name, symbol.value, 0, GLOBAL, NOTYPE, "ABS")
        linked.sym("aggregate", rp.OVERLAY_VMA + 20, 12, GLOBAL, OBJECT, ".overlay_001")
        linked.sym("first", rp.OVERLAY_VMA + 32, 0, GLOBAL, OBJECT, ".overlay_001")
        linked.sym("second", rp.OVERLAY_VMA + 40, 0, GLOBAL, OBJECT, ".overlay_001")
        self.world.elf = rp.Elf("linked", linked.build())
        self.world.by_name = {s.name: [s] for s in self.world.elf.symbols if s.name}
        self.world.map = [rp.MapInput(".overlay_001", ".data", rp.OVERLAY_VMA + start, size,
            "build/src/" + source + ".c.o") for start, size, source in
            ((20, 12, self.source), (32, 8, self.provider), (40, 8, other))]
        self.world.module_info[1]["inputs"] = self.world.map
        expected = {(20 + i * 4, R32): dict(op=rp.OP_LOCAL, symbol_index=32,
            full=("ov", 1, target), table=2, position=i) for i, target in enumerate((32, 40))}
        self.world.expected_cache = lambda _ov: expected
        raw.local_ro_providers = tuple("build/src/" + source + ".c.o" for source in (self.provider, other))
        raw.local_ro_provider = raw.local_ro_providers[0]
        return raw, expected

    def test_grouped_mixed_aggregate_uses_both_real_providers_and_keeps_scalars(self):
        raw, _expected = self.grouped_inputs()
        self.assertEqual(2, rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw))
        self.assertEqual({"first": (1, 32), "second": (1, 40)}, raw.data_local_identities)
        self.assertEqual(37, rp.u32(raw.bytes_of(".data"), 8))
        rp.check_data_import_holds(self.world)
        provider = self.paths["raw"] / "src/overlays/o001/tail.c.o"
        provider.write_bytes(provider.read_bytes() + b"changed")
        with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
            rp.check_data_import_holds(self.world)

    def test_grouped_missing_zero_pointer_wrong_order_role_and_owner_refuse(self):
        for case in ("null", "order", "role", "owner"):
            with self.subTest(case=case):
                self.setUp()
                raw, expected = self.grouped_inputs(missing_first=case == "null")
                self.assertEqual(words(0, 8, 37), rp.Elf(self.paths["build"] / "src" /
                    (self.source + ".c.o")).bytes_of(".data"))
                if case == "order":
                    raw.local_ro_providers = tuple(reversed(raw.local_ro_providers))
                elif case == "role":
                    expected[(20, R32)]["symbol_index"] = 16
                elif case == "owner":
                    self.world.by_name["aggregate"] = []
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world, self.exports, 1, self.row, self.source, raw)


    def mixed_storage_inputs(self, missing=False):
        import link_overlay_module as link
        raw,expected=self.grouped_inputs(missing_first=missing)
        origin,member=raw.local_ro_providers
        provider_row=self.world.amods[1]["data_rodata_ownership"][1]
        provider_row["section"]=".rodata"
        for group in ("raw","build"):
            path=self.paths[group]/"src"/(self.provider+".c.o")
            obj=self.write(path,ObjBuilder().section(".rodata",b"one\0xxxx")
                .sym("first",0,0,GLOBAL,OBJECT,".rodata"))
            data=bytearray(obj.data)
            struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+obj.section(".rodata")["index"]*40+8,2)
            path.write_bytes(data)
        self.world.map[1]=rp.MapInput(".overlay_001",".rodata",rp.OVERLAY_VMA+32,8,origin)
        self.paths["map"]=self.root/"linked.map"
        self.paths["map"].write_text("Linker script and memory map\n.overlay_001\n"+"".join(
            " %s 0x%x 0x%x %s\n"%(m.insec,m.addr,m.size,m.file) for m in self.world.map))
        self.world._plain_data_declarations=({member:"ro-member"},{member:origin},{member:".rodata"})
        self.world._literal_array_plans={member:[("literal-end",(".data",8,"src/overlays/o001/tail.c"))]}
        def fresh(world,source):
            obj=rp.Elf(world.paths["raw"]/"src"/(source+".c.o"))
            if source=="overlays/o001/tail":obj.literal_end_proofs={".data":{"held-by-provider-fixture":True}}
            return obj
        self.provider_mock.side_effect=fresh
        raw.local_ro_aggregate=link.local_aggregate_shape(raw)
        raw.local_ro_mixed_group=True
        return raw,expected

    def test_mixed_storage_group_uses_actual_roles_and_refuses_lost_or_swapped_source_records(self):
        for case in ("valid","null","swap","role","missing-provider"):
            with self.subTest(case=case):
                self.setUp();raw,expected=self.mixed_storage_inputs(missing=case=="null")
                configured=rp.Elf(self.paths["build"]/"src"/(self.source+".c.o")).bytes_of(".data")
                self.assertEqual(configured,words(0,8,37))
                if case=="role":self.world._plain_data_declarations[0][raw.local_ro_providers[1]]="data"
                if case=="missing-provider":self.world.by_name.pop("second")
                if case=="swap":
                    rels=raw.rels(".data")
                    patch=mock.patch.object(raw,"rels",side_effect=lambda sec:[rp.Rel(0,R32,rels[1].sym),rp.Rel(4,R32,rels[0].sym)] if sec==".data" else [])
                else:patch=contextlib.nullcontext()
                with patch:
                    if case=="valid":
                        self.assertEqual(rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw),2)
                        self.assertEqual(raw.data_local_identities,{"first":(1,32),"second":(1,40)})
                    else:
                        with self.assertRaises(rp.PackError):
                            rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw)

    def test_mixed_group_stale_provider_after_success_clears_publication_and_recovers(self):
        for family in ("root","objects"):
            self.setUp()
            raw,_expected=(self.two_object_inputs() if family=="objects" else self.mixed_storage_inputs())
            provider=self.paths["raw"]/"src/overlays/o001/tail.c.o";original=provider.read_bytes()
            declarations=self.world._plain_data_declarations
            def validate(world,_ort):
                world._plain_data_declarations=declarations
                world.data_import_inputs={};world.data_import_contexts=[];world.data_import_providers={}
                rp.validate_data_imports(world,self.exports,1,self.row,self.source,raw)
                rp.check_data_import_holds(world)
                return {1:[rp.ObjRef(1,raw.path,self.source,0,0,"c",raw,{".data":(20,"link")},raw.data_local_identities)]}
            with mock.patch.object(rp,"_guard_data_module_imports",side_effect=validate):
                rp.guard_data_module_imports(self.world,self.exports)
                first=self.world._guarded_data_objects[1][0]
                self.write(provider,ObjBuilder().section(".data",b"bad\0yyyy").sym("second",0,0,GLOBAL,OBJECT,".data"))
                with self.assertRaises(rp.PackError):rp.guard_data_module_imports(self.world,self.exports)
                self.assertIsNone(self.world._guarded_data_objects);self.assertIsNone(self.world._objects);self.assertIsNone(self.world._defs)
                self.assertEqual(self.world._plain_data_declarations,({},{},{}))
                provider.write_bytes(original)
                rp.guard_data_module_imports(self.world,self.exports)
                self.assertIsNot(self.world._guarded_data_objects[1][0],first)

    def test_mixed_loaded_provider_is_bound_before_interpreting_and_held_afterward(self):
        path=self.paths["raw"]/"src"/(self.provider+".c.o")
        original=rp.Elf(path);expected=hashlib.sha256(original.data).hexdigest()
        name=str(path.relative_to(self.root))
        provider=rp.load_mixed_group_provider(self.world,name,expected)
        self.assertEqual(provider.data,original.data)
        changed=bytearray(original.data);changed[-1]^=1;path.write_bytes(changed)
        # Cached old parse must never be reported using current on-disk hashes.
        with mock.patch.object(rp,"Elf",return_value=original):
            with self.assertRaisesRegex(rp.PackError,"loaded mixed LOCAL provider"):
                rp.load_mixed_group_provider(self.world,name,hashlib.sha256(changed).hexdigest())
        with self.assertRaisesRegex(rp.PackError,"held data-only input changed"):
            rp.check_data_import_holds(self.world)

    def two_object_inputs(self, missing=False):
        import link_overlay_module as link
        raw,expected=self.mixed_storage_inputs(missing=missing)
        producer=(ObjBuilder().section(".data",words(0,0,37,0))
            .sym("pointers",0,8,GLOBAL,OBJECT,".data").sym("columns",8,4,GLOBAL,OBJECT,".data")
            .sym("first",type=OBJECT).sym("second",type=OBJECT))
        if not missing:producer.rel(".data",0,R32,"first")
        producer.rel(".data",4,R32,"second")
        raw=self.write(raw.path,producer)
        self.write(self.paths["build"]/"src"/(self.source+".c.o"),
            ObjBuilder().section(".data",words(0,8,37,0)).sym("pointers",0,8,GLOBAL,OBJECT,".data")
                .sym("columns",8,4,GLOBAL,OBJECT,".data"))
        self.row.update(size="0x10",end_offset="0x14")
        rows=self.world.amods[1]["data_rodata_ownership"]
        for row in rows[1:]:
            row["offset"]=hex(int(row["offset"],16)+4);row["end_offset"]=hex(int(row["end_offset"],16)+4)
        self.world.map=[rp.MapInput(item.outsec,item.insec,item.addr+(4 if index else 0),16 if index==0 else item.size,item.file)
                        for index,item in enumerate(self.world.map)]
        self.world.module_info[1]["inputs"]=self.world.map
        self.paths["map"].write_text("Linker script and memory map\n.overlay_001\n"+"".join(
            " %s 0x%x 0x%x %s\n"%(item.insec,item.addr,item.size,item.file) for item in self.world.map))
        expected={(20+4*i,R32):dict(op=rp.OP_LOCAL,symbol_index=36,full=("ov",1,target),table=2,position=i)
                  for i,target in enumerate((36,44))}
        self.world.expected_cache=lambda _ov:expected
        old=self.world.elf;body=old.bytes_of(".overlay_001")
        linked=ObjBuilder().section(".overlay_001",body[:20]+words(0,8,37,0)+body[32:],addr=rp.OVERLAY_VMA)
        for symbol in old.symbols:
            if symbol.name and symbol.name!="aggregate" and symbol.type!=3:
                linked.sym(symbol.name,symbol.value+(4 if symbol.name in ("first","second") else 0),symbol.size,symbol.bind,symbol.type,symbol.section)
        linked.sym("pointers",rp.OVERLAY_VMA+20,8,GLOBAL,OBJECT,".overlay_001")
        linked.sym("columns",rp.OVERLAY_VMA+28,4,GLOBAL,OBJECT,".overlay_001")
        self.world.elf=rp.Elf("linked",linked.build());self.world.by_name={s.name:[s] for s in self.world.elf.symbols if s.name}
        raw.local_ro_providers=("build/src/"+self.provider+".c.o","build/src/overlays/o001/tail.c.o")
        raw.local_ro_provider=raw.local_ro_providers[0];raw.local_ro_mixed_group=True
        raw.local_ro_objects=link.local_objects_shape(raw) if not missing else link.local_objects_shape(self.write(self.root/"complete.o",
            ObjBuilder().section(".data",words(0,0,37,0)).sym("pointers",0,8,GLOBAL,OBJECT,".data")
            .sym("columns",8,4,GLOBAL,OBJECT,".data").sym("first",type=OBJECT).sym("second",type=OBJECT)
            .rel(".data",0,R32,"first").rel(".data",4,R32,"second")))
        return raw,expected

    def test_two_source_objects_use_each_actual_final_definition_and_refuse_missing_pointer(self):
        raw,_expected=self.two_object_inputs()
        self.assertEqual(rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw),2)
        self.assertEqual(raw.data_local_identities,{"first":(1,36),"second":(1,44)})
        for case in ("null","definition"):
            with self.subTest(case=case):
                self.setUp();raw,_expected=self.two_object_inputs(missing=case=="null")
                if case=="definition":self.world.by_name["columns"]*=2
                with self.assertRaises(rp.PackError):
                    rp.validate_data_imports(self.world,self.exports,1,self.row,self.source,raw)

    def plain_row(self):
        return self.world.amods[1]["data_rodata_ownership"][1]

    def test_plain_complete_input_captures_once_and_accepts_unsized_anchor_only(self):
        builder = (ObjBuilder().section(".data", self.provider_bytes)
                   .sym("first", 0, 0, GLOBAL, OBJECT, ".data")
                   .sym("second", 4, 4, GLOBAL, OBJECT, ".data"))
        for group in ("raw", "build"):
            self.write(self.paths[group] / "src" / (self.provider + ".c.o"), builder)
        linked = (ObjBuilder().section(".overlay_001", bytes(24) + self.provider_bytes,
                                      addr=rp.OVERLAY_VMA)
                  .sym("first", rp.OVERLAY_VMA + 24, 0, GLOBAL, OBJECT, ".overlay_001")
                  .sym("second", rp.OVERLAY_VMA + 28, 4, GLOBAL, OBJECT, ".overlay_001"))
        self.world.elf = rp.Elf("linked", linked.build())
        self.world.by_name = {sym.name: [sym] for sym in self.world.elf.symbols if sym.name}
        raw, start = rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
        self.assertEqual(start, 24)
        self.assertEqual(next(sym.size for sym in raw.symbols if sym.name == "first"), 0)
        self.provider_mock.assert_called_once_with(self.world, self.provider)

    def readonly_origin(self, *, first=0, writable=False, address=0):
        builder=(ObjBuilder().section(".rodata",self.provider_bytes)
                 .sym("first",first,0,GLOBAL,OBJECT,".rodata")
                 .sym("second",4,0,GLOBAL,OBJECT,".rodata"))
        for group in ("raw","build"):
            path=self.paths[group]/"src"/(self.provider+".c.o")
            data=bytearray(builder.build())
            sec=rp.Elf("probe",data).section(".rodata")
            struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+sec["index"]*40+8,3 if writable else 2)
            struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+sec["index"]*40+12,address)
            path.write_bytes(data)
        item=self.world.map[-1]
        self.world.map[-1]=rp.MapInput(item.outsec,".rodata",item.addr,item.size,item.file)
        row=self.plain_row();row["section"]=".rodata"
        linked=(ObjBuilder().section(".overlay_001",bytes(24)+self.provider_bytes,addr=rp.OVERLAY_VMA)
                .sym("first",rp.OVERLAY_VMA+24+first,0,GLOBAL,OBJECT,".overlay_001")
                .sym("second",rp.OVERLAY_VMA+28,0,GLOBAL,OBJECT,".overlay_001"))
        self.world.elf=rp.Elf("linked",linked.build())
        self.world.by_name={sym.name:[sym] for sym in self.world.elf.symbols if sym.name}
        return row

    def test_readonly_origin_preserves_unsized_definitions_and_holds_provider(self):
        row=self.readonly_origin()
        raw,start=rp.validate_plain_data(self.world,1,row,self.provider,storage=".rodata")
        self.assertEqual(start,24)
        self.assertEqual([s.size for s in raw.symbols if s.name in ("first","second")],[0,0])
        self.provider_mock.assert_called_once()
        source=self.root/"src"/(self.provider+".c")
        source.write_text("/* changed readonly provider */\n")
        with self.assertRaisesRegex(rp.PackError,"held data-only input changed"):
            rp.check_data_import_holds(self.world)
        with self.assertRaisesRegex(rp.PackError,"conflicting held"):
            rp.validate_plain_data(self.world,1,row,self.provider,storage=".rodata")

    def test_readonly_origin_wrong_flags_first_base_and_abs_definition_refuse(self):
        for case in ("writable","first-base","raw-base","abs"):
            with self.subTest(case=case):
                self.world.data_import_inputs={};self.world.data_import_providers={}
                row=self.readonly_origin(first=1 if case=="first-base" else 0,writable=case=="writable",
                                         address=4 if case=="raw-base" else 0)
                if case=="abs":
                    sym=rp.Elf("abs",ObjBuilder().sym("first",24,0,GLOBAL,OBJECT,"ABS").build()).symbols[-1]
                    self.world.by_name["first"]=[sym]
                with self.assertRaises(rp.PackError):
                    rp.validate_plain_data(self.world,1,row,self.provider,storage=".rodata")

    def test_plain_loaded_configured_bytes_must_match_the_bound_receipt(self):
        import proof_provenance as provenance
        self.provider_compile.stop()
        self.world.paths.update(elf=self.root/"linked.elf",map=self.root/"linked.map")
        fresh=self.write(self.root/"fresh.o",self.provider_object())
        receipt={"raw_sha256":rp.hashlib.sha256(fresh.data).hexdigest(),
                 "configured_sha256":"0"*64,"inputs":{"configured":"0"*64}}
        with mock.patch.object(provenance,"capture_data_provider_raw",
                return_value=(fresh.path,[],receipt,lambda:receipt["inputs"])):
            with self.assertRaisesRegex(rp.PackError,"configured receipt"):
                rp.validate_plain_data(self.world,1,self.plain_row(),self.provider)

    def test_plain_same_payload_stale_symbol_geometry_is_freshly_refused(self):
        import proof_provenance as provenance
        self.provider_compile.stop()
        self.world.paths.update(elf=self.root / "linked.elf", map=self.root / "linked.map")
        fresh = self.write(self.root / "fresh.o", ObjBuilder().section(".data", self.provider_bytes)
            .sym("first", 4, 4, GLOBAL, OBJECT, ".data")
            .sym("second", 0, 4, GLOBAL, OBJECT, ".data"))
        with mock.patch.object(provenance, "capture_data_provider_raw",
                return_value=(fresh.path, [], {"raw_sha256": rp.hashlib.sha256(fresh.data).hexdigest()}, lambda: {})) as compiler:
            with self.assertRaisesRegex(rp.PackError, "stale ordinary raw"):
                rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
            compiler.assert_called_once()

    def test_plain_actual_map_start_drift_is_refused(self):
        item = self.world.map[-1]
        self.world.map[-1] = rp.MapInput(item.outsec, item.insec, item.addr + 4, item.size, item.file)
        with self.assertRaisesRegex(rp.PackError, "source row/final input geometry differs"):
            rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)

    def test_plain_source_is_held_and_changed_source_cannot_reuse_warm_provider(self):
        rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
        source = self.root / "src" / (self.provider + ".c")
        source.write_text("/* changed with identical configured payload */\n")
        with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
            rp.check_data_import_holds(self.world)
        with self.assertRaisesRegex(rp.PackError, "conflicting held"):
            rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
        self.provider_mock.assert_called_once()
        self.world.data_import_inputs = {}
        self.world.data_import_providers = {}
        rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
        self.assertEqual(self.provider_mock.call_count, 2)

    def test_plain_relocations_duplicate_map_and_assembly_are_refused(self):
        for case in ("relocation", "bss", "common", "unnamed", "duplicate-map", "inline-asm", "global-asm"):
            with self.subTest(case=case):
                if case == "relocation":
                    path = self.paths["raw"] / "src" / (self.provider + ".c.o")
                    original = path.read_bytes()
                    self.write(path, self.provider_object().rel(".data", 0, R32, "first"))
                elif case in ("bss", "common", "unnamed"):
                    path = self.paths["raw"] / "src" / (self.provider + ".c.o")
                    original = path.read_bytes()
                    builder = (ObjBuilder().section(".data", self.provider_bytes)
                               if case == "unnamed" else self.provider_object())
                    if case == "bss":
                        builder.section(".bss", nobits=4)
                    elif case == "common":
                        builder.sym("reserve", 4, 4, GLOBAL, OBJECT, "COMMON")
                    self.write(path, builder)
                elif case == "duplicate-map":
                    self.world.map.append(self.world.map[-1])
                else:
                    path = self.root / "src" / (self.provider + ".c")
                    original = path.read_bytes()
                    path.write_text('asm("x");' if case == "inline-asm" else '#pragma GLOBAL_ASM("x.s")')
                self.world.data_import_inputs = {}
                with self.assertRaises(rp.PackError):
                    rp.validate_plain_data(self.world, 1, self.plain_row(), self.provider)
                if case == "duplicate-map":
                    self.world.map.pop()
                else:
                    path.write_bytes(original)



class DataOnlyProducerDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tree = Tree(Path(self.temp.name))
        self.assertEqual(run(self.tree.args("ort", "--write"))[0], 0)
        self.paths = rp.resolve_paths(type("Args", (), {
            "root": str(self.tree.root), **{key: None for key in rp.DEFAULTS}})())
        # A configured backend makes lazy discovery read the actual ORT input.
        self.tree.p("Makefile").write_text("all:\n\t@:\n")
        self.world = rp.World(self.paths)
        self.exports = rp.OrtNames.load(self.paths["ort"])
        self.source = "overlays/o001/pointers"
        builder = (ObjBuilder().section(".data", bytes(8))
                   .sym("pointers", 0, 8, GLOBAL, OBJECT, ".data")
                   .sym("b_exported").rel(".data", 0, R32, "b_exported")
                   .rel(".data", 4, R32, "b_exported"))
        path = self.tree.p("build/runlink_raw/src/" + self.source + ".c.o")
        path.write_bytes(builder.build())
        self.obj = rp.ObjRef(1, path, self.source, 0, 0, "c",
            rp.Elf("fresh-authenticated-capture", builder.build()),
            {".data": (0x48, "link")}, {"b_exported": (1, 0x20)})

    def test_all_explicit_plain_selections_must_be_consumed(self):
        import postprocess_audit as audit
        for name in ("tools/proof_provenance.py", "tools/source_module_link_proof.py",
                     "tools/postprocess_audit.py", "tools/static_symbols.py", ".venv/bin/python"):
            path = self.tree.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        marker = ("build/src/overlays/o001/unowned.c.o: PLAIN_DATA_PROOF = 1\n"
                  "build/src/overlays/o001/unowned.c.o: PLAIN_DATA_RUNTIME_ROLE = data\n")
        with mock.patch.object(audit, "run_make_database", return_value=marker):
            for _attempt in range(2):
                with self.assertRaisesRegex(rp.PackError, "selection lacks one canonical"):
                    rp.guard_data_module_imports(self.world, self.exports)
                self.assertIsNone(self.world._guarded_data_objects)
                self.assertIsNone(self.world._objects)
                self.assertIsNone(self.world._defs)

    def test_changed_held_plain_role_clears_inventory_and_retry_is_fresh(self):
        import postprocess_audit as audit
        for name in ("tools/proof_provenance.py", "tools/source_module_link_proof.py",
                     "tools/postprocess_audit.py", "tools/static_symbols.py", ".venv/bin/python"):
            path = self.tree.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        self.world.amods[1]["data_rodata_ownership"].append(dict(type="c", canonical=True,
            section=".data", source=self.source, offset="0x8", size="0x8", end_offset="0x10"))
        target = "build/src/" + self.source + ".c.o"
        map_path = self.world.paths["map"]
        map_path.write_text(map_path.read_text() + " .data 0xf0000048 0x8 " + target + "\n")
        self.world.map = rp.parse_map(map_path)
        marker = target + ": PLAIN_DATA_PROOF = 1\n"
        original = marker + target + ": PLAIN_DATA_RUNTIME_ROLE = data\n"
        changed = marker + target + ": PLAIN_DATA_RUNTIME_ROLE = ro-origin\n"
        directory = self.tree.root / "build/plain-capture"
        directory.mkdir(parents=True, exist_ok=True)
        def reproduce(world, *_args):
            world.data_import_provider_receipts[self.source] = {"directory": "build/plain-capture"}
            return self.obj.elf, 0x48
        with mock.patch.object(audit, "run_make_database", side_effect=[original, changed, original, original]), \
                mock.patch.object(rp, "validate_plain_data", side_effect=reproduce) as compiler:
            with self.assertRaisesRegex(rp.PackError, "held data-only capture context changed"):
                rp.guard_data_module_imports(self.world, self.exports)
            self.assertIsNone(self.world._guarded_data_objects)
            self.assertIsNone(self.world._objects)
            rp.guard_data_module_imports(self.world, self.exports)
            self.assertEqual(self.world._guarded_data_objects[1][0].runtime_role, "data")
            self.assertEqual(compiler.call_count, 2)

    def test_readonly_member_warm_section_loss_refuses_and_retry_publishes_fresh_inventory(self):
        import postprocess_audit as audit
        import proof_provenance as provenance
        for name in ("tools/proof_provenance.py","tools/source_module_link_proof.py",
                     "tools/postprocess_audit.py","tools/link_overlay_module.py","tools/static_symbols.py",".venv/bin/python"):
            path=self.tree.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text("fixture")
        origin="overlays/o001/origin";origin_target="build/src/"+origin+".c.o"
        target="build/src/"+self.source+".c.o"
        for source,offset,storage in ((origin,0,".rodata"),(self.source,8,".data")):
            self.world.amods[1]["data_rodata_ownership"].append(dict(type="c",canonical=True,
                section=storage,source=source,offset=hex(offset),size="0x8",end_offset=hex(offset+8)))
        path=self.world.paths["map"]
        path.write_text(path.read_text()+" .rodata 0xf0000040 0x8 "+origin_target+"\n .data 0xf0000048 0x8 "+target+"\n")
        self.world.map=rp.parse_map(path)
        marker=(target+": PLAIN_DATA_PROOF = 1\n"+target+": PLAIN_DATA_RUNTIME_ROLE = ro-member\n"+
                target+": PLAIN_DATA_RO_ORIGIN_OBJECT = "+origin_target+"\n"+
                target+": PLAIN_DATA_RO_ORIGIN_SECTION = .rodata\n"+
                target+": POSTPROCESS = python3 tools/trim_elf_section.py "+target+
                " .data 8 --literal-array-end src/"+self.source+".c\n")
        changed=marker.replace("PLAIN_DATA_RO_ORIGIN_SECTION = .rodata\n", "PLAIN_DATA_RO_ORIGIN_SECTION = .data\n")
        readonly=rp.Elf("origin",ObjBuilder().section(".rodata",bytes(8))
                        .sym("label",type=1,section=".rodata").build())
        member=rp.Elf("member",ObjBuilder().section(".data",bytes(8)).build())
        def validate(world,_ov,_row,source,**keywords):
            directory="build/capture-"+source.rsplit("/",1)[1]
            (self.tree.root/directory).mkdir(parents=True,exist_ok=True)
            world.data_import_provider_receipts[source]={"directory":directory}
            self.assertEqual(keywords,{"storage":".rodata"} if source==origin else {})
            return (readonly,0x40) if source==origin else (member,0x48)
        with mock.patch.object(audit,"run_make_database",side_effect=[marker,marker,changed,marker,marker]),                 mock.patch.object(provenance,"literal_profile_inputs",return_value={}),                 mock.patch.object(rp,"validate_plain_data",side_effect=validate) as fresh:
            rp.guard_data_module_imports(self.world,self.exports)
            first, readonly_obj = self.world._guarded_data_objects[1]
            self.assertEqual((first.runtime_role,first.runtime_origin),("ro-member",0x40))
            resolver = rp.Resolver(self.world, self.exports)
            label = resolver.resolve_name("label", 1)
            self.assertIs(label.obj, readonly_obj)
            self.assertEqual(label.secname, ".rodata")
            self.assertEqual(resolver.target_base(label), ("ov", 1, 0x40))
            with self.assertRaisesRegex(rp.PackError,"origin section"):
                rp.guard_data_module_imports(self.world,self.exports)
            self.assertIsNone(self.world._guarded_data_objects);self.assertIsNone(self.world._objects)
            self.assertIsNone(self.world._defs)
            rp.guard_data_module_imports(self.world,self.exports)
            self.assertIsNot(self.world._guarded_data_objects[1][0],first)
            self.assertIsNot(resolver.resolve_name("label", 1).obj, readonly_obj)
            self.assertEqual(fresh.call_count,4)

    def test_overlay_padding_inventory_excludes_resident_recipes(self):
        import postprocess_audit as audit
        from proof_provenance import MetadataProofError
        for name in ("tools/proof_provenance.py", "tools/source_module_link_proof.py",
                     "tools/postprocess_audit.py", "tools/static_symbols.py", ".venv/bin/python"):
            path = self.tree.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        resident = ("build/src/main/menu.c.o: POSTPROCESS = $(OBJCOPY) --weaken-symbol=state $@ && "
                    "$(HOST_PYTHON) $(TOOLS_DIR)/trim_elf_section.py $@ .data 0x4 --compiler-end-padding\n")
        overlay = resident.replace("main/menu.c.o", "overlays/o001/a.c.o")
        with mock.patch.object(audit, "run_make_database", return_value=resident):
            rp.guard_data_module_imports(self.world, self.exports)
            self.assertEqual(self.world._end_padding_plans, {})
        with mock.patch.object(audit, "run_make_database", return_value=overlay):
            with self.assertRaisesRegex(MetadataProofError, "unsupported objcopy metadata operation"):
                rp.guard_data_module_imports(self.world, self.exports)

    def test_literal_parser_inputs_are_held_before_initial_metadata_snapshot(self):
        import postprocess_audit as audit
        import proof_provenance as provenance
        for name in ("tools/proof_provenance.py", "tools/source_module_link_proof.py",
                     "tools/postprocess_audit.py", "tools/static_symbols.py", ".venv/bin/python"):
            path=self.tree.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text("fixture")
        parser=self.tree.root/"literal_parser.py";parser.write_text("parser")
        target="build/src/overlays/o001/strings.c.o"
        marker=target+": POSTPROCESS = python3 tools/trim_elf_section.py "+target+" .data 7 --literal-array-end src/overlays/o001/strings.c\n"
        with mock.patch.object(audit,"run_make_database",return_value=marker), \
             mock.patch.object(provenance,"literal_profile_inputs",return_value={"literal_parser.py":hashlib.sha256(parser.read_bytes()).hexdigest()}):
            rp.guard_data_module_imports(self.world,self.exports)
        self.assertIn(parser.resolve(),rp.metadata_input_paths(self.paths,self.world))
        parser.write_text("changed after snapshot")
        with self.assertRaisesRegex(rp.PackError,"held.*changed"):
            rp.check_data_import_holds(self.world)

    def test_objects_before_pack_discover_only_published_inputs_with_current_exports(self):
        with mock.patch.object(rp, "_guard_data_module_imports", return_value={1: [self.obj]}) as guard:
            objects = self.world.objects(1)
            self.assertIn(self.obj, objects)
            self.assertEqual(guard.call_args.args[1].rows, self.exports.rows)
            self.assertIn((self.obj, next(s for s in self.obj.elf.symbols
                                         if s.name == "pointers")), self.world.defs()["pointers"])
            self.assertIn(self.obj.path, rp.metadata_input_paths(self.paths, self.world))
            self.assertNotEqual(self.obj.path, self.obj.elf.path)
            rp.pack_all(self.world, self.exports)
            self.assertEqual(guard.call_count, 2)
            self.assertIs(guard.call_args.args[1], self.exports)

    def test_failed_warm_revalidation_clears_previous_objects_and_definitions(self):
        failure = rp.PackError("changed source or provider")
        with mock.patch.object(rp, "_guard_data_module_imports",
                side_effect=[{1: [self.obj]}, failure, failure]):
            self.assertIn(self.obj, self.world.objects(1))
            self.world.defs()
            with self.assertRaisesRegex(rp.PackError, "changed source or provider"):
                rp.guard_data_module_imports(self.world, self.exports)
            self.assertIsNone(self.world._guarded_data_objects)
            self.assertIsNone(self.world._objects)
            self.assertIsNone(self.world._defs)
            with self.assertRaisesRegex(rp.PackError, "changed source or provider"):
                self.world.objects(1)

    def test_recursion_cannot_expose_a_half_built_inventory(self):
        with mock.patch.object(rp, "_guard_data_module_imports",
                side_effect=lambda world, _exports: world.objects(1)):
            with self.assertRaisesRegex(rp.PackError, "recursive data-only producer"):
                self.world.objects(1)
        self.assertFalse(self.world._data_guard_active)
        self.assertIsNone(self.world._guarded_data_objects)
        self.assertIsNone(self.world._objects)

    def test_missing_text_input_never_leaves_a_partial_inventory_on_retry(self):
        (self.paths["raw"] / "src/overlays/o001/a.c.o").unlink()
        with mock.patch.object(rp, "_guard_data_module_imports", return_value={1: [self.obj]}):
            for _attempt in range(2):
                with self.assertRaisesRegex(rp.PackError, "raw object.*missing"):
                    self.world.objects(1)
                self.assertIsNone(self.world._objects)
                self.assertIsNone(self.world._defs)

    def test_generated_looking_import_uses_provider_identity_and_never_spelling_fallback(self):
        name = "D_overlay_001_F0001234_00000000"
        builder = ObjBuilder().section(".data", bytes(4)).sym(name).rel(".data", 0, R32, name)
        self.obj.elf = rp.Elf("authenticated-capture", builder.build())
        self.obj.data_imports = {name: (1, 0x48)}
        resolver = mock.Mock()
        reference = rp.collect_relocs(self.world, resolver, self.obj)[0]
        self.assertEqual(reference.target.ident, ("ov", 1, 0x48))
        self.assertEqual(reference.target.route, "data-source-export")
        resolver.resolve_name.assert_not_called()
        self.obj.data_imports = {}
        with self.assertRaisesRegex(rp.PackError, "lacks its actual import identity"):
            rp.collect_relocs(self.world, resolver, self.obj)
        resolver.resolve_name.assert_not_called()

    def held_ort_resolver(self, *, missing=False, conflicting=False):
        name = "D_overlay_001_F0001234_00000000"
        builder = ObjBuilder().section(".data", bytes(4)).sym(name).rel(".data", 0, R32, name)
        self.obj.elf = rp.Elf("authenticated-capture", builder.build())
        self.obj.data_imports = {} if missing else {name: (1, 0x48)}
        self.exports = rp.OrtNames([name], {})
        self.paths["ort"].write_text(self.exports.render())
        objects = [self.obj]
        if conflicting:
            objects.append(rp.ObjRef(1, self.obj.path, "overlays/o001/other", 0, 0,
                "c", self.obj.elf, self.obj.placement, {name: (1, 0x4C)}))
        with mock.patch.object(rp, "_guard_data_module_imports", return_value={1: objects}):
            rp.guard_data_module_imports(self.world, self.exports)
        return name, rp.Resolver(self.world, self.exports)

    def test_ort_held_provider_bypasses_coordinate_spelling_without_reordering_name_resolution(self):
        name, resolver = self.held_ort_resolver()
        self.assertEqual(resolver.ort_identity(0), ("ov", 1, 0x48))
        self.assertEqual(resolver.rows_by_ident()[("ov", 1, 0x48)], [0])
        # General name resolution deliberately keeps its compatibility behavior.
        self.assertEqual(resolver.resolve_name(name).route, "generated-name")
        self.assertEqual(resolver.name_identity(name), ("ov", 1, 0x1234))

    def test_nonort_local_inputs_do_not_enter_the_held_ort_namespace(self):
        name, resolver = self.held_ort_resolver()
        local_name = "D_overlay_001_F0007777_00000000"
        elf = rp.Elf("local", ObjBuilder().section(".data", bytes(4)).sym(local_name)
            .rel(".data", 0, R32, local_name).build())
        elf.local_ro_provider = "build/src/overlays/o001/labels.c.o"
        elf.data_local_identities = {local_name: (1, 0x80)}
        obj = rp.ObjRef(1, Path("raw/local.o"), "overlays/o001/local", 0, 0, "c", elf,
                       {".data": (0x60, "link")}, {local_name: (1, 0x80)})
        self.world._guarded_data_objects[1].append(obj)
        self.assertEqual(resolver.ort_identity(0), ("ov", 1, 0x48))
        self.assertEqual(set(resolver._held_ort_targets), {name})
        self.assertEqual(rp.collect_relocs(self.world, resolver, obj)[0].target.ident,
                         ("ov", 1, 0x80))

    def test_old_ort_membership_loss_never_turns_into_a_local_or_spelling_route(self):
        name, resolver = self.held_ort_resolver()
        self.assertEqual(resolver.ort_identity(0), ("ov", 1, 0x48))
        resolver.ort.by_name.pop(name)
        self.world._guarded_data_objects = dict(self.world._guarded_data_objects)
        with self.assertRaisesRegex(rp.PackError, "lacks its held provider"):
            resolver.ort_identity(0)
        with self.assertRaisesRegex(rp.PackError, "lacks its held provider"):
            resolver.resolve_name(name)

    def test_ort_missing_or_conflicting_held_provider_never_uses_spelling(self):
        for arguments, message in (({"missing": True}, "lacks its held provider"),
                                   ({"conflicting": True}, "ambiguous held provider")):
            with self.subTest(arguments=arguments):
                _name, resolver = self.held_ort_resolver(**arguments)
                with self.assertRaisesRegex(rp.PackError, message):
                    resolver.ort_identity(0)

    def test_revalidated_inventory_refreshes_ort_grouping_and_cached_definition_before_return(self):
        _name, resolver = self.held_ort_resolver()
        self.assertEqual(resolver.ort_identity(0), ("ov", 1, 0x48))
        resolver.rows_by_ident()
        old_target = resolver.resolve_name("b_exported", 1)
        self.obj.data_imports = {_name: (1, 0x4C)}
        with mock.patch.object(rp, "_guard_data_module_imports", return_value={1: [self.obj]}):
            rp.guard_data_module_imports(self.world, self.exports)
        # No ORT call may be needed to invalidate a stale Target/ObjRef cache.
        new_target = resolver.resolve_name("b_exported", 1)
        self.assertIsNot(new_target.obj, old_target.obj)
        self.assertEqual(resolver.ort_identity(0), ("ov", 1, 0x4C))
        self.assertNotIn(("ov", 1, 0x48), resolver.rows_by_ident())
        self.assertEqual(resolver.rows_by_ident()[("ov", 1, 0x4C)], [0])

    def test_failed_revalidation_refuses_all_previous_namespace_cache_paths(self):
        _name, resolver = self.held_ort_resolver()
        resolver.ort_identity(0)
        resolver.rows_by_ident()
        resolver.resolve_name("b_exported", 1)
        resolver.name_of(("ov", 1, 0x48))
        with mock.patch.object(rp, "_guard_data_module_imports", side_effect=rp.PackError("stale provider")):
            with self.assertRaisesRegex(rp.PackError, "stale provider"):
                rp.guard_data_module_imports(self.world, self.exports)
        for call in (lambda: resolver.ort_identity(0), resolver.rows_by_ident,
                     lambda: resolver.resolve_name("b_exported", 1),
                     lambda: resolver.name_of(("ov", 1, 0x48))):
            with self.assertRaisesRegex(rp.PackError, "ORT provider inventory is unavailable"):
                call()


class FunctionProxyAuthorityTests(unittest.TestCase):
    def provider(self, *, raw_type=FUNC, raw_size=4, raw_bind=GLOBAL, raw_value=4, raw_addr=0,
                 final_type=FUNC, final_size=4, final_value=None,
                 final_section=".overlay_001", map_size=8, map_section=".overlay_001"):
        self.name = "func_overlay_099_F0001234_00000000"
        self.proxy = self.name + "Reloc"
        raw = rp.Elf("raw/provider.o", ObjBuilder().section(".text", words(0, 0), addr=raw_addr).sym(
            self.name, raw_value, raw_size, raw_bind, raw_type, ".text").build())
        obj = rp.ObjRef(1, raw.path, "overlays/o001/provider", 0x20, 8, "c", raw)
        symbol = next(s for s in raw.symbols if s.name == self.name)
        final = rp.Elf("final", ObjBuilder().section(".overlay_001", bytes(0x30),
            addr=rp.OVERLAY_VMA).sym(self.name,
                rp.OVERLAY_VMA + 0x24 if final_value is None else final_value,
                final_size, GLOBAL, final_type, final_section).build())
        self.definitions = {self.name: [(obj, symbol)]}
        item = rp.MapInput(map_section, ".text", rp.OVERLAY_VMA + 0x20, map_size,
                           "build/src/overlays/o001/provider.c.o")
        self.world = SimpleNamespace(need_raw=True,
            layout=rp.ResidentLayout(TB, DB, BB, BE), defs=lambda: self.definitions,
            _guarded_data_objects={}, module_info={1: {"inputs": [item]}},
            by_name={self.name: [s for s in final.symbols if s.name == self.name]})
        return rp.Resolver(self.world, rp.OrtNames([], {}))

    def test_proxy_uses_actual_qualified_function_not_embedded_module_or_coordinates(self):
        resolver = self.provider()
        target = resolver.resolve_name(self.proxy)
        self.assertEqual(target.route, "source-function-proxy")
        self.assertEqual(resolver.target_base(target), ("ov", 1, 0x24))
        self.assertEqual(target.obj.source, "overlays/o001/provider")

    def test_present_invalid_function_never_falls_back_to_coordinates(self):
        for arguments in ({"raw_type": OBJECT}, {"raw_size": 0}, {"raw_bind": 2},
                          {"raw_size": 8},
                          {"raw_value": 5, "raw_size": 1, "final_size": 1,
                           "final_value": rp.OVERLAY_VMA + 0x25},
                          {"raw_size": 1, "final_size": 1}, {"raw_addr": 4}):
            with self.subTest(arguments=arguments):
                resolver = self.provider(**arguments)
                with self.assertRaisesRegex(rp.PackError, "bounded real function"):
                    resolver.resolve_name(self.proxy)

    def test_ambiguous_function_definitions_refuse(self):
        resolver = self.provider()
        self.definitions[self.name] *= 2
        with self.assertRaisesRegex(rp.PackError, "ambiguous function proxy"):
            resolver.resolve_name(self.proxy)

    def test_stale_or_wrong_module_final_geometry_refuses(self):
        for arguments in ({"final_size": 8}, {"final_value": rp.OVERLAY_VMA + 0x28},
                          {"final_type": OBJECT}, {"final_section": "ABS"},
                          {"map_size": 4}, {"map_section": ".overlay_002"}):
            with self.subTest(arguments=arguments):
                resolver = self.provider(**arguments)
                with self.assertRaisesRegex(rp.PackError, "raw/final input geometry"):
                    resolver.resolve_name(self.proxy)

    def test_duplicate_or_overlapping_input_ownership_refuses(self):
        resolver = self.provider()
        self.world.module_info[1]["inputs"] *= 2
        with self.assertRaisesRegex(rp.PackError, "raw/final input geometry"):
            resolver.resolve_name(self.proxy)
        resolver = self.provider()
        self.world.module_info[1]["inputs"].append(rp.MapInput(".overlay_001", ".text",
            rp.OVERLAY_VMA + 0x24, 4, "build/src/overlays/o001/other.c.o"))
        with self.assertRaisesRegex(rp.PackError, "overlapping final input"):
            resolver.resolve_name(self.proxy)

    def test_absent_definition_remains_visibly_compatibility_after_cache_refresh(self):
        resolver = self.provider()
        self.assertEqual(resolver.resolve_name(self.proxy).route, "source-function-proxy")
        self.definitions.clear()
        self.world._guarded_data_objects = {}  # successful catalogue revalidation
        target = resolver.resolve_name(self.proxy)
        self.assertEqual(target.route, "generated-proxy")
        self.assertEqual(resolver.target_base(target), ("ov", 99, 0x1234))


class ResidentFunctionAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.name = "func_80000900"  # Deliberately disagrees with the actual definition.

    def provider(self, *, source="build/src/main/provider.c.o", outsec=".main",
                 raw_type=FUNC, raw_size=4, raw_value=4, raw_addr=0,
                 final_type=FUNC, final_size=4, final_value=TB + 0x24, final_section=None,
                 map_size=8, map_addr=TB + 0x20):
        self.path = self.root / source
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_bytes(ObjBuilder().section(".text", words(0, 0), addr=raw_addr).sym(
            self.name, raw_value, raw_size, GLOBAL, raw_type, ".text").build())
        final = rp.Elf("final", ObjBuilder().section(outsec, bytes(0x100), addr=TB).sym(
            self.name, final_value, final_size, GLOBAL, final_type,
            outsec if final_section is None else final_section).build())
        final_path, map_path = self.root / "build/final.elf", self.root / "build/final.map"
        final_path.write_bytes(final.data)
        map_path.write_text("Linker script and memory map\n"
                            f"{outsec} 0x{TB:X} 0x100\n"
                            f" .text 0x{map_addr:X} 0x{map_size:X} {source}\n")
        self.item, = rp.parse_map(map_path)
        self.world = SimpleNamespace(need_raw=True, defs=lambda: {}, _guarded_data_objects={},
            paths={"build": self.root / "build", "elf": final_path, "map": map_path},
            map_data=map_path.read_bytes(), map=[self.item], elf=final,
            layout=rp.ResidentLayout(TB, DB, BB, BE),
            by_name={self.name: [s for s in final.symbols if s.name == self.name]})
        return rp.Resolver(self.world, rp.OrtNames([self.name], {}))

    def test_real_c_and_asm_definitions_precede_coordinates_and_aliases(self):
        for source, outsec in (("build/src/main/provider.c.o", ".main"),
                               ("build/asm/main/provider.s.o", ".entry")):
            with self.subTest(source=source):
                resolver = self.provider(source=source, outsec=outsec)
                target = resolver.resolve_name(self.name)
                self.assertEqual(target.route, "source-resident-function")
                self.assertEqual(target.ident, ("res", TB + 0x24))
                self.assertEqual(resolver.ort_identity(0), target.ident)
                alias = resolver.resolve_name(self.name + "_o001Reloc")
                self.assertEqual(alias.route, "surface-alias:source-resident-function")
                self.assertEqual(alias.ident, target.ident)
                self.assertEqual(self.world.data_import_inputs[self.path],
                                 hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_nonfunction_abs_unsized_or_absent_canonical_stays_compatibility(self):
        for arguments in ({"final_type": OBJECT}, {"final_size": 0}, {"final_section": "ABS"}):
            with self.subTest(arguments=arguments):
                resolver = self.provider(**arguments)
                self.assertEqual(resolver.resolve_name(self.name).route, "generated-name")
        resolver = self.provider()
        self.world.by_name.clear()
        self.assertEqual(resolver.resolve_name(self.name).route, "generated-name")

    def test_present_invalid_provider_refuses_instead_of_coordinates(self):
        for arguments in ({"raw_type": OBJECT}, {"raw_size": 0}, {"raw_size": 8},
                          {"raw_value": 5, "raw_size": 1, "final_size": 1,
                           "final_value": TB + 0x25}, {"raw_addr": 4},
                          {"source": "build/assets/blob.o"}):
            with self.subTest(arguments=arguments):
                resolver = self.provider(**arguments)
                with self.assertRaisesRegex(rp.PackError, "bounded real source function"):
                    resolver.resolve_name(self.name)

    def test_nonrelocatable_or_nonexecutable_provider_refuses(self):
        for field in ("elf_type", "flags"):
            resolver = self.provider()
            data = bytearray(self.path.read_bytes())
            if field == "elf_type":
                struct.pack_into(">H", data, 16, 2)
            else:
                struct.pack_into(">I", data, rp.u32(data, 32) + 40 + 8, 2)
            self.path.write_bytes(data)
            with self.assertRaisesRegex(rp.PackError, "bounded real source function"):
                resolver.resolve_name(self.name)

    def test_missing_or_ambiguous_source_and_canonical_definitions_refuse(self):
        resolver = self.provider()
        self.world.map.clear()
        with self.assertRaisesRegex(rp.PackError, "unique source input"):
            resolver.resolve_name(self.name)
        resolver = self.provider()
        self.world.map *= 2
        with self.assertRaisesRegex(rp.PackError, "unique source input"):
            resolver.resolve_name(self.name)
        resolver = self.provider()
        other = self.root / "build/src/main/other.c.o"
        other.write_bytes(self.path.read_bytes())
        self.world.map.append(rp.MapInput(".main", ".text", TB + 0x40, 8,
                                          "build/src/main/other.c.o"))
        with self.assertRaisesRegex(rp.PackError, "unique source input"):
            resolver.resolve_name(self.name)
        resolver = self.provider()
        self.world.by_name[self.name] *= 2
        with self.assertRaisesRegex(rp.PackError, "ambiguous resident function"):
            resolver.resolve_name(self.name)

    def test_stale_map_final_extent_and_overlapping_ownership_refuse(self):
        for arguments in ({"final_size": 8}, {"final_value": TB + 0x28}, {"map_size": 4},
                          {"map_addr": TB + 0x21, "final_value": TB + 0x25}):
            with self.subTest(arguments=arguments):
                resolver = self.provider(**arguments)
                with self.assertRaisesRegex(rp.PackError, "source/final input geometry"):
                    resolver.resolve_name(self.name)
        resolver = self.provider()
        self.world.map.append(rp.MapInput(".main", ".data", TB + 0x24, 4, "build/other.o"))
        with self.assertRaisesRegex(rp.PackError, "overlapping final input"):
            resolver.resolve_name(self.name)

    def test_revalidation_refreshes_index_names_ort_groups_and_failure_refuses(self):
        resolver = self.provider()
        resolver.resolve_name(self.name)
        resolver.ort_identity(0)
        resolver.rows_by_ident()
        previous = self.world
        self.provider(map_addr=TB + 0x30, final_value=TB + 0x34)
        previous.__dict__.update(self.world.__dict__)
        self.world = previous
        self.world.data_import_inputs = {}  # successful guard starts fresh holds
        self.world._guarded_data_objects = {}
        self.assertEqual(resolver.resolve_name(self.name).ident, ("res", TB + 0x34))
        self.assertEqual(resolver.ort_identity(0), ("res", TB + 0x34))
        self.assertNotIn(("res", TB + 0x24), resolver.rows_by_ident())
        self.world._guarded_data_objects = None
        for call in (lambda: resolver.resolve_name(self.name), lambda: resolver.ort_identity(0),
                     resolver.rows_by_ident):
            with self.assertRaisesRegex(rp.PackError, "inventory is unavailable"):
                call()

    def test_pack_main_reread_conflict_and_end_hold_refuse_mutation(self):
        resolver = self.provider()
        resolver.resolve_name(self.name)
        self.world.shipped = SimpleNamespace(main=[])
        original = self.path.read_bytes()
        self.path.write_bytes(original + b"changed")
        with self.assertRaisesRegex(rp.PackError, "conflicting held"):
            rp.pack_main(self.world, resolver)
        with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
            rp.check_data_import_holds(self.world)
        self.path.write_bytes(original)
        rp.check_data_import_holds(self.world)

    def test_final_pack_checks_observations_after_last_resolution(self):
        Tree(self.root)
        paths = {key: self.root / value for key, value in rp.DEFAULTS.items()}
        world = rp.World(paths)
        exports = rp.generate_ort(world)
        original = rp.pack_main
        def changed_after_read(*arguments):
            result = original(*arguments)
            path = self.root / "build/src/main/r.c.o"
            path.write_bytes(path.read_bytes() + b"changed after parsing")
            return result
        with mock.patch.object(rp, "pack_main", side_effect=changed_after_read):
            with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
                rp.pack_all(world, exports)

    def test_loaded_final_and_map_are_held_not_rehashed_as_new_authority(self):
        for key in ("elf", "map"):
            with self.subTest(key=key):
                resolver = self.provider()
                path = self.world.paths[key]
                path.write_bytes(path.read_bytes() + b"changed after World parsing")
                resolver.resolve_name(self.name)
                with self.assertRaisesRegex(rp.PackError, "held data-only input changed"):
                    rp.check_data_import_holds(self.world)


class HeldDataCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.world = SimpleNamespace(paths={"build": self.root / "build"})

    def receipt(self, dependency):
        return {"inputs": {"source": "source-hash", "configured": "object-hash",
            "dependencies": {"include/shared.h": dependency},
            "generated_metadata": {"inputs": {}}, "wrapper_source_directory": "early-tree"}}

    def test_later_capture_cannot_overwrite_a_conflicting_held_dependency(self):
        early = self.receipt("early-hash")
        rp.hold_data_capture(self.world, "overlays/o001/first", early, lambda: early["inputs"])
        later = self.receipt("later-hash")
        with self.assertRaisesRegex(rp.PackError, "conflicting held"):
            rp.hold_data_capture(self.world, "overlays/o001/second", later, lambda: later["inputs"])
        self.assertEqual(self.world.data_import_inputs[self.root / "include/shared.h"], "early-hash")

    def test_end_of_guard_rechecks_earlier_context_even_when_latest_context_is_valid(self):
        early, later = self.receipt("same-hash"), self.receipt("same-hash")
        rp.hold_data_capture(self.world, "overlays/o001/first", early, lambda: early["inputs"])
        rp.hold_data_capture(self.world, "overlays/o001/second", later, lambda: later["inputs"])
        early["inputs"]["wrapper_source_directory"] = "changed-after-validation"
        with self.assertRaisesRegex(rp.PackError, "held data-only capture context changed"):
            rp.check_data_import_holds(self.world)

    def loaded_objects(self):
        objects = []
        for name in ("ordinary", "fresh", "configured", "replayed"):
            path = self.root / (name + ".o")
            path.write_bytes(ObjBuilder().section(".data", words(0)).build())
            objects.append(rp.Elf(path))
        ordinary, fresh, configured, replayed = objects
        digest = hashlib.sha256(configured.data).hexdigest()
        receipt = {"raw_sha256": hashlib.sha256(fresh.data).hexdigest(),
                   "configured_sha256": digest, "inputs": {"configured": digest}}
        link = {"configured_sha256": hashlib.sha256(replayed.data).hexdigest(),
                "compiler_sha256": hashlib.sha256(fresh.data).hexdigest()}
        return receipt, link, objects

    def test_loaded_capture_objects_must_match_each_original_receipt_digest(self):
        for field in ("raw", "helper-compiler", "configured", "configured-input", "replayed"):
            with self.subTest(field=field):
                receipt, link, objects = self.loaded_objects()
                if field == "raw": receipt["raw_sha256"] = "different"
                if field == "helper-compiler": link["compiler_sha256"] = "different"
                if field == "configured": receipt["configured_sha256"] = "different"
                if field == "configured-input": receipt["inputs"]["configured"] = "different"
                if field == "replayed": link["configured_sha256"] = "different"
                with self.assertRaisesRegex(rp.PackError, "loaded data-only object"):
                    rp.hold_loaded_data_import(self.world, receipt, link, *objects)

    def test_loaded_observations_are_not_replaced_by_newer_capture_path_hashes(self):
        for index in range(4):
            with self.subTest(object=index):
                self.world.data_import_inputs = {}
                self.world.data_import_contexts = []
                receipt, link, objects = self.loaded_objects()
                objects[index].path.write_bytes(objects[index].data + b"changed after parsing")
                rp.hold_loaded_data_import(self.world, receipt, link, *objects)
                with self.assertRaisesRegex(rp.PackError, "held data-only"):
                    rp.check_data_import_holds(self.world)
                objects[index].path.write_bytes(objects[index].data)
                rp.check_data_import_holds(self.world)
                self.assertEqual(set(self.world.data_import_inputs), {objects[0].path, objects[2].path})


class UnitTests(unittest.TestCase):
    def test_two_object_prefix_make_optin_is_explicit_and_fail_closed(self):
        target = "build/src/overlays/o059/frames.c.o"
        marker = target + ": LOCAL_DATA_PREFIX_OBJECTS = 1\n"
        self.assertEqual(rp.local_prefix_objects_targets(marker * 2), {target})
        self.assertEqual(rp.local_prefix_objects_targets(""), set())
        for invalid in (marker.replace(" = 1", " = 2"), marker.replace(" = 1", " = yes"),
                        marker.replace("build/src/", "build/asm/")):
            with self.assertRaises(rp.PackError):
                rp.local_prefix_objects_targets(invalid)

    def test_plain_selection_requires_one_explicit_compatible_role(self):
        target = "build/src/overlays/o001/values.c.o"
        selected = target + ": PLAIN_DATA_PROOF = 1\n"
        role = target + ": PLAIN_DATA_RUNTIME_ROLE = data\n"
        self.assertEqual(rp.plain_data_targets(selected + role), {target: "data"})
        # Recursive Make databases repeat identical resolved target variables.
        self.assertEqual(rp.plain_data_targets((selected + role) * 2), {target: "data"})
        self.assertEqual(rp.plain_data_targets(target + ": MODULE_LINK = helper\n"), {})
        for marker in (selected, role, selected + role + target + ": PLAIN_DATA_RUNTIME_ROLE = ro-origin\n",
                       selected.replace(" = 1", " = yes") + role,
                       "build/asm/values.s.o: PLAIN_DATA_PROOF = 1\n"):
            with self.assertRaises(rp.PackError):
                rp.plain_data_targets(marker)


    def test_ro_member_context_uses_actual_origin_and_rejects_missing_foreign_and_changed_maps(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"map"
            origin="build/src/overlays/o001/labels.c.o"
            target="build/src/overlays/o001/tail.c.o"
            text=" .data 0xf0000040 0x10 "+origin+"\n .data 0xf0000050 0x10 "+target+"\n"
            # Map parser associates input lines with their actual output section.
            path.write_text("Linker script and memory map\n\n.overlay_001 0xf0000000 0x60\n"+text)
            world=SimpleNamespace(paths={"map":path},module_info={1:{"text_size":32}})
            roles={target:"ro-member"};origins={target:origin}
            context=rp.plain_data_role_context(world,roles,origins)
            self.assertEqual(context[target]["origin"],64)
            with self.assertRaises(rp.PackError): rp.plain_data_role_context(world,roles,{})
            path.write_text("Linker script and memory map\n\n.overlay_002 0xf0000000 0x50\n"+text.splitlines()[0]+"\n.overlay_001 0xf0000000 0x60\n"+text.splitlines()[1]+"\n")
            with self.assertRaises(rp.PackError): rp.plain_data_role_context(world,roles,origins)
            path.write_text("Linker script and memory map\n\n.overlay_001 0xf0000000 0x60\n"+text.replace("0040","003c"))
            self.assertNotEqual(context,rp.plain_data_role_context(world,roles,origins))

    def test_readonly_provider_helper_loaded_source_identity_is_bound_before_lazy_use(self):
        actual=Path.read_bytes
        def changed(path):
            data=actual(path)
            return data+b"# changed helper" if path==rp.REPO/"tools/link_overlay_module.py" else data
        with mock.patch.object(Path,"read_bytes",changed):
            with self.assertRaisesRegex(rp.PackError,"link_overlay_module"):
                rp.readonly_provider_identity()

    def test_explicit_readonly_origin_precedes_member_in_same_module(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"map"
            origin="build/src/overlays/o001/labels.c.o";target="build/src/overlays/o001/tail.c.o"
            header="Linker script and memory map\n\n.overlay_001 0xf0000000 0x90\n"
            text=" .rodata 0xf0000040 0x40 "+origin+"\n .data 0xf0000080 0xc "+target+"\n"
            path.write_text(header+text)
            world=SimpleNamespace(paths={"map":path},module_info={1:{"text_size":32},2:{"text_size":32}},
                                  _literal_array_plans={target:[("literal-end",(".data",12,"source"))]})
            roles={target:"ro-member"};origins={target:origin};sections={target:".rodata"}
            declaration=target+": PLAIN_DATA_RO_ORIGIN_SECTION = .rodata\n"
            self.assertEqual(rp.plain_data_origin_sections(declaration*2),sections)
            context=rp.plain_data_role_context(world,roles,origins,sections)[target]
            self.assertEqual((context["origin"],context["origin_size"]),(64,64))
            from runlink.adapters import msu
            from runlink import rules, codec
            obj=SimpleNamespace(module=1,runtime_role="ro-member",runtime_origin=context["origin"])
            target_view=SimpleNamespace(kind="section",obj=obj,secname=".data")
            base=msu.runtime_local_base(rp,target_view,1,32)
            refs=[rules.Ref(".text",0,HI16,base=("ov",1,0x84),full=("ov",1,0x84),
                            target_section=".data",runtime_local_base=base)]
            replay=rules.build_module(1,refs,codec.Header(0,0,32,108,0,0,0,-1,-1),bytes(140),rodata_base=96)
            self.assertEqual((replay.table2[0].rec.symidx,replay.table2[0].full),(64,("ov",1,0x84)))
            path.write_text(header + text.replace("0080", "0084"))
            world._literal_array_plans = {}
            later_member = rp.plain_data_role_context(world, roles, origins, sections)[target]
            self.assertEqual((later_member["origin"], later_member["input_start"]), (0x40, 0x84))
            for case in ("default","no-origin","wrong-role","unknown-section","overlap","foreign","duplicate"):
                with self.subTest(case=case):
                    path.write_text(header+text);world._literal_array_plans={target:[]}
                    r,o,q=dict(roles),dict(origins),dict(sections)
                    if case=="default":q={}
                    elif case=="no-origin":o={}
                    elif case=="wrong-role":r[target]="data"
                    elif case=="unknown-section":q[target]=".data"
                    elif case=="overlap":path.write_text(header+text.replace("0080","007c"))
                    elif case=="foreign":path.write_text(header+text.splitlines()[0]+"\n.overlay_002 0xf0000000 0x90\n"+text.splitlines()[1]+"\n")
                    elif case=="duplicate":path.write_text(header+text+text.splitlines()[0]+"\n")
                    with self.assertRaises(rp.PackError):rp.plain_data_role_context(world,r,o,q)
            with self.assertRaises(rp.PackError):rp.plain_data_origin_sections(declaration.replace(".rodata",".data"))

    def test_in_place_addends_pair_hi_with_the_next_lo_and_reuse_it(self):
        b = (ObjBuilder().section(".text", words(lui(1), addiu(0x8000), addiu(4), jal(3), 0x12345678))
             .sym("x").rel(".text", 0, HI16, "x").rel(".text", 4, LO16, "x").rel(".text", 8, LO16, "x")
             .rel(".text", 12, R26, "x").rel(".text", 16, R32, "x"))
        elf = rp.Elf("x.o", b.build())
        rels = elf.rels(".text")
        self.assertEqual(rp.in_place_addends(elf, ".text", rels),
                         [0x10000 - 0x8000, 0x10000 - 0x8000, 0x10004, 12, 0x12345678])

    def test_parse_map_reads_wrapped_input_lines(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "m.map"
            p.write_text("Linker script and memory map\n\n.main 0x80000450 0x100\n"
                         " .text.long_section_name\n                0x80000460       0x20 build/x.o\n"
                         " .text          0x80000480       0x10 build/y.o\n")
            got = rp.parse_map(p)
        self.assertEqual([(m.insec, m.addr, m.size, m.file) for m in got],
                         [(".text.long_section_name", 0x80000460, 0x20, "build/x.o"),
                          (".text", 0x80000480, 0x10, "build/y.o")])

    def test_generated_names_round_trip(self):
        layout = rp.ResidentLayout(TB, DB, BB, BE)
        info = {3: {"text_size": 0x100, "data_size": 0x20, "rom_start": 0x1000}}
        for ident in (("ov", 3, 0x40), ("ov", 3, 0x110), ("ov", 3, 0x200), ("res", 0x80000500), ("res", 0x80002010)):
            name = rp.generated_name(ident, layout, info)
            self.assertEqual(rp.parse_generated(name, layout), ident, name)
            self.assertEqual(rp.parse_generated(name + "_ort12", layout), ident)
        self.assertEqual(rp.generated_name(("ov", 3, 0x110), layout, info), "D_overlay_003_F0000110_1110")
        self.assertEqual(rp.generated_name(("ov", 3, 0x200), layout, info), "B_overlay_003_F0000200")

    def test_ort_list_round_trips_and_refuses_duplicates(self):
        o = rp.OrtNames(["a", "b"], {(1, "resume"): "b"})
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "ort.txt"
            p.write_text(o.render())
            back = rp.OrtNames.load(p)
        self.assertEqual(back.rows, ["a", "b"])
        self.assertEqual(back.entries, {(1, "resume"): "b"})
        with self.assertRaises(rp.PackError):
            rp.OrtNames(["a", "a"], {})

    def test_manifest_keys_cover_differences_and_borrowings(self):
        res = [rp.Residual("callee", 4, 0x10, "SYMBOL f", "SYMBOL g")]
        bor = {"placeholder": [[4, "D_10", 2]], "hybrid-data": [[4, "0x80"]]}
        keys = rp.manifest_keys(json.loads(rp.render_manifest(rp.manifest_from(res, bor))))
        self.assertEqual(keys, {("diff", "callee", 4, "0x10"), ("borrowed", "placeholder", 4, "D_10", 2),
                                ("borrowed", "hybrid-data", 4, "0x80")})

    def test_record_encoding(self):
        r = rp.Record(2, rp.OP_JUMP, 7, 0x1234, R26)
        self.assertEqual(r.encode(), struct.pack(">II", 7, (0x1234 << 8) | 0x42))



class SourceBssAddressTests(unittest.TestCase):
    def setUp(self):
        from test_source_module_link_proof import CrossOverlayBssTests
        self.fixture = CrossOverlayBssTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def world(self, **kwargs):
        from runlink.synth import ElfBuilder
        _, linked, ort = self.fixture.inputs(**kwargs)
        root = self.fixture.root
        path = root / "build/asm/data/overlays/o002/reserve.bss.s.o"
        path.parent.mkdir(parents=True)
        path.write_bytes(ElfBuilder().section(".bss", nobits=16)
                         .sym("external", 4, 0, GLOBAL, OBJECT, ".bss").build())
        source = root / "asm/data/overlays/o002/reserve.bss.s"
        source.parent.mkdir(parents=True)
        source.write_text(".section .bss\n.globl external\n.space 4\nexternal:\n.space 12\n")
        map_path = root / "canonical.map"
        map_path.write_bytes(b"fixture map")
        world = SimpleNamespace(paths={"build": root / "build", "elf": linked.path,
                                      "map": map_path}, elf=linked, by_name=collections.defaultdict(list),
                                map_data=map_path.read_bytes(),
                                map=[rp.MapInput(".overlay_002_bss", ".bss", rp.OVERLAY_VMA+32,
                                                 16, str(path.relative_to(root)))],
                                shipped=SimpleNamespace(rom=self.fixture.rom, modules=self.fixture.modules))
        for symbol in linked.symbols:
            world.by_name[symbol.name].append(symbol)
        return world, ort, path

    def test_actual_definition_not_encoded_name_and_held_provider(self):
        world, ort, path = self.world()
        self.assertEqual(rp.source_bss_identity(world, "external"), (2, 36))
        self.assertEqual(rp.address_export_row(world, ort, "external"), 0)
        rp.check_data_import_holds(world)
        path.write_bytes(path.read_bytes()+b"changed")
        with self.assertRaisesRegex(rp.PackError, "held.*changed"):
            rp.check_data_import_holds(world)

    def test_selected_receipt_missing_or_changed_source_refuses(self):
        import trap_names as trap
        from test_trap_names import PairedAddressTests
        world, _, _ = self.world()
        root = self.fixture.root
        path = root / "build/asm/main/owner.s.o"
        path.parent.mkdir(parents=True)
        source = root / "asm/main/owner.s"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"fixture source")
        original = PairedAddressTests().original()
        configured, record = trap.rename_addresses(original, "workspace")
        path.write_bytes(configured)
        record.update(source="asm/main/owner.s", source_sha256=hashlib.sha256(source.read_bytes()).hexdigest())
        Path(str(path)+trap.ADDRESS_RAW_SUFFIX).write_bytes(original)
        receipt = Path(str(path)+trap.ADDRESS_SUFFIX)
        receipt.write_text(json.dumps(record))
        elf = rp.Elf(path)
        item = rp.MapInput(".main", ".text", 0x80000450, elf.size(".text"), "build/asm/main/owner.s.o")
        self.assertEqual(set(rp.resident_address_names(world,item,path,elf,"workspace")), {0,12,16,20})
        source.write_bytes(b"changed")
        with self.assertRaisesRegex(rp.PackError,"stale paired-address source"):
            rp.resident_address_names(world,item,path,elf,"workspace")
        receipt.unlink()
        with self.assertRaises(rp.PackError):
            rp.resident_address_names(world,item,path,elf,"workspace")

    def test_abs_missing_ambiguous_and_wrong_map_refuse(self):
        for options in ({"symbol_section": "ABS"}, {"missing": True}, {"duplicate": True}):
            with self.subTest(options=options):
                world, _, _ = self.world(**options)
                with self.assertRaises(rp.PackError):
                    rp.source_bss_identity(world, "external")
                self.fixture.doCleanups()
                self.fixture.setUp()
        world, _, _ = self.world()
        mi = world.map[0]
        world.map[0] = rp.MapInput(mi.outsec, mi.insec, mi.addr+4, mi.size, mi.file)
        with self.assertRaises(rp.PackError):
            rp.source_bss_identity(world, "external")


class LiteralEffectiveViewTests(unittest.TestCase):
    def test_fresh_source_view_preserves_original_unsized_input_and_refuses_warm_source_change(self):
        import proof_provenance as provenance
        from test_proof_provenance import LiteralArrayEndTests
        root=Path(provenance.__file__).resolve().parent.parent
        (root/"build").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="literal-test-",dir=root/"build") as directory:
            directory=Path(directory);source=directory/"strings.c";source.write_bytes(LiteralArrayEndTests.SOURCE)
            rawpath=directory/"raw.o";rawpath.write_bytes(LiteralArrayEndTests.raw().data);raw=rp.Elf(rawpath)
            command="tools/ido/cc -c -nostdinc -o "+str(rawpath.relative_to(root))+" "+str(source.relative_to(root))
            with mock.patch.object(provenance.subprocess,"run",return_value=SimpleNamespace(
                    returncode=0,stdout=LiteralArrayEndTests.SOURCE,stderr=b"")):
                record=provenance.prove_literal_arrays(raw,source,root,compiler_command=command)
            data=bytearray(raw.data)
            struct.pack_into(">I",data,struct.unpack_from(">I",data,32)[0]+raw.section(".data")["index"]*40+20,7)
            configured=rp.Elf("configured",data)
            with self.assertRaisesRegex(rp.PackError,"unproved compiler end"):
                rp.effective_compiler_object(raw,configured,{".data":7})
            view=rp.effective_compiler_object(raw,configured,{".data":7},literal_proofs={".data":record},root=root)
            self.assertEqual((view.size(".data"),view.compiler_original.size(".data")),(7,16))
            self.assertEqual(view.compiler_original.data,raw.data)
            self.assertTrue(all(s.size==0 for s in view.symbols if s.type==OBJECT))
            source.write_bytes(source.read_bytes()+b"/* same code, changed source */")
            with self.assertRaisesRegex(rp.PackError,"stale literal"):
                rp.effective_compiler_object(raw,configured,{".data":7},literal_proofs={".data":record},root=root)



class EditedDefinitionRouteTests(unittest.TestCase):
    """Only actual current allocated definitions can enter the selected route."""
    def elf(self, builder):
        return rp.Elf('synthetic', builder.build())

    def function(self, duplicate=False):
        builder = ObjBuilder().section('.text', bytes(16)).sym('entry', 0, 16, type=FUNC, section='.text')
        if duplicate:
            builder.sym('entry', 0, 16, type=FUNC, section='ABS')
        return self.elf(builder)

    def test_actual_zero_function_export_keeps_symbol_semantics(self):
        raw = self.elf(ObjBuilder().section('.text', words(jal(), 0, 0, 0))
            .sym('entry', 0, 16, type=FUNC, section='.text').rel('.text', 0, R26, 'entry'))
        linked = self.elf(ObjBuilder().section('.text', words(jal(), 0, 0, 0))
            .sym('entry', 0, 16, type=FUNC, section='.text'))
        obj = rp.edited_prepare_object(raw, linked)
        selected = {75: {'exports': ['entry'], 'entries': {'init': 'entry', 'resume': None},
                         'kinds': {'entry': 'function'}}}
        result = rp.edited_module_records(75, {75: obj}, selected, rp.OrtNames(['entry'], {}), {})
        self.assertEqual(result['exports'], {0: ('ov', 75, 0)})
        self.assertEqual(result['module'].header.init, 0)
        self.assertEqual(result['module'].table2[0].op, rp.OP_SYMBOL)
        self.assertEqual(result['module'].table2[0].symidx, 0)
        selected[75]['kinds']['entry'] = 'object'
        with self.assertRaisesRegex(rp.PackError, 'owner kind'):
            rp.edited_module_records(75, {75: obj}, selected, rp.OrtNames(['entry'], {}), {})

    def test_linked_abs_shadow_and_unknown_program_sections_refuse(self):
        raw = self.function()
        with self.assertRaisesRegex(rp.PackError, 'ordinary symbol'):
            rp.edited_global_target(rp.edited_prepare_object(raw, self.function(True)), 'entry')
        unknown = self.elf(ObjBuilder().section('.text', bytes(16)).section('.sdata', bytes(16)))
        with self.assertRaisesRegex(rp.PackError, 'unknown allocated'):
            rp.edited_prepare_object(unknown, unknown)
        wrong = self.function()
        wrong.section('.text')['addr'] = 4
        with self.assertRaisesRegex(rp.PackError, 'nonzero'):
            rp.edited_prepare_object(wrong, wrong)
        wrong = self.function()
        wrong.section('.text')['flags'] = 3
        with self.assertRaisesRegex(rp.PackError, 'type/flags'):
            rp.edited_prepare_object(wrong, wrong)

    def test_every_common_requires_actual_sized_allocation_and_onepast_refuses(self):
        raw = self.elf(ObjBuilder().section('.text', bytes(16))
            .sym('state', 4, 8, type=OBJECT, section='COMMON'))
        linked = self.elf(ObjBuilder().section('.text', bytes(16)).section('.bss', nobits=16)
            .sym('state', 0, 8, type=OBJECT, section='.bss'))
        obj = rp.edited_prepare_object(raw, linked)
        target = rp.edited_global_target(obj, 'state')
        self.assertEqual(target, ('.bss', 0, 8, OBJECT))
        with self.assertRaisesRegex(rp.PackError, 'one-past'):
            rp.edited_object_operand(target, 8)
        bad = self.elf(ObjBuilder().section('.text', bytes(16)).section('.bss', nobits=16)
            .sym('state', 0, 4, type=OBJECT, section='.bss'))
        with self.assertRaisesRegex(rp.PackError, 'COMMON allocation'):
            rp.edited_prepare_object(raw, bad)  # Unreferenced COMMON must also refuse.
        with self.assertRaisesRegex(rp.PackError, 'actual allocation'):
            rp.edited_prepare_object(raw, self.function())

class EditedInputGroupTests(unittest.TestCase):
    def elf(self, name, data):
        image=rp.Elf(name,data); payload=bytearray(data); offset=rp.u32(data,0x20)
        for section in image.sections:
            if section['name'] in ('.text','.data'):
                struct.pack_into('>I',payload,offset+40*section['index']+8,
                                 6 if section['name']=='.text' else 3)
                struct.pack_into('>I',payload,offset+40*section['index']+32,4)
        return rp.Elf(name,bytes(payload))
    def fixture(self):
        first=self.elf('first.o',ObjBuilder().section('.text',words(0)).section('.data',words(97))
            .sym('first',0,4,type=FUNC,section='.text').sym('context',0,4,type=OBJECT,section='.data').build())
        second=self.elf('second.o',ObjBuilder().section('.text',words(lui(1),addiu(0)))
            .sym('caller',0,8,type=FUNC,section='.text').sym('context')
            .rel('.text',0,HI16,'context').rel('.text',4,LO16,'context').build())
        aggregate=self.elf('group.o',ObjBuilder().section('.text',words(0,lui(1),addiu(0))).section('.data',words(97))
            .sym('first',0,4,type=FUNC,section='.text').sym('caller',4,8,type=FUNC,section='.text')
            .sym('context',0,4,type=OBJECT,section='.data')
            .rel('.text',4,HI16,'context').rel('.text',8,LO16,'context').build())
        mapping=[rp.MapInput('.text','.text',0,4,'first.o'),rp.MapInput('.data','.data',0,4,'first.o'),
                 rp.MapInput('.text','.text',4,8,'second.o')]
        return [first,second],aggregate,mapping,['first.o','second.o']

    def test_actual_nonzero_origin_keeps_original_symbol_and_data_edge(self):
        inputs,aggregate,mapping,names=self.fixture()
        origins,joins=rp.edited_group_origins(inputs,aggregate,mapping,names)
        self.assertEqual(origins[1]['.text'],4)
        self.assertEqual([(j['input'],j['ordinal'],j['offset'],j['aggregate_offset']) for j in joins],
                         [(1,0,0,4),(1,1,4,8)])
        self.assertEqual([j['symbol_index'] for j in joins],[inputs[1].rels('.text')[0].sym.index]*2)
        with self.assertRaisesRegex(rp.PackError,'out-of-object'):
            rp.edited_object_operand(('.data',0,4,OBJECT),4)

    def test_missing_shifted_foreign_duplicate_and_changed_bits_refuse(self):
        import dataclasses
        for kind in ('missing','shift','foreign','foreign-zero','unknown-alloc','duplicate','opcode','provider'):
            inputs,aggregate,mapping,names=self.fixture()
            if kind=='missing':mapping.pop()
            elif kind=='shift':mapping[-1]=dataclasses.replace(mapping[-1],addr=8)
            elif kind=='foreign':mapping[-1]=dataclasses.replace(mapping[-1],file='foreign.o')
            elif kind=='foreign-zero':mapping.append(rp.MapInput('.data','.data',4,0,'foreign.o'))
            elif kind=='unknown-alloc':inputs[0].sections.append(dict(inputs[0].section('.data'),name='.other'))
            elif kind=='duplicate':names[1]=names[0]
            elif kind=='opcode':
                data=bytearray(aggregate.data);data[aggregate.section('.text')['offset']+4]^=0x40;aggregate.data=bytes(data)
            else:
                at=next(i for i,x in enumerate(aggregate.symbols) if x.name=='context')
                aggregate.symbols[at]=dataclasses.replace(aggregate.symbols[at],size=8)
            with self.subTest(kind=kind),self.assertRaises(rp.PackError):
                rp.edited_group_origins(inputs,aggregate,mapping,names)

    def bss_fixture(self, addend=0):
        caller=self.elf('caller.o',ObjBuilder().section('.text',words(lui(0),addiu(addend),0,0))
            .sym('caller',0,16,type=FUNC,section='.text').sym('state',type=OBJECT)
            .rel('.text',0,HI16,'state').rel('.text',4,LO16,'state').build())
        def state(name, with_text=False, relocations=False):
            builder=ObjBuilder()
            if with_text:builder.section('.text',words(lui(0),addiu(addend),0,0)).sym('caller',0,16,type=FUNC,section='.text')
            builder.section('.bss',nobits=32).sym('state',0,20,type=OBJECT,section='.bss')
            if relocations:builder.rel('.text',0,HI16,'state').rel('.text',4,LO16,'state')
            image=self.elf(name,builder.build());data=bytearray(image.data);row=image.section('.bss')
            at=rp.u32(data,32)+40*row['index'];struct.pack_into('>I',data,at+8,3);struct.pack_into('>I',data,at+32,16)
            return rp.Elf(name,bytes(data))
        provider=state('provider.o');aggregate=state('aggregate.o',True,True);linked=state('linked.o',True)
        mapping=[rp.MapInput('.text','.text',0,16,'caller.o'),rp.MapInput('.bss','.bss',0,32,'provider.o')]
        return [caller,provider],aggregate,linked,mapping,['caller.o','provider.o']

    def test_internal_nobits_provider_keeps_local_runtime_identity_and_original_indices(self):
        inputs,aggregate,linked,mapping,names=self.bss_fixture()
        exports=rp.OrtNames(['caller'],{})
        providers=rp.edited_group_providers(inputs,exports,['caller'])
        self.assertIn(('state',1,next(s for s in inputs[1].symbols if s.name=='state').index),providers)
        origins,joins=rp.edited_group_origins(inputs,aggregate,mapping,names)
        obj=rp.edited_prepare_object(aggregate,linked)
        obj['source_inputs']=tuple(dict(raw=e,compiler=e,symbol_correspondence=(tuple((s.index,s.index) for s in e.symbols),(),()),linked=linked,input_origins=o,input_path=n) for e,o,n in zip(inputs,origins,names))
        selected={75:dict(exports=['caller'],entries=dict(init=None,resume=None),kinds=dict(caller='function'))}
        result=rp.edited_module_records(75,{75:obj},selected,exports,{})
        self.assertEqual(result['module'].header.bss,32)
        self.assertEqual([j['row'] for j in result['joins']],[None,None])
        self.assertEqual([j['full'] for j in result['joins']],[('ov',75,16)]*2)
        self.assertEqual([j['original_symbol_index'] for j in result['joins']],[inputs[0].rels('.text')[0].sym.index]*2)
        self.assertEqual(exports.rows,['caller'])

    def test_nobits_allocation_map_padding_and_common_refuse(self):
        import dataclasses
        for fault in ('nonalloc','wrongkind','nonzerobase','invalidalign','tail-reserve','overlap','unknown-owner','foreign-zero','map-origin','aggregate-tail','aggregate-alignment','aggregate-alias','partial-zero-word','COMMON'):
            inputs,aggregate,linked,mapping,names=self.bss_fixture()
            if fault=='nonalloc':inputs[1].section('.bss')['flags']=0
            elif fault=='wrongkind':inputs[1].section('.bss')['type']=1
            elif fault=='nonzerobase':inputs[1].section('.bss')['addr']=4
            elif fault=='invalidalign':inputs[1].section('.bss')['align']=3
            elif fault=='partial-zero-word':inputs[1].section('.bss')['size']=31
            elif fault=='tail-reserve':inputs[1].section('.bss')['size']=48
            elif fault=='overlap':
                inputs[1].symbols.append(dataclasses.replace(next(s for s in inputs[1].symbols if s.name=='state'),name='alias'))
            elif fault=='unknown-owner':
                at=next(s for s in inputs[1].symbols if s.name=='state').index;inputs[1].symbols[at]=dataclasses.replace(inputs[1].symbols[at],size=0)
            elif fault=='foreign-zero':mapping.append(rp.MapInput('.bss','.bss',32,0,'foreign.o'))
            elif fault=='map-origin':mapping[-1]=dataclasses.replace(mapping[-1],addr=16)
            elif fault=='aggregate-tail':aggregate.section('.bss')['size']=48
            elif fault=='aggregate-alignment':aggregate.section('.bss')['align']=4
            elif fault=='aggregate-alias':aggregate.symbols.append(dataclasses.replace(next(s for s in aggregate.symbols if s.name=='state'),bind=LOCAL))
            else:inputs[1].symbols.append(rp.Symbol(99,'common',4,4,GLOBAL,OBJECT,rp.SHN_COMMON,'COMMON'))
            with self.subTest(fault=fault),self.assertRaises(rp.PackError):
                rp.edited_group_origins(inputs,aggregate,mapping,names)

    def test_original_correspondence_and_scoped_static_extent_cannot_be_forged(self):
        inputs,aggregate,linked,mapping,names=self.bss_fixture()
        raw=inputs[0]
        member=dict(raw=raw,compiler=raw,symbol_correspondence=(tuple((s.index,s.index) for s in raw.symbols),(),()))
        rel=raw.rels('.text')[0]
        self.assertEqual(rp.edited_original_record(member,'.text',0,rel),rel)
        member['symbol_correspondence']=(((rel.sym.index,0),),(),())
        with self.assertRaisesRegex(rp.PackError,'original compiler'):
            rp.edited_original_record(member,'.text',0,rel)
        image=self.elf('static',ObjBuilder().section('.text',bytes(16))
            .sym('helper',0,16,bind=LOCAL,type=FUNC,section='.text').build())
        symbol=next(s for s in image.symbols if s.name=='helper')
        member=dict(raw=image,symbol_correspondence=((),(),((symbol.index,'helper',0,16,'source'),)))
        self.assertEqual(len(rp.edited_static_function_joins([member],image,[{'.text':0}])),1)
        with self.assertRaisesRegex(rp.PackError,'scoped map'):
            rp.edited_static_function_joins([member],image,[{'.text':16}])

    def test_duplicate_and_external_abi_shadow_providers_refuse(self):
        inputs,aggregate,linked,mapping,names=self.bss_fixture()
        with self.assertRaisesRegex(rp.PackError,'duplicate internal'):
            rp.edited_group_providers(inputs+[inputs[1]],rp.OrtNames(['caller'],{}),['caller'])
        with self.assertRaisesRegex(rp.PackError,'conflicts with external ABI'):
            rp.edited_group_providers(inputs,rp.OrtNames(['caller','state'],{}),['caller'])

    def test_internal_reference_cannot_target_compiler_bss_padding(self):
        inputs,aggregate,linked,mapping,names=self.bss_fixture(addend=20)
        origins,_=rp.edited_group_origins(inputs,aggregate,mapping,names)
        obj=rp.edited_prepare_object(aggregate,linked)
        obj['source_inputs']=tuple(dict(raw=e,compiler=e,symbol_correspondence=(tuple((s.index,s.index) for s in e.symbols),(),()),linked=linked,input_origins=o,input_path=n) for e,o,n in zip(inputs,origins,names))
        selected={75:dict(exports=['caller'],entries=dict(init=None,resume=None),kinds=dict(caller='function'))}
        with self.assertRaisesRegex(rp.PackError,'out-of-object'):
            rp.edited_module_records(75,{75:obj},selected,rp.OrtNames(['caller'],{}),{})

    def test_original_abi_and_map_retained_masks_have_distinct_authority(self):
        def image(name,mask,gp=0x7ff0,flags=0x10000000):
            data=ObjBuilder().section('.reginfo',words(mask,0,0,0,0,gp)).build()
            elf=rp.Elf(name,data);payload=bytearray(data)
            struct.pack_into('>I',payload,36,flags)
            section=elf.section('.reginfo');at=rp.u32(data,32)+40*section['index']
            for offset,value in ((4,0x70000006),(8,2),(32,4)):struct.pack_into('>I',payload,at+offset,value)
            return rp.Elf(name,bytes(payload))
        first=image('a.o',1);second=image('b.o',2,flags=0x10000001)
        aggregate=image('group.o',1,0x7fef,0x10000001)
        mapping=[rp.MapInput('.reginfo','.reginfo',0,24,'a.o')]
        result=rp.edited_group_abi([first,second],aggregate,mapping,['a.o','b.o'])
        self.assertEqual(result['retained_inputs'],[0]);self.assertEqual(result['originals'][1]['reginfo'][0],2)
        for fault in ('nonfirst-gp','nonfirst-flags','gp-symbol','gp-section','gp-relocation','foreign-zero','wrong-map','wrong-mask'):
            inputs=[first,second];rows=list(mapping);output=aggregate
            if fault=='nonfirst-gp':inputs[1]=image('b.o',1<<28)
            elif fault=='nonfirst-flags':inputs[1]=image('b.o',2,flags=0x10000004)
            elif fault=='gp-symbol':
                inputs[1]=image('b.o',2);inputs[1].symbols.append(rp.Symbol(9,'_gp',0,0,GLOBAL,OBJECT,0,'UND'))
            elif fault=='gp-section':
                inputs[1]=image('b.o',2);inputs[1].section('.reginfo')['flags'] |= 0x10000000
            elif fault=='gp-relocation':
                inputs[1]=image('b.o',2);inputs[1].rels=lambda name:[rp.Rel(0,7,first.symbols[0])]
            elif fault=='foreign-zero':rows.append(rp.MapInput('.reginfo','.reginfo',0,0,'foreign.o'))
            elif fault=='wrong-map':rows=[rp.MapInput('.reginfo','.reginfo',0,24,'b.o')]
            else:output=image('group.o',3,0x7fef,0x10000001)
            with self.subTest(fault=fault),self.assertRaises(rp.PackError):
                rp.edited_group_abi(inputs,output,rows,['a.o','b.o'])

    def test_original_input_order_survives_linker_relocation_regrouping(self):
        first=self.elf('a.o',ObjBuilder().section('.text',words(jal()))
            .sym('first',0,4,type=FUNC,section='.text').rel('.text',0,R26,'first').build())
        second=self.elf('b.o',ObjBuilder().section('.text',words(jal()))
            .sym('caller',0,4,type=FUNC,section='.text').sym('first').rel('.text',0,R26,'first').build())
        def group(relocations):
            b=ObjBuilder().section('.text',words(jal(),jal())).sym('first',0,4,type=FUNC,section='.text')
            b.sym('caller',4,4,type=FUNC,section='.text')
            for offset in relocations:b.rel('.text',offset,R26,'first')
            return self.elf('group',b.build())
        raw,linked=group([4,0]),group([])
        origins,joins=rp.edited_group_origins([first,second],raw,
            [rp.MapInput('.text','.text',0,4,'a.o'),rp.MapInput('.text','.text',4,4,'b.o')],['a.o','b.o'])
        obj=rp.edited_prepare_object(raw,linked)
        obj['source_inputs']=tuple(dict(raw=e,compiler=e,symbol_correspondence=(tuple((s.index,s.index) for s in e.symbols),(),()),linked=linked,input_origins=o,input_path=n)
            for e,o,n in zip([first,second],origins,['a.c','b.c']))
        selected={75:dict(exports=['first','caller'],entries=dict(init=None,resume=None),
                          kinds=dict(first='function',caller='function'))}
        result=rp.edited_module_records(75,{75:obj},selected,rp.OrtNames(['first','caller'],{}),{})
        self.assertEqual([j['offset'] for j in result['joins']],[0,4])
        self.assertEqual([j['input'] for j in result['joins']],[0,1])


class EditedResidentCellTests(unittest.TestCase):
    def initialized_fixture(self, *, value=0, padding=0, prefix_value=0, prefix_relocation=None,
                            relocation_type=R32):
        def image(label, builder, section, flags):
            data = bytearray(builder.build())
            elf = rp.Elf(label, data)
            row = elf.section(section)
            struct.pack_into(">I", data, struct.unpack_from(">I", data, 32)[0] + row["index"] * 40 + 8, flags)
            return rp.Elf(label, bytes(data))

        def source(label, data):
            return image(label, ObjBuilder().section(".data", data)
                         .sym("cell", 0, 4, GLOBAL, OBJECT, ".data"), ".data", 3)

        original = source("original", words(value, padding, 0, 0))
        configured = source("configured", words(value))
        builder = ObjBuilder().section(".main", words(0, 0, prefix_value, 0x1020), addr=0x80001000)
        builder.sym("cell", 8, 4, GLOBAL, OBJECT, ".main")
        if prefix_relocation is not None:
            builder.rel(".main", prefix_relocation, relocation_type, "cell")
        prefix = image("prefix", builder, ".main", 7)
        item = rp.MapInput(".main", ".data", 0x80001008, 4, "build/src/main/provider.c.o")
        ctx = dict(elf=prefix, map=[item], holds={}, prefix_capture=SimpleNamespace(current=lambda: {}))
        return ctx, original, configured, item

    def fixture(self):
        import dataclasses
        original=rp.Elf('original',ObjBuilder().section('.bss',nobits=16)
            .sym('cell',8,4,GLOBAL,OBJECT,'.bss').build())
        configured=rp.Elf('configured',original.data)
        prefix=rp.Elf('prefix',ObjBuilder().section('.main_bss',nobits=64,addr=0x80001000)
            .sym('cell',8,4,GLOBAL,OBJECT,'.main_bss').build())
        item=rp.MapInput('.main_bss','.bss',0x80001000,16,'build/src/main/provider.c.o')
        context={'elf':prefix,'map':[item],'holds':{},'prefix_capture':SimpleNamespace(current=lambda:{})}
        return context,original,configured,item

    def test_vector_cached_cell_keeps_each_consumer_origin_cpp_and_original_index(self):
        import proof_provenance as pp
        import compile_recipe as batch
        import dataclasses
        context, original, configured, item = self.fixture()
        context['root'] = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            first = rp.Elf('first.o', ObjBuilder().section('.text', words(0))
                .sym('first', 0, 4, type=FUNC, section='.text').build())
            def caller(name):
                return rp.Elf(name+'.o', ObjBuilder().section('.text', words(lui(0), addiu(0)))
                    .sym(name, 0, 8, type=FUNC, section='.text').sym('cell', size=4, type=OBJECT)
                    .rel('.text', 0, HI16, 'cell').rel('.text', 4, LO16, 'cell').build())
            inputs = [first, caller('second'), caller('third')]
            def combined(rels):
                b = ObjBuilder().section('.text', words(0,lui(0),addiu(0),lui(0),addiu(0)))
                for name, value, size in [('first',0,4),('second',4,8),('third',12,8)]:
                    b.sym(name,value,size,type=FUNC,section='.text')
                b.sym('cell',size=4,type=OBJECT)
                if rels:
                    for offset,kind in [(4,HI16),(8,LO16),(12,HI16),(16,LO16)]: b.rel('.text',offset,kind,'cell')
                return rp.Elf('combined',b.build())
            raw, linked = combined(True), combined(False)
            mapping = [rp.MapInput('.text','.text',offset,image.size('.text'),str(image.path))
                       for offset,image in zip((0,4,12),inputs)]
            for image in (*inputs,raw,linked):
                image.section('.text')['align']=4
            origins,_ = rp.edited_group_origins(inputs,raw,mapping,[str(e.path) for e in inputs])
            bad = list(mapping); bad[1] = dataclasses.replace(bad[1],addr=8)
            with self.assertRaises(rp.PackError):
                rp.edited_group_origins(inputs,raw,bad,[str(e.path) for e in inputs])
            obj = rp.edited_prepare_object(raw,linked)
            members = []
            for i,(image,origin) in enumerate(zip(inputs,origins)):
                source=path/(str(i)+'.c'); source.write_text('extern unsigned short *cell;')
                cpp=source.with_suffix('.i'); cpp.write_bytes(source.read_bytes())
                member=dict(raw=image,compiler=image,linked=linked,bases=obj['bases'],input_origins=origin,
                    input_path=str(source),source_path=source,source_sha256=rp.edited_sha(source),
                    source_closure={},compiler_flags=['-32'],effective_cpp=(cpp.read_bytes(),cpp),
                    symbol_correspondence=(tuple((s.index,s.index) for s in image.symbols),(),()))
                def held(member=member, cpp=cpp, data=cpp.read_bytes()):
                    rp.edited_require(cpp.read_bytes()==data,'fixture CPP changed')
                member['capture_current']=held; members.append(member)
            obj['source_inputs']=tuple(members)
            observations=tuple((e,hashlib.sha256(e.data).hexdigest(),pp._static_parsed_surface(e))
                               for e in (original,configured,context['elf']))
            cell_type = ('pointer', ('primitive', ('short', 'unsigned')))
            witness=rp.EditedResidentCell('cell',0x80001008,original,configured,context,item,
                observations, (), lambda: ({}, cell_type), {}, rp._EDITED_CELL_SEAL, cell_type)
            context['cells']={'cell':witness}
            selected={66:dict(exports=['first','second','third'],entries=dict(init=None,resume=None),
                            kinds={name:'function' for name in ('first','second','third')})}
            exports=rp.OrtNames(['first','second','third','cell'],{})
            with (
                mock.patch.object(batch, 'source_dependencies', return_value={}),
                mock.patch.object(pp, 'resident_cell_declarations',
                                  wraps=pp.resident_cell_declarations) as declarations,
            ):
                result=rp.edited_module_records(66,{66:obj},selected,exports,context)
                self.assertEqual(declarations.call_count, 2)
                self.assertEqual([j['offset'] for j in result['joins']],[4,8,12,16])
                self.assertEqual([j['full'] for j in result['joins']],[('res',0x80001008)]*4)
                self.assertEqual([j['original_offset'] for j in result['joins']],[0,4,0,4])
                self.assertEqual(len(context['cells']['cell'].consumer_holds),2)
                hold=context['cells']['cell'].current
                hold()
                second=members[2]; cpp=second['effective_cpp'][1]; saved=cpp.read_bytes()
                cpp.write_bytes(saved+b' ')
                with self.assertRaises(rp.PackError):hold()
                cpp.write_bytes(saved); hold()
                origin=second['input_origins']; origin['.text']+=4
                with self.assertRaises(rp.PackError):hold()
                origin['.text']-=4; hold()
                original_hold=second['capture_current'];second['capture_current']=lambda:None
                with self.assertRaises(rp.PackError):hold()
                second['capture_current']=original_hold;hold()
                correspondence=second['symbol_correspondence'];second['symbol_correspondence']=((),(),())
                with self.assertRaises(rp.PackError):rp.edited_module_records(66,{66:obj},selected,exports,context)
                second['symbol_correspondence']=correspondence
                other_source = path / 'incompatible.c'
                other_source.write_text('extern void *cell;')
                other_cpp = other_source.with_suffix('.i')
                other_cpp.write_bytes(other_source.read_bytes())
                other = dict(second, source_path=other_source, source_sha256=rp.edited_sha(other_source),
                             effective_cpp=(other_cpp.read_bytes(), other_cpp))
                obj['source_inputs'] = (*members[:2], other)
                with self.assertRaisesRegex(rp.PackError, 'resident cell types differ'):
                    rp.edited_module_records(66, {66: obj}, selected, exports, context)
                obj['source_inputs'] = tuple(members)
                context['cells']['cell']=dataclasses.replace(context['cells']['cell'],address=0x8000100c)
                with self.assertRaises(rp.PackError):rp.edited_module_records(66,{66:obj},selected,exports,context)

    def test_fresh_pointer_cell_binds_matching_effective_aggregate_type(self):
        import compile_recipe as batch
        import proof_provenance as pp

        provider_type = b"typedef union { unsigned int words[2]; long long align; } Packet; "
        code = (
            ObjBuilder()
            .section(".text", words(lui(0), addiu(0)))
            .sym("read_cell", 0, 8, type=FUNC, section=".text")
            .sym("cell", size=4, type=OBJECT)
            .rel(".text", 0, HI16, "cell")
            .rel(".text", 4, LO16, "cell")
        )
        consumer = rp.Elf("consumer", code.build())
        flags = ("-32",)

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "consumer.c"
            cpp = source.with_suffix(".i")
            text = provider_type + b"extern Packet *cell;"
            for file in (source, cpp):
                file.write_bytes(text)
            member = dict(raw=consumer, compiler=consumer, linked=consumer, bases={},
                          source_path=source, source_sha256=rp.edited_sha(source),
                          source_closure={}, compiler_flags=flags, effective_cpp=(text, cpp),
                          capture_current=lambda: self.assertEqual(cpp.read_bytes(), text))
            incompatible = provider_type.replace(b"words[2]", b"words[3]")
            for owner_type, initialized in ((provider_type, False), (incompatible, False),
                                            (provider_type, True), (incompatible, True)):
                with self.subTest(owner=owner_type, initialized=initialized):
                    fixture = self.initialized_fixture if initialized else self.fixture
                    context, original, configured, item = fixture()
                    context.update(root=Path.cwd(), prefix_capture=mock.Mock(spec=pp.EditedPrefixCapture))
                    declaration = b"Packet *cell = 0;" if initialized else b"Packet *cell;"
                    capture = (original, configured, owner_type + declaration, flags,
                               lambda: {}, {"inputs": {}}, {})
                    with (
                        mock.patch.object(batch, "source_dependencies", return_value={}),
                        mock.patch.object(rp, "edited_resident_source_capture", return_value=capture),
                    ):
                        rel = consumer.rels(".text")[0]
                        if provider_type == owner_type:
                            self.assertEqual(rp.edited_resident_cell(context, "cell", member, ".text", rel, 0),
                                             (("res", 0x80001008), (item.insec, 0, 4, OBJECT)))
                            context["cells"]["cell"].current()
                        else:
                            with self.assertRaisesRegex(rp.PackError, "resident cell types differ"):
                                rp.edited_resident_cell(context, "cell", member, ".text", rel, 0)
                            self.assertFalse(context["cells"])

    def test_initialized_cell_requires_null_bytes_and_untouched_extent(self):
        for prefix_relocation in (None, 4):
            context, original, configured, item = self.initialized_fixture(prefix_relocation=prefix_relocation)
            self.assertEqual(rp.edited_cell_geometry(context, "cell", original, configured, item), 0x80001008)
        for changes, message in (
            (dict(value=1), "initialized cell is not null"),
            (dict(padding=1), "outside zero padding"),
            (dict(prefix_value=1), "initialized cell is not null"),
            (dict(prefix_relocation=8), "relocation touches"),
            (dict(prefix_relocation=4, relocation_type=rp.R_MIPS_64), "relocation touches"),
            (dict(prefix_relocation=0, relocation_type=0xff), "unknown relocation width"),
        ):
            with self.subTest(changes=changes), self.assertRaisesRegex(rp.PackError, message):
                context, original, configured, item = self.initialized_fixture(**changes)
                rp.edited_cell_geometry(context, "cell", original, configured, item)

    def test_cached_pointer_cell_requires_the_requested_name_and_provider(self):
        context, _, _, item = self.fixture()
        original = rp.Elf('original', ObjBuilder().section('.bss', nobits=16)
            .sym('first', 8, 4, GLOBAL, OBJECT, '.bss')
            .sym('second', 12, 4, GLOBAL, OBJECT, '.bss').build())
        configured = rp.Elf('configured', original.data)
        context['elf'] = rp.Elf('prefix', ObjBuilder().section('.main_bss', nobits=64, addr=0x80001000)
            .sym('first', 8, 4, GLOBAL, OBJECT, '.main_bss')
            .sym('second', 12, 4, GLOBAL, OBJECT, '.main_bss').build())
        compiler = rp.Elf('consumer', ObjBuilder().section('.text', words(lui(0), lui(0)))
            .sym('first', size=4, type=OBJECT).sym('second', size=4, type=OBJECT)
            .rel('.text', 0, HI16, 'first').rel('.text', 4, HI16, 'second').build())
        consumer = {'compiler': compiler}
        pointee = ('pointer', ('primitive', ('short', 'unsigned')))
        first, second = (
            rp.EditedResidentCell(name, address, original, configured, context, item, (), (),
                                  lambda: ({}, pointee), {}, rp._EDITED_CELL_SEAL, pointee,
                                  ((consumer, lambda: None),))
            for name, address in (('first', 0x80001008), ('second', 0x8000100c))
        )
        rel_first, rel_second = compiler.rels('.text')
        context['cells'] = {'first': first, 'second': second}
        for rel, witness in ((rel_first, first), (rel_second, second)):
            self.assertEqual(rp.edited_resident_cell(context, witness.name, consumer, '.text', rel, 0),
                             witness.current())
        with self.assertRaisesRegex(rp.PackError, 'witness identity differs: first'):
            rp.edited_resident_cell(dict(context), 'first', consumer, '.text', rel_first, 0)
        context['cells'] = {'first': second, 'second': first}
        with self.assertRaisesRegex(rp.PackError, 'witness identity differs: first'):
            rp.edited_resident_cell(context, 'first', consumer, '.text', rel_first, 0)
        with self.assertRaisesRegex(rp.PackError, 'witness identity differs: first'):
            rp.edited_check_provider_holds(context)

    def test_actual_sized_cell_and_unrelated_local_name(self):
        import dataclasses
        context,original,configured,item=self.fixture()
        self.assertEqual(rp.edited_cell_geometry(context,'cell',original,configured,item),0x80001008)
        symbol=next(s for s in context['elf'].symbols if s.name=='cell')
        context['elf'].symbols.append(dataclasses.replace(symbol,bind=LOCAL,value=48))
        self.assertEqual(rp.edited_cell_geometry(context,'cell',original,configured,item),0x80001008)
        with self.assertRaisesRegex(rp.PackError,'FUNCTION'):
            rp.edited_resident_function(context,'cell')

    def test_wrong_allocation_role_index_and_overlap_refuse(self):
        import dataclasses
        changes=('size','type','common','abs','local','raw-flags','prefix-flags','prefix-type',
                 'short-map','shift-map','asm-map','index','overlap','duplicate','source-overlap')
        for change in changes:
            context,original,configured,item=self.fixture()
            row=next(s for s in original.symbols if s.name=='cell')
            if change in ('size','type','common','abs','local','index'):
                fields={'size':{'size':0},'type':{'type':FUNC},'common':{'shndx':rp.SHN_COMMON},
                        'abs':{'shndx':rp.SHN_ABS},'local':{'bind':LOCAL},'index':{'index':row.index+1}}[change]
                original.symbols[original.symbols.index(row)]=dataclasses.replace(row,**fields)
            elif change=='raw-flags':original.section('.bss')['flags']=2
            elif change=='prefix-flags':context['elf'].section('.main_bss')['flags']=7
            elif change=='prefix-type':context['elf'].section('.main_bss')['type']=1
            elif change in ('short-map','shift-map','asm-map'):
                fields={'short-map':{'size':8},'shift-map':{'addr':item.addr+4},
                        'asm-map':{'file':'build/asm/data/proxy.bss.s.o'}}[change]
                item=dataclasses.replace(item,**fields);context['map']=[item]
            elif change=='overlap':context['map'].append(dataclasses.replace(item,file='build/src/main/other.c.o'))
            elif change=='duplicate':context['elf'].symbols.append(next(s for s in context['elf'].symbols if s.name=='cell'))
            else:original.symbols.append(dataclasses.replace(row,name='alias',value=8))
            with self.subTest(change=change), self.assertRaises(rp.PackError):
                rp.edited_cell_geometry(context,'cell',original,configured,item)

    def test_fullword_zero_addend_text_hilo_profile_is_closed(self):
        symbol=rp.Symbol(1,'cell',0,4,GLOBAL,OBJECT,0,'UND')
        for section,kind,addend in (('.data',HI16,0),('.text',R32,0),('.text',R26,0),
                                   ('.text',LO16,1),('.text',HI16,-1),('.text',LO16,4)):
            with self.subTest(section=section,kind=kind,addend=addend), self.assertRaisesRegex(rp.PackError,'only zero-addend'):
                rp.edited_resident_cell({},'cell',{},section,rp.Rel(0,kind,symbol),addend)

    def test_sealed_parsed_observations_and_context_are_live(self):
        import dataclasses
        import proof_provenance as pp
        context,original,configured,item=self.fixture()
        observations=tuple((e,hashlib.sha256(e.data).hexdigest(),pp._static_parsed_surface(e))
                           for e in (original,configured,context['elf']))
        state={'epoch':1}
        pointee = ('pointer', ('primitive', ('short', 'unsigned')))
        witness=rp.EditedResidentCell('cell',0x80001008,original,configured,context,item,
            observations, (), lambda: (dict(state), pointee), dict(state), rp._EDITED_CELL_SEAL, pointee)
        self.assertEqual(witness.current()[0],('res',0x80001008))
        with self.assertRaisesRegex(rp.PackError,'untrusted'):
            dataclasses.replace(witness,seal=object()).current()
        with self.assertRaisesRegex(rp.PackError,'address changed'):
            dataclasses.replace(witness,address=0x8000100C).current()
        with self.assertRaisesRegex(rp.PackError, 'capture context changed'):
            dataclasses.replace(witness, cell_type=('pointer', ('primitive', ('void',)))).current()
        row=next(s for s in original.symbols if s.name=='cell');at=original.symbols.index(row)
        original.symbols[at]=dataclasses.replace(row,index=row.index+1)
        with self.assertRaisesRegex(rp.PackError,'parsed observation'):
            witness.current()
        original.symbols[at]=row;self.assertEqual(witness.current()[0],('res',0x80001008))
        state['epoch']=2
        with self.assertRaisesRegex(rp.PackError,'capture context'):
            witness.current()


class CallbackWorldTests(unittest.TestCase):
    def test_real_guard_entry_routes_with_held_exports_before_raw_byte_equality(self):
        from types import SimpleNamespace
        from unittest import mock
        world,exports,raw,p1,p2=self.fixture()
        with mock.patch.object(rp,'validate_callback_data',return_value=2) as callback, p1:
            self.assertEqual(rp.validate_data_imports(world,exports,1,{},'actions',raw),2)
            callback.assert_called_once_with(world,exports,1,{},'actions',raw)
            rp.data_import_input.assert_not_called()

    def fixture(self):
        import proof_provenance as pp,link_overlay_module as lm
        from test_link_overlay_module import callback_fixture
        from test_proof_provenance import CallbackSourceTests
        from runlink.synth import ElfBuilder
        from unittest import mock
        from types import SimpleNamespace
        root=Path(__file__).resolve().parent.parent
        raw=rp.Elf(root/'build/original.o',callback_fixture())
        facts=pp.callback_data_facts(CallbackSourceTests.source.encode(),['-32'],root)
        cap=pp.CallbackCapture(raw,hashlib.sha256(raw.data).hexdigest(),pp._static_parsed_surface(raw),
            json.dumps(facts),root,(),lambda:True,pp._CALLBACK_SEAL)
        view=lm.callback_effective_input(raw,cap,root/'build/callback-test-effective.o')
        self.addCleanup((root/'build/callback-test-effective.o').unlink,missing_ok=True)
        provider=rp.Elf(root/'build/src/overlays/o001/provider.c.o',
            ElfBuilder().section('.text',bytes(8)).sym('test',0,4,1,2,'.text')
            .sym('update',4,4,1,2,'.text').build())
        view.callback_providers=[provider]
        body=bytearray(view.bytes_of('.data'));struct.pack_into('>I',body,4,0)
        cfg=rp.Elf('configured',ElfBuilder().section('.data',body).sym('rows',0,18,1,1,'.data').build())
        final=rp.Elf('final',ElfBuilder().section('.overlay_001',bytes(8)+body,addr=rp.OVERLAY_VMA)
            .sym('test',rp.OVERLAY_VMA,4,1,2,'.overlay_001')
            .sym('update',rp.OVERLAY_VMA+4,4,1,2,'.overlay_001')
            .sym('rows',rp.OVERLAY_VMA+8,18,1,1,'.overlay_001').build())
        item=rp.MapInput('.overlay_001','.text',rp.OVERLAY_VMA,8,'build/src/overlays/o001/provider.c.o')
        records={(8,2):{'full':('ov',1,0),'table':2,'op':rp.OP_LOCAL,'symbol_index':0},
                 (12,2):{'full':('ov',1,4),'table':2,'op':rp.OP_SYMBOL,'symbol_index':7}}
        by_name={}
        for s in final.symbols:by_name.setdefault(s.name,[]).append(s)
        world=SimpleNamespace(paths={'build':root/'build'},module_info={1:{'inputs':[item]}},
            elf=final,by_name=by_name,expected_cache=lambda ov:records,
            data_import_contexts=[],data_import_inputs={})
        definition=SimpleNamespace(signatures_json=json.dumps({'test':'s32(void)','update':'void(void)'}),
            current=lambda:True,held=())
        patches=mock.patch.multiple(rp,data_import_input=mock.Mock(return_value=(cfg,8)))
        providers=mock.patch.object(pp,'capture_callback_functions',return_value=definition)
        return world,SimpleNamespace(by_name={'update':7}),view,patches,providers

    def test_paired_late_identity_map_mutation_invalidates_inventory_and_restores_fresh(self):
        world,exports,raw,p1,p2=self.fixture()
        with p1,p2:
            self.assertEqual(rp.validate_callback_data(world,exports,1,{},'actions',raw),2)
            world._guarded_data_objects={1:[]}
            world._objects={'old':True};world._defs={'old':True}
            raw.data_local_identities['test']=(1,4)
            raw.callback_private_identities['test']=(1,4)
            with self.assertRaisesRegex(rp.PackError,'namespace changed'):
                rp.check_data_import_holds(world)
            self.assertIsNone(world._guarded_data_objects)
            self.assertIsNone(world._objects);self.assertIsNone(world._defs)
            raw.data_local_identities['test']=(1,0)
            raw.callback_private_identities['test']=(1,0)
            self.assertEqual(rp.validate_callback_data(world,exports,1,{},'actions',raw),2)

    def test_source_first_both_runtime_roles_and_missing_full_set_refusal(self):
        world,exports,raw,p1,p2=self.fixture()
        with p1,p2:
            self.assertEqual(rp.validate_callback_data(world,exports,1,{},'actions',raw),2)
            self.assertEqual(raw.callback_private_identities,{'test':(1,0)})
            # This removes the offset-zero pointer despite identical configured bytes.
            records=world.expected_cache(1);del records[(8,2)]
            with self.assertRaisesRegex(rp.PackError,'complete runtime set'):
                rp.validate_callback_data(world,exports,1,{},'actions',raw)

    def test_actual_final_type_value_size_and_map_are_required(self):
        import dataclasses
        for field,value in (('type',1),('value',rp.OVERLAY_VMA+4),('size',8)):
            with self.subTest(field=field):
                world,exports,raw,p1,p2=self.fixture()
                target=world.by_name['test'][0]
                world.by_name['test']=[dataclasses.replace(target,**{field:value})]
                with p1,p2,self.assertRaisesRegex(rp.PackError,'final definition'):
                    rp.validate_callback_data(world,exports,1,{},'actions',raw)
        world,exports,raw,p1,p2=self.fixture()
        world.module_info[1]['inputs'][0]=dataclasses.replace(world.module_info[1]['inputs'][0],addr=rp.OVERLAY_VMA+4)
        with p1,p2,self.assertRaisesRegex(rp.PackError,'geometry'):
            rp.validate_callback_data(world,exports,1,{},'actions',raw)


if __name__ == "__main__":
    unittest.main()
