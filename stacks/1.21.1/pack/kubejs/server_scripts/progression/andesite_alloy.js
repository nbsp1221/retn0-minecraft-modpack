ServerEvents.recipes(event => {
  [
    'create:crafting/materials/andesite_alloy',
    'create:crafting/materials/andesite_alloy_from_zinc',
    'create:mixing/andesite_alloy',
    'create:mixing/andesite_alloy_from_zinc'
  ].forEach(id => event.remove({ id: id }))

  event.shaped(Item.of('create:andesite_alloy', 2), [
    'BB',
    'AA'
  ], {
    A: 'minecraft:andesite',
    B: 'architects_palette:algal_brick'
  }).id('kubejs:progression/andesite_alloy_manual')

  event.shaped(Item.of('create:andesite_alloy', 2), [
    'AA',
    'BB'
  ], {
    A: 'minecraft:andesite',
    B: 'architects_palette:algal_brick'
  }).id('kubejs:progression/andesite_alloy_manual_flipped')

  event.recipes.create.mixing(
    Item.of('create:andesite_alloy', 2),
    [
      'architects_palette:algal_brick',
      'minecraft:andesite'
    ]
  ).id('kubejs:progression/andesite_alloy_mixing')
})
