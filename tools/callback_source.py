"""Source types and initializers for ordinary o32 callback tables."""

from collections import defaultdict
import hashlib
from pathlib import Path
import re


IMPLEMENTATION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def plain(decl):
    return not (decl.quals or getattr(decl, 'funcspec', None) or getattr(decl, 'bitsize', None)
                or getattr(decl, 'align', None))


class CallbackTypes:
    def __init__(self, ast, tree):
        self.ast = ast
        self.aliases = defaultdict(list)
        for node in tree.ext:
            if isinstance(node, ast.Typedef):
                self.aliases[node.name].append(node.type)

    def resolve(self, node, seen=()):
        ast = self.ast
        if isinstance(node, ast.TypeDecl) and isinstance(node.type, ast.IdentifierType):
            words = node.type.names
            if len(words) == 1 and words[0] in self.aliases:
                name = words[0]
                if node.quals or name in seen or len(self.aliases[name]) != 1:
                    raise ValueError('callback typedef is qualified or ambiguous')
                return self.resolve(self.aliases[name][0], (*seen, name))
        return node

    def value(self, node):
        ast = self.ast
        node = self.resolve(node)
        if isinstance(node, ast.PtrDecl) and not node.quals and self.value(node.type) == 'f32':
            return 'f32*'
        if (not isinstance(node, ast.TypeDecl) or node.quals
                or getattr(node, 'align', None) or not isinstance(node.type, ast.IdentifierType)):
            raise ValueError('unsupported callback value type')
        words = sorted(node.type.names)
        if words == ['void']:
            return 'void'
        if words == ['float']:
            return 'f32'
        if words in (['long'], ['long', 'signed'], ['int', 'long'], ['int', 'long', 'signed']):
            return 's32'
        if words in (['short', 'unsigned'], ['int', 'short', 'unsigned']):
            return 'u16'
        raise ValueError('unsupported callback primitive')

    def signature(self, node):
        ast = self.ast
        node = self.resolve(node)
        if not isinstance(node, ast.FuncDecl) or node.args is None or not node.args.params:
            raise ValueError('callback requires a complete parameter list')
        args = []
        for arg in node.args.params:
            if not isinstance(arg, (ast.Decl, ast.Typename)) or not plain(arg) or getattr(arg, 'storage', None):
                raise ValueError('unsupported callback parameter declaration')
            args.append(self.value(arg.type))
        if args == ['void'] and isinstance(node.args.params[0], ast.Typename):
            pass
        elif any(arg not in ('s32', 'f32', 'f32*') for arg in args):
            raise ValueError('unsupported callback parameter type')
        result = self.value(node.type)
        if result not in ('void', 's32'):
            raise ValueError('unsupported callback return type')
        return f'{result}({",".join(args)})'

    def null(self, node):
        ast = self.ast
        if isinstance(node, ast.Constant):
            return node.type == 'int' and node.value == '0'
        return (isinstance(node, ast.Cast) and isinstance(node.to_type, ast.Typename)
                and isinstance(node.to_type.type, ast.PtrDecl) and not node.to_type.type.quals
                and self.value(node.to_type.type.type) == 'void'
                and isinstance(node.expr, ast.Constant) and node.expr.type == 'int' and node.expr.value == '0')


def unsigned_short(ast, node):
    if isinstance(node, ast.Constant) and re.fullmatch(r'(?:0[xX][0-9a-fA-F]+|0|[1-9][0-9]*)[uU]?', node.value):
        value = int(node.value.rstrip('uU'), 0)
    elif isinstance(node, ast.BinaryOp) and node.op in ('|', '<<'):
        left = unsigned_short(ast, node.left)
        right = unsigned_short(ast, node.right)
        if node.op == '<<' and right > 15:
            raise ValueError('callback mask shift exceeds its scalar type')
        value = left | right if node.op == '|' else left << right
    else:
        raise ValueError('callback mask is not a closed unsigned integer constant')
    if not 0 <= value <= 65535:
        raise ValueError('callback mask exceeds its actual unsigned-short type')
    return value


