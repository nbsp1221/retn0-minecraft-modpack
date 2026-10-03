import importlib.util
from pathlib import Path
import unittest
from copy import deepcopy
import json
import hashlib
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('qualification', Path(__file__).parents[1] / 'scripts/effective_recipe_qualification.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def graph(identity, **kwargs):
    return {'resources': [], 'processes': [dict(id=identity, type='test:type', **{'in': {}, 'out': {}, 'requirements': {}}, **kwargs)]}


def binding(recipe_id, payload):
    return {'historical_date': '2026-10-03', 'historical_recipes': {recipe_id: deepcopy(payload)}}, {
        'historical_inputs': {'jar': 'a' * 64}, 'current_inputs': {'jar': 'a' * 64},
        'required_inputs': ['jar'], 'evidence': {'code': 'b' * 64}}


class QualificationTests(unittest.TestCase):
    def test_create_default_zero_keeps_placeholder_and_no_mutation(self):
        g = graph('test:crush', time=1)
        original = deepcopy(g)
        out, _ = m.apply(g, {'test:crush': {'type': 'create:crushing', 'processingTime': 450}})
        self.assertEqual(out['processes'][0]['time'], 1)
        self.assertEqual(out['processes'][0]['requirements']['decodedProcessingTime'], 0)
        self.assertEqual(out['processes'][0]['requirements']['throughputPolicy'], 'exclude')
        self.assertEqual(g, original)

    def test_create_invalid_duration_rejected(self):
        for duration in (-1, True, 1.5):
            with self.assertRaises(m.QualificationError):
                m.apply(graph('t:r'), {'t:r': {'type': 'create:crushing', 'processing_time': duration}})

    def test_ie_weights_and_outputs_not_renormalized(self):
        payload = {'type': 'immersiveengineering:mineral_mix', 'ores': [{'chance': .5416666}], 'biome_predicates': [['test:biome']]}
        g = graph('t:r')
        g['processes'][0]['out'] = {'item:test:ore': .48749994}
        out, _ = m.apply(g, {'t:r': payload})
        self.assertEqual(out['processes'][0]['out'], g['processes'][0]['out'])
        self.assertEqual(out['processes'][0]['requirements']['extractionConditions'], payload)

    def test_container_guards_without_historical_proof(self):
        payload = {'type': 'crafting', 'ingredient': {'type': 'immersiveengineering:fluid_stack'}}
        out, _ = m.apply(graph('t:r'), {'t:r': payload})
        self.assertEqual(out['processes'][0]['processKind'], 'dynamic')
        self.assertEqual(out['processes'][0]['requirements']['containerRecipe'], payload)

    def test_opaque_review_without_invented_material_equivalence(self):
        for identity in m.OPAQUE_IDS:
            out, _ = m.apply(graph(identity), {identity: {'type': 'test:opaque'}})
            self.assertEqual(out['processes'][0]['requirements']['cyclePolicy'], 'review')

    def test_default_review_caps_exact_and_preserves_weaker_fidelity(self):
        cases = [
            ('supplementaries:soap/clear', {'type': 'test:opaque'}),
            ('stellaris:rocket', {'type': 'test:state'}),
            ('test:container', {'ingredient': {'type': 'immersiveengineering:fluid_stack'}}),
        ]
        for identity, payload in cases:
            for fidelity in ('exact', 'structural', 'contextual', 'opaque', None):
                with self.subTest(identity=identity, fidelity=fidelity):
                    g = graph(identity)
                    if fidelity is not None:
                        g['processes'][0]['fidelity'] = fidelity
                    before = deepcopy(g)
                    result, _ = m.apply(g, {identity: payload})
                    process = result['processes'][0]
                    expected = 'structural' if fidelity == 'exact' else fidelity
                    self.assertEqual(process.get('fidelity'), expected)
                    self.assertEqual('fidelity' in process, fidelity is not None)
                    self.assertEqual(process['requirements']['cyclePolicy'], 'review')
                    self.assertEqual(process['processKind'], 'dynamic')
                    self.assertEqual(g, before)

    def test_fluid_mapping_and_historical_scope(self):
        identity = 'stellaris:fuel_refining'
        payload = {'type': 'stellaris:fuel_refinery', 'ingredient': {'id': 'stellaris:oil', 'amount': 10},
                   'fuel': {'id': 'stellaris:fuel', 'amount': 5}, 'diesel': {'id': 'stellaris:diesel', 'amount': 5}, 'energyContainer': 100}
        support, applicability = binding(identity, payload)
        for key in ('ingredient', 'fuel', 'diesel'):
            support['historical_recipes'][identity][key]['fluid'] = payload[key]['id']
        out, report = m.apply(graph(identity), {identity: payload}, support=support, applicability=applicability)
        process = out['processes'][0]
        self.assertEqual(process['in'], {'fluid:stellaris:oil': 10})
        self.assertEqual(process['out'], {'fluid:stellaris:fuel': 5, 'fluid:stellaris:diesel': 5})
        self.assertIn('no current execution', process['requirements']['stateEvidence']['scope'])
        self.assertEqual(report['inheritedStateProcesses'], [identity])
        payload['fuel']['id'] = 'minecraft:water'
        with self.assertRaises(m.QualificationError):
            m.apply(graph(identity), {identity: payload}, support=support, applicability=applicability)

    def test_input_drift_rejected(self):
        support, applicability = binding('t:r', {})
        applicability['current_inputs']['jar'] = 'c' * 64
        with self.assertRaises(m.QualificationError):
            m.apply(graph('t:r'), {}, support=support, applicability=applicability)

    def test_unproved_state_remains_review(self):
        out, report = m.apply(graph('stellaris:rocket'), {})
        self.assertEqual(out['processes'][0]['requirements']['cyclePolicy'], 'review')
        self.assertEqual(report['inheritedStateProcesses'], [])

    def test_ae2_exact_synthetic_binding(self):
        identity = 'ae2:runtime/condenser/test'
        g = graph(identity)
        g['processes'][0]['requirements']['storageComponentCapacityAtLeast'] = 256
        support, applicability = binding(identity, {})
        support['historical_processes'] = {identity: deepcopy(g['processes'][0])}
        g['processes'][0]['requirements']['supportLineage'] = {'authenticated': 'caller'}
        out, _ = m.apply(g, {}, support=support, applicability=applicability)
        self.assertEqual(out['processes'][0]['requirements']['storageComponentBytesAtLeast'], 32)
        self.assertEqual(out['processes'][0]['requirements']['supportLineage'], {'authenticated': 'caller'})
        support['historical_processes'][identity]['in'] = {'item:test:other': 1}
        with self.assertRaises(m.QualificationError):
            m.apply(g, {}, support=support, applicability=applicability)

    def test_extra_state_field_not_silently_discarded(self):
        payload = {'ingredients': [{'item': 'test:part'}], 'output': {'id': 'test:rocket', 'count': 1}}
        support, applicability = binding('stellaris:rocket', payload)
        payload['unknown'] = 1
        with self.assertRaises(m.QualificationError):
            m.apply(graph('stellaris:rocket'), {'stellaris:rocket': payload}, support=support, applicability=applicability)

    def test_bucket_inheritance_checks_concrete_inputs_and_preserves_date(self):
        rows, recipes, processes = [], {}, []
        for index in range(16):
            identity = f'test:recipe{index}'
            recipes[identity] = {'type': 'minecraft:crafting_shaped', 'key': {'a': {'tag': 'test:material'}},
                                 'pattern': ['a'], 'result': {'id': 'test:output', 'count': 1}}
            processes.extend(graph(identity)['processes'])
            rows.append({'recipe': identity, 'passed': True, 'matches': True, 'wrongFluidMatches': False,
                         'width': 1, 'height': 1, 'input': ['test:input'],
                         'output': {'item': 'test:output', 'count': 1, 'empty': False},
                         'remainders': [{'slot': 0, 'empty': True}]})
        raw = json.dumps({'passed': True, 'world_mutation': False, 'rows': rows}).encode()
        support, applicability = binding('unused', {})
        support.update(historical_recipes=recipes, bucket_witnesses=raw,
                       historical_tags={'item:test:material': ['test:input']},
                       current_tags={'item:test:material': ['test:input']},
                       historical_bucket_fluids={}, current_bucket_fluids={})
        module = m._bucket_module()
        # Synthetic fixture pin replaces only this isolated imported test module.
        module.REPORT_HASH = hashlib.sha256(raw).hexdigest()
        with patch.object(m, '_bucket_module', return_value=module):
            out, report = m.apply({'processes': processes, 'resources': []}, recipes,
                                  support=support, applicability=applicability)
            self.assertEqual(report['bucketWitnessesInherited'], 16)
            self.assertEqual(len(out['processes']), 32)
            self.assertEqual(out['processes'][-1]['requirements']['historicalDate'], '2026-10-03')
            self.assertIn('not executed', out['processes'][-1]['requirements']['witnessStatus'])
            support['current_tags']['item:test:material'] = ['test:other']
            with self.assertRaises(m.QualificationError):
                m.apply({'processes': processes, 'resources': []}, recipes, support=support, applicability=applicability)
            support['historical_tags'] = deepcopy(support['current_tags'])
            with self.assertRaises(m.QualificationError):
                m.apply({'processes': processes, 'resources': []}, recipes, support=support, applicability=applicability)

    def test_unpinned_bucket_report_rejected(self):
        support, applicability = binding('t:r', {})
        support['bucket_witnesses'] = b'{}'
        with self.assertRaises(m.QualificationError):
            m.apply(graph('t:r'), {}, support=support, applicability=applicability)


if __name__ == '__main__':
    unittest.main()
