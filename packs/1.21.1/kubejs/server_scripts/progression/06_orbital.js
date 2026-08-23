ServerEvents.recipes(event => {
  const mechanism = 'kubejs:orbital_mechanism'
  const incomplete = 'kubejs:incomplete_orbital_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'kubejs:nuclear_mechanism', [
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:pellet_polonium']),
    event.recipes.create.deploying(incomplete, [incomplete, 'ae2:engineering_processor']),
    event.recipes.create.deploying(incomplete, [incomplete, 'creatingspace:monel_sheet']),
    event.recipes.create.pressing(incomplete, incomplete)
  ])
    .transitionalItem(incomplete)
    .loops(1)
    .id('kubejs:progression/orbital_mechanism')

  event.remove({ id: 'creatingspace:crafting/machines/rocket_engineer_table' })
  event.shaped('creatingspace:rocket_engineer_table', [
    'WWW',
    'WWW',
    ' M '
  ], {
    M: mechanism,
    W: '#minecraft:wooden_slabs'
  }).id('kubejs:progression/rocket_engineer_table')

  // The upstream recipe requires cobalt, but this pack's only cobalt source is
  // on the Moon. Monel preserves the nickel-alloy material step without making
  // the first rocket depend on a resource reachable only after that flight.
  event.remove({ id: 'creatingspace:crafting/machines/rocket_casing' })
  event.shaped('creatingspace:rocket_casing', [
    'MSM',
    'SMS',
    'MSM'
  ], {
    M: 'creatingspace:monel_ingot',
    S: '#c:plates/aluminum'
  }).id('kubejs:progression/rocket_casing')
})
