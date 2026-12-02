"""Measure IDO static objects without modifying a link input."""

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re

import proof_provenance as pp
import runlink_pack as rp


STORAGE = ('.data', '.bss')
PROBE_PREFIX = 'mickey_static_extent_'
_SEAL = object()
IMPLEMENTATION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def anchor_metadata(elf, reader):
    """Join each compiler storage offset to its declared scope."""
    debug = [section for section in reader._sections(elf.data) if section[-1] == '.mdebug']
    rp.edited_require(len(debug) == 1, 'static extent proof needs one compiler debug table')
    anchors = {section: {} for section in STORAGE}
    storage_sections = {reader.SC_DATA: '.data', reader.SC_BSS: '.bss'}
    scopes = {}
    names = set()
    for rows in reader._debug_files(elf.data, debug[0]):
        if not any(kind == reader.ST_STATIC and storage in storage_sections for _, _, kind, storage in rows):
            continue
        stack = []
        for name, offset, kind, storage in rows:
            if kind == reader.ST_STATIC and storage in storage_sections:
                rp.edited_require(name not in names and re.fullmatch(r'[A-Za-z_]\w*', name)
                                  and len(stack) in (1, 2) and stack[0][0] == reader.ST_FILE,
                                  'ambiguous compiler static name or scope: ' + name)
                if len(stack) == 2:
                    procedure, function = stack[1]
                    rp.edited_require(procedure in (reader.ST_PROC, reader.ST_STATIC_PROC),
                                      'static extent requires a declaration in the function body: ' + name)
                    scopes[name] = function
                names.add(name)
                anchors[storage_sections[storage]][name] = offset
            if storage == reader.SC_TEXT:
                if kind in (reader.ST_FILE, reader.ST_PROC, reader.ST_STATIC_PROC, reader.ST_BLOCK):
                    stack.append((kind, name))
                elif kind == reader.ST_END:
                    rp.edited_require(stack and stack[-1][1] == name, 'ambiguous compiler static scope')
                    stack.pop()
        rp.edited_require(not stack, 'unclosed compiler static scope')
    return anchors, scopes


def scoped_probe_source(cpp, scope_by_name, root):
    """Declare each probe in the lexical scope where sizeof can name the static."""
    ca, parser, inputs, lexical_identity = pp._effective_parser(root)
    import candidate_context as lexical

    text = cpp.decode('utf-8')
    # Blank the CPP line controls so AST line numbers index the effective source.
    physical = re.sub(r'(?m)^[ \t]*#[ \t]*(?:line[ \t]+)?[0-9]+[^\n]*',
                      lambda match: ' ' * len(match[0]), text)
    try:
        tree = parser.CParser().parse(physical)
    except Exception as error:
        raise rp.PackError('static extent source scopes cannot be parsed') from error
    edits = {}
    measured = set()
    for function in tree.ext:
        if not isinstance(function, ca.FuncDef) or function.decl.name not in scope_by_name.values():
            continue
        wanted = {name for name, owner in scope_by_name.items() if owner == function.decl.name}
        statements = function.body.block_items or []
        first = next((node for node in statements if not isinstance(node, (ca.Decl, ca.Typedef))), None)
        declarations = [node for node in statements if isinstance(node, ca.Decl) and node.name in wanted]
        rp.edited_require(first is not None and first.coord and {node.name for node in declarations} == wanted
                          and len(declarations) == len(wanted)
                          and all(node.storage == ['static'] and node.coord.line < first.coord.line
                                  for node in declarations),
                          'static extent requires distinct declarations before statements')
        line = first.coord.line - 1
        physical_line = physical.splitlines()[line]
        rp.edited_require(line not in edits and not physical_line[:first.coord.column - 1].strip(),
                          'static extent requires a separate line for the first statement')
        edits[line] = ''.join(f'    extern unsigned char {PROBE_PREFIX}{name}[sizeof({name})];\n'
                              for name in sorted(wanted))
        measured.update(wanted)
    rp.edited_require(measured == set(scope_by_name), 'compiler static scope lacks an effective C declaration')
    rp.edited_require(pp.literal_profile_inputs(root) == inputs and lexical.identity() == lexical_identity,
                      'loaded static extent parser changed')
    lines = text.splitlines(keepends=True)
    for index, declarations in sorted(edits.items(), reverse=True):
        lines.insert(index, declarations)
    return ''.join(lines).encode('utf-8')


