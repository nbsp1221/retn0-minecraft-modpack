"""Quest-book reachability and player-visible text."""
from copy import deepcopy
import importlib.util
import sys
import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location('campaign_routes', ROOT / 'scripts/validate-campaign.py')
campaign = importlib.util.module_from_spec(spec)
spec.loader.exec_module(campaign)


class QuestLocaleTest(unittest.TestCase):
    def test_checkmarks_and_descriptions_need_both_languages(self):
        quest = {'key': 'work', 'description': {'ko_kr': ['첫 주문'], 'en_us': ['First order']},
                 'tasks': [{'type': 'checkmark', 'title': {'ko_kr': '가동', 'en_us': 'Running'}}],
                 'dependencies': [{'quest': 'east'}, {'quest': 'west'}]}
        authored = {'shop': {'chapter': {'quests': [quest]}}}
        campaign.validate_localization(authored)
        for obj, key, value in [(quest['description'], 'ko_kr', ['']),
                                (quest['tasks'][0]['title'], 'en_us', '')]:
            with self.subTest(key=key):
                before = obj[key]
                obj[key] = value
                with self.assertRaises(ValueError):
                    campaign.validate_localization(authored)
                obj[key] = before


class PlayerRoutesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = {p.stem: yaml.safe_load(p.read_text()) for p in (ROOT / 'stacks/1.21.1/pack/sources/ftbquests/chapters').glob('*.yaml')}

    def setUp(self):
        self.docs = deepcopy(self.chapters)

    def quest(self, chapter, key):
        return next(q for q in self.docs[chapter]['chapter']['quests'] if q['key'] == key)

    def test_independent_industry_travel_and_homecoming(self):
        campaign.validate_player_routes(self.docs)

    def test_ore_line_can_return_dust_without_sampling_crystals(self):
        self.quest('ore_refining', 'trial')['dependencies'].append({'quest': 'sample'})
        with self.assertRaisesRegex(ValueError, 'ore_refining.trial without optional branches'):
            campaign.validate_player_routes(self.docs)

    def test_fusion_ignition_counts_toward_its_chapter(self):
        self.quest('fusion_power', 'burn')['optional'] = True
        with self.assertRaisesRegex(ValueError, 'missing chapter milestone: fusion_power.burn'):
            campaign.validate_player_routes(self.docs)

    def test_optional_railway_stays_outside_campaign(self):
        self.docs['freight_network']['chapter']['group'] = self.docs['campaign_briefing']['chapter']['group']
        with self.assertRaisesRegex(ValueError, 'side chapter in main group: freight_network'):
            campaign.validate_player_routes(self.docs)

    def test_casing_can_use_ordinary_component_recipe(self):
        self.quest('factory_network', 'order_trial')['dependencies'].append({'quest': 'blueprint'})
        with self.assertRaisesRegex(ValueError, 'casing without blueprint'):
            campaign.validate_player_routes(self.docs)

    def test_casing_order_brings_both_workshops_together(self):
        dependencies = self.quest('factory_network', 'order_trial')['dependencies']
        dependencies.remove({'quest': 'processor_patterns'})
        with self.assertRaisesRegex(ValueError, 'casing order missing processor_patterns'):
            campaign.validate_player_routes(self.docs)

    def test_optional_chapters_still_have_local_goals(self):
        for chapter in ('freight_network', 'petroleum', 'airfield', 'alloy_workshop', 'power_grid'):
            with self.subTest(chapter=chapter):
                quests = self.docs[chapter]['chapter']['quests']
                counted = [quest for quest in quests if not quest.get('optional')]
                for quest in counted:
                    quest['optional'] = True
                with self.assertRaisesRegex(ValueError, 'missing chapter milestone: ' + chapter):
                    campaign.validate_player_routes(self.docs)
                for quest in counted:
                    quest['optional'] = False

    def test_link_does_not_count_optional_refinery_toward_space_chapter(self):
        self.quest('petroleum', 'diesels')['optional'] = False
        with self.assertRaisesRegex(ValueError, 'project link counts toward space_expedition'):
            campaign.validate_player_routes(self.docs)

    def test_counted_local_goal_cannot_gate_rocket(self):
        self.quest('space_expedition', 'rocket')['dependencies'].append({'quest': 'alloy_workshop.alloy_supply'})
        with self.assertRaisesRegex(ValueError, 'rocket without optional'):
            campaign.validate_player_routes(self.docs)

    def test_local_progress_can_change_without_gating_the_campaign(self):
        # Hypothetical edits, not prescriptions for how to finish these chapters.
        self.quest('airfield', 'airliner')['optional'] = True
        self.quest('power_grid', 'black_start')['optional'] = True
        self.quest('freight_network', 'freight_service')['optional'] = False
        campaign.validate_player_routes(self.docs)

    def test_non_optional_storage_project_cannot_gate_the_moon(self):
        self.quest('space_expedition', 'moon')['dependencies'].append(
            {'quest': 'factory_network.first_network'}
        )
        with self.assertRaisesRegex(ValueError, 'campaign ends on first lunar arrival'):
            campaign.validate_player_routes(self.docs)

    def test_first_workshop_allows_parallel_jobs(self):
        for target, blocker in [
            ('fire_clay', 'build_furnace'),
            ('hot_foundry', 'stamp_consumable_mold'),
            ('stamp_consumable_mold', 'hot_foundry'),
            ('make_bronze_pickaxe', 'hot_foundry'),
        ]:
            with self.subTest(target=target):
                deps = self.quest('manual_metallurgy', target)['dependencies']
                deps.append({'quest': blocker})
                with self.assertRaisesRegex(ValueError, 'blocked legal route'):
                    campaign.validate_player_routes(self.docs)
                deps.pop()

    def test_parallel_factory_orders_stay_independent(self):
        for chapter, target, blocker, reason in [
            ('steel_and_power', 'first_fin', 'digital_chemistry.processor_workshop', 'first fin before electronics'),
            ('digital_chemistry', 'infuser', 'steel_and_power.first_fin', 'infusion before flight orders'),
            ('digital_chemistry', 'silicon_press', 'processor_workshop', 'press search'),
            ('polymer_chemistry', 'polymer', 'digital_chemistry.infuser_ports', 'first sheet'),
        ]:
            with self.subTest(target=target):
                deps = self.quest(chapter, target)['dependencies']
                deps.append({'quest': blocker})
                try:
                    with self.assertRaisesRegex(ValueError, reason):
                        campaign.validate_player_routes(self.docs)
                finally:
                    deps.pop()

    def test_wash_line_is_an_investment_not_a_steel_gate(self):
        self.quest('steel_and_power', 'blast_furnace')['dependencies'].append(
            {'quest': 'create_ore_beneficiation.return_to_foundry'}
        )
        with self.assertRaisesRegex(ValueError, 'steel from hand-cast iron'):
            campaign.validate_player_routes(self.docs)

    def test_hidden_railway_gate_is_rejected(self):
        self.quest('digital_chemistry', 'infusion')['dependencies'].append({'quest': 'freight_network.freight_service'})
        with self.assertRaisesRegex(ValueError, 'rocket without optional'):
            campaign.validate_player_routes(self.docs)

    def test_highlands_requires_all_three_branches(self):
        quest = self.quest('twilight_expedition', 'crossroads')
        original = quest['dependencies']
        for parent in original:
            with self.subTest(parent=parent):
                quest['dependencies'] = [edge for edge in original if edge != parent]
                with self.assertRaisesRegex(ValueError, 'Highlands missing branch'):
                    campaign.validate_player_routes(self.docs)
        quest['dependencies'] = original

    def test_icy_branch_does_not_require_fire_swamp(self):
        self.quest('twilight_expedition', 'den')['dependencies'].append({'quest': 'hydra'})
        with self.assertRaisesRegex(ValueError, 'independent forest route'):
            campaign.validate_player_routes(self.docs)

    def test_provider_does_not_require_a_pattern_encoding_terminal(self):
        self.quest('factory_network', 'provider')['dependencies'].append({'quest': 'encode'})
        with self.assertRaisesRegex(ValueError, 'pattern provider without engineering processor'):
            campaign.validate_player_routes(self.docs)

    def test_airfield_can_start_with_a_single_model(self):
        self.quest('airfield', 'apron')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(ValueError, 'first aircraft without flight logs'):
            campaign.validate_player_routes(self.docs)

    def test_upper_tier_rockets_include_body_material(self):
        for tier, metal in [('two', 'desh'), ('three', 'ostrum'), ('four', 'calorite')]:
            build = self.quest('planetary_logistics', 'tier_' + tier)
            hull = metal + '_hull'
            self.assertIn(hull, {p['quest'] for p in build['dependencies']})
            tasks = self.quest('planetary_logistics', hull)['tasks']
            self.assertTrue(any(t['fields']['item']['id'] == f'ad_astra:{metal}_block'
                                and t['fields']['count'] == 6 for t in tasks))

    def test_return_before_next_planet_is_rejected(self):
        self.quest('planetary_logistics', 'venus')['dependencies'].append({'quest': 'planetary_logistics.home'})
        with self.assertRaisesRegex(ValueError, 'independent arrival'):
            campaign.validate_player_routes(self.docs)

    def test_moved_alternative_cannot_silently_disappear_from_a_route_check(self):
        self.quest('steel_and_power', 'preheater')['key'] = 'relocated_heater'
        with self.assertRaisesRegex(ValueError, 'remap route endpoints.*preheater'):
            campaign.validate_player_routes(self.docs)

    def test_launch_lesson_can_separate_ship_and_arrival(self):
        chapter = self.docs['planetary_logistics']['chapter']
        chapter['quests'].append({'key': 'navigate', 'dependencies': [{'quest': 'tier_four'}]})
        self.quest('planetary_logistics', 'glacio')['dependencies'] = [{'quest': 'navigate'}]
        campaign.validate_player_routes(self.docs)
        lesson = self.quest('planetary_logistics', 'navigate')
        lesson['fields'] = {'dependency_requirement': 'one_completed'}
        lesson['dependencies'].append({'quest': 'tier_three'})
        with self.assertRaisesRegex(ValueError, 'arrival missing ship: glacio'):
            campaign.validate_player_routes(self.docs)

    def test_return_may_follow_a_shared_landing_milestone(self):
        home = self.quest('planetary_logistics', 'home')
        milestone = {'key': 'landed', 'dependencies': home['dependencies'],
                     'fields': {'dependency_requirement': 'one_completed'}}
        self.docs['planetary_logistics']['chapter']['quests'].append(milestone)
        home['dependencies'] = [{'quest': 'landed'}]
        campaign.validate_player_routes(self.docs)
        milestone['dependencies'] = []
        with self.assertRaisesRegex(ValueError, 'homecoming completes before departure'):
            campaign.validate_player_routes(self.docs)

    def test_optional_iron_dust_does_not_force_processing(self):
        first = self.quest('manual_metallurgy', 'cast_create_entry_iron')
        fields = {'item': {'id': 'alltheores:iron_dust'}, 'optional_task': True}
        first['tasks'].append({'type': 'item', 'fields': fields})
        campaign.validate_player_routes(self.docs)
        fields['optional_task'] = False
        with self.assertRaisesRegex(ValueError, 'raw iron'):
            campaign.validate_player_routes(self.docs)

    def test_campaign_does_not_require_a_second_trip(self):
        self.quest('space_expedition', 'moon')['dependencies'].append({'quest': 'planetary_logistics.tier_two'})
        with self.assertRaisesRegex(ValueError, 'campaign ends on first lunar arrival'):
            campaign.validate_player_routes(self.docs)

    def test_map_does_not_present_bonus_travel_as_required(self):
        self.docs['campaign_briefing']['chapter']['quest_links'].append({'quest': 'planetary_logistics.glacio'})
        with self.assertRaisesRegex(ValueError, 'overview must end at the Moon'):
            campaign.validate_player_routes(self.docs)

    def test_map_cannot_finish_with_only_a_link_to_the_moon(self):
        self.quest('campaign_briefing', 'lunar_arrival')['optional'] = True
        self.docs['campaign_briefing']['chapter']['quest_links'].append({'quest': 'space_expedition.moon'})
        with self.assertRaisesRegex(ValueError, 'overview must end at the Moon'):
            campaign.validate_player_routes(self.docs)

    def test_print_shop_completion_does_not_count_the_storage_network(self):
        self.docs['digital_chemistry']['chapter']['quest_links'].append({'quest': 'factory_network.first_network'})
        with self.assertRaisesRegex(ValueError, 'project link counts toward digital_chemistry'):
            campaign.validate_player_routes(self.docs)

    def test_glacio_needs_the_interstellar_ship(self):
        self.quest('planetary_logistics', 'glacio')['dependencies'] = [{'quest': 'tier_three'}]
        with self.assertRaisesRegex(ValueError, 'arrival missing ship: glacio'):
            campaign.validate_player_routes(self.docs)

    def test_team_can_use_desh_without_own_moon_visit(self):
        self.quest('planetary_logistics', 'desh')['dependencies'] = [{'quest': 'space_expedition.moon'}]
        with self.assertRaisesRegex(ValueError, 'independent arrival: planetary_logistics.mars'):
            campaign.validate_player_routes(self.docs)

    def test_all_worlds_before_homecoming_is_rejected(self):
        self.quest('planetary_logistics', 'home')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(ValueError, 'choice after'):
            campaign.validate_player_routes(self.docs)

    def test_charcoal_route_is_not_a_coke_project(self):
        self.quest('steel_and_power', 'blast_furnace')['dependencies'] = [{'quest': 'coke_oven'}]
        with self.assertRaisesRegex(ValueError, 'charcoal'):
            campaign.validate_player_routes(self.docs)

    def test_preheater_does_not_gate_digital_entry(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'steel_and_power.preheater'})
        with self.assertRaisesRegex(ValueError, 'single-load grid'):
            campaign.validate_player_routes(self.docs)

    def test_improved_furnace_does_not_gate_infuser(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'steel_and_power.improved_steel'})
        with self.assertRaisesRegex(ValueError, 'infuser without furnace upgrades'):
            campaign.validate_player_routes(self.docs)

    def test_nose_materials_do_not_gate_wing_production(self):
        self.quest('space_expedition', 'airframe')['dependencies'].append({'quest': 'nuclear_operations.plutonium'})
        with self.assertRaisesRegex(ValueError, 'independent wing production'):
            campaign.validate_player_routes(self.docs)

    def test_outpost_can_continue_without_returning(self):
        self.quest('planetary_logistics', 'outpost_power')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(ValueError, 'choice after'):
            campaign.validate_player_routes(self.docs)

    def test_direct_circuit_infusion_needs_no_alloy_checklist(self):
        self.quest('digital_chemistry', 'advanced_controls')['dependencies'].append({'quest': 'atomic_alloy'})
        with self.assertRaisesRegex(ValueError, 'direct circuit infusion'):
            campaign.validate_player_routes(self.docs)

    def test_energy_acceptor_does_not_need_fluix(self):
        self.quest('factory_network', 'network_power')['dependencies'] = [{'quest': 'fluix'}]
        with self.assertRaisesRegex(ValueError, 'acceptor without fluix'):
            campaign.validate_player_routes(self.docs)

    def test_external_processing_needs_no_molecular_assembler(self):
        self.quest('factory_network', 'processing_pattern')['dependencies'].append({'quest': 'autocrafting'})
        with self.assertRaisesRegex(ValueError, 'external processing without a molecular assembler'):
            campaign.validate_player_routes(self.docs)

    def test_rolling_stock_can_precede_the_mainline(self):
        self.quest('freight_network', 'commission_train')['dependencies'].append({'quest': 'mainline'})
        with self.assertRaisesRegex(ValueError, 'rolling stock before a finished mainline'):
            campaign.validate_player_routes(self.docs)

    def test_single_shuttle_does_not_require_signals(self):
        self.quest('freight_network', 'schedule')['dependencies'].append({'quest': 'signals'})
        with self.assertRaisesRegex(ValueError, 'single Create shuttle'):
            campaign.validate_player_routes(self.docs)

    def test_palace_chest_is_accessible_before_boss(self):
        self.quest('twilight_expedition', 'frost')['dependencies'].append({'quest': 'winter'})
        with self.assertRaisesRegex(ValueError, 'palace loot before the Snow Queen'):
            campaign.validate_player_routes(self.docs)

    def test_each_rocket_fuel_must_work_on_its_own(self):
        reserve = self.quest('space_expedition', 'fuel_reserve')
        for edge in reserve['dependencies'][:]:
            with self.subTest(fuel=edge['quest']):
                reserve['dependencies'].remove(edge)
                with self.assertRaisesRegex(ValueError, 'blocked legal route'):
                    campaign.validate_player_routes(self.docs)
                reserve['dependencies'].append(edge)

    def test_generator_does_not_require_both_diesel_sources(self):
        self.quest('power_grid', 'diesel_option')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(ValueError, 'generator on'):
            campaign.validate_player_routes(self.docs)

    def test_sulfurized_diesel_alone_must_count(self):
        self.quest('petroleum', 'diesels')['tasks'][0]['fields']['optional_task'] = False
        with self.assertRaisesRegex(ValueError, 'either diesel sample'):
            campaign.validate_player_routes(self.docs)

    def test_flying_the_jet_does_not_require_the_cessna(self):
        self.quest('airfield', 'airliner')['dependencies'].append({'quest': 'cessna_build'})
        with self.assertRaisesRegex(ValueError, 'independent flight'):
            campaign.validate_player_routes(self.docs)

    def test_biodiesel_is_a_complete_flight_option(self):
        self.quest('space_expedition', 'fuel_reserve')['fields']['dependency_requirement'] = 'all_completed'
        with self.assertRaisesRegex(ValueError, 'biodiesel without oil'):
            campaign.validate_player_routes(self.docs)

    def test_trip_does_not_require_a_cargo_customer(self):
        self.quest('freight_network', 'scenic_run')['dependencies'].append({'quest': 'cargo_customer'})
        with self.assertRaisesRegex(ValueError, 'drive without freight'):
            campaign.validate_player_routes(self.docs)

    def test_alternate_silicon_can_feed_the_printer(self):
        self.quest('digital_chemistry', 'printed_silicon')['dependencies'].append({'quest': 'silicon'})
        with self.assertRaisesRegex(ValueError, 'alternate silicon supply'):
            campaign.validate_player_routes(self.docs)

    def test_refuelling_does_not_require_an_oxygen_workshop(self):
        self.quest('planetary_logistics', 'outpost_refuel')['dependencies'] = [{'quest': 'outpost_power'}]
        with self.assertRaisesRegex(ValueError, 'portable refuelling'):
            campaign.validate_player_routes(self.docs)

    def test_storage_material_can_be_prepared_before_power(self):
        self.quest('steel_and_power', 'redstone_acid')['dependencies'] = [{'quest': 'grid_load'}]
        with self.assertRaisesRegex(ValueError, 'prepare storage electrolyte'):
            campaign.validate_player_routes(self.docs)

    def test_second_load_cannot_gate_first_infusion(self):
        self.quest('digital_chemistry', 'infuser')['dependencies'].append({'quest': 'power_grid.power_budget'})
        with self.assertRaisesRegex(ValueError, 'single-load grid'):
            campaign.validate_player_routes(self.docs)

    def test_first_electrical_operation_still_matters(self):
        for foundation in ('grid_load', 'buffer'):
            with self.subTest(foundation=foundation):
                quest = self.quest('steel_and_power', 'buffer') if foundation == 'grid_load' else self.quest('digital_chemistry', 'infuser')
                excluded = 'grid_load' if foundation == 'grid_load' else 'steel_and_power.buffer'
                original = quest['dependencies']
                quest['dependencies'] = [d for d in original if d['quest'] != excluded]
                with self.assertRaisesRegex(ValueError, 'infusion missing electrical foundation'):
                    campaign.validate_player_routes(self.docs)
                quest['dependencies'] = original


if __name__ == '__main__':
    unittest.main()
