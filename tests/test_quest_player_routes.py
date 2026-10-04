"""Sandbox routes must survive chapter guidance and optional factory projects."""
import importlib.util
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('campaign_routes', ROOT / 'scripts/validate-campaign.py')
campaign = importlib.util.module_from_spec(spec)
spec.loader.exec_module(campaign)

class PlayerRoutesTest(unittest.TestCase):
    def setUp(self):
        self.docs = {p.stem: yaml.safe_load(p.read_text()) for p in (ROOT / 'stacks/1.21.1/pack/sources/ftbquests/chapters').glob('*.yaml')}

    def quest(self, chapter, key):
        return next(q for q in self.docs[chapter]['chapter']['quests'] if q['key'] == key)

    def test_independent_industry_travel_and_homecoming(self):
        campaign.validate_player_routes(self.docs)

    def test_hidden_railway_gate_is_rejected(self):
        self.quest('digital_chemistry', 'infusion')['dependencies'].append({'quest': 'freight_network.freight_service'})
        with self.assertRaisesRegex(AssertionError, 'rocket without optional'):
            campaign.validate_player_routes(self.docs)

    def test_highlands_requires_bosses_along_preserved_tour(self):
        quest = self.quest('twilight_expedition', 'find_giants')
        original = quest['dependencies']
        for parent in original:
            with self.subTest(parent=parent):
                quest['dependencies'] = [edge for edge in original if edge != parent]
                with self.assertRaisesRegex(AssertionError, 'Highlands missing branch'):
                    campaign.validate_player_routes(self.docs)
        quest['dependencies'] = original

    def test_return_before_next_planet_is_rejected(self):
        self.quest('planetary_logistics', 'venus')['dependencies'].append({'quest': 'planetary_logistics.home'})
        with self.assertRaisesRegex(AssertionError, 'independent arrival'):
            campaign.validate_player_routes(self.docs)

    def test_all_worlds_before_homecoming_is_rejected(self):
        self.quest('planetary_logistics', 'home')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(AssertionError, 'choice after'):
            campaign.validate_player_routes(self.docs)

    def test_charcoal_route_is_not_a_coke_project(self):
        self.quest('steel_and_power', 'blast_furnace')['dependencies'] = [{'quest': 'coke_oven'}]
        with self.assertRaisesRegex(AssertionError, 'charcoal'):
            campaign.validate_player_routes(self.docs)

    def test_preheater_does_not_gate_digital_entry(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'steel_and_power.preheater'})
        with self.assertRaisesRegex(AssertionError, 'single-load grid'):
            campaign.validate_player_routes(self.docs)

    def test_improved_furnace_does_not_gate_infuser(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'steel_and_power.improved_steel'})
        with self.assertRaisesRegex(AssertionError, 'infuser without furnace upgrades'):
            campaign.validate_player_routes(self.docs)

    def test_nose_materials_do_not_gate_wing_production(self):
        self.quest('space_expedition', 'airframe')['dependencies'].append({'quest': 'nuclear_operations.plutonium'})
        with self.assertRaisesRegex(AssertionError, 'independent wing production'):
            campaign.validate_player_routes(self.docs)

    def test_outpost_can_continue_without_returning(self):
        self.quest('planetary_logistics', 'outpost_power')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(AssertionError, 'choice after'):
            campaign.validate_player_routes(self.docs)

    def test_direct_circuit_infusion_needs_no_alloy_checklist(self):
        self.quest('digital_chemistry', 'advanced_controls')['dependencies'].append({'quest': 'atomic_alloy'})
        with self.assertRaisesRegex(AssertionError, 'direct circuit infusion'):
            campaign.validate_player_routes(self.docs)

    def test_energy_acceptor_does_not_need_fluix(self):
        self.quest('factory_network', 'network_power')['dependencies'] = [{'quest': 'fluix'}]
        with self.assertRaisesRegex(AssertionError, 'acceptor without fluix'):
            campaign.validate_player_routes(self.docs)

    def test_external_processing_needs_no_molecular_assembler(self):
        self.quest('factory_network', 'processing_pattern')['dependencies'].append({'quest': 'autocrafting'})
        with self.assertRaisesRegex(AssertionError, 'external processing without a molecular assembler'):
            campaign.validate_player_routes(self.docs)

    def test_rolling_stock_can_precede_the_mainline(self):
        self.quest('freight_network', 'commission_train')['dependencies'].append({'quest': 'mainline'})
        with self.assertRaisesRegex(AssertionError, 'rolling stock before a finished mainline'):
            campaign.validate_player_routes(self.docs)

    def test_diesel_recovery_does_not_gate_rocket_fuel(self):
        self.quest('space_expedition', 'fuel_reserve')['dependencies'].append({'quest': 'diesel_outlet'})
        with self.assertRaisesRegex(AssertionError, 'independent refinery outputs'):
            campaign.validate_player_routes(self.docs)

    def test_alternate_silicon_can_feed_the_printer(self):
        self.quest('digital_chemistry', 'printed_silicon')['dependencies'].append({'quest': 'silicon'})
        with self.assertRaisesRegex(AssertionError, 'alternate silicon supply'):
            campaign.validate_player_routes(self.docs)

    def test_refuelling_does_not_require_an_oxygen_workshop(self):
        self.quest('planetary_logistics', 'outpost_refuel')['dependencies'] = [{'quest': 'outpost_power'}]
        with self.assertRaisesRegex(AssertionError, 'portable refuelling'):
            campaign.validate_player_routes(self.docs)

    def test_storage_material_can_be_prepared_before_power(self):
        self.quest('steel_and_power', 'redstone_acid')['dependencies'] = [{'quest': 'grid_load'}]
        with self.assertRaisesRegex(AssertionError, 'prepare storage electrolyte'):
            campaign.validate_player_routes(self.docs)

    def test_second_load_cannot_gate_first_infusion(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'power_grid.power_budget'})
        with self.assertRaisesRegex(AssertionError, 'single-load grid'):
            campaign.validate_player_routes(self.docs)

    def test_first_electrical_operation_still_matters(self):
        for foundation in ('grid_load', 'buffer'):
            with self.subTest(foundation=foundation):
                quest = self.quest('steel_and_power', 'buffer') if foundation == 'grid_load' else self.quest('digital_chemistry', 'infuser')
                excluded = 'grid_load' if foundation == 'grid_load' else 'steel_and_power.buffer'
                original = quest['dependencies']
                quest['dependencies'] = [d for d in original if d['quest'] != excluded]
                with self.assertRaisesRegex(AssertionError, 'infusion missing electrical foundation'):
                    campaign.validate_player_routes(self.docs)
                quest['dependencies'] = original


if __name__ == '__main__':
    unittest.main()