def probe_source(cpp, anchors, scopes, root):
    """Use already expanded C so a trailing macro cannot redirect a name."""
    names = sorted(name for section in STORAGE for name in anchors[section])
    rp.edited_require(bool(names), 'empty static probe')
    rp.edited_require(re.search(rb'\b' + PROBE_PREFIX.encode('ascii'), cpp) is None,
                      'effective source uses the reserved static probe prefix')
    if scopes:
        cpp = scoped_probe_source(cpp, scopes, root)
    # IDO completes each tentative file definition from its scoped extern.
    declarations = ''.join(f'unsigned char {PROBE_PREFIX}{name}[{"" if name in scopes else f"sizeof({name})"}];\n'
                           for name in names)
    return cpp + b'\n' + declarations.encode('ascii')


@dataclass(frozen=True)
class StaticExtent:
    name: str
    section: str
    offset: int
    size: int
    scope: str | None = None


@dataclass(frozen=True, eq=False)
class StaticExtentWitness:
    raw: rp.Elf
    linked: rp.Elf
    raw_surface: str
    linked_surface: str
    extents: tuple[StaticExtent, ...]
    seal: object

    def exact_anchor(self, raw, linked, section, offset, reference_offset=None):
        rp.edited_require(self.seal is _SEAL and raw is self.raw and linked is self.linked,
                          'untrusted static extent observation')
        rp.edited_require(pp._static_parsed_surface(raw) == self.raw_surface
                          and pp._static_parsed_surface(linked) == self.linked_surface,
                          'static extent observation changed')
        choices = [extent for extent in self.extents if (extent.section, extent.offset) == (section, offset)]
        rp.edited_require(len(choices) == 1, 'static extent operand lacks one exact source anchor')
        extent, = choices
        if extent.scope is not None:
            homes = [s for s in raw.symbols if s.section == '.text' and s.type == rp.STT_FUNC
                     and reference_offset is not None and s.value <= reference_offset < s.value + s.size]
            rp.edited_require(len(homes) == 1 and homes[0].name == extent.scope,
                              'static extent operand is outside its compiler procedure')
        return extent


def symbol_key(symbol):
    # An appended probe may introduce or grow the BSS section symbol.
    size = 0 if symbol.type == rp.STT_SECTION and symbol.section == '.bss' else symbol.size
    return symbol.name, symbol.section, symbol.bind, symbol.type, symbol.value, size


