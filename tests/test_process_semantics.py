import importlib.util
from pathlib import Path
import unittest
import json
import tempfile

spec = importlib.util.spec_from_file_location('semantics', Path(__file__).parents[1] / 'scripts/process_semantics.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ProcessSemanticsTests(unittest.TestCase):
    def test_evidence_inventory_and_payload_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = root / 'bytecode.txt'
            payload.write_text('audited implementation')
            inventory = root / 'inventory.json'
            inventory.write_text(json.dumps({'bytecode.txt': m.digest(payload)}))
            expected = {'inventory.json': m.digest(inventory)}
            self.assertEqual(m.verify_evidence(root, root, expected), expected)
            payload.write_text('changed implementation')
            with self.assertRaises(ValueError):
                m.verify_evidence(root, root, expected)
            inventory.write_text(json.dumps({'bytecode.txt': m.digest(payload)}))
            with self.assertRaises(ValueError):
                m.verify_evidence(root, root, expected)

    def test_me_fluid_rounds_each_transfer(self):
        self.assertEqual(m.condenser(0, 8192, 256, 64, 124, 'me_fluid'), (124, 0, 0))
        self.assertEqual(m.condenser(0, 8192, 256, 64, 124, 'fluid'), (124, 0, 124 / 125))
        self.assertEqual(m.condenser(255, 8192, 256, 64, 125, 'me_fluid'), (125, 1, 0))

    def test_clamp_precedes_output(self):
        self.assertEqual(m.condenser(0, 8192, 256, 64, 16384, 'me_item'), (16384, 32, 0))

    def test_blocked_output_handler_difference(self):
        self.assertEqual(m.condenser(8191, 8192, 256, 0, 1000, 'fluid'), (1000, 0, 8192))
        self.assertEqual(m.condenser(8191, 8192, 256, 0, 1000, 'me_fluid'), (0, 0, 8191))

    def test_direct_fluid_call_limit(self):
        self.assertEqual(m.condenser(0, 8192, 256, 64, 32000, 'fluid'), (1000, 0, 8))

    def test_empty_direct_transfer_does_not_process_stored_credit(self):
        for handler in ('item', 'fluid'):
            self.assertEqual(m.condenser(256, 8192, 256, 1, 0, handler), (0, 0, 256))

    def test_refinery_strict_boundary_and_independent_outputs(self):
        self.assertEqual(m.refinery(9994, 9994), dict(oil=10, FE=100, fuel=5, diesel=5))
        self.assertEqual(m.refinery(9995, 0), dict(oil=10, FE=100, fuel=0, diesel=5))
        self.assertEqual(m.refinery(9995, 9995), dict(oil=0, FE=0, fuel=0, diesel=0))

    def test_separator_partial_and_blocked_outputs(self):
        self.assertEqual(m.separator(5990, 5995), dict(water=5, FE=50, hydrogen=10, oxygen=5))
        self.assertEqual(m.separator(5999, 6000), dict(water=5, FE=50, hydrogen=1, oxygen=0))
        self.assertEqual(m.separator(6000, 6000), dict(water=0, FE=0, hydrogen=0, oxygen=0))

    def test_invalid_state_rejected(self):
        for call in (lambda: m.refinery(-1, 0), lambda: m.separator(6001, 0),
                     lambda: m.condenser(0, 8192, 256, 64, 1, 'unknown')):
            with self.assertRaises(ValueError):
                call()

    def test_overlay_preserves_unrelated_and_exposes_conditions(self):
        unrelated = {'id': 'test:unchanged', 'in': {}, 'out': {'item:test:a': 1}, 'requirements': {}}
        graph = {'resources': ['item:test:a'], 'processes': [unrelated,
            {'id': 'stellaris:rocket', 'in': {}, 'out': {}, 'requirements': {}},
            {'id': 'test:fluid_recipe', 'in': {'tag:test:fluid': 1000}, 'out': {}, 'requirements': {}}]}
        recipes = {'stellaris:rocket': {'ingredients': [{'item': 'stellaris:rocket_fin'}] * 4,
                                      'output': {'id': 'stellaris:rocket', 'count': 1}},
                   'test:fluid_recipe': {'key': {'f': {'type': 'immersiveengineering:fluid_stack', 'amount': 1000}}}}
        result, changes = m.qualify(graph, recipes)
        self.assertEqual(result['processes'][0], unrelated)
        self.assertEqual(graph['processes'][1]['in'], {})
        rocket = result['processes'][1]
        self.assertEqual(rocket['in'], {'item:stellaris:rocket_fin': 4})
        self.assertEqual(rocket['requirements']['orderedSlots'], recipes['stellaris:rocket']['ingredients'])
        self.assertEqual(rocket['requirements']['cyclePolicy'], 'review')
        fluid = result['processes'][2]
        self.assertEqual(fluid['fidelity'], 'structural')
        self.assertEqual(fluid['requirements']['containerRecipe'], recipes['test:fluid_recipe'])
        self.assertEqual(changes, ['stellaris:rocket', 'test:fluid_recipe'])
