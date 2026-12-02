"""Source and provider proofs for bounded resident array reads.

Keep the complete allocation separate from an element addend. Audit receipts
cannot reconstruct a witness or replace the captured source/compiler inputs.
"""

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass, field

import proof_provenance as pp
from proof_provenance import (
    MetadataProofError,
    _effective_parser,
    literal_profile_inputs,
)
from runlink_pack import (
    EditedResidentCell,
    Elf,
    R_MIPS_64,
    R_MIPS_HI16,
    R_MIPS_LO16,
    SHN_UNDEF,
    SHN_ABS,
    SHN_COMMON,
    STB_GLOBAL,
    STT_OBJECT,
    TYPE_NAMES,
    SHT_NOBITS,
    edited_require,
    edited_sha,
    edited_resident_source_capture,
    edited_original_record,
    edited_resident_cell,
)

_LOADED = hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()


def _loaded_current():
    if pp.sha256_file(pathlib.Path(__file__)) != _LOADED:
        raise MetadataProofError("resident array proof implementation changed")


# Whole instruction words conservatively cover the static halfword fields.
_EDITED_CELL_RELOCATION_WIDTHS = {
    0: 0,  # NONE
    **dict.fromkeys(TYPE_NAMES, 4),
    1: 4,  # 16
    3: 4,  # REL32
    7: 4,  # GPREL16
    8: 4,  # LITERAL
    9: 4,  # GOT16
    10: 4,  # PC16
    11: 4,  # CALL16
    12: 4,  # GPREL32
    R_MIPS_64: 8,
}


def check_null_cell_bytes(elf, section, offset, *, relocation_base=0):
    edited_require(elf.bytes_of(section)[offset:offset+4] == bytes(4),
                   'resident initialized cell is not null')
    start = offset + relocation_base
    for rel in elf.rels(section):
        width = _EDITED_CELL_RELOCATION_WIDTHS.get(rel.type)
        edited_require(width is not None, 'unknown relocation width in resident cell section')
        edited_require(not (width and rel.offset < start+4 and start < rel.offset+width),
                       'relocation touches resident initialized cell')


@dataclass(frozen=True)
class IndexedArrayReads:
    function: str
    count: int


@dataclass(frozen=True)
class CountedArrayAccess:
    function: str


def counted_array_access(ca, uses, parents, bound, declaration_words, require):
    """Check that every use indexes the array in one complete counted loop."""
    def tree(node):
        yield node
        for _, child in node.children():
            yield from tree(child)

    def is_index(node, name):
        return isinstance(node, ca.ID) and node.name == name

    def expressions(node):
        return node.exprs if isinstance(node, ca.ExprList) else [node]

    require(bound is not None and uses, 'counted array requires a complete bound and a use')
    owners = set()
    for use in uses:
        access = parents.get(id(use))
        require(isinstance(access, ca.ArrayRef) and access.name is use
                and isinstance(access.subscript, ca.ID), 'counted array use is not a direct subscript')
        index = access.subscript.name
        node = parents.get(id(access))
        while node is not None:
            if (isinstance(node, ca.For) and isinstance(node.cond, ca.BinaryOp)
                    and is_index(node.cond.left, index)):
                break
            node = parents.get(id(node))
        require(node is not None and node.cond.op == '<'
                and isinstance(node.cond.right, ca.Constant)
                and node.cond.right.type == 'int'
                and re.fullmatch(r'[1-9][0-9]*|0[xX][0-9a-fA-F]+', node.cond.right.value)
                and int(node.cond.right.value, 0) == bound, 'counted array loop does not use its bound')
        loop = node
        require(any(item is access for item in tree(loop.stmt)),
                'counted array subscript is outside the loop body')
        starts = [expr for expr in expressions(loop.init)
                  if isinstance(expr, ca.Assignment) and expr.op == '='
                  and is_index(expr.lvalue, index) and isinstance(expr.rvalue, ca.Constant)
                  and expr.rvalue.type == 'int' and expr.rvalue.value == '0']
        increments = [expr for expr in expressions(loop.next)
                      if isinstance(expr, ca.UnaryOp) and expr.op in ('p++', '++')
                      and is_index(expr.expr, index)]
        require(len(starts) == len(increments) == 1, 'counted array induction is not zero-based')
        for other in [loop.stmt, *(expr for expr in expressions(loop.init) if expr not in starts),
                      *(expr for expr in expressions(loop.next) if expr not in increments)]:
            for item in tree(other):
                require(not (isinstance(item, (ca.Case, ca.Default))
                             or isinstance(item, ca.Assignment) and is_index(item.lvalue, index)
                             or isinstance(item, ca.UnaryOp) and item.op in ('&', '++', 'p++', '--', 'p--')
                             and is_index(item.expr, index)), 'counted array index is modified or escapes')
        function = parents.get(id(loop))
        while function is not None and not isinstance(function, ca.FuncDef):
            function = parents.get(id(function))
        require(function is not None, 'counted array loop lacks its function')
        scope = list(tree(function))
        declarations = [item for item in scope if isinstance(item, ca.Decl) and item.name == index]
        require(len(declarations) == 1 and declarations[0] in function.body.block_items
                and not any(isinstance(item, ca.Goto)
                            or isinstance(item, ca.UnaryOp) and item.op == '&' and is_index(item.expr, index)
                            for item in scope)
                and sorted(declaration_words(declarations[0].type)) in (
                    ['int'], ['long'], ['int', 'long'], ['signed'], ['int', 'signed'],
                    ['long', 'signed'], ['int', 'long', 'signed']),
                'counted array requires an unshadowed signed local index')
        owners.add((id(loop), function.decl.name))
    require(len(owners) == 1, 'counted array uses more than one loop')
    (_, function), = owners
    return CountedArrayAccess(function)


