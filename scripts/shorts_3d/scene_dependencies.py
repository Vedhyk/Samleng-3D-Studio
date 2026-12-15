"""Find project-local scene imports without executing Blender modules."""
import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _imports(path, root):
    package = path.relative_to(root).parent.parts
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield tuple(alias.name.split('.'))
        elif isinstance(node, ast.ImportFrom):
            prefix = ()
            if node.level:
                if node.level > len(package):
                    continue
                prefix = package[:len(package) - node.level + 1]
            parts = prefix + tuple(node.module.split('.') if node.module else ())
            yield parts
            for alias in node.names:
                if alias.name != '*':
                    yield parts + (alias.name,)


def scene_sources(root, seeds):
    """Include package initializers, relative imports and optional local branches."""
    root = root.resolve()
    pending = list(seeds)
    seen = set()
    while pending:
        path = pending.pop().resolve()
        if not path.is_relative_to(root):
            raise ValueError(f'Scene source outside pipeline: {path}')
        if path in seen:
            continue
        seen.add(path)
        for parts in _imports(path, root):
            for n in range(1, len(parts)+1):
                module = root.joinpath(*parts[:n])
                init = module/'__init__.py'
                if init.is_file():
                    pending.append(init)
                elif module.with_suffix('.py').is_file():
                    pending.append(module.with_suffix('.py'))
                    break
    return sorted(seen)


def scene_inventory():
    inventory = {}
    for plan in sorted(HERE.glob('*.json')):
        data = json.loads(plan.read_text())
        if not isinstance(data, dict) or 'production' not in data or 'frames' not in data:
            continue
        profile = data['production']
        builder = HERE/profile['builder']
        sources = scene_sources(HERE, [builder])
        declared = set(profile.get('deps', []))
        relative = [str(p.relative_to(HERE)) for p in sources if p != builder]
        inventory[plan.name] = dict(slug=profile['slug'], builder=builder.name,
                                    imports=relative, declaredExtras=sorted(declared-set(relative)),
                                    assets=profile.get('assets', []),
                                    audio=profile.get('audio_deps', []))
    return inventory


if __name__ == '__main__':
    print(json.dumps(scene_inventory(), indent=2))
