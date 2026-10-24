"""Conservative complete owned-application snapshot before scientific inference.

All Python files under labenv/, scripts/, integrations/ and the project root
are captured, including package initializers and currently unused providers.
The installed SDK/model runtime remains a separately pinned evidence boundary.
No owned source is imported or executed to construct this inventory.
"""
from pathlib import Path
from .adaptive_source_closure_v2 import native_registry

OWNED_DIRECTORIES = ('labenv', 'scripts', 'integrations')


def owned_application_sources(root):
    root = Path(root).resolve()
    paths = set(root.glob('*.py'))
    for name in OWNED_DIRECTORIES:
        directory = root/name
        if directory.is_dir(): paths.update(directory.rglob('*.py'))
    for path in paths:
        if not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError('Owned application Python source escapes repository')
    return sorted(path.resolve() for path in paths)


def application_dependencies(root, entries):
    """Compatibility API: return all owned application sources, not an AST guess."""
    root = Path(root).resolve(); paths = owned_application_sources(root); available = set(paths)
    if any((root/name).resolve() not in available for name in entries):
        raise ValueError('Every declared entrypoint must be an owned application source')
    if not set(native_registry(root)).issubset(available):
        raise ValueError('Current explicit native source registry is not wholly owned')
    return paths