def parameter_index_reads(ca, uses, parents, declaration_words, require):
    """Recognize evaluated pointer-array reads with one signed parameter index."""
    keys = set()
    for use in uses:
        array = parents.get(id(use))
        require(isinstance(array, ca.ArrayRef) and array.name is use and isinstance(array.subscript, ca.ID),
                'not a direct parameter subscript')
        assignment = parents.get(id(array))
        require(isinstance(assignment, ca.Assignment) and assignment.op == '='
                and assignment.rvalue is array and isinstance(assignment.lvalue, ca.ID)
                and isinstance(parents.get(id(assignment)), ca.Compound), 'not an evaluated indexed pointer read')
        function = parents.get(id(assignment))
        while function is not None and not isinstance(function, ca.FuncDef):
            function = parents.get(id(function))
        require(function is not None and function.decl.type.args is not None,
                'indexed read lacks a prototype parameter')
        index = array.subscript.name
        parameters = [p for p in function.decl.type.args.params
                      if isinstance(p, ca.Decl) and p.name == index]
        require(len(parameters) == 1, 'indexed read lacks one parameter declaration')
        parameter, = parameters
        words = sorted(declaration_words(parameter.type))
        require(words in (['int'], ['long'], ['int', 'long'], ['signed'], ['int', 'signed'],
                          ['long', 'signed'], ['int', 'long', 'signed']),
                'indexed read requires a signed o32 parameter')
        body = [function.body]
        while body:
            node = body.pop()
            require(not isinstance(node, ca.Decl) or node.name != index, 'array index parameter is shadowed')
            body.extend(child for _name, child in node.children())
        keys.add((function.decl.name, index))
    require(len(keys) == 1, 'indexed reads do not share a source function and parameter')
    (function, _index), = keys
    return IndexedArrayReads(function, len(uses))


