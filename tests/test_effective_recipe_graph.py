"""Small authenticated captures exercise graph coverage, typing, and freshness."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import effective_recipe_capture as capture
import effective_recipe_graph as m


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture_fixture(folder):
    """Real validator input: three live recipe identities and four typed tags."""
    folder.mkdir()
    (folder / 'cold-effective-payloads').mkdir()
    definitions = [
        ('recipe', 'example:normal', None, 'minecraft:crafting', 'minecraft:crafting_shapeless',
         {'type': 'minecraft:crafting_shapeless', 'ingredients': [{'item': 'minecraft:cobblestone'}],
          'result': {'id': 'minecraft:stone', 'count': 1}}),
        ('recipe', 'example:unsupported', None, 'example:dynamic', 'example:dynamic',
         {'type': 'example:dynamic', 'note': 'No numeric production rule is known.'}),
        ('recipe', 'almostunified:example', None, 'almostunified:client_recipe_tracker',
         'almostunified:client_recipe_tracker', {'type': 'almostunified:client_recipe_tracker'}),
        ('tag', 'example:ordered', 'minecraft:item', None, None, ['minecraft:stone', 'minecraft:dirt']),
        ('tag', 'example:empty', 'minecraft:item', None, None, []),
        ('tag', 'example:ordered', 'minecraft:block', None, None, ['minecraft:dirt', 'minecraft:stone']),
        ('tag', 'example:ordered', 'minecraft:fluid', None, None, ['minecraft:water', 'minecraft:lava']),
    ]
    entries, inventory = [], []
    for ordinal, (kind, rid, registry, recipe_type, serializer, value) in enumerate(definitions):
        text = json.dumps(value, ensure_ascii=False)
        row = {'ordinal': ordinal, 'kind': kind, 'id': rid, 'registryId': registry,
               'byteCount': len(text.encode('utf-8'))}
        if kind == 'recipe':
            row.update(type=recipe_type, serializer=serializer, representation='recipe_codec')
            inventory.append({'ordinal': len(inventory), 'id': rid, 'type': recipe_type, 'serializer': serializer})
        write_json(folder / 'cold-effective-payloads' / f'{ordinal:05d}.json', {**row, 'jsonText': text})
        entries.append({**row, 'payloadFile': f'kubejs/export/cold-effective-payloads/{ordinal:05d}.json'})
    report = {
        'schema': 2, 'status': 'COMPLETE', 'phase': 'complete', 'errors': [],
        'limits': capture.LIMITS, 'recipeIdentityVerified': True, 'orderedTagsVerified': True,
        'inventoryComplete': True, 'currentRecipeId': None, 'startedMillis': 100,
        'finishedMillis': 120, 'elapsedMillis': 20, 'activeTicks': 2, 'batches': 2,
        'maxBatchMillis': 10, 'recipeCount': 3, 'initialRecipeCount': 3,
        'codecRecipeCount': 3, 'adapterRecipeCount': 0, 'tagCount': 4, 'tagMemberCount': 6,
        'totalBytes': sum(e['byteCount'] for e in entries),
        'maxPayloadBytes': max(e['byteCount'] for e in entries), 'entries': entries,
    }
    write_json(folder / 'cold-effective-result.json', report)
    write_json(folder / 'cold-effective-inventory.json', {
        'schema': 2, 'complete': True, 'recipeIdentityVerified': True,
        'initialRecipeCount': 3, 'recipeCount': 3, 'entries': inventory,
    })
    return report


class Catalog:
    def __init__(self):
        self.metadata = {}

    def simple(self, kind, identity):
        resource = kind + ':' + identity
        self.metadata[resource] = {'kind': kind, 'id': identity}
        return resource


class MetadataOnly(Exception):
    classification = 'non-recipe-metadata'
    reason = 'Client recipe-list marker, not a production rule.'


def example_normalizer(row, payload, catalog, *, payload_sha256):
    if row['id'] == 'almostunified:example':
        raise MetadataOnly(MetadataOnly.reason)
    if row['id'] == 'example:unsupported':
        raise ValueError('No supported production accounting for this live recipe.')
    return [{
        'id': row['id'], 'type': row['serializer'], 'source': row['payloadFile'],
        'in': {catalog.simple('item', 'minecraft:cobblestone'): 1},
        'out': {catalog.simple('item', 'minecraft:stone'): 1}, 'catalyst': {},
        'fidelity': 'structural', 'requirements': {'normalizationOnly': True,
            'effectiveRecipe': {'id': row['id'], 'representation': row['representation'],
                                'recipeType': row['type'], 'serializer': row['serializer'],
                                'ordinal': row['ordinal'], 'payloadFile': row['payloadFile'],
                                'payloadSha256': payload_sha256, 'payload': copy.deepcopy(payload)}},
    }]


class EffectiveRecipeGraphTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.capture = self.root / 'capture'
        capture_fixture(self.capture)
        self.pins = {
            'report_sha256': digest(self.capture / 'cold-effective-result.json'),
            'inventory_sha256': digest(self.capture / 'cold-effective-inventory.json'),
            'payload_inventory_sha256': capture.validate(self.capture)['payloadInventorySha256'],
        }

    def load(self):
        return m.load_capture(self.capture, **self.pins)

    def assemble(self, **kwargs):
        validation, recipes, tags = self.load()
        self.assertEqual(validation['recipeCount'], 3)
        return m.assemble_graph(recipes, tags, Catalog(), normalizer=example_normalizer,
                                dynamic_error=MetadataOnly, **kwargs)

    def test_every_live_recipe_gets_a_disposition_including_unsupported_and_metadata(self):
        bundle = self.assemble()
        dispositions = {entry['id']: entry for entry in bundle['dispositions']}
        self.assertEqual(set(dispositions), {'example:normal', 'example:unsupported', 'almostunified:example'})
        self.assertEqual(dispositions['example:normal']['status'], 'normalized')
        self.assertEqual(dispositions['example:unsupported']['status'], 'unsupported')
        self.assertEqual(dispositions['almostunified:example']['status'], 'dynamic')
        self.assertEqual(dispositions['almostunified:example']['classification'], 'non-recipe-metadata')
        self.assertIn('No supported', dispositions['example:unsupported']['reason'])
        self.assertTrue(bundle['report']['allLiveIdsAccounted'])
        self.assertFalse(bundle['report']['normalizationComplete'])
        self.assertEqual(bundle['report']['sourceRecipes'], 3)
        self.assertEqual(bundle['report']['unsupportedRecipes'], 1)

    def test_typed_tags_preserve_member_order_empty_membership_and_distinct_provenance(self):
        bundle = self.assemble()
        inventory = {(entry['registryId'], entry['id']): entry for entry in bundle['tagInventory']}
        self.assertEqual(inventory[('minecraft:item', 'example:ordered')]['members'],
                         ['minecraft:stone', 'minecraft:dirt'])
        self.assertEqual(inventory[('minecraft:item', 'example:empty')]['members'], [])
        self.assertEqual(inventory[('minecraft:block', 'example:ordered')]['members'],
                         ['minecraft:dirt', 'minecraft:stone'])
        self.assertEqual(inventory[('minecraft:fluid', 'example:ordered')]['members'],
                         ['minecraft:water', 'minecraft:lava'])
        self.assertIn('tag:example:empty', bundle['graph']['resources'])
        expected = {
            ('item:minecraft:stone', 'tag:example:ordered', 0),
            ('item:minecraft:dirt', 'tag:example:ordered', 1),
            ('block:minecraft:dirt', 'block-tag:example:ordered', 0),
            ('block:minecraft:stone', 'block-tag:example:ordered', 1),
            ('fluid:minecraft:water', 'fluid-tag:example:ordered', 0),
            ('fluid:minecraft:lava', 'fluid-tag:example:ordered', 1),
        }
        actual = set()
        for process in bundle['graph']['processes']:
            requirements = process['requirements']
            if 'effectiveTag' not in requirements:
                self.assertIn('effectiveRecipe', requirements)
                continue
            self.assertNotIn('effectiveRecipe', requirements)
            proof = requirements['effectiveTag']
            source, = process['in']
            target, = process['out']
            actual.add((source, target, proof['memberOrdinal']))
            self.assertEqual(process['in'][source], 1)
            self.assertEqual(process['out'][target], 1)
            self.assertEqual(process['processKind'], 'relation')
            self.assertEqual(proof['payloadSha256'], inventory[(proof['registryId'], proof['id'])]['payloadSha256'])
            self.assertEqual(process['source'], proof['payloadFile'])
        self.assertEqual(actual, expected)

    def test_recipe_provenance_uses_original_inner_utf8_bytes(self):
        bundle = self.assemble()
        process, = [p for p in bundle['graph']['processes'] if p['id'] == 'example:normal']
        wrapper = json.loads((self.capture / 'cold-effective-payloads/00000.json').read_text())
        expected = hashlib.sha256(wrapper['jsonText'].encode('utf-8')).hexdigest()
        proof = process['requirements']['effectiveRecipe']
        self.assertEqual(proof['payloadSha256'], expected)
        self.assertNotEqual(proof['payloadSha256'], digest(self.capture / 'cold-effective-payloads/00000.json'))
        self.assertEqual(proof['payload'], json.loads(wrapper['jsonText']))
        self.assertNotIn('effectiveTag', process['requirements'])

    def test_authenticated_capture_loader_rejects_manifest_drift(self):
        for relative in ('cold-effective-result.json', 'cold-effective-inventory.json'):
            with self.subTest(relative=relative):
                path = self.capture / relative
                before = path.read_bytes()
                path.write_bytes(before + b' ')
                try:
                    with self.assertRaises(ValueError):
                        self.load()
                finally:
                    path.write_bytes(before)

    def test_authenticated_capture_loader_rejects_changed_inner_payload(self):
        path = self.capture / 'cold-effective-payloads/00000.json'
        value = json.loads(path.read_text())
        # Same byte length: an old byte-count check alone would miss this.
        value['jsonText'] = value['jsonText'].replace('minecraft:stone', 'minecraft:glass')
        write_json(path, value)
        with self.assertRaises(ValueError):
            self.load()

    def test_payload_change_after_validation_is_not_accepted_on_second_read(self):
        actual_validate = m.validate
        changed = False

        def validate_then_change(folder):
            nonlocal changed
            result = actual_validate(folder)
            if not changed:
                path = self.capture / 'cold-effective-payloads/00000.json'
                wrapper = json.loads(path.read_text())
                wrapper['jsonText'] = wrapper['jsonText'].replace('minecraft:stone', 'minecraft:glass')
                write_json(path, wrapper)
                changed = True
            return result

        with patch.object(m, 'validate', side_effect=validate_then_change), self.assertRaises(ValueError):
            self.load()

    def test_noncanonical_payload_path_is_rejected_even_with_rehashed_report(self):
        path = self.capture / 'cold-effective-result.json'
        value = json.loads(path.read_text())
        value['entries'][0]['payloadFile'] = 'kubejs/export/cold-effective-payloads/../escape.json'
        write_json(path, value)
        self.pins['report_sha256'] = digest(path)
        with self.assertRaises(ValueError):
            self.load()

    def test_existing_output_is_never_overwritten(self):
        output = self.root / 'output'
        bundle = self.assemble()
        m.save_bundle(output, bundle)
        before = {p.relative_to(output).as_posix(): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        changed = copy.deepcopy(bundle)
        changed['report']['unexpected'] = 'second build must not overwrite first evidence'
        with self.assertRaises((ValueError, FileExistsError)):
            m.save_bundle(output, changed)
        after = {p.relative_to(output).as_posix(): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        self.assertTrue(before)
        self.assertEqual(after, before)

    def test_pack_and_builder_source_pins_reject_changed_bytes(self):
        base = self.root / 'pinned'
        relative_paths = ('pack/pack.toml', 'pack/index.toml', 'scripts/effective_recipe_graph.py')
        for relative in relative_paths:
            path = base / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('reviewed input\n')
        pins = {relative: digest(base / relative) for relative in relative_paths}
        m.verify_file_pins(base, pins)
        for relative in relative_paths:
            with self.subTest(relative=relative):
                path = base / relative
                before = path.read_bytes()
                path.write_bytes(b'unreviewed input\n')
                try:
                    with self.assertRaises(ValueError):
                        m.verify_file_pins(base, pins)
                finally:
                    path.write_bytes(before)

    def test_file_pin_paths_cannot_escape_or_alias_the_reviewed_root(self):
        base = self.root / 'pinned'
        base.mkdir()
        target = base / 'source.py'
        target.write_text('reviewed input\n')
        outside = self.root / 'outside.py'
        outside.write_bytes(target.read_bytes())
        alias = base / 'alias.py'
        alias.symlink_to(target)
        for relative in ('../outside.py', str(outside), './source.py', 'alias.py'):
            with self.subTest(relative=relative), self.assertRaises(ValueError):
                m.verify_file_pins(base, {relative: digest(target)})

    def test_duplicate_live_identity_is_rejected_even_if_process_ids_differ(self):
        _, recipes, tags = self.load()
        count = 0
        duplicate_row = copy.deepcopy(recipes[0][0])
        duplicate_row.update(ordinal=7, payloadFile='kubejs/export/cold-effective-payloads/00007.json')
        duplicate = (duplicate_row, copy.deepcopy(recipes[0][1]), recipes[0][2])

        def distinct_process_ids(row, payload, catalog, *, payload_sha256):
            nonlocal count
            result = example_normalizer(row, payload, catalog, payload_sha256=payload_sha256)
            count += 1
            result[0]['id'] = f'example:distinct_{count}'
            return result

        with self.assertRaises(ValueError):
            m.assemble_graph([recipes[0], duplicate], tags, Catalog(),
                             normalizer=distinct_process_ids)

    def test_duplicate_normalized_process_ids_are_rejected(self):
        _, recipes, tags = self.load()

        def duplicate_process_ids(row, payload, catalog, *, payload_sha256):
            record, = example_normalizer(row, payload, catalog, payload_sha256=payload_sha256)
            return [record, copy.deepcopy(record)]

        with self.assertRaises(ValueError):
            m.assemble_graph([recipes[0]], tags, Catalog(), normalizer=duplicate_process_ids)

    def test_historical_support_is_explicitly_separate_and_not_fresh(self):
        historical = {'id': 'example:historical_machine', 'type': 'example:dynamic',
                      'in': {'item:minecraft:cobblestone': 2}, 'out': {'item:minecraft:stone': 1},
                      'catalyst': {}, 'source': 'older/runtime-semantics.json',
                      'requirements': {'existingConstraint': 'preserve me'}, 'fidelity': 'contextual'}
        before = copy.deepcopy(historical)
        lineage = {'manifestSha256': 'b' * 64,
                   'scope': 'Historical support; no fresh execution witness.'}
        bundle = self.assemble(historical_processes=[historical], lineage=lineage)
        process, = [p for p in bundle['graph']['processes'] if p['id'] == historical['id']]
        self.assertEqual(process['source'], 'historical-support:older/runtime-semantics.json')
        self.assertEqual(process['requirements']['supportLineage'], lineage)
        self.assertNotIn('effectiveRecipe', process['requirements'])
        self.assertNotIn('effectiveTag', process['requirements'])
        self.assertEqual(process['fidelity'], 'contextual')
        self.assertFalse(bundle['qualification']['executionWitnessesRefreshed'])
        self.assertEqual(bundle['qualification']['historicalSupport'], lineage)
        self.assertEqual(historical, before)
        process['requirements']['supportLineage']['scope'] = 'changed output'
        self.assertEqual(lineage['scope'], 'Historical support; no fresh execution witness.')
        with self.assertRaises(ValueError):
            self.assemble(historical_processes=[historical])

    def test_empty_normalizer_result_is_retained_as_unsupported_not_silently_omitted(self):
        _, recipes, tags = self.load()
        bundle = m.assemble_graph([recipes[0]], tags, Catalog(),
                                  normalizer=lambda *args, **kwargs: [])
        self.assertEqual(len(bundle['dispositions']), 1)
        self.assertEqual(bundle['dispositions'][0]['id'], 'example:normal')
        self.assertEqual(bundle['dispositions'][0]['status'], 'unsupported')
        self.assertFalse(bundle['report']['normalizationComplete'])
        self.assertTrue(bundle['report']['allLiveIdsAccounted'])

    def test_empty_historical_chemical_tag_is_preserved_but_requires_lineage(self):
        _, recipes, tags = self.load()
        catalog = Catalog()
        resource = catalog.simple('chemical-tag', 'example:historical_empty')
        lineage = {'scope': 'Historical tag support, not a current captured registry.'}
        bundle = m.assemble_graph([recipes[0]], tags, catalog, normalizer=example_normalizer,
                                  historical_resources={resource}, lineage=lineage)
        self.assertIn(resource, bundle['graph']['resources'])
        self.assertEqual(bundle['graph']['resourceMetadata'][resource]['kind'], 'chemical-tag')
        self.assertFalse(bundle['qualification']['executionWitnessesRefreshed'])
        with self.assertRaises(ValueError):
            m.assemble_graph([recipes[0]], tags, catalog, normalizer=example_normalizer,
                             historical_resources={resource})

    def test_cli_rejects_repository_source_pin_drift_before_external_dependencies(self):
        repository = Path(__file__).parents[1]
        names = ('effective_recipe_graph.py', 'effective_recipe_capture.py',
                 'effective_recipe_normalization.py', 'quest_graph_lineage.py', 'runtime_capture.py')
        source_pins = {'scripts/' + name: digest(repository / 'scripts' / name) for name in names}
        source_pins['scripts/effective_recipe_normalization.py'] = '0' * 64
        pins_file = self.root / 'pins.json'
        write_json(pins_file, {'repoSources': source_pins})
        args = []
        for name in ('capture', 'support', 'pack', 'workbench', 'out'):
            args.extend(['--' + name, str(self.root / name)])
        args.extend(['--pins', str(pins_file), '--pins-sha256', digest(pins_file)])
        with patch.object(m, 'authenticate_inputs') as authenticate:
            with self.assertRaisesRegex(ValueError, 'pinned file drift'):
                m.main(args)
            authenticate.assert_not_called()

    def test_runtime_support_direct_references_get_only_registry_backed_metadata(self):
        _, recipes, tags = self.load()
        catalog = Catalog()
        catalog.registry_kinds = {'example:tritium': {'chemical'}, 'example:steam': {'fluid'},
                                  'example:casing': {'item'}}
        historical = {'id': 'mekanismgenerators:runtime/fusion/burn', 'type': 'runtime:operation',
                      'in': {'chemical:example:tritium': 2},
                      'out': {'energy:mekanismgenerators:fusion_heat': 100, 'fluid:example:steam': 1},
                      'catalyst': {'item:example:casing': 1}, 'source': 'runtime-operations',
                      'requirements': {}, 'fidelity': 'contextual'}
        lineage = {'scope': 'Authenticated historical runtime support, no fresh witness.'}
        before = copy.deepcopy(historical)
        bundle = m.assemble_graph([recipes[0]], tags, catalog, normalizer=example_normalizer,
                                  historical_processes=[historical], lineage=lineage)
        metadata = bundle['graph']['resourceMetadata']
        for resource in ('chemical:example:tritium', 'fluid:example:steam', 'item:example:casing'):
            self.assertEqual(metadata[resource]['origin'], 'authenticated-historical-registry')
            self.assertEqual(metadata[resource]['supportLineage'], lineage)
        energy = metadata['energy:mekanismgenerators:fusion_heat']
        self.assertEqual(energy['sourceProcess'], historical['id'])
        self.assertEqual(energy['origin'], 'synthetic-installed-operation')
        self.assertEqual(historical, before)
        self.assertFalse(bundle['qualification']['executionWitnessesRefreshed'])

    def test_historical_metadata_rejects_unknown_wrong_kind_and_unproved_energy(self):
        for resource in ('item:example:missing', 'item:example:chemical',
                         'choice:example:unknown', 'energy:example:unknown',
                         'energy:mekanismgenerators:fusion_heat'):
            with self.subTest(resource=resource):
                catalog = Catalog()
                catalog.registry_kinds = {'example:chemical': {'chemical'}}
                with self.assertRaises(ValueError):
                    m.assemble_graph([], [], catalog, historical_resources={resource},
                                     lineage={'scope': 'historical'})

    def test_support_metadata_repair_does_not_mask_missing_live_recipe_metadata(self):
        _, recipes, _ = self.load()

        def broken_normalizer(row, payload, catalog, *, payload_sha256):
            result = example_normalizer(row, payload, catalog, payload_sha256=payload_sha256)
            result[0]['out'] = {'item:example:unregistered': 1}
            return result

        with self.assertRaisesRegex(ValueError, 'resource metadata missing'):
            m.assemble_graph([recipes[0]], [], Catalog(), normalizer=broken_normalizer,
                             lineage={'scope': 'historical'})


if __name__ == '__main__':
    unittest.main()
