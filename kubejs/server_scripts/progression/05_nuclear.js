ServerEvents.recipes(event => {
  const mechanism = 'kubejs:nuclear_mechanism'
  const incomplete = 'kubejs:incomplete_nuclear_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'kubejs:chemical_mechanism', [
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:ultimate_control_circuit']),
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:alloy_atomic']),
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:basic_chemical_tank']),
    event.recipes.create.pressing(incomplete, incomplete)
  ])
    .transitionalItem(incomplete)
    .loops(1)
    .id('kubejs:progression/nuclear_mechanism')

  event.remove({ id: 'mekanismgenerators:fission_reactor/casing' })
  event.shaped('4x mekanismgenerators:fission_reactor_casing', [
    ' L ',
    'LML',
    ' L '
  ], {
    L: '#c:ingots/lead',
    M: mechanism
  }).id('kubejs:progression/fission_reactor_casing')
})