def validate_probe(compiler, prepared, linked, probe, reader):
    """Require unchanged code and actual per-object sizeof results at the same anchors."""
    anchors, scopes = anchor_metadata(compiler, reader)
    rp.edited_check_sections(compiler)
    rp.edited_check_sections(probe)
    rp.edited_require(anchor_metadata(probe, reader) == (anchors, scopes),
                      'static extent probe moved a compiler anchor')
    rp.edited_require(compiler.data[:24] == probe.data[:24] and compiler.data[36:40] == probe.data[36:40],
                      'static extent probe changed the compiler ABI')
    for section in (*rp.EDITED_SECTIONS, *rp.EDITED_ABI, '.options'):
        ignored = {'index', 'offset', 'size'} if section == '.bss' else {'index', 'offset'}
        before, after = ({k: v for k, v in (image.section(section) or {}).items() if k not in ignored}
                         for image in (compiler, probe))
        rp.edited_require((before == after or (section == '.bss' and not before))
                          and compiler.bytes_of(section) == probe.bytes_of(section),
                          'static extent probe changed allocated bytes or section attributes: ' + section)
    for section in rp.EDITED_SECTIONS:
        roles = [[(rel.offset, rel.type, symbol_key(rel.sym)) for rel in image.rels(section)]
                 for image in (compiler, probe)]
        rp.edited_require(roles[0] == roles[1], 'static extent probe changed relocation identity: ' + section)
    names = {PROBE_PREFIX + name: name for section in STORAGE for name in anchors[section]}
    original = [symbol_key(symbol) for symbol in compiler.symbols]
    forwarded = []
    sizes = {}
    cells = []
    for symbol in probe.symbols:
        name = names.get(symbol.name)
        if name is None:
            if symbol.type != rp.STT_SECTION or symbol.section != '.bss' or compiler.section('.bss'):
                forwarded.append(symbol_key(symbol))
            continue
        rp.edited_require(name not in sizes and symbol.type == rp.STT_OBJECT and symbol.bind == rp.STB_GLOBAL
                          and symbol.section == '.bss' and 0 <= symbol.value < symbol.value + symbol.size
                          <= probe.size('.bss'), 'static extent probe lacks a unique sized compiler object: ' + name)
        sizes[name] = symbol.size
        cells.append((symbol.value, symbol.size))
    rp.edited_require(original == forwarded and set(sizes) == set(names.values()),
                      'static extent probe changed existing definitions or omitted a measurement')
    extents = []
    bss_end = 0
    for section in STORAGE:
        if not anchors[section] and section != '.bss':
            continue
        size = compiler.size(section)
        rp.edited_require(size == prepared.size(section) == linked.size(section),
                          'static extent allocation changed across ordinary link: ' + section)
        if not size:
            continue
        rows = []
        for symbol in prepared.symbols:
            if symbol.section != section or symbol.type in (rp.STT_SECTION, rp.STT_FILE):
                continue
            static_offset = anchors[section].get(symbol.name)
            if static_offset is not None:
                rp.edited_require((symbol.bind, symbol.type, symbol.value, symbol.size)
                                  == (rp.STB_LOCAL, rp.STT_OBJECT, static_offset, 0),
                                  'static extent differs from its prepared LOCAL anchor: ' + symbol.name)
                extent = StaticExtent(symbol.name, section, static_offset, sizes[symbol.name])
                extents.append(extent)
            else:
                rp.edited_require(symbol.type == rp.STT_OBJECT and symbol.size > 0,
                                  'storage allocation contains an unknown owner: ' + symbol.name)
                extent = StaticExtent(symbol.name, section, symbol.value, symbol.size)
            rows.append(extent)
            matches = [other for other in linked.symbols if other.section == section and other.name == symbol.name]
            rp.edited_require(len(matches) == 1 and symbol_key(matches[0]) == symbol_key(symbol),
                              'static extent lacks an ordinary linked definition: ' + symbol.name)
        definitions = [symbol.name for symbol in linked.symbols if symbol.section == section
                       and symbol.type not in (rp.STT_SECTION, rp.STT_FILE)]
        rp.edited_require(sorted(definitions) == sorted(row.name for row in rows),
                          'ordinary link introduced storage without a source definition')
        for name, offset in anchors[section].items():
            if name in scopes:
                rp.edited_require(name not in definitions, 'scoped static conflicts with a prepared definition: ' + name)
                extent = StaticExtent(name, section, offset, sizes[name], scopes[name])
                rows.append(extent)
                extents.append(extent)
        end = 0
        for row in sorted(rows, key=lambda row: row.offset):
            rp.edited_require(end <= row.offset < row.offset + row.size <= size,
                              'static extent overlaps or escapes compiler allocation: ' + row.name)
            end = row.offset + row.size
        if section == '.bss':
            bss_end = end
        alignment = compiler.section(section)['align']
        rp.edited_require(end + (-end % alignment) == size,
                          'static storage leaves an unexplained section suffix: ' + section)
    rp.edited_require({(row.section, row.name) for row in extents}
                      == {(section, name) for section, entries in anchors.items() for name in entries},
                      'prepared symbols lost a compiler static anchor')
    # Probes can start in former compiler tail padding. They cannot overlap
    # a real object or each other, and their allocation is never linked.
    for offset, size in sorted(cells):
        rp.edited_require(offset >= bss_end, 'static probe overlaps a real object or another probe')
        bss_end = offset + size
    return StaticExtentWitness(prepared, linked, pp._static_parsed_surface(prepared),
                               pp._static_parsed_surface(linked), tuple(extents), _SEAL)