def resident_array_source(cpp, flags, root, name, *, definition):
    """Prove the o32 element type, C bound and one supported read."""
    _loaded_current()
    import candidate_context as lexical

    def require(ok, message):
        if not ok:
            raise MetadataProofError("resident array: " + message)

    require(
        "-32" in flags and not any(x in flags for x in ("-64", "-n32", "-n64")),
        "requires actual o32 flags",
    )
    ca, parser, before, identity = _effective_parser(root)
    require(len(cpp) <= lexical.MAX_SOURCE_BYTES, "CPP exceeds source bound")
    try:
        tree = parser.CParser().parse(cpp.decode("utf-8"))
    except Exception as error:
        raise MetadataProofError("resident array: invalid effective C") from error
    nodes, parents = [], {}

    def walk(node):
        nodes.append(node)
        for _, child in node.children():
            parents[id(child)] = node
            walk(child)

    walk(tree)
    for node in nodes:
        if not isinstance(node, ca.Pragma):
            continue
        alias = re.fullmatch(r"weak\s+([A-Za-z_]\w*)\s*=\s*([A-Za-z_]\w*)", node.string)
        require(
            not definition and node in tree.ext and alias is not None and name not in alias.groups(),
            "unsupported or array-affecting pragma",
        )
    typedefs = {}
    for node in tree.ext:
        if isinstance(node, ca.Typedef):
            typedefs.setdefault(node.name, []).append(node.type)

    def declaration_words(node):
        seen = set()
        while True:
            require(
                isinstance(node, ca.TypeDecl)
                and not node.quals
                and not getattr(node, "align", None)
                and isinstance(node.type, ca.IdentifierType),
                "unsupported array element declaration",
            )
            words = node.type.names
            if len(words) != 1 or words[0] not in typedefs:
                break
            alias = words[0]
            require(alias not in seen and len(typedefs[alias]) == 1, "ambiguous element typedef")
            seen.add(alias)
            node = typedefs[alias][0]
        return words

    def element_type(node):
        signature = pp.o32_type_signature(ca, typedefs, node)
        if signature == ("pointer", ("primitive", ("void",))):
            return "void *"
        if signature == ("primitive", ("long", "unsigned")):
            return "unsigned long"
        if signature[0] in ("Struct", "Union") or signature == ("pointer", ("primitive", ("char", "unsigned"))):
            return signature
        raise MetadataProofError("resident array: unsupported element type")

    declarations = [n for n in nodes if isinstance(n, ca.Decl) and n.name == name]
    require(declarations, "missing declaration: " + name)
    bounds, elements = [], set()
    for row in declarations:
        require(
            row in tree.ext
            and not row.quals
            and not row.funcspec
            and not row.bitsize
            and not getattr(row, "align", None)
            and row.init is None
            and row.storage in ([], ["extern"]),
            "non-file-scope/plain declaration",
        )
        array = row.type
        require(
            isinstance(array, ca.ArrayDecl) and not array.dim_quals,
            "not a plain one-dimensional array",
        )
        elements.add(element_type(array.type))
        bound = None
        if array.dim is not None:
            require(
                isinstance(array.dim, ca.Constant)
                and array.dim.type == "int"
                and re.fullmatch(r"(?:[1-9][0-9]*|0[xX][0-9a-fA-F]+)", array.dim.value),
                "bound is not a positive integer literal",
            )
            bound = int(
                array.dim.value, 16 if array.dim.value.lower().startswith("0x") else 10
            )
            require(0 < bound <= 0x1FFFFFFF, "bound exceeds o32 allocation range")
        require(row.storage or bound is not None, "incomplete definition")
        bounds.append(bound)
    complete = {b for b in bounds if b is not None}
    require(len(complete) <= 1, "conflicting complete bounds")
    require(len(elements) == 1, "conflicting element types")
    element, = elements
    require(
        sum(not row.storage for row in declarations) == int(definition),
        "definition count differs",
    )
    uses = [n for n in nodes if isinstance(n, ca.ID) and n.name == name]
    if definition:
        require(not uses, "provider uses its array")
        result = (next(iter(complete)), element, None)
    else:
        require(
            all(row.storage == ["extern"] for row in declarations),
            "consumer is not external",
        )
        if isinstance(element, tuple):
            bound = next(iter(complete), None)
            fact = counted_array_access(ca, uses, parents, bound, declaration_words, require)
            require(before == literal_profile_inputs(root) and lexical.identity() == identity, "loaded parser changed")
            return bound, element, fact
        if element == "void *" and uses and all(
            isinstance(parents.get(id(use)), ca.ArrayRef) and
            isinstance(parents[id(use)].subscript, ca.ID) for use in uses
        ):
            indexed = parameter_index_reads(ca, uses, parents, declaration_words, require)
            result = (next(iter(complete), None), element, indexed)
            require(before == literal_profile_inputs(root) and lexical.identity() == identity, "loaded parser changed")
            return result
        require(len(uses) == 1, "consumer requires one unique array use")
        use = uses[0]
        array = parents.get(id(use))
        require(
            isinstance(array, ca.ArrayRef)
            and array.name is use
            and isinstance(array.subscript, ca.Constant)
            and array.subscript.type == "int"
            and re.fullmatch(
                r"(?:0|[1-9][0-9]*|0[xX][0-9a-fA-F]+)", array.subscript.value
            ),
            "use is not a static direct subscript",
        )
        index = int(
            array.subscript.value,
            16 if array.subscript.value.lower().startswith("0x") else 10,
        )
        if element == "void *":
            assignment = parents.get(id(array))
            block = parents.get(id(assignment))
            function = parents.get(id(block))
            require(
                isinstance(assignment, ca.Assignment) and assignment.op == "="
                and assignment.rvalue is array and isinstance(block, ca.Compound)
                and isinstance(function, ca.FuncDef) and function.body is block,
                "read is not a direct evaluated function-body RHS",
            )
        else:
            mask = parents.get(id(array))
            require(
                isinstance(mask, ca.BinaryOp) and mask.op == "&" and mask.left is array
                and isinstance(mask.right, ca.Constant) and mask.right.type == "int"
                and re.fullmatch(r"[1-9][0-9]*|0[xX][0-9a-fA-F]+", mask.right.value)
                and 0 < int(mask.right.value, 0) <= 0xFFFFFFFF,
                "word read is not a literal bitmask",
            )
            condition = mask
            test = parents.get(id(condition))
            if (isinstance(test, ca.BinaryOp) and test.op == "!=" and test.left is condition
                    and isinstance(test.right, ca.Constant) and test.right.type == "int"
                    and test.right.value == "0"):
                condition, test = test, parents.get(id(test))
            if isinstance(test, ca.BinaryOp) and test.op == "&&" and test.left is condition:
                condition, test = test, parents.get(id(test))
            require(isinstance(test, ca.If) and test.cond is condition, "word read is not in an if test")
            function = parents.get(id(test))
            while function is not None and not isinstance(function, ca.FuncDef):
                function = parents.get(id(function))
        require(function in tree.ext, "read is not in a file-scope function")
        bound = next(iter(complete), None)
        require(bound is None or index < bound, "index exceeds declared bound")
        result = (bound, element, (function.decl.name, index))
    require(
        before == literal_profile_inputs(root) and lexical.identity() == identity,
        "loaded parser changed",
    )
    return result