def data_facts(ast, tree):
    types = CallbackTypes(ast, tree)
    declarations = defaultdict(list)
    for node in tree.ext:
        if isinstance(node, ast.Decl):
            declarations[node.name].append(node)
        elif not isinstance(node, ast.Typedef):
            raise ValueError('callback producer contains unsupported top-level source')
    definitions = [node for rows in declarations.values() for node in rows if node.storage != ['extern']]
    if len(definitions) != 1 or any(len(rows) != 1 for rows in declarations.values()):
        raise ValueError('callback DATA requires one unique complete array definition')
    owner = definitions[0]
    array = owner.type
    if (owner.storage or not plain(owner) or not isinstance(array, ast.ArrayDecl)
            or array.dim_quals or not isinstance(array.dim, ast.Constant)
            or array.dim.type != 'int' or not re.fullmatch(r'[1-9][0-9]{0,8}', array.dim.value)
            or not isinstance(owner.init, ast.InitList)):
        raise ValueError('callback DATA needs a positive literal-bound record array')
    record = types.resolve(array.type)
    if not isinstance(record, ast.TypeDecl) or record.quals or not isinstance(record.type, ast.Struct):
        raise ValueError('callback array element is not its unique complete struct')
    fields = record.type.decls
    if not fields or len(fields) < 2 or len({field.name for field in fields}) != len(fields):
        raise ValueError('callback record has unsupported fields')
    if any(not plain(field) or field.storage for field in fields) or types.value(fields[-1].type) != 'u16':
        raise ValueError('callback record must end in an unsigned-short mask')
    signatures = []
    for field in fields[:-1]:
        if not isinstance(field.type, ast.PtrDecl) or field.type.quals:
            raise ValueError('callback field is not an unqualified function pointer')
        signatures.append(types.signature(field.type.type))
    stride = len(fields) * 4
    count = int(array.dim.value)
    if not 0 < count <= ((1 << 31) - 1) // stride or len(owner.init.exprs) != count:
        raise ValueError('callback array has incomplete initializer rows')
    callbacks, masks = [], []
    for index, row in enumerate(owner.init.exprs):
        if not isinstance(row, ast.InitList) or len(row.exprs) != len(fields):
            raise ValueError('callback row has missing or extra initialized fields')
        for column, node in enumerate(row.exprs[:-1]):
            if types.null(node):
                continue
            if not isinstance(node, ast.ID):
                raise ValueError('callback pointer is not a direct named function base')
            declaration = next(iter(declarations.get(node.name, ())), None)
            if (declaration is None or declaration.storage != ['extern'] or not plain(declaration)
                    or declaration.init is not None):
                raise ValueError('callback target lacks one compatible extern prototype')
            signature = signatures[column]
            if types.signature(declaration.type) != signature:
                raise ValueError('callback initializer function signature disagrees')
            callbacks.append(dict(offset=index * stride + column * 4, name=node.name, signature=signature))
        masks.append(unsigned_short(ast, row.exprs[-1]))
    if set(declarations) != {owner.name, *(field['name'] for field in callbacks)}:
        raise ValueError('callback source has extra declarations')
    return dict(owner=owner.name, count=count, record_stride=stride, logical_extent=count * stride,
                declared_field_bytes=count * (stride - 2), internal_padding_bytes=count * 2,
                callbacks=callbacks, masks=masks)


def function_facts(ast, tree, wanted):
    types = CallbackTypes(ast, tree)
    result = {}
    for name in wanted:
        rows = [node for node in tree.ext if isinstance(node, ast.FuncDef) and node.decl.name == name]
        if len(rows) != 1:
            raise ValueError('callback lacks one actual source function: ' + name)
        definition, = rows
        decl = definition.decl
        if decl.storage or not plain(decl) or definition.param_decls:
            raise ValueError('callback function has unsupported linkage/parameters: ' + name)
        result[name] = types.signature(decl.type)
    return result
