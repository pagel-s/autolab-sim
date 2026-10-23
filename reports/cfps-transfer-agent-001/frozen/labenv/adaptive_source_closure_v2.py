"""Conservative static closure including current native child source registry.

No application script is imported or executed. Native child entrypoints and
their current declared source registry enter the worklist before traversal.
Repository-local relative imports and existing Python filename literals are
also traversed, including imports inside functions and provider branches.
"""
import ast
from pathlib import Path


def resolve_application(root, name, *, package=None):
    root = Path(root).resolve(); path = Path(name)
    candidates = [root/path, root/'labenv'/path, root/'scripts'/path]
    if package is not None: candidates.insert(0, Path(package)/path)
    existing = {p.resolve() for p in candidates if p.is_file() and p.resolve().is_relative_to(root) and p.suffix == '.py' and not p.resolve().is_relative_to(root/'vendor')}
    if len(existing) > 1: raise ValueError('Ambiguous local Python source: ' + str(name))
    return next(iter(existing)) if existing else None


def native_registry(root):
    root = Path(root).resolve(); entry = root/'scripts/qualify_native_labs.py'; tree = ast.parse(entry.read_text())
    start = next(n.lineno for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'sources' for t in n.targets))
    stop = next(n.lineno for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'report' for t in n.targets) and n.lineno > start)
    paths = {entry}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith('.py') and start <= node.lineno < stop:
            path = resolve_application(root, node.value)
            if path is None: raise ValueError('Declared native source does not resolve: ' + node.value)
            paths.add(path)
    required = {root/'labenv'/n for n in ('native_lab_runner.py', 'native_support.py', 'native_dynamics.py', 'native_placement.py', 'native_session_control.py')}
    if not required.issubset(paths): raise ValueError('Current explicit native child registry is incomplete')
    return sorted(paths)


def application_dependencies(root, entries):
    root = Path(root).resolve(); todo = [root/name for name in entries] + native_registry(root); seen = set()
    while todo:
        path = todo.pop().resolve()
        if path in seen: continue
        if not path.is_relative_to(root) or not path.is_file() or path.is_relative_to(root/'vendor'): raise ValueError('Existing local application source required')
        seen.add(path); tree = ast.parse(path.read_text()); package = path.parent
        for node in ast.walk(tree):
            imports = []
            if isinstance(node, ast.Import): imports.extend(n.name for n in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    parent = package
                    for _ in range(node.level - 1): parent = parent.parent
                    if node.module: imports.append(str((parent/Path(*node.module.split('.'))).relative_to(root)))
                    else: imports.extend(str((parent/n.name).relative_to(root)) for n in node.names)
                elif node.module: imports.append(node.module)
            for name in imports:
                normalized = name.replace('.', '/') if '/' not in name else name
                target = resolve_application(root, normalized + '.py', package=package)
                if target and target not in seen: todo.append(target)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.endswith('.py'):
                target = resolve_application(root, node.value, package=package)
                if target and target not in seen: todo.append(target)
    return sorted(seen)