def resident_array_pair(compiler, prepared, name, fact, count, *, size=None, original_record=None):
    """Join the proved C access to its untouched compiler relocation pairs."""
    _loaded_current()
    import runlink_pack as rp

    def require(ok, message):
        if not ok:
            raise MetadataProofError("resident array: " + message)

    indexed = isinstance(fact, IndexedArrayReads)
    counted = isinstance(fact, CountedArrayAccess)
    function, index = (fact.function, 0) if indexed or counted else fact
    reads = 2 if counted else fact.count if indexed else 1
    require(type(count) is int and 0 <= index < count <= 0x1FFFFFFF, "index outside actual owner")
    if counted:
        require(type(size) is int and count <= size and size % count == 0, "invalid counted owner extent")
    require(
        compiler.bytes_of(".text") == prepared.bytes_of(".text"),
        "prepared executable bytes differ",
    )
    old, new = compiler.rels(".text"), prepared.rels(".text")
    require(len(old) == len(new), "original/prepared record count differs")
    for ordinal, (a, b) in enumerate(zip(old, new)):
        original = original_record(ordinal, b) if original_record is not None else b
        require(
            a == original
            and (a.offset, a.type) == (b.offset, b.type)
            and compiler.symbols[a.sym.index] is a.sym
            and prepared.symbols[b.sym.index] is b.sym,
            "original/prepared indexed record correspondence differs",
        )
    selected = []
    for section in compiler.sections:
        rels = compiler.rels(section["name"])
        additions = rp.in_place_addends(compiler, section["name"], rels)
        selected.extend(
            (section["name"], i, r, a)
            for i, (r, a) in enumerate(zip(rels, additions))
            if r.sym.name == name
        )
    require(len(selected) == reads * 2, "uncovered or ambiguous array references")
    funcs = [
        s
        for s in compiler.symbols
        if s.name == function
        and s.section == ".text"
        and s.type == rp.STT_FUNC
        and s.size > 0
    ]
    require(len(funcs) == 1, "source function lacks one compiler definition")
    fn = funcs[0]
    text = compiler.bytes_of(".text")

    def transfer(word):
        op, rs, code = word >> 26, (word >> 21) & 31, word & 63
        return (
            op in (1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23)
            or op == 0
            and code in (8, 9)
            or op in (16, 17, 18, 19)
            and rs == 8
        )

    prepared_addends = rp.in_place_addends(prepared, ".text", new)
    pairs = []
    for pair in range(0, len(selected), 2):
        (section, hi_i, hi, ha), (section2, lo_i, lo, la) = selected[pair:pair + 2]
        gaps = (4, 8, 12) if counted else (8, 12) if indexed else (4,)
        expected = ha if counted else index * 4
        symbol_sizes = (size,) if counted else (0, count * 4)
        require(
            section == section2 == ".text"
            and (hi.type, lo.type) == (rp.R_MIPS_HI16, rp.R_MIPS_LO16)
            and hi.sym is lo.sym and hi.sym.shndx == rp.SHN_UNDEF
            and hi.sym.bind == rp.STB_GLOBAL and hi.sym.type == rp.STT_OBJECT
            and hi.sym.size in symbol_sizes
            and ha == la == expected and hi.offset % 4 == 0
            and lo.offset - hi.offset in gaps,
            "not an original array OBJECT HI/LO pair",
        )
        for ordinal in (hi_i, lo_i):
            row = new[ordinal]
            require(row.sym.name == name and row.sym.shndx == rp.SHN_UNDEF
                    and row.sym.bind == rp.STB_GLOBAL and row.sym.type == rp.STT_OBJECT
                    and row.sym.size == hi.sym.size, "prepared array identity differs")
        require(fn.value <= hi.offset < lo.offset and lo.offset + 4 <= fn.value + fn.size,
                "pair outside source function")
        high, low = rp.u32(text, hi.offset), rp.u32(text, lo.offset)
        base, target = (high >> 16) & 31, (low >> 16) & 31
        require(high >> 26 == 15 and (high >> 21) & 31 == 0 and base != 0
                and low >> 26 == (9 if counted else 35)
                and (low >> 21) & 31 == base and target != 0,
                "pair is not a counted array address" if counted else "pair is not an actual word read")
        if counted:
            require(all((rp.u32(text, off) >> 26 in (9, 15))
                        and ((rp.u32(text, off) >> 16) & 31) != base
                        for off in range(hi.offset + 4, lo.offset, 4)),
                    "counted array address setup has unknown effects")
        if indexed:
            addition = rp.u32(text, hi.offset + 4)
            sources = {(addition >> 21) & 31, (addition >> 16) & 31}
            require(addition >> 26 == 0 and addition & 2047 == 33
                    and (addition >> 11) & 31 == base and base in sources
                    and len(sources) == 2 and 0 not in sources, "indexed read lacks a base-register sum")
            if lo.offset - hi.offset == 12:
                branch = rp.u32(text, hi.offset + 8)
                require(branch >> 16 == (4 << 10), "indexed LW has an unsupported branch delay")
        require(hi.offset == 0 or not transfer(rp.u32(text, hi.offset - 4)),
                "address setup begins in a control-transfer delay slot")
        for off in range(fn.value, fn.value + fn.size, 4):
            word = rp.u32(text, off)
            op = word >> 26
            if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op in (16, 17, 18, 19) and (word >> 21) & 31 == 8:
                imm = word & 65535
                imm = imm - 65536 if imm & 32768 else imm
                destination = off + 4 + imm * 4
                require(not hi.offset < destination <= lo.offset, "branch enters the read after address setup")
            elif op == 2 or op == 0 and word & 63 == 9:
                raise MetadataProofError("resident array: unproved jump in source function")
            elif op == 0 and word & 63 == 8:
                require((word >> 21) & 31 == 31, "unproved indirect branch in source function")
        require(prepared_addends[hi_i] == prepared_addends[lo_i] == expected,
                "prepared subscript addend differs")
        pairs.append((hi_i, lo_i, hi.offset, lo.offset, hi.sym.index, new[hi_i].sym.index, expected))
    if counted:
        require(sorted(pair[-1] for pair in pairs) == [0, size],
                "counted array addresses must span the whole object")
    return tuple(pairs) if indexed or counted else pairs[0]


