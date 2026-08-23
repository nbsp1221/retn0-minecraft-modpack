ServerEvents.recipes(event => {
  const mechanism = 'kubejs:kinetic_mechanism'
  const incomplete = 'kubejs:incomplete_kinetic_mechanism'

  // CABIN's early manual fallback: expensive enough to motivate automation,
  // but available before brass and deployers exist.
  event.shaped(mechanism, [
    'ACA',
    'SLS',
    'ACA'
  ], {
    A: 'create:andesite_alloy',
    C: 'create:cogwheel',
    L: '#minecraft:logs',
    S: 'create:shaft'
  }).id('kubejs:progression/kinetic_mechanism_manual')

  // Once deployers are available, the same component becomes cheaper and
  // repeatable. Two loops consume two of each deployed component.
  event.recipes.create.sequenced_assembly([
    mechanism
  ], '#minecraft:logs', [
    event.recipes.create.deploying(incomplete, [incomplete, 'create:andesite_alloy']),
    event.recipes.create.deploying(incomplete, [incomplete, 'create:cogwheel']),
    event.recipes.create.deploying(incomplete, [incomplete, 'create:shaft'])
  ])
    .transitionalItem(incomplete)
    .loops(2)
    .id('kubejs:progression/kinetic_mechanism_automated')

  const kineticMachines = [
    'create:crafting/kinetics/encased_fan',
    'create:crafting/kinetics/mechanical_drill',
    'create:crafting/kinetics/mechanical_harvester',
    'create:crafting/kinetics/mechanical_mixer',
    'create:crafting/kinetics/mechanical_plough',
    'create:crafting/kinetics/mechanical_press',
    'create:crafting/kinetics/mechanical_saw',
    'create:crafting/kinetics/millstone'
  ]

  kineticMachines.forEach(id => {
    event.replaceInput({ id }, 'create:andesite_casing', mechanism)
  })
})
