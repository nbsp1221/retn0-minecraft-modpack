ServerEvents.recipes(event => {
  const mechanism = 'kubejs:orbital_mechanism'
  const incomplete = 'kubejs:incomplete_orbital_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'kubejs:nuclear_mechanism', [
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:pellet_polonium']),
    event.recipes.create.deploying(incomplete, [incomplete, 'ae2:engineering_processor']),
    event.recipes.create.deploying(incomplete, [incomplete, 'creatingspace:hastelloy_sheet']),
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
})