_EDITED_ARRAY_SEAL = object()


def edited_array_registry(context):
    """Keep consumed witnesses in a closure, independently of mutable audit maps."""
    registry, consumed = {}, {}

    def current():
        _loaded_current()
        edited_require(
            context.get("arrays") is registry
            and context.get("array_current") is current
            and context.get("array_register") is register
            and registry.keys() == consumed.keys()
            and all(registry[key] is witness for key, witness in consumed.items()),
            "consumed resident array registry changed",
        )
        for witness in consumed.values():
            witness.current()
        return tuple(consumed.values())

    def register(key, witness):
        current()
        edited_require(
            isinstance(witness, EditedResidentArray) and key not in consumed,
            "duplicate/untrusted resident array registration",
        )
        registry[key] = consumed[key] = witness

    context.update(arrays=registry, array_current=current, array_register=register)
    return current, register


def edited_array_surface(image):
    import proof_provenance as pp

    return (
        image.path,
        hashlib.sha256(image.data).hexdigest(),
        pp._static_parsed_surface(image),
        tuple(tuple(sorted(row.items())) for row in image.sections),
        tuple(tuple(vars(row).items()) for row in image.symbols),
        tuple(
            (section["name"], rel.offset, rel.type, rel.sym.index)
            for section in image.sections
            for rel in image.rels(section["name"])
        ),
    )


