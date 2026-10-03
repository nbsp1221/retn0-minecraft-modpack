"""Add only the audited runtime bucket witnesses to the qualified rc8 graph.

Unspecified containers retain dynamic review records; their optimistic fluid-only
coefficients are excluded from numeric cycle solving. This is a partial domain,
not proof of all container behaviors or new gameplay recipes.
"""
import argparse
from collections import Counter
import copy
import json
from pathlib import Path

from process_semantics import digest, require_hash

GRAPH_HASH = '42b759a8af12d08eb7416b47108cfc7b992c0f9424af4ab2c30b55e4e22326d5'
REPORT_HASH = 'f331921607b61b95bef8e920e37ee6a80166ae8474b8af4952d9a37952e3ab75'
PROBE_HASH = 'f29f8b342b70622177dc8bc4ed763ded9ad8f94330e062b4d14bbd32873b9610'
PROVENANCE_HASH = '99942dc51894a56a0b71d7561204996a376ba36294a5db74703a84bb6f9762bc'
LIFECYCLE_HASH = '76be4cc4e352a75c4b264d6be06ee37c9192fe44431f5b581f64bf6251e22c6a'
QUALIFICATION_HASH = 'd8e193ce7287c8e5241b24d9665f3f97be84b37498beb9eebbf33cf1d9e86c49'


def add_witnesses(graph, report):
    if report.get('passed') is not True or report.get('world_mutation') is not False:
        raise ValueError('probe did not pass or scope changed')
    graph = copy.deepcopy(graph)
    processes = {p['id']: p for p in graph['processes']}
    covered = set()
    witnesses = []
    for row in report['rows']:
        identity = row['recipe']
        if identity in covered or identity not in processes:
            raise ValueError('duplicate or absent source recipe: ' + identity)
        covered.add(identity)
        if not row['passed'] or not row['matches'] or row['wrongFluidMatches']:
            raise ValueError('failed row: ' + identity)
        area = row['width'] * row['height']
        if area <= 0 or len(row['input']) < area or any(item != 'minecraft:air' for item in row['input'][area:]):
            raise ValueError('invalid grid: ' + identity)
        # CraftingInput.of trims the all-air trailing row of the observed
        # shapeless fixtures. No nonempty slot or leading offset is inferred.
        grid = row['input'][:area]
        source = processes[identity]
        output = row['output']
        if output['empty'] or output['count'] <= 0:
            raise ValueError('empty result: ' + identity)
        inputs = Counter('item:' + item for item in grid if item != 'minecraft:air')
        outputs = Counter({'item:' + output['item']: output['count']})
        slots = set()
        for remainder in row['remainders']:
            slot = remainder['slot']
            if slot in slots or not 0 <= slot < area:
                raise ValueError('invalid remainder slot: ' + identity)
            slots.add(slot)
            if not remainder['empty']:
                if remainder['count'] <= 0 or remainder['item'] == 'minecraft:air':
                    raise ValueError('invalid remainder: ' + identity)
                outputs['item:' + remainder['item']] += remainder['count']
        if slots != set(range(area)):
            raise ValueError('missing remainder slots: ' + identity)
        witness_id = 'runtime:bucket_witness/' + identity.replace(':', '/', 1)
        if witness_id in processes:
            raise ValueError('witness already exists: ' + witness_id)
        witnesses.append({
            'id': witness_id, 'type': source['type'], 'adapter': 'runtime-bucket-witness',
            'fidelity': 'exact', 'processKind': 'production', 'time': 1.0,
            'in': dict(inputs), 'out': dict(outputs), 'catalyst': {},
            'source': 'runtime-probe:' + identity,
            'requirements': {'sourceRecipe': identity, 'width': row['width'], 'height': row['height'],
                             'orderedInputItems': grid, 'remainderSlots': row['remainders'],
                             'scope': 'observed concrete bucket inputs only; no arbitrary-container equivalence',
                             'timing': 'crafting normalization placeholder, not measured throughput'},
            'evidence': [REPORT_HASH, PROBE_HASH],
        })
        if 'containerRecipe' in source.get('requirements', {}):
            source['processKind'] = 'dynamic'
            source['requirements']['cyclePolicy'] = 'review'
            source['requirements']['numericCoverage'] = 'Use concrete runtime bucket witness; other containers unresolved.'
    graph['processes'].extend(witnesses)
    graph['resources'] = sorted(set(graph['resources']) | {
        r for p in witnesses for key in ('in', 'out') for r in p[key]})
    metadata = graph.setdefault('resourceMetadata', {})
    for witness in witnesses:
        for field in ('in', 'out'):
            for resource in witness[field]:
                metadata.setdefault(resource, {'kind': 'item', 'value': resource.removeprefix('item:')})
    return graph, sorted(covered)


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('graph', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('provenance', type=Path)
    parser.add_argument('lifecycle', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pack', type=Path, default=root / 'stacks/1.21.1/pack')
    args = parser.parse_args()
    inputs = {args.graph: GRAPH_HASH, args.report: REPORT_HASH, args.provenance: PROVENANCE_HASH,
              args.lifecycle: LIFECYCLE_HASH, root / 'tests/runtime/container_crafting.js': PROBE_HASH,
              args.graph.with_suffix('.qualification.json'): QUALIFICATION_HASH}
    for path, expected in inputs.items():
        require_hash(path, expected)
    provenance = json.loads(args.provenance.read_text())
    for name, expected in provenance['pack_hashes'].items():
        require_hash(args.pack / name, expected)
    graph, covered = add_witnesses(json.loads(args.graph.read_text()), json.loads(args.report.read_text()))
    if len(covered) != 16:
        raise ValueError('expected sixteen audited rows')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise ValueError('refusing to overwrite graph')
    args.output.write_text(json.dumps(graph, sort_keys=True) + '\n')
    evidence = {'schema': 1, 'inputs': {str(p): h for p, h in inputs.items()},
                'implementation_sha256': digest(Path(__file__)), 'output_sha256': digest(args.output),
                'coveredRecipes': covered, 'scope': 'exact concrete witnesses; partial container domain'}
    args.output.with_suffix('.witnesses.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print(json.dumps({'witnesses': len(covered), 'output_sha256': evidence['output_sha256']}))


if __name__ == '__main__':
    main()
