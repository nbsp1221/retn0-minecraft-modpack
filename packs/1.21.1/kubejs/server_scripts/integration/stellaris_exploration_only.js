const disabledStellarisRecipeIds = [
  'stellaris:armor/jet_suit_boots',
  'stellaris:armor/jet_suit_chestplate',
  'stellaris:armor/jet_suit_helmet',
  'stellaris:armor/jet_suit_leggings',
  'stellaris:fuel_refining',
  'stellaris:water_separation',
  'stellaris:misc/big_oxygen_tank',
  'stellaris:misc/diesel_generator',
  'stellaris:misc/fuel_refinery',
  'stellaris:misc/modules/auto_feeder_module',
  'stellaris:misc/modules/base_module_tier_1',
  'stellaris:misc/modules/base_module_tier_2',
  'stellaris:misc/modules/fuel_module',
  'stellaris:misc/modules/jet_module',
  'stellaris:misc/modules/oil_finder_module',
  'stellaris:misc/oil_finder',
  'stellaris:misc/oxygen_distributor',
  'stellaris:misc/oxygen_tank',
  'stellaris:misc/pumpjack',
  'stellaris:misc/pumpjack_drill',
  'stellaris:misc/rocket_engine',
  'stellaris:misc/rocket_fin',
  'stellaris:misc/rocket_launch_pad',
  'stellaris:misc/rocket_nose_cone',
  'stellaris:misc/rocket_station_block',
  'stellaris:misc/spacesuit_boots',
  'stellaris:misc/spacesuit_chestplate',
  'stellaris:misc/spacesuit_helmet',
  'stellaris:misc/spacesuit_leggings',
  'stellaris:misc/upgrade_station_block',
  'stellaris:misc/water_separator',
  'stellaris:rocket'
]

ServerEvents.recipes(event => {
  disabledStellarisRecipeIds.forEach(id => event.remove({ id }))
})