def edited_array_geometry(context, name, original, configured, item, count, *, size=None):
    """A complete source allocation mapped into resident NOBITS; no slot objects."""
    edited_require(
        type(count) is int and 0 < count <= 0x1FFFFFFF, "invalid resident array bound"
    )
    size = count * 4 if size is None else size
    edited_require(type(size) is int and count <= size and size % count == 0, "invalid resident array extent")
    elf = context["elf"]
    finals = [
        s
        for s in elf.symbols
        if s.name == name and s.bind == STB_GLOBAL and s.shndx != SHN_UNDEF
    ]
    edited_require(len(finals) == 1, "resident array definition missing/ambiguous")
    final = finals[0]
    output = elf.section(final.section)
    edited_require(
        final.type == STT_OBJECT
        and final.size == size
        and final.section == ".main_bss"
        and final.shndx not in (SHN_UNDEF, SHN_ABS, SHN_COMMON)
        and output
        and output["type"] == SHT_NOBITS
        and output["flags"] == 3,
        "resident array is not the complete allocated NOBITS object",
    )
    address = output["addr"] + final.value
    edited_require(
        item in context["map"]
        and item.outsec == ".main_bss"
        and item.insec == ".bss"
        and re.fullmatch(r"build/src/main/[A-Za-z0-9_/-]+\.c\.o", item.file),
        "resident array lacks a resident C contributor",
    )
    rows = []
    for image in (original, configured):
        matches = [
            s
            for s in image.symbols
            if s.name == name and s.bind == STB_GLOBAL and s.shndx != SHN_UNDEF
        ]
        edited_require(
            len(matches) == 1, "resident array source definition missing/ambiguous"
        )
        row = matches[0]
        section = image.section(".bss")
        edited_require(
            row.section == ".bss"
            and row.shndx not in (SHN_UNDEF, SHN_ABS, SHN_COMMON)
            and row.type == STT_OBJECT
            and row.size == size
            and section
            and section["type"] == SHT_NOBITS
            and section["flags"] == 3
            and section["addr"] == 0
            and section["align"] >= 4
            and section["align"] & (section["align"] - 1) == 0
            and row.value >= 0
            and row.value % 4 == 0
            and row.value + size <= section["size"] == item.size
            and not image.rels(".bss"),
            "resident array source extent/section differs",
        )
        edited_require(
            not any(
                other is not row
                and other.section == ".bss"
                and other.type == STT_OBJECT
                and (
                    not other.size
                    or other.value < row.value + size
                    and row.value < other.value + other.size
                )
                for other in image.symbols
            ),
            "resident array has unknown/overlapping source objects",
        )
        rows.append(row)
    edited_require(
        rows[0] == rows[1], "original resident array definition/index changed"
    )
    edited_require(
        address % 4 == item.addr % 4 == 0
        and final.value >= 0
        and final.value + size <= output["size"]
        and address == item.addr + rows[0].value,
        "resident array prefix map/extent differs",
    )
    edited_require(
        not any(
            other is not item
            and other.outsec == item.outsec
            and other.size
            and other.addr < address + size
            and address < other.addr + other.size
            for other in context["map"]
        ),
        "resident array overlaps another input",
    )
    edited_require(
        not any(
            other is not final
            and other.section == final.section
            and other.type == STT_OBJECT
            and other.value < final.value + size
            and final.value < other.value + other.size
            for other in elf.symbols
        ),
        "resident array overlaps another linked object",
    )
    return address


