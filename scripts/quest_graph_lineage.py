#!/usr/bin/env python3
"""Verify the audited Stage 4 → Stage 6 quest-only graph reuse boundary.

This does not expand graph coverage or rerun historical machine witnesses.
Anchors deliberately require a new audit when either capture changes.
"""
import argparse
import json
from pathlib import Path
import re
import tomllib

from runtime_capture import digest, inventory, relative_name, verify_artifacts, verify_pack


GRAPH = '401d452a0e6d87faefb66ee652ed8714d7a9d7a109d5b7077f183b83316ddd8d'
WITNESSES = '6a0457426dc49aa20a8fa458e09af9bd670070eeb83ded314455593adf24f2a5'
OLD_CAPTURE = 'ef90ad6a93625c652012e0fab9582e17f75a0057e42dfda3604c96623b09ed14'
NEW_CAPTURE = 'd0abe16a463e0ca68178cf3d66df579019e03d268aaf60c89a612fa6af0b69cb'
LIFECYCLE = 'fa23431bf6ac09694e8d06048d9451a8dacc3caa2f773d45fcf6888dc9632045'
QUEST_CHANGES = {
    'config/ftbquests/quests/chapters/04_power_grid.snbt',
    'config/ftbquests/quests/lang/en_us.snbt',
    'config/ftbquests/quests/lang/ko_kr.snbt',
}
FORMATTED_CONFIGS = {'config/everycomp-hazardous.toml', 'config/fml.toml', 'config/stellaris-config.json'}


def sha(path):
    return digest(path, 'sha256', lambda: None)


def require_hash(path, expected):
    if sha(path) != expected:
        raise ValueError(f'evidence drift: {path}')


def load_anchored(path, expected):
    require_hash(path, expected)
    return json.loads(path.read_text())


def checked_file(root, name):
    name = relative_name(name)
    path = root / name
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f'symlink evidence path: {name}')
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'escaping evidence path: {name}')
    return path


def verify_capture(root, manifest):
    expected = manifest['exportFiles']
    # Additional qualification sidecars are not raw KubeJS export payloads.
    tops = {name.split('/')[0] for name in expected}
    allowed = tops | {'server-inputs', 'workbench-manifest.json', 'runtime-semantics.json'}
    if {p.name for p in root.iterdir()} - allowed:
        raise ValueError('unexpected capture root entry')
    actual = {}
    for top in tops:
        path = checked_file(root, top)
        if path.is_dir():
            actual.update({f'{top}/{name}': value for name, value in inventory(path, lambda: None).items()})
        else:
            actual[top] = sha(path)
    if actual != expected:
        raise ValueError('export payload drift or unexpected file')
    names = json.loads((root / 'index.json').read_text())
    indexed = [relative_name(name.replace(':', '/')) for name in names]
    if len(indexed) != len(set(indexed)) or set(indexed) | {'index.json'} != set(expected):
        raise ValueError('export index does not cover payload')
    if inventory(root / 'server-inputs', lambda: None) != manifest['serverInputFiles']:
        raise ValueError('server input payload drift')


def registry_identity(value):
    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise ValueError('unsupported registry representation')
    # Only a JVM-generated lambda address at the end of a class name is noise.
    return {k: re.sub(r'(?<=\$\$Lambda)/0x[0-9a-fA-F]+$', '/ADDRESS', v) for k, v in value.items()}


