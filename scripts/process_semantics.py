"""Qualify the audited rc8 graph with installed-code state constraints.

This overlay changes evidence, not game recipes. Numeric graph I/O denotes a
reachable full-yield operating region, not guaranteed output for every state.
Executable transitions below specify the lossy regimes. Generic graph solvers
must still review these conditional processes; they do not execute this model.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path

GRAPH_SHA256 = 'a7e5a1263e51ace5195adfffcda1cf8e4af61dcc0d2c7f4e97ebdf11bf5f180b'
MANIFEST_SHA256 = 'ef90ad6a93625c652012e0fab9582e17f75a0057e42dfda3604c96623b09ed14'
EVIDENCE = {
    'ae2/evidence-hashes.json': '102dece85961212aef158ab384f366d94a750115445357fb234c9d1c56afcd94',
    'stellaris/evidence-sha256.json': '8f5fdb999d0f6d88871bb9cefd9f5bad417f212e7b100d4989cdc10b38889369',
    'fluids/evidence.json': '019bd8be367fbc1a68a8e990adb15c22a105a1465b27c545f0852021c468f2a9',
}


def condenser(power, capacity, threshold, room, amount, handler):
    """Fixed valid output mode/component; return accepted amount, output, credit."""
    if min(power, capacity, room, amount) < 0 or threshold <= 0:
        raise ValueError('invalid condenser state')
    if handler not in ('item', 'me_item', 'fluid', 'me_fluid'):
        raise ValueError('unknown handler')
    if handler in ('item', 'fluid') and amount == 0:
        return 0, 0, power
    if handler != 'fluid' and room == 0:
        return 0, 0, power
    accepted = min(amount, 1000) if handler == 'fluid' else amount
    credit = accepted
    if handler == 'fluid':
        credit = accepted / 125
    elif handler == 'me_fluid':
        credit = accepted // 125
    stored = min(capacity, power + credit)
    output = min(int(stored // threshold), room)
    return accepted, output, stored - output * threshold


def refinery(fuel, diesel):
    """Sufficient matching oil/FE and compatible tanks; mB/FE per invocation."""
    if not (0 <= fuel <= 10000 and 0 <= diesel <= 10000):
        raise ValueError('invalid refinery tank state')
    a, b = fuel + 5 < 10000, diesel + 5 < 10000
    return {'oil': 10 if a or b else 0, 'FE': 100 if a or b else 0,
            'fuel': 5 * a, 'diesel': 5 * b}


def separator(hydrogen, oxygen):
    """Sufficient water/FE and normal output identities; mB/FE per invocation."""
    if not (0 <= hydrogen <= 6000 and 0 <= oxygen <= 6000):
        raise ValueError('invalid separator tank state')
    active = hydrogen < 6000 or oxygen < 6000
    return {'water': 5 if active else 0, 'FE': 50 if active else 0,
            'hydrogen': min(10, 6000 - hydrogen), 'oxygen': min(5, 6000 - oxygen)}


def qualify(graph, recipes):
    graph = copy.deepcopy(graph)
    changes = []
    for process in graph['processes']:
        identity = process['id']
        requirements = process.setdefault('requirements', {})
        if identity.startswith('ae2:runtime/condenser/'):
            threshold = requirements.pop('storageComponentCapacityAtLeast')
            requirements.update({
                'storageCreditCapacityAtLeast': threshold,
                'storageComponentBytesAtLeast': threshold / 8,
                'creditCapacityFormula': '8 * component bytes',
                'model': 'process_semantics.condenser',
                'fixedIOMeaning': 'attainable loss-free cost from zero initial credit',
                'conditions': ['selected output mode', 'adequate output space',
                               'transfers avoid pre-output capacity clamping',
                               'ME fluid transfers divisible by 125 mB'],
                'timing': 'synchronous insertion/state-change calls; time is a placeholder',
                'cyclePolicy': 'review',
            })
            process['notes'] = ['Direct fluid credits fractions; ME fluid rounds down per insertion. '
                                'Generic solvers do not evaluate handler/state constraints.']
            changes.append(identity)
        elif identity in ('stellaris:fuel_refining', 'stellaris:water_separation', 'stellaris:rocket'):
            recipe = recipes[identity]
            process.update(adapter='audited-installed-semantics', fidelity='structural', processKind='dynamic')
            requirements.update(cyclePolicy='review', fixedIOMeaning='conditional full-yield operation',
                                timing='at most once per tick-method invocation; time is a placeholder')
            if identity == 'stellaris:rocket':
                inputs = {}
                for ingredient in recipe['ingredients']:
                    kind = 'item' if 'item' in ingredient else 'tag'
                    key = kind + ':' + ingredient[kind]
                    inputs[key] = inputs.get(key, 0) + 1
                process['in'] = inputs
                process['out'] = {'item:' + recipe['output']['id']: recipe['output']['count']}
                requirements.update(machine='item:stellaris:rocket_station',
                                    orderedSlots=recipe['ingredients'], outputSlot=14,
                                    conditions=['compatible output slot with space'], assemblyFE=0)
            else:
                ingredient = recipe['ingredient']
                process['in'] = {'fluid:' + ingredient['fluid']: ingredient['amount']}
                outputs = ([recipe['fuel'], recipe['diesel']] if identity.endswith('fuel_refining')
                           else recipe['results'])
                process['out'] = {'fluid:' + output['fluid']: output['amount'] for output in outputs}
                process['energy'] = recipe['energyContainer']
                requirements['energyUnit'] = 'FE'
                requirements['model'] = ('process_semantics.refinery' if identity.endswith('fuel_refining')
                                         else 'process_semantics.separator')
                requirements['conditions'] = (
                    ['matching oil and sufficient FE', 'compatible output identities',
                     'fuel < 9995 mB and diesel < 9995 mB for full yield']
                    if identity.endswith('fuel_refining') else
                    ['matching water and sufficient FE', 'normal hydrogen/oxygen output identities',
                     'hydrogen <= 5990 mB and oxygen <= 5995 mB for full yield'])
                requirements['losses'] = 'Either available output permits full input/FE consumption; blocked coproduct is lost.'
            process['notes'] = ['Installed-code I/O recovered; positional/state conditions require explicit review.']
            changes.append(identity)
        elif identity in recipes and 'immersiveengineering:fluid_stack' in json.dumps(recipes[identity]):
            process['fidelity'] = 'structural'
            requirements.update(cyclePolicy='review', containerRecipe=recipes[identity],
                                containerSemantics='Per-slot filled item required; fluid-tag totals omit container state and remainders.')
            changes.append(identity)
    graph['resources'] = sorted(set(graph['resources']) | {
        resource for process in graph['processes'] for field in ('in', 'out', 'catalyst')
        for resource in process.get(field, {})})
    return graph, sorted(changes)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_hash(path, expected):
    if digest(path) != expected:
        raise ValueError('evidence drift: ' + str(path))


def verify_evidence(root, repository, expected=EVIDENCE):
    for relative, fingerprint in expected.items():
        path = root / relative
        require_hash(path, fingerprint)
        inventory = json.loads(path.read_text())
        base = path.parent
        if relative == 'fluids/evidence.json':
            inventory = inventory['artifacts']
            base = repository
        for name, value in inventory.items():
            require_hash(base / name, value)
    return expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graph', type=Path)
    parser.add_argument('runtime', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pack', type=Path, default=Path(__file__).resolve().parents[1] / 'stacks/1.21.1/pack')
    parser.add_argument('--evidence', type=Path, default=Path(__file__).resolve().parents[1] / '.cache/stage5-semantics')
    args = parser.parse_args()
    manifest_path = args.runtime / 'workbench-manifest.json'
    require_hash(args.graph, GRAPH_SHA256)
    require_hash(manifest_path, MANIFEST_SHA256)
    evidence = verify_evidence(args.evidence, Path(__file__).resolve().parents[1])
    manifest = json.loads(manifest_path.read_text())
    for name, expected in manifest['pack']['files'].items():
        if digest(args.pack / name) != expected:
            raise ValueError('pack drift: ' + name)
    for name in ('ImmersiveEngineering-1.21.1-12.4.2-194.jar',
                 'appliedenergistics2-19.2.17.jar', 'stellaris-1.21-neoforge-1.4.25.jar'):
        if digest(args.runtime / 'server-inputs/mods' / name) != manifest['installedArtifacts'][name]['sha256']:
            raise ValueError('installed artifact drift: ' + name)
    config = 'config/ae2-common.toml'
    if digest(args.runtime / 'server-inputs' / config) != manifest['serverInputFiles'][config]:
        raise ValueError('AE2 configuration drift')
    recipes = {}
    for relative, expected in manifest['exportFiles'].items():
        if relative.startswith('recipes/'):
            path = args.runtime / relative
            if digest(path) != expected:
                raise ValueError('recipe drift: ' + relative)
            recipes[relative.removeprefix('recipes/').removesuffix('.json').replace('/', ':', 1)] = json.loads(path.read_text())
    graph, changed = qualify(json.loads(args.graph.read_text()), recipes)
    if len(changed) != 22:
        raise ValueError(f'expected seven dynamic plus fifteen fluid recipes, got {len(changed)}')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise ValueError('refusing to overwrite graph')
    args.output.write_text(json.dumps(graph, sort_keys=True) + '\n')
    report = {'input_sha256': GRAPH_SHA256, 'capture_manifest_sha256': MANIFEST_SHA256,
              'implementation_sha256': digest(Path(__file__)), 'output_sha256': digest(args.output),
              'changedProcesses': changed, 'scope': 'conditional semantics; no gameplay edits; no runtime execution proof',
              'evidenceInventories': evidence,
              'evidence': 'docs/process-semantics-audit-2026-10-03.md'}
    args.output.with_suffix('.qualification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