@dataclass(frozen=True)
class EditedResidentArray:
    name: str
    address: int
    size: int
    count: int
    provider: object = field(repr=False)
    original: object = field(repr=False)
    configured: object = field(repr=False)
    item: object
    obj: object = field(repr=False)
    pair: tuple
    observations: tuple = field(repr=False)
    inputs: tuple = field(repr=False)
    capture_current: object = field(repr=False)
    expected_context: object = field(repr=False)
    consumer_current: object = field(repr=False)
    prefix: object = field(repr=False)
    seal: object = field(repr=False)
    _instance_guard: object = field(default=None, init=False, repr=False, compare=False)

    def current(self):
        _loaded_current()
        edited_require(
            self.seal is _EDITED_ARRAY_SEAL and callable(self._instance_guard),
            "untrusted resident array witness",
        )
        self._instance_guard(self)
        self.prefix.current()
        edited_require(
            json.dumps(self.capture_current(), sort_keys=True) == self.expected_context,
            "resident array provider context changed",
        )
        self.consumer_current()
        edited_require(
            all(
                edited_array_surface(image) == surface
                for image, surface in self.observations
            ),
            "resident array loaded observation changed",
        )
        edited_require(
            all(edited_sha(path) == value for path, value in self.inputs),
            "resident array held input changed",
        )
        edited_require(
            edited_array_geometry(
                self.provider,
                self.name,
                self.original,
                self.configured,
                self.item,
                self.count,
                size=self.size,
            )
            == self.address,
            "resident array allocation changed",
        )
        return ("res", self.address), (".bss", 0, self.size, STT_OBJECT)

    def operand(self, obj, section, rel, addend):
        result = self.current()
        rels = self.obj["raw"].rels(".text")
        pairs = self.pair if isinstance(self.pair[0], tuple) else (self.pair,)
        edited_require(
            obj is self.obj and section == ".text"
            and any(addend == expected and rel.sym.index == prepared_index
                    and rel.sym is self.obj["raw"].symbols[prepared_index]
                    and (rel == rels[hi] or rel == rels[lo])
                    for hi, lo, _h, _l, _original_index, prepared_index, expected in pairs),
            "resident array operand differs from held original read",
        )
        return result


def edited_resident_object(context, name, obj, section, rel, addend):
    """Choose independently closed source classes; allocation size is no type proof."""
    import proof_provenance as pp

    if rel.sym.size == 1 and addend == 0:
        return edited_resident_cell(context, name, obj, section, rel, addend)
    if rel.sym.size == 4 and addend == 0:
        cell = context.get("cells", {}).get(name)
        if isinstance(cell, EditedResidentCell) and any(
            member is obj for member, _held in cell.consumer_holds
        ):
            return edited_resident_cell(context, name, obj, section, rel, addend)
        if (name, id(obj)) in context.get("arrays", {}):
            return edited_resident_array_element(context, name, obj, section, rel, addend)

        effective = obj.get("effective_cpp")
        if effective is not None:
            try:
                resident_array_source(
                    effective[0],
                    obj["compiler_flags"],
                    context["root"],
                    name,
                    definition=False,
                )
            except pp.MetadataProofError:
                pass
            else:
                return edited_resident_array_element(
                    context, name, obj, section, rel, addend
                )
        return edited_resident_cell(context, name, obj, section, rel, addend)
    return edited_resident_array_element(context, name, obj, section, rel, addend)


