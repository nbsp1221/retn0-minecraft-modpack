"""Protect the non-consuming handoffs exercised in the integrated client."""
import sys
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import quest_tool

PACK = ROOT / 'stacks/1.21.1/pack'


class IndustrialDetectionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.quests = {}
        for path in (PACK / 'sources/ftbquests/chapters').glob('*.yaml'):
            chapter = yaml.safe_load(path.read_text())['chapter']
            for quest in chapter['quests']:
                cls.quests[f"{chapter['key']}.{quest['key']}"] = quest

    def test_inventory_detection_uses_mod_delay_and_keeps_items(self):
        settings = quest_tool.load_snbt(PACK / 'config/ftbquests/quests/data.snbt')
        self.assertNotIn('detection_delay', settings)
        self.assertFalse(settings['default_consume_items'])
        self.assertEqual(settings['progression_mode'], 'flexible')

    def test_outputs_can_replace_consumed_parts(self):
        # FTB Quests 2101.1.41 treats an all-optional list as any one.
        # A credit in a later node does not satisfy a missing parent task.
        handoffs = [
            ('steel_and_power', 'redstone_acid buffer', 'mekanism:metallurgic_infuser'),
            ('digital_chemistry', 'rose_quartz polished_quartz electron_tubes', 'ae2:inscriber'),
            ('digital_chemistry', 'printed_silicon calculation_processor', 'mekanism:steel_casing'),
            ('digital_chemistry', 'printed_silicon engineering_processor', 'ad_astra:rocket_nose_cone'),
            ('digital_chemistry', 'infusion', 'mekanism:electrolytic_separator'),
            ('digital_chemistry', 'basic_circuit advanced_circuit elite_circuit advanced_controls',
             'ad_astra:steel_engine'),
            ('polymer_chemistry', 'gas_outlets', 'mekanism:pressurized_reaction_chamber'),
            ('polymer_chemistry', 'biofuel ethylene substrate_buffer liquid_ethene hdpe_pellet polymer',
             'mekanism:hdpe_sheet'),
            ('nuclear_operations', 'yellowcake first_burn plutonium', 'ad_astra:rocket_nose_cone'),
            ('space_expedition', 'oil_feed', 'ad_astra:fuel_bucket'),
            ('space_expedition', 'airframe tanks hull mission_nose engine', 'ad_astra:tier_1_rocket'),
        ]
        for chapter, keys, output in handoffs:
            for key in keys.split():
                with self.subTest(quest=key, output=output):
                    tasks = self.quests[f'{chapter}.{key}']['tasks']
                    self.assertTrue(all(t['fields'].get('optional_task') for t in tasks))
                    items = [t['fields'] for t in tasks if t['type'] == 'item']
                    self.assertIn((output, 1), [(t['item']['id'], t['count']) for t in items])
                    self.assertFalse(any(t.get('task_screen_only') for t in items))

    def test_parts_retain_quantities_and_arrival_is_separate(self):
        for key, item, count in [('airframe', 'ad_astra:rocket_fin', 4),
                                 ('tanks', 'ad_astra:steel_tank', 2),
                                 ('hull', 'alltheores:steel_block', 6)]:
            tasks = self.quests[f'space_expedition.{key}']['tasks']
            self.assertCountEqual([(t['fields']['item']['id'], t['fields']['count']) for t in tasks],
                                  [(item, count), ('ad_astra:tier_1_rocket', 1)])
        self.assertEqual([t['type'] for t in self.quests['space_expedition.moon']['tasks']], ['dimension'])

    def test_assembled_machines_can_be_revisited(self):
        for key, block in [('blastbrick', 'blast_furnace'), ('metal_press', 'metal_press'),
                           ('arc_furnace', 'arc_furnace')]:
            tasks = self.quests[f'steel_and_power.{key}']['tasks']
            self.assertCountEqual([t['type'] for t in tasks], ['advancement', 'observation'])
            self.assertTrue(all(t['fields']['optional_task'] for t in tasks))
            look = next(t for t in tasks if t['type'] == 'observation')
            self.assertEqual(look['fields']['to_observe'], 'immersiveengineering:' + block)
            self.assertEqual(look['fields']['observation_type'], 'block')
            self.assertEqual(set(look['title']), {'ko_kr', 'en_us'})


if __name__ == '__main__':
    unittest.main()