def compare_captures(old_root, new_root, old, new):
    for key in ('schema', 'producer', 'runtimeMods', 'installedArtifacts', 'completion'):
        if old[key] != new[key]:
            raise ValueError(f'runtime identity drift: {key}')
    if old['exportFiles'].keys() != new['exportFiles'].keys():
        raise ValueError('export domain drift')
    normalized = []
    for name, fingerprint in old['exportFiles'].items():
        if fingerprint == new['exportFiles'][name]:
            continue
        if not name.startswith('registries/') or not name.endswith('.json'):
            raise ValueError(f'process export drift: {name}')
        a = json.loads(checked_file(old_root, name).read_text())
        b = json.loads(checked_file(new_root, name).read_text())
        if registry_identity(a) != registry_identity(b):
            raise ValueError(f'registry identity drift: {name}')
        normalized.append(name)
    a, b = old['serverInputFiles'], new['serverInputFiles']
    if a.keys() != b.keys():
        raise ValueError('server input domain drift')
    changed = {name for name in a if a[name] != b[name]}
    if changed != QUEST_CHANGES:
        raise ValueError(f'not the audited quest-only input change: {sorted(changed)}')
    return {'changedQuestInputs': sorted(changed), 'normalizedRegistryExports': sorted(normalized),
            'byteIdenticalExports': len(old['exportFiles']) - len(normalized)}


def verify_managed_sources(pack, runtime, inputs):
    formatted = []
    for name, fingerprint in inputs.items():
        source = checked_file(pack, name)
        if not source.is_file() or sha(source) == fingerprint:
            continue
        if name not in FORMATTED_CONFIGS:
            raise ValueError(f'managed source drift: {name}')
        installed = checked_file(runtime / 'server-inputs', name)
        require_hash(installed, fingerprint)
        parse = tomllib.loads if source.suffix == '.toml' else json.loads
        if parse(source.read_text()) != parse(installed.read_text()):
            raise ValueError(f'managed configuration value drift: {name}')
        formatted.append(name)
    return sorted(formatted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('graph', 'old_runtime', 'new_runtime', 'lifecycle', 'pack', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('refusing to overwrite lineage evidence')
    require_hash(args.graph, GRAPH)
    witnesses = load_anchored(args.graph.with_suffix('.witnesses.json'), WITNESSES)
    for name, expected in witnesses['inputs'].items():
        require_hash(Path(name), expected)
    old = load_anchored(args.old_runtime / 'workbench-manifest.json', OLD_CAPTURE)
    new = load_anchored(args.new_runtime / 'workbench-manifest.json', NEW_CAPTURE)
    lifecycle = load_anchored(args.lifecycle, LIFECYCLE)
    if not lifecycle['passed'] or lifecycle['failures'] or lifecycle['pack_hashes'] != new['pack']['files']:
        raise ValueError('unsuccessful or mismatched runtime lifecycle')
    for root, manifest in ((args.old_runtime, old), (args.new_runtime, new)):
        verify_capture(root, manifest)
    comparison = compare_captures(args.old_runtime, args.new_runtime, old, new)
    entries = verify_pack(args.pack, new['pack']['files'], lambda: None)
    artifacts = verify_artifacts(args.pack, args.new_runtime / 'server-inputs/mods', entries, lambda: None)
    if artifacts != new['installedArtifacts']:
        raise ValueError('current pack artifact identity drift')
    comparison['formattedManagedConfigs'] = verify_managed_sources(args.pack, args.new_runtime, new['serverInputFiles'])
    report = {'schema': 1, 'evidenceGrade': 'partial',
              'claim': 'Bounded quest-only reuse inference; no expanded process coverage or new runtime witnesses.',
              'graph': {'path': str(args.graph.resolve()), 'sha256': GRAPH},
              'oldCapture': OLD_CAPTURE, 'newCapture': NEW_CAPTURE, 'lifecycle': LIFECYCLE,
              'currentPack': new['pack']['files'], 'witnesses': WITNESSES,
              'implementation': sha(Path(__file__)), 'comparison': comparison,
              'limits': ['Historical graph and witness evidence remain unchanged.',
                         'Registry normalization ignores JSON key order and terminal JVM lambda addresses only.',
                         'Uncaptured world/trade/container behavior and dynamic-state coverage remain unresolved.']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as handle:
        json.dump(report, handle, indent=2)
        handle.write('\n')
    print(json.dumps({'lineage': str(args.output), 'sha256': sha(args.output), 'graph_sha256': GRAPH}))


if __name__ == '__main__':
    main()
