from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))
import container_witnesses as m


class ContainerWitnessTests(unittest.TestCase):
    def fixture(self):
        graph = {'resources': [], 'processes': [{'id': 'test:recipe', 'type': 'test:crafting',
                 'processKind': 'production', 'requirements': {'containerRecipe': {}}}]}
        report = {'passed': True, 'world_mutation': False, 'rows': [{
            'recipe': 'test:recipe', 'passed': True, 'matches': True, 'wrongFluidMatches': False,
            'width': 3, 'height': 1, 'input': ['test:acid_bucket', 'test:acid_bucket', 'minecraft:air'],
            'output': {'item': 'test:result', 'count': 2, 'empty': False},
            'remainders': [{'slot': 0, 'item': 'minecraft:bucket', 'count': 1, 'empty': False},
                           {'slot': 1, 'item': 'minecraft:bucket', 'count': 1, 'empty': False},
                           {'slot': 2, 'item': 'minecraft:air', 'count': 0, 'empty': True}]}]}
        return graph, report

    def test_repeated_slots_and_returned_buckets_conserved(self):
        graph, report = self.fixture()
        output, covered = m.add_witnesses(graph, report)
        witness = output['processes'][-1]
        self.assertEqual(witness['in'], {'item:test:acid_bucket': 2})
        self.assertEqual(witness['out'], {'item:test:result': 2, 'item:minecraft:bucket': 2})
        self.assertEqual(output['processes'][0]['processKind'], 'dynamic')
        self.assertEqual(graph['processes'][0]['processKind'], 'production')
        self.assertEqual(covered, ['test:recipe'])
        self.assertEqual(output['resourceMetadata']['item:minecraft:bucket'],
                         {'kind': 'item', 'value': 'minecraft:bucket'})

    def test_no_container_recipe_does_not_invent_bucket(self):
        graph, report = self.fixture()
        graph['processes'][0]['requirements'] = {}
        for row in report['rows'][0]['remainders']:
            row.update(item='minecraft:air', count=0, empty=True)
        output, _ = m.add_witnesses(graph, report)
        self.assertNotIn('item:minecraft:bucket', output['processes'][-1]['out'])
        self.assertEqual(output['processes'][0]['processKind'], 'production')

    def test_trailing_empty_grid_row_trimmed_without_losing_material(self):
        graph, report = self.fixture()
        report['rows'][0]['input'] += ['minecraft:air'] * 3
        output, _ = m.add_witnesses(graph, report)
        self.assertEqual(len(output['processes'][-1]['requirements']['orderedInputItems']), 3)
        report['rows'][0]['input'][-1] = 'test:acid_bucket'
        with self.assertRaises(ValueError):
            m.add_witnesses(graph, report)

    def test_failed_wrong_fluid_and_duplicate_rows_rejected(self):
        for change in ('wrong', 'duplicate', 'missing', 'invalid_slot'):
            graph, report = self.fixture()
            if change == 'wrong': report['rows'][0]['wrongFluidMatches'] = True
            if change == 'duplicate': report['rows'] *= 2
            if change == 'missing': report['rows'][0]['remainders'].pop()
            if change == 'invalid_slot': report['rows'][0]['remainders'][0]['slot'] = 5
            with self.assertRaises(ValueError):
                m.add_witnesses(graph, report)