def edited_resident_array_element(context, name, obj, section, rel, addend):
    """Prove the complete resident array and the selected word read."""
    import proof_provenance as pp

    edited_require(
        section == ".text"
        and rel.type in (R_MIPS_HI16, R_MIPS_LO16)
        and rel.sym.shndx == SHN_UNDEF
        and rel.sym.bind == STB_GLOBAL
        and rel.sym.type == STT_OBJECT,
        "resident array requires a text OBJECT HI/LO import",
    )
    key = (name, id(obj))
    registry = context["arrays"]
    if key in registry:
        witness = registry[key]
        edited_require(
            isinstance(witness, EditedResidentArray), "untrusted resident array witness"
        )
        return witness.operand(obj, section, rel, addend)
    compiler, raw, linked = obj.get("compiler"), obj["raw"], obj["linked"]
    held, effective = obj.get("capture_current"), obj.get("effective_cpp")
    edited_require(
        isinstance(compiler, Elf)
        and callable(held)
        and type(effective) is tuple
        and len(effective) == 2
        and type(effective[0]) is bytes,
        "resident array lacks held consumer CPP",
    )
    held()
    cpp, cpp_path = effective
    consumer_count, consumer_element, fact = resident_array_source(
        cpp, obj["compiler_flags"], context["root"], name, definition=False
    )
    prefix = context.get("prefix_capture")
    edited_require(
        isinstance(prefix, pp.EditedPrefixCapture),
        "resident array needs authenticated prefix",
    )
    prefix.current()
    finals = [
        s
        for s in context["elf"].symbols
        if s.name == name and s.bind == STB_GLOBAL and s.shndx != SHN_UNDEF
    ]
    edited_require(
        len(finals) == 1 and finals[0].size > 0, "resident array lacks sized provider"
    )
    final = finals[0]
    output = context["elf"].section(final.section)
    edited_require(output is not None, "resident array lacks allocated output")
    address = output["addr"] + final.value
    items = [
        m
        for m in context["map"]
        if m.outsec == ".main_bss"
        and m.insec == ".bss"
        and m.addr <= address
        and address + final.size <= m.addr + m.size
        and re.fullmatch(r"build/src/main/[A-Za-z0-9_/-]+\.c\.o", m.file)
    ]
    edited_require(len(items) == 1, "resident array lacks unique actual C contributor")
    item = items[0]
    original, configured, provider_cpp, flags, provider_current, receipt, holds = (
        edited_resident_source_capture(context, item)
    )
    count, element, _ = resident_array_source(
        provider_cpp, flags, context["root"], name, definition=True
    )
    edited_require(
        consumer_count in (None, count),
        "resident array consumer/provider bounds disagree",
    )
    edited_require(consumer_element == element, "resident array consumer/provider element types disagree")
    correspondence = (
        (lambda ordinal, record: edited_original_record(obj, ".text", ordinal, record))
        if "input_origins" in obj
        else None
    )
    size = final.size if isinstance(fact, CountedArrayAccess) else count * 4
    pair = resident_array_pair(
        compiler, raw, name, fact, count, size=size, original_record=correspondence
    )
    address = edited_array_geometry(context, name, original, configured, item, count, size=size)
    bases = dict(obj["bases"])
    origin = obj.get("input_origins")
    origin_seal = tuple(origin.items()) if origin is not None else None

    def consumer_current():
        edited_require(
            obj.get("capture_current") is held
            and obj.get("effective_cpp") is effective
            and obj["compiler"] is compiler
            and obj["raw"] is raw
            and obj["linked"] is linked
            and obj["bases"] == bases
            and obj.get("input_origins") is origin
            and (origin is None or tuple(origin.items()) == origin_seal),
            "resident array consumer/callback/origin replaced",
        )
        held()

    observations = tuple(
        (image, edited_array_surface(image))
        for image in (original, configured, context["elf"], compiler, raw, linked)
    )
    inputs = tuple(holds.items()) + ((cpp_path, hashlib.sha256(cpp).hexdigest()),)
    witness = EditedResidentArray(
        name,
        address,
        size,
        count,
        context,
        original,
        configured,
        item,
        obj,
        pair,
        observations,
        inputs,
        provider_current,
        json.dumps(receipt["inputs"], sort_keys=True),
        consumer_current,
        prefix,
        _EDITED_ARRAY_SEAL,
    )
    register, array_current = context["array_register"], context["array_current"]
    values = (
        name,
        address,
        size,
        count,
        pair,
        observations,
        inputs,
        provider_current,
        json.dumps(receipt["inputs"], sort_keys=True),
        consumer_current,
        prefix,
    )
    prefix_elf, prefix_map = context["elf"], context["map"]

    def instance_guard(observed):
        edited_require(
            observed is witness
            and observed.provider is context
            and observed.original is original
            and observed.configured is configured
            and observed.item is item
            and observed.obj is obj
            and context["elf"] is prefix_elf
            and context["map"] is prefix_map
            and context.get("arrays") is registry
            and registry.get(key) is witness
            and context.get("array_register") is register
            and context.get("array_current") is array_current
            and context.get("prefix_capture") is prefix
            and (
                observed.name,
                observed.address,
                observed.size,
                observed.count,
                observed.pair,
                observed.observations,
                observed.inputs,
                observed.capture_current,
                observed.expected_context,
                observed.consumer_current,
                observed.prefix,
            )
            == values,
            "resident array factory instance/registry replaced",
        )

    object.__setattr__(witness, "_instance_guard", instance_guard)
    register(key, witness)
    return witness.operand(obj, section, rel, addend)
