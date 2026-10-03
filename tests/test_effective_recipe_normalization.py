"""Boundary and material-accounting checks for effective recipe evidence.

Fixtures are small declared examples. They do not require a runtime capture or
the external workbench package, and do not assert recipe execution fidelity.
"""
import copy
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import effective_recipe_normalization as m


SHA = 'a' * 64
REPRESENTATION = 'vanilla_shaped_effective_v1'

# Patterns are the ten reviewed live geometries, including boundary holes.
# Counts below are declared separately so a dropped/repeated slot is observable.
SHAPES = {
    'item_conductor_whistle': ('GG/GG/GG', {'G': 'c:ingots/gold'}, {'c:ingots/gold': 6}),
    'item_golden_spike': ('GG/G./G.', {'G': 'c:ingots/gold'}, {'c:ingots/gold': 4}),
    'item_hook': ('SS/S./S.', {'S': 'c:ingots/steel'}, {'c:ingots/steel': 4}),
    'item_large_wrench': ('.S./SSS/S.S', {'S': 'c:ingots/steel'}, {'c:ingots/steel': 6}),
    'item_manual': ('S.S/SBS/S.S', {'S': 'c:ingots/steel', 'B': 'c:book'}, {'c:ingots/steel': 6, 'c:book': 1}),
    'item_paint_brush': ('W/I/R', {'W': 'minecraft:wool', 'I': 'c:ingots/iron', 'R': 'c:rods/wooden'}, {'minecraft:wool': 1, 'c:ingots/iron': 1, 'c:rods/wooden': 1}),
    'item_radio_control_card': ('.B./TIT/.D.', {'B': 'c:barsiron', 'T': 'oc:materialtransistor', 'I': 'c:ingots/iron', 'D': 'oc:datacard1'}, {'c:barsiron': 1, 'oc:materialtransistor': 2, 'c:ingots/iron': 1, 'oc:datacard1': 1}),
    'item_rail': ('S.S/SPS/S.S', {'S': 'c:ingots/steel', 'P': 'c:paper'}, {'c:ingots/steel': 6, 'c:paper': 1}),
    'item_switch_key': ('.S/.S/SS', {'S': 'c:ingots/steel'}, {'c:ingots/steel': 4}),
    'item_track_exchanger': ('GGG/WIR/GDG', {'G': 'c:glass_panes', 'W': 'c:item_large_wrench', 'I': 'c:ingots/iron', 'R': 'c:item_rail', 'D': 'c:dusts/redstone'}, {'c:glass_panes': 5, 'c:item_large_wrench': 1, 'c:ingots/iron': 1, 'c:item_rail': 1, 'c:dusts/redstone': 1}),
}


def adapter_fixture(name='item_radio_control_card'):
    pattern, symbols, _ = SHAPES[name]
    lines = pattern.split('/')
    rid = 'immersiverailroading:' + name
    payload = {
        'type': 'minecraft:crafting_shaped',
        'recipeType': 'minecraft:crafting',
        'serializer': 'minecraft:crafting_shaped',
        'adapterVersion': REPRESENTATION,
        'originalCodecFailure': 'Cannot encode unpacked recipe',
        'exactClass': 'net.minecraft.world.item.crafting.ShapedRecipe',
        'width': len(lines[0]), 'height': len(lines),
        'ingredients': [([] if symbol == '.' else {'tag': symbols[symbol]})
                        for line in lines for symbol in line],
        'result': {'id': rid, 'count': 1},
        'group': '', 'category': 'misc', 'showNotification': True,
    }
    return recipe_row(rid, REPRESENTATION, 'minecraft:crafting', payload['serializer']), payload


def recipe_row(rid, representation='recipe_codec', recipe_type='create:sequenced_assembly', serializer=None):
    return {'kind': 'recipe', 'id': rid, 'representation': representation,
            'type': recipe_type, 'serializer': serializer or recipe_type,
            'ordinal': 7, 'payloadFile': 'kubejs/export/cold-effective-payloads/00007.json'}


