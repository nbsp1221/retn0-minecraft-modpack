const disabledStellarisLootItems = [
  'stellaris:big_oxygen_tank',
  'stellaris:big_rocket_upgrade',
  'stellaris:jet_suit_boots',
  'stellaris:jet_suit_chestplate',
  'stellaris:jet_suit_helmet',
  'stellaris:jet_suit_leggings',
  'stellaris:normal_rocket_upgrade',
  'stellaris:oxygen_tank',
  'stellaris:skin_frozy',
  'stellaris:skin_galaxy',
  'stellaris:skin_military',
  'stellaris:skin_normal',
  'stellaris:skin_rusty',
  'stellaris:small_rocket_upgrade',
  'stellaris:space_suit_boots',
  'stellaris:space_suit_chestplate',
  'stellaris:space_suit_helmet',
  'stellaris:space_suit_leggings',
  'stellaris:tiny_rocket_upgrade'
]

LootJS.lootTables(event => {
  const stellarisStructureLoot = event.modifyLootTables(/^stellaris:chests\//)
  disabledStellarisLootItems.forEach(item => stellarisStructureLoot.removeItem(item))
})
