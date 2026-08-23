ServerEvents.recipes(event => {
  const mechanism = 'kubejs:electrical_mechanism'
  const incomplete = 'kubejs:incomplete_electrical_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'kubejs:industrial_mechanism', [
    event.recipes.create.deploying(incomplete, [incomplete, 'immersiveengineering:electron_tube']),
    event.recipes.create.deploying(incomplete, [incomplete, 'immersiveengineering:coil_lv']),
    event.recipes.create.deploying(incomplete, [incomplete, 'immersiveengineering:component_iron']),
    event.recipes.create.pressing(incomplete, incomplete)
  ])
    .transitionalItem(incomplete)
    .loops(1)
    .id('kubejs:progression/electrical_mechanism')

  event.remove({ id: 'immersiveengineering:crafting/heavy_engineering' })
  event.shaped('4x immersiveengineering:heavy_engineering', [
    'IPI',
    'PMP',
    'IPI'
  ], {
    I: '#c:sheetmetals/steel',
    M: mechanism,
    P: 'immersiveengineering:component_steel'
  }).id('kubejs:progression/heavy_engineering')

  const electromechanicalConverters = [
    'createaddition:mechanical_crafting/alternator',
    'createaddition:mechanical_crafting/electric_motor'
  ]

  electromechanicalConverters.forEach(id => {
    event.replaceInput({ id }, '#c:rods/iron', mechanism)
  })

  event.remove({ id: 'mekanism:metallurgic_infuser' })
  event.shaped('mekanism:metallurgic_infuser', [
    'IMI',
    'ROR',
    'I#I'
  ], {
    '#': 'minecraft:furnace',
    I: '#c:ingots/iron',
    M: mechanism,
    O: '#c:ingots/osmium',
    R: '#c:dusts/redstone'
  }).id('kubejs:progression/metallurgic_infuser')
})
