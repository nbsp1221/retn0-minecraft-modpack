ServerEvents.recipes(event => {
  [
    'create:crafting/materials/andesite_alloy',
    'create:crafting/materials/andesite_alloy_from_zinc',
    'create:mixing/andesite_alloy',
    'create:mixing/andesite_alloy_from_zinc'
  ].forEach(id => event.remove({ id }))

  event.shaped(Item.of('create:andesite_alloy', 2), [
    'ABI',
    'IBA'
  ], {
    A: 'minecraft:andesite',
    B: 'architects_palette:algal_brick',
    I: '#c:nuggets/iron'
  }).id('kubejs:progression/andesite_alloy_manual')

  event.recipes.create.mixing(
    Item.of('create:andesite_alloy', 2),
    [
      'minecraft:andesite',
      'architects_palette:algal_brick',
      '#c:nuggets/iron'
    ]
  ).id('kubejs:progression/andesite_alloy_mixing')
})
