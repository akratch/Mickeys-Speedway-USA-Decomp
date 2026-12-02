"""Resolve exports from the current overlay linker inputs."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
import hashlib
import re

import runlink_pack as rp
from proof_artifacts import run_owned


IMPLEMENTATION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
TEXT_BLOCK = re.compile(r'^        overlay_(\d{3})_TEXT_START = \.;\n(.*?)^        overlay_\1_TEXT_END = \.;',
                        re.MULTILINE | re.DOTALL)
SELECTOR = re.compile(r'build/(?:src|asm)/overlays/o\d{3}/[A-Za-z0-9_]+\.(?:c|s)\.o\(\.text\);')
LAYOUT_BLOCK = re.compile(
    r'^    (?P<output>\.overlay_(?P<number>[0-9]{3})(?P<bss>_bss)?) '
    r'(?(bss)\(NOLOAD\) :|0xF0000000 : AT\(overlay_(?P=number)_ROM_START\)) '
    r'SUBALIGN\((?P<alignment>[14])\)\n    \{\n(?P<body>.*?)^    \}\n', re.MULTILINE | re.DOTALL)
LAYOUT_INPUT = re.compile(
    r'(build/(?:src|asm|asm/data|assets)/overlays/o[0-9]{3}/[\w.-]+\.o)\((\.text|\.data|\.rodata|\.bss)\);')


def text_input_groups(script):
    """Ordered C text contributions before any remaining assembly input."""
    for match in TEXT_BLOCK.finditer(script):
        number = int(match[1])
        lines = match[2].splitlines()
        if not lines or lines.pop().strip() != '. = ALIGN(., 8);':
            continue
        paths = [line.strip().removesuffix('(.text);') for line in lines if SELECTOR.fullmatch(line.strip())]
        if len(paths) != len(lines) or len(paths) != len(set(paths)):
            continue
        source_prefix = []
        for name in paths:
            if not name.startswith(f'build/src/overlays/o{number:03d}/'):
                break
            source_prefix.append(name)
        if source_prefix:
            yield number, tuple(source_prefix)


@dataclass(frozen=True)
class OverlayExport:
    name: str
    module: int
    offset: int
    size: int
    input: str
    input_offset: int
    input_section: str = '.text'
    kind: int = rp.STT_FUNC

    def target(self):
        return ('ov', self.module, self.offset), (self.input_section, self.offset, self.size, self.kind)

    def verify_final(self, elf, mapping):
        outsec = f'.overlay_{self.module:03d}'
        if self.input_section == '.bss':
            outsec += '_bss'
        final = [symbol for symbol in elf.symbols if symbol.name == self.name and symbol.bind == rp.STB_GLOBAL
                 and symbol.shndx != rp.SHN_UNDEF]
        source = [row for row in mapping if row.file == self.input and row.outsec == outsec
                  and row.insec == self.input_section]
        address = rp.OVERLAY_VMA + self.offset
        rp.edited_require(len(final) == len(source) == 1
                          and (final[0].section, final[0].value, final[0].size, final[0].type)
                          == (outsec, address, self.size, self.kind)
                          and source[0].addr + self.input_offset == address
                          and 0 <= self.input_offset and self.input_offset + max(1, self.size) <= source[0].size,
                          'final compiled overlay provider differs: ' + self.name)


def capture(root, directory, script, objects, selected, exports, resident, holds, commands):
    """Build export homes and edited call providers from ordinary TEXT projections."""
    import link_overlay_module as linker

    def file_digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    helper = root / 'tools/edited_overlay_providers.py'
    rp.edited_require(helper.resolve() == Path(__file__).resolve() and file_digest(helper) == IMPLEMENTATION,
                      'loaded overlay provider helper changed')
    local = {symbol.name for obj in objects.values() for symbol in obj['raw'].symbols
             if symbol.bind == rp.STB_GLOBAL and symbol.shndx != rp.SHN_UNDEF}
    local.update(symbol.name for symbol in resident['elf'].symbols
                 if symbol.bind == rp.STB_GLOBAL and symbol.shndx != rp.SHN_UNDEF)
    wanted = {rel.sym.name for obj in objects.values() for member in obj.get('source_inputs', (obj,))
              for rel in member['raw'].rels('.text') if rel.sym.shndx == rp.SHN_UNDEF and rel.type == rp.R_MIPS_26
              and rel.sym.name in exports.by_name and rel.sym.name not in local}
    names = exports.by_name.keys() - local
    found = defaultdict(list)
    artifacts = {}
    for module, paths in text_input_groups(script):
        rp.edited_require(module not in selected, 'outside provider projection includes a selected module')
        images = [rp.Elf(root / name) for name in paths]
        chosen = [(image, symbol) for image in images for symbol in image.symbols
                  if symbol.name in names and symbol.bind == rp.STB_GLOBAL
                  and symbol.section == '.text' and symbol.type == rp.STT_FUNC and symbol.size > 0]
        if not chosen:
            continue
        for name, image in zip(paths, images):
            rp.edited_require(hashlib.sha256(image.data).hexdigest() == holds.get(name),
                              'outside provider input differs from the held projection')
        area = directory / f'outside-text-{module}'
        area.mkdir()
        group = linker.callback_text_group(images, area, root / 'tools/binutils/mips64-elf-ld', commands, root=root)
        artifacts.update({path: hashlib.sha256(payload).hexdigest()
                          for path, payload in group.callback_artifacts})
        for image, symbol in chosen:
            definitions = [entry for entry in group.symbols if entry.name == symbol.name and entry.bind == rp.STB_GLOBAL
                           and entry.section == '.text' and entry.type == rp.STT_FUNC]
            rp.edited_require(len(definitions) == 1 and definitions[0].size == symbol.size,
                              'outside provider lacks one actual linked function: ' + symbol.name)
            found[symbol.name].append(OverlayExport(symbol.name, module, definitions[0].value,
                                                      symbol.size, image.path.relative_to(root).as_posix(), symbol.value))
    rp.edited_require(all(len(rows) == 1 for rows in found.values()), 'registry export has competing overlay providers')
    functions = {name: rows[0] for name, rows in sorted(found.items())}
    imports = {name: function for name, function in functions.items() if name in wanted}
    return MappingProxyType(imports), MappingProxyType(functions), artifacts


def storage_layouts(script):
    """Read the Splat body and BSS commands, excluding runtime table sections."""
    groups = defaultdict(dict)
    for match in LAYOUT_BLOCK.finditer(script):
        module, bss = int(match['number']), bool(match['bss'])
        rp.edited_require(bss not in groups[module], f'duplicate overlay section for module {module}')
        groups[module][bss] = match
    for module, matches in groups.items():
        rp.edited_require(set(matches) == {False, True}, f'incomplete overlay layout for module {module}')
        selections = set()
        for match in matches.values():
            for line in match['body'].splitlines():
                line = line.strip()
                if not line.startswith('build/'):
                    continue
                selector = LAYOUT_INPUT.fullmatch(line)
                rp.edited_require(selector and f'/overlays/o{module:03d}/' in selector[1],
                                  f'unsupported overlay input for module {module}: ' + line)
                item = selector.groups()
                rp.edited_require(item not in selections, f'duplicate overlay input for module {module}')
                selections.add(item)
        yield module, matches, selections


def capture_storage(root, directory, script, names, holds, commands):
    """Locate DATA and BSS exports before the outside catalog is decoded."""
    results = {}
    artifacts = {}
    images = {}
    for module, matches, selectors in storage_layouts(script):
        candidates = []
        for name, section in sorted(selectors):
            if section == '.text' or name.startswith('build/assets/'):
                continue
            path = root / name
            if name not in images:
                raw = rp.Elf(path)
                rp.edited_require(hashlib.sha256(raw.data).hexdigest() == holds.get(name),
                                  'overlay storage input differs from the held projection')
                images[name] = raw
            raw = images[name]
            for symbol in raw.symbols:
                if (symbol.name in names and symbol.bind == rp.STB_GLOBAL and symbol.type == rp.STT_OBJECT
                        and symbol.section == section
                        and (symbol.size > 0 or (section == '.bss' and name.endswith('.s.o')))):
                    candidates.append((name, raw, symbol))
        if not candidates:
            continue
        label = f'.overlay_{module:03d}'
        body, bss = matches[False], matches[True]
        # ld -r needs an explicit BSS start to reproduce the ordinary link's dot.
        text = (f"SECTIONS {{\n{label} {rp.OVERLAY_VMA:#x} : SUBALIGN({body['alignment']}) {{\n{body['body']}}}\n"
                f"{label}_bss ADDR({label}) + SIZEOF({label}) (NOLOAD) : "
                f"SUBALIGN({bss['alignment']}) {{\n{bss['body']}}}\n"
                "/DISCARD/ : { *(.mdebug) *(.gptab.bss) *(.gptab.data) }\n}\n")
        for name, _section in selectors:
            rp.edited_require(name in holds, 'overlay storage layout names an unheld input: ' + name)
        area = directory / f'outside-storage-{module}'
        area.mkdir()
        link, output, mapfile = (area / name for name in ('storage.ld', 'storage.elf', 'storage.map'))
        link.write_text(text)
        command = ['tools/binutils/mips64-elf-ld', '-r', '-T', link.relative_to(root).as_posix(),
                   '-Map', mapfile.relative_to(root).as_posix(), '-o', output.relative_to(root).as_posix()]
        commands.append(command)
        process = run_owned(command, cwd=root, capture_output=True, text=True)
        rp.edited_require(process.returncode == 0, process.stderr.strip())
        linked = rp.Elf(output)
        mapping = mapfile.read_bytes()
        placements = rp.parse_map(mapfile, mapping)
        for name, raw, symbol in candidates:
            section = raw.section(symbol.section)
            span = max(1, symbol.size)
            bss = symbol.section == '.bss'
            outsec = label + ('_bss' if bss else '')
            kind = rp.SHT_NOBITS if bss else 1
            rp.edited_require(symbol.name not in results and section and section['type'] == kind
                              and section['flags'] & 6 == 2 and section['addr'] == 0
                              and 0 <= symbol.value and symbol.value + span <= section['size'],
                              'overlay export lacks unique allocated input storage: ' + symbol.name)
            out = linked.section(outsec)
            actual = [entry for entry in linked.symbols if entry.name == symbol.name and entry.bind == symbol.bind]
            homes = [item for item in placements if item.outsec == outsec and item.file == name
                     and item.insec == symbol.section]
            rp.edited_require(out and out['type'] == kind and len(actual) == len(homes) == 1
                              and (actual[0].section, actual[0].type, actual[0].size)
                              == (outsec, symbol.type, symbol.size)
                              and actual[0].value + out['addr'] == homes[0].addr + symbol.value
                              and symbol.value + span <= homes[0].size,
                              'linked overlay storage export differs: ' + symbol.name)
            results[symbol.name] = OverlayExport(symbol.name, module, out['addr'] + actual[0].value - rp.OVERLAY_VMA,
                                                symbol.size, name, symbol.value, symbol.section, symbol.type)
        artifacts.update({path: hashlib.sha256(data).hexdigest()
                          for path, data in ((link, text.encode()), (output, linked.data), (mapfile, mapping))})
    return MappingProxyType(results), artifacts


def resolve_import(provider, symbol, member, section, rel, addend):
    from resident_array_proof import EditedResidentArray, edited_resident_object

    compiled = provider.get('overlay_functions', {}).get(symbol.name)
    if compiled is not None:
        rp.edited_require(isinstance(compiled, OverlayExport) and compiled.name == symbol.name
                          and compiled.kind == rp.STT_FUNC and compiled.input_section == '.text'
                          and rel.type == rp.R_MIPS_26 and addend == 0,
                          'unsupported operand for a compiled overlay function')
        base, target = compiled.target()
    else:
        candidates = [item for item in provider['elf'].symbols if item.name == symbol.name
                      and item.bind == rp.STB_GLOBAL and item.shndx != rp.SHN_UNDEF]
        if rel.type != rp.R_MIPS_26 and len(candidates) == 1 and candidates[0].type == rp.STT_OBJECT:
            base, target = edited_resident_object(provider, symbol.name, member, section, rel, addend)
            array = provider.get('arrays', {}).get((symbol.name, id(member)))
            if isinstance(array, EditedResidentArray) and addend == target[2]:
                # The witnessed compiler operand materializes the loop's end address.
                return base, target, target[0], target[1] + addend
        else:
            base, target = rp.edited_resident_function(provider, symbol.name)
    kind, offset = rp.edited_object_operand(target, addend)
    return base, target, kind, offset
