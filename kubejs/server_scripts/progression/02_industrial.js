ServerEvents.recipes(event => {
  const mechanism = 'kubejs:industrial_mechanism'
  const incomplete = 'kubejs:incomplete_industrial_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'immersiveengineering:component_steel', [
    event.recipes.create.deploying(incomplete, [incomplete, 'kubejs:kinetic_mechanism']),
    event.recipes.create.deploying(incomplete, [incomplete, 'immersiveengineering:treated_wood_horizontal']),
    event.recipes.create.deploying(incomplete, [incomplete, 'immersiveengineering:wirecoil_copper']),
    event.recipes.create.pressing(incomplete, incomplete)
  ])
    .transitionalItem(incomplete)
    .loops(1)
    .id('kubejs:progression/industrial_mechanism')

  event.remove({ id: 'immersiveengineering:crafting/light_engineering' })
  event.shaped('4x immersiveengineering:light_engineering', [
    'IPI',
    'PMP',
    'IPI'
  ], {
    I: '#c:sheetmetals/iron',
    M: mechanism,
    P: 'immersiveengineering:component_iron'
  }).id('kubejs:progression/light_engineering')

  event.replaceInput(
    { id: 'createaddition:crafting/rolling_mill' },
    'create:andesite_casing',
    mechanism
  )
})