def sequence_fixture(loops=5):
    parent = {'tag': 'c:plates/gold'}
    transitional = {'item': 'create:incomplete_precision_mechanism'}
    steps = []
    for position, side in enumerate(({'item': 'create:cogwheel'},
                                     {'item': 'create:large_cogwheel'},
                                     {'tag': 'c:nuggets/iron'})):
        steps.append({'type': 'create:deploying',
                      'ingredients': [[copy.deepcopy(transitional), copy.deepcopy(parent)]
                                      if position == 0 else copy.deepcopy(transitional), side],
                      'results': [{'id': 'create:incomplete_precision_mechanism'}]})
    payload = {'type': 'create:sequenced_assembly', 'ingredient': parent,
               'transitional_item': {'id': 'create:incomplete_precision_mechanism'},
               'sequence': steps, 'loops': loops,
               'results': [{'id': 'create:precision_mechanism', 'count': 1}]}
    return recipe_row('create:sequenced_assembly/precision_mechanism'), payload


def track_sequence_fixture(alternative_nuggets=False):
    """Small copied shapes from captured wide umbran and narrow bamboo tracks."""
    if alternative_nuggets:
        suffix, parent = 'bamboo_narrow', {'item': 'minecraft:bamboo'}
        side = [{'tag': 'c:nuggets/iron'}, {'tag': 'c:nuggets/zinc'}]
    else:
        suffix = 'biomesoplenty_umbran_wide'
        parent = {'item': 'railways:track_biomesoplenty_umbran'}
        side = {'tag': 'railways:compat_slabs/biomesoplenty/umbran'}
    transitional = 'railways:track_incomplete_' + suffix
    steps = []
    for kind in ('cutting', 'deploying', 'pressing'):
        ingredients = [[{'item': transitional}, copy.deepcopy(parent)]] if kind == 'cutting' else [{'item': transitional}]
        if kind == 'deploying':
            ingredients.append(side)
        steps.append({'type': 'create:' + kind, 'ingredients': ingredients,
                      'results': [{'id': transitional}]})
    payload = {'type': 'create:sequenced_assembly', 'ingredient': parent,
               'transitional_item': {'id': transitional}, 'sequence': steps,
               'results': [{'id': 'railways:track_' + suffix}]}
    return recipe_row('railways:sequenced_assembly/track_' + suffix), payload


def filling_sequence_fixture():
    """Captured sturdy-sheet shape: 500 mB lava followed by two press steps."""
    transitional = 'create:unprocessed_obsidian_sheet'
    parent = {'tag': 'c:dusts/obsidian'}
    payload = {
        'type': 'create:sequenced_assembly', 'ingredient': parent,
        'transitional_item': {'id': transitional},
        'sequence': [
            {'type': 'create:filling',
             'ingredients': [[{'item': transitional}, copy.deepcopy(parent)],
                             {'type': 'neoforge:single', 'fluid': 'minecraft:lava', 'amount': 500}],
             'results': [{'id': transitional}]},
            {'type': 'create:pressing', 'ingredients': [{'item': transitional}],
             'results': [{'id': transitional}]},
            {'type': 'create:pressing', 'ingredients': [{'item': transitional}],
             'results': [{'id': transitional}]},
        ],
        'results': [{'id': 'create:sturdy_sheet'}],
    }
    return recipe_row('create:sequenced_assembly/sturdy_sheet'), payload


def material(ingredient):
    """A deliberately tiny downstream consumer, not the production normalizer."""
    if not isinstance(ingredient, dict) or len(ingredient) != 1:
        raise AssertionError('Ambiguous/contextual ingredient reached downstream accounting')
    kind, value = next(iter(ingredient.items()))
    if kind not in ('item', 'tag') or not isinstance(value, str):
        raise AssertionError('Unexpected test ingredient')
    return kind + ':' + value


class ExampleSpec:
    def __init__(self, inputs, outputs):
        self.inputs, self.outputs = inputs, outputs

    def as_graph_record(self, identity, recipe_type, source):
        return {'id': identity, 'type': recipe_type, 'source': source,
                'in': dict(self.inputs), 'out': dict(self.outputs), 'catalyst': {},
                'fidelity': 'exact', 'requirements': {'cyclePolicy': 'safe', 'downstreamFlag': 'retained'}}


class AccountingConsumer:
    """Model only the plain input/count contract delegated by the adapter.

    It cannot interpret an effective first-step OR or identify adapter formats.
    Consequently tests fail if contextual terms leak across that boundary.
    """
    def __init__(self):
        self.calls = []

    def __call__(self, payload, catalog):
        self.calls.append((copy.deepcopy(payload), catalog))
        inputs = Counter()
        if payload['type'] == 'create:sequenced_assembly':
            inputs[material(payload['ingredient'])] += 1
            transitional = 'item:' + payload['transitional_item']['id']
            for step in payload['sequence']:
                for ingredient in step['ingredients']:
                    if isinstance(ingredient, dict) and ingredient.get('type') == 'neoforge:single':
                        inputs['fluid:' + ingredient['fluid']] += ingredient['amount'] * payload.get('loops', 1)
                        continue
                    key = material(ingredient)
                    if key != transitional:
                        inputs[key] += payload.get('loops', 1)
            result = payload['results'][0]
        else:
            for ingredient in payload['ingredients']:
                inputs[material(ingredient)] += 1
            result = payload['result']
        return [ExampleSpec(inputs, {'item:' + result['id']: result.get('count', 1)})]


class EffectiveRecipeNormalizationTests(unittest.TestCase):
    def setUp(self):
        self.consumer = AccountingConsumer()
        # Empty bound tags must survive as requirements, unlike empty grid cells.
        self.catalog = {'tags': {'oc:materialtransistor': [], 'oc:datacard1': []}}

    def normalize(self, row, payload, **kwargs):
        return m.normalize_effective_recipe(row, payload, self.catalog,
                                            payload_sha256=SHA,
                                            normalize_recipe=self.consumer, **kwargs)

    def test_all_ten_reviewed_shapes_preserve_material_counts_and_geometry(self):
        for name, (_, _, expected) in SHAPES.items():
            with self.subTest(name=name):
                row, payload = adapter_fixture(name)
                before = copy.deepcopy(payload)
                processes = self.normalize(row, payload)
                self.assertEqual(len(processes), 1)
                process = processes[0]
                self.assertEqual(process['in'], {'tag:' + key: count for key, count in expected.items()})
                self.assertEqual(process['out'], {'item:immersiverailroading:' + name: 1})
                self.assertEqual(process['requirements']['shapedGeometry'], {
                    'width': payload['width'], 'height': payload['height'],
                    'orderedIngredients': payload['ingredients']})
                self.assertEqual(process['fidelity'], 'structural')
                self.assertEqual(process['requirements']['cyclePolicy'], 'review')
                self.assertEqual(payload, before)

    def test_empty_tag_stays_required_while_empty_grid_slots_are_removed(self):
        row, payload = adapter_fixture()
        process, = self.normalize(row, payload)
        self.assertEqual(process['in']['tag:oc:materialtransistor'], 2)
        self.assertEqual(process['in']['tag:oc:datacard1'], 1)
        downstream, catalog = self.consumer.calls[-1]
        self.assertIs(catalog, self.catalog)
        self.assertEqual(len(downstream['ingredients']), 5)
        self.assertNotIn([], downstream['ingredients'])
        self.assertEqual(process['requirements']['shapedGeometry']['orderedIngredients'].count([]), 4)

    def test_full_result_components_and_provenance_are_not_aliased_or_discarded(self):
        row, payload = adapter_fixture('item_manual')
        payload['result'].update(count=2, components={
            'minecraft:custom_name': '철도 설명서',
            'minecraft:custom_data': {'nested': [1, {'route': 'A'}]}})
        payload.update(group='한글', category='equipment', showNotification=False)
        expected = copy.deepcopy(payload)
        original_row = copy.deepcopy(row)
        process, = self.normalize(row, payload)
        self.assertEqual(process['out'], {'item:immersiverailroading:item_manual': 2})
        provenance = process['requirements']['effectiveRecipe']
        for field, value in {
            'id': row['id'], 'representation': row['representation'],
            'recipeType': row['type'], 'serializer': row['serializer'],
            'ordinal': 7, 'payloadFile': row['payloadFile'], 'payloadSha256': SHA,
            'payload': expected}.items():
            self.assertEqual(provenance[field], value)
        self.assertEqual(self.consumer.calls[-1][0]['result'], expected['result'])
        self.assertEqual(row, original_row)
        payload['result']['components']['minecraft:custom_data']['nested'].append('later edit')
        payload['ingredients'][0]['tag'] = 'example:changed'
        row['id'] = 'example:changed'
        self.assertEqual(provenance['payload'], expected)
        self.assertEqual(provenance['id'], original_row['id'])

    def test_unreviewed_adapter_identity_class_and_failure_are_rejected_before_delegation(self):
        cases = [
            ('unreviewed ID', lambda r, p: r.update(id='example:unknown')),
            ('subclass', lambda r, p: p.update(exactClass='example.CustomShapedRecipe')),
            ('other codec failure', lambda r, p: p.update(originalCodecFailure='Different error')),
            ('almost same failure', lambda r, p: p.update(originalCodecFailure='Cannot encode unpacked recipe ')),
            ('serializer drift', lambda r, p: r.update(serializer='example:custom')),
            ('recipe type drift', lambda r, p: r.update(type='example:custom')),
            ('adapter version drift', lambda r, p: p.update(adapterVersion='vanilla_shaped_effective_v2')),
            ('missing guard', lambda r, p: p.pop('exactClass')),
        ]
        for label, mutate in cases:
            with self.subTest(label=label):
                row, payload = adapter_fixture()
                mutate(row, payload)
                calls = len(self.consumer.calls)
                with self.assertRaises(m.UnsupportedEffectiveRecipe):
                    self.normalize(row, payload)
                self.assertEqual(len(self.consumer.calls), calls)

    def test_bad_dimensions_slots_and_result_fail_closed(self):
        changes = [
            lambda p: p.update(width=True), lambda p: p.update(height=0),
            lambda p: p.update(width=4), lambda p: p.update(ingredients=p['ingredients'][:-1]),
            lambda p: p['ingredients'].__setitem__(0, {}),
            lambda p: p['ingredients'].__setitem__(0, [None]),
            lambda p: p['ingredients'].__setitem__(0, [[]]),
            lambda p: p['ingredients'].__setitem__(0, [[{'tag': 'c:ingots/iron'}]]),
            lambda p: p['ingredients'].__setitem__(0, {'tag': ''}),
            lambda p: p.update(result={'id': 'invalid'}),
            lambda p: p['result'].update(count=True),
            lambda p: p['result'].update(count=0),
            lambda p: p['result'].update(components=[]),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                row, payload = adapter_fixture()
                change(payload)
                with self.assertRaises(m.UnsupportedEffectiveRecipe):
                    self.normalize(row, payload)

    def test_create_parent_is_consumed_once_and_side_ingredients_once_per_loop(self):
        for loops in (1, 5):
            with self.subTest(loops=loops):
                row, payload = sequence_fixture(loops)
                before = copy.deepcopy(payload)
                process, = self.normalize(row, payload)
                self.assertEqual(process['in'], {
                    'tag:c:plates/gold': 1,
                    'item:create:cogwheel': loops,
                    'item:create:large_cogwheel': loops,
                    'tag:c:nuggets/iron': loops,
                })
                self.assertEqual(process['out'], {'item:create:precision_mechanism': 1})
                self.assertNotIn('item:create:incomplete_precision_mechanism', process['in'])
                self.assertEqual(process['fidelity'], 'structural')
                self.assertEqual(process['requirements']['cyclePolicy'], 'review')
                self.assertEqual(process['requirements']['effectiveRecipe']['payload'], before)
                self.assertEqual(process['requirements']['sequenceContext']['orderedSteps'], before['sequence'])
                self.assertEqual(process['requirements']['sequenceContext']['loops'], loops)
                self.assertEqual(payload, before)
                delegated = self.consumer.calls[-1][0]
                self.assertEqual(delegated['sequence'][0]['ingredients'][0],
                                 {'item': 'create:incomplete_precision_mechanism'})
                self.assertEqual(delegated['ingredient'], {'tag': 'c:plates/gold'})

    def test_create_unproven_alternatives_and_context_are_rejected(self):
        changes = [
            lambda p: p['sequence'][0]['ingredients'].__setitem__(0, [
                {'item': 'create:incomplete_precision_mechanism'}, {'item': 'minecraft:dirt'}]),
            lambda p: p['sequence'][0]['ingredients'][0].append({'item': 'minecraft:dirt'}),
            lambda p: p['sequence'][1]['ingredients'].__setitem__(0, copy.deepcopy(p['sequence'][0]['ingredients'][0])),
            lambda p: p['sequence'][0].update(keep_held_item=True),
            lambda p: p['sequence'][0].update(type='example:unknown_processing'),
            lambda p: p['sequence'][0]['results'][0].update(id='minecraft:diamond'),
            lambda p: p.update(loops=0), lambda p: p.update(loops=True),
        ]
        for kind in ('neoforge:compound', 'neoforge:or'):
            for field in ('children', 'ingredients'):
                changes.append(lambda p, kind=kind, field=field:
                    p['sequence'][0]['ingredients'].__setitem__(0, {
                        'type': kind,
                        field: copy.deepcopy(p['sequence'][0]['ingredients'][0]),
                    }))
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                row, payload = sequence_fixture()
                change(payload)
                calls = len(self.consumer.calls)
                with self.assertRaises(m.UnsupportedEffectiveRecipe):
                    self.normalize(row, payload)
                self.assertEqual(len(self.consumer.calls), calls)

    def test_cutting_and_pressing_add_no_material_to_wide_track(self):
        row, payload = track_sequence_fixture()
        before = copy.deepcopy(payload)
        process, = self.normalize(row, payload)
        self.assertEqual(process['in'], {
            'item:railways:track_biomesoplenty_umbran': 1,
            'tag:railways:compat_slabs/biomesoplenty/umbran': 1,
        })
        self.assertEqual(process['out'], {'item:railways:track_biomesoplenty_umbran_wide': 1})
        self.assertEqual(process['requirements']['sequenceContext']['loops'], 1)
        self.assertEqual(process['requirements']['sequenceContext']['orderedSteps'], before['sequence'])
        self.assertEqual(payload, before)

    def test_sturdy_sheet_filling_repeats_fluid_but_not_parent_input(self):
        for loops, expected_lava in ((None, 500), (3, 1500)):
            with self.subTest(loops=loops):
                row, payload = filling_sequence_fixture()
                if loops is not None:
                    payload['loops'] = loops
                before = copy.deepcopy(payload)
                process, = self.normalize(row, payload)
                self.assertEqual(process['in'], {'tag:c:dusts/obsidian': 1, 'fluid:minecraft:lava': expected_lava})
                self.assertEqual(process['out'], {'item:create:sturdy_sheet': 1})
                self.assertEqual(process['requirements']['effectiveRecipe']['payload'], before)
                self.assertEqual(self.consumer.calls[-1][0]['sequence'][0]['ingredients'][1],
                                 {'type': 'neoforge:single', 'fluid': 'minecraft:lava', 'amount': 500})
                self.assertEqual(payload, before)

    def test_narrow_track_side_alternatives_remain_either_iron_or_zinc(self):
        def alternate_consumer(decoded, catalog):
            # The downstream implementation owns alternative expansion. This
            # fixture consumer supports exactly this one side-choice boundary.
            self.assertEqual(decoded['sequence'][0]['ingredients'][0],
                             {'item': 'railways:track_incomplete_bamboo_narrow'})
            choices = decoded['sequence'][1]['ingredients'][1]
            self.assertEqual(choices, [{'tag': 'c:nuggets/iron'}, {'tag': 'c:nuggets/zinc'}])
            specs = []
            for choice in choices:
                branch = copy.deepcopy(decoded)
                branch['sequence'][1]['ingredients'][1] = choice
                specs.extend(self.consumer(branch, catalog))
            return specs

        row, payload = track_sequence_fixture(alternative_nuggets=True)
        payload['loops'] = 3
        records = m.normalize_effective_recipe(row, payload, self.catalog, payload_sha256=SHA,
                                                normalize_recipe=alternate_consumer)
        self.assertEqual(len(records), 2)
        self.assertEqual([record['in'] for record in records], [
            {'item:minecraft:bamboo': 1, 'tag:c:nuggets/iron': 3},
            {'item:minecraft:bamboo': 1, 'tag:c:nuggets/zinc': 3},
        ])
        self.assertTrue(all(record['out'] == {'item:railways:track_bamboo_narrow': 1} for record in records))

    def test_unreviewed_fluid_and_material_free_step_shapes_fail_closed(self):
        changes = [
            lambda p: p['sequence'][0]['ingredients'][1].update(amount=0),
            lambda p: p['sequence'][0]['ingredients'][1].update(amount=True),
            lambda p: p['sequence'][0]['ingredients'][1].update(type='neoforge:tag'),
            lambda p: p['sequence'][0]['ingredients'][1].update(fluid='invalid'),
            lambda p: p['sequence'][0]['ingredients'][1].update(components={'example:unknown': True}),
            lambda p: p['sequence'][0]['ingredients'].pop(),
            lambda p: p['sequence'][1]['ingredients'].append({'item': 'minecraft:iron_ingot'}),
            lambda p: p['sequence'][0].update(keep_held_item=True),
            lambda p: p['sequence'][1].update(heat_requirement='heated'),
            lambda p: p['sequence'][1].update(processing_time=-1),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                row, payload = filling_sequence_fixture()
                change(payload)
                with self.assertRaises(m.UnsupportedEffectiveRecipe):
                    self.normalize(row, payload)

    def test_reviewed_processing_metadata_survives_projection(self):
        row, payload = track_sequence_fixture()
        payload['sequence'][0].update(processing_time=100, heat_requirement='none')
        payload['sequence'][2].update(processing_time=0)
        before = copy.deepcopy(payload)
        process, = self.normalize(row, payload)
        self.assertEqual(process['requirements']['sequenceContext']['orderedSteps'], before['sequence'])
        delegated = self.consumer.calls[-1][0]
        self.assertEqual(delegated['sequence'][0]['processing_time'], 100)
        self.assertEqual(delegated['sequence'][0]['heat_requirement'], 'none')
        self.assertEqual(delegated['sequence'][2]['processing_time'], 0)

    def test_ordinary_codec_keeps_downstream_classification_and_metadata(self):
        row = recipe_row('example:plain', recipe_type='minecraft:crafting', serializer='minecraft:crafting_shapeless')
        payload = {'type': 'minecraft:crafting_shapeless',
                   'ingredients': [{'item': 'minecraft:iron_ingot'}],
                   'result': {'id': 'minecraft:iron_nugget', 'count': 9}}
        process, = self.normalize(row, payload)
        self.assertEqual(process['in'], {'item:minecraft:iron_ingot': 1})
        self.assertEqual(process['out'], {'item:minecraft:iron_nugget': 9})
        self.assertEqual(process['fidelity'], 'exact')
        self.assertEqual(process['requirements']['cyclePolicy'], 'safe')
        self.assertEqual(process['requirements']['downstreamFlag'], 'retained')
        self.assertEqual(self.consumer.calls[-1][0], payload)

    def test_special_projection_does_not_promote_weaker_downstream_evidence(self):
        class ClassifiedSpec(ExampleSpec):
            def as_graph_record(self, *args):
                record = super().as_graph_record(*args)
                record['fidelity'] = label
                return record

        for label in ('structural', 'contextual', 'opaque'):
            with self.subTest(label=label):
                row, payload = adapter_fixture()
                process, = m.normalize_effective_recipe(
                    row, payload, self.catalog, payload_sha256=SHA,
                    normalize_recipe=lambda decoded, catalog: [ClassifiedSpec({}, {})])
                self.assertEqual(process['fidelity'], label)
                self.assertEqual(process['requirements']['cyclePolicy'], 'review')
                self.assertEqual(process['requirements']['normalizerFidelity'], label)

    def test_missing_disposition_and_existing_provenance_are_rejected(self):
        class ConflictingSpec(ExampleSpec):
            def as_graph_record(self, *args):
                record = super().as_graph_record(*args)
                record['requirements'][reserved] = 'untrusted previous attribution'
                return record

        row, payload = adapter_fixture()
        with self.assertRaises(m.UnsupportedEffectiveRecipe):
            m.normalize_effective_recipe(row, payload, self.catalog, payload_sha256=SHA,
                                         normalize_recipe=lambda decoded, catalog: [])
        for reserved in ('effectiveRecipe', 'normalizationOnly', 'effectiveEvidence'):
            with self.subTest(reserved=reserved), self.assertRaises(m.UnsupportedEffectiveRecipe):
                m.normalize_effective_recipe(
                    row, payload, self.catalog, payload_sha256=SHA,
                    normalize_recipe=lambda decoded, catalog: [ConflictingSpec({}, {})])

    def test_untrusted_row_metadata_does_not_reach_consumer(self):
        for fields in ({'kind': 'tag'}, {'ordinal': True}, {'id': 'invalid'},
                       {'representation': 'raw_json'}):
            row, payload = adapter_fixture()
            row.update(fields)
            with self.subTest(fields=fields), self.assertRaises(m.UnsupportedEffectiveRecipe):
                self.normalize(row, payload)
        row, payload = adapter_fixture()
        for digest in ('', 'A' * 64, '0' * 63, 'not-a-digest'):
            with self.subTest(digest=digest), self.assertRaises(m.UnsupportedEffectiveRecipe):
                m.normalize_effective_recipe(row, payload, self.catalog, payload_sha256=digest,
                                             normalize_recipe=self.consumer)
        self.assertEqual(self.consumer.calls, [])


if __name__ == '__main__':
    unittest.main()
