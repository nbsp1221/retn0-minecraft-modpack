ServerEvents.recipes(event => {
  const removeIds = [
    'productivemetalworks:crafting/black_foundry_controller',
    'productivemetalworks:crafting/liquid_heating_coil',
    'productivemetalworks:casting/cast/ingot',
    'productivemetalworks:casting/cast/ingot_brick',
    'immersiveengineering:alloysmelter/bronze',
    'alltheores:alloysmelter/bronze/ingot',
    'alltheores:crafting/bronze/alloy_blending_from_dust',
    'minecraft:iron_ingot_from_smelting_raw_iron',
    'minecraft:iron_ingot_from_blasting_raw_iron',
    'minecraft:iron_ingot_from_smelting_deepslate_iron_ore',
    'minecraft:iron_ingot_from_blasting_deepslate_iron_ore',
    'deeperdarker:iron_ingot_from_smelting_gloomslate_iron_ore',
    'deeperdarker:iron_ingot_from_blasting_gloomslate_iron_ore',
    'create:smelting/iron_ingot_from_crushed',
    'create:blasting/iron_ingot_from_crushed',
    'alltheores:smelting/iron/dust_smelting',
    'alltheores:smelting/iron/dust_blasting',
    'productivemetalworks:melting/raw_materials/iron',
    'productivemetalworks:melting/storage_blocks/raw_iron',
    'productivemetalworks:melting/ores/iron',
    'productivemetalworks:melting/dusts/iron',
    'productivemetalworks:melting/create/crushed_raw_iron',
    'alltheores:crafting/hammer/iron/dust_from_raw',
    'alltheores:crafting/hammer/iron/dust_from_ore',
    'create:splashing/crushed_raw_iron'
  ]

  removeIds.forEach(id => event.remove({ id }))

  event.shaped('productivemetalworks:black_foundry_controller', [
    'FFF',
    'FVF',
    'FFF'
  ], {
    F: 'productivemetalworks:fire_brick',
    V: 'minecraft:furnace'
  }).id('kubejs:progression/basic_metallurgy/black_foundry_controller')

  event.shaped('productivemetalworks:liquid_heating_coil', [
    'CCC',
    'CPC',
    'FFF'
  ], {
    C: '#c:ingots/copper',
    P: 'create:fluid_pipe',
    F: 'productivemetalworks:fire_brick'
  }).id('kubejs:progression/basic_metallurgy/liquid_heating_coil')

  event.shaped('productivemetalworks:ingot_cast', [
    ' F ',
    'FBF',
    ' F '
  ], {
    F: 'productivemetalworks:fire_brick',
    B: 'minecraft:brick'
  }).id('kubejs:progression/basic_metallurgy/ingot_cast')

  const burdenInputs = [
    ['raw_iron', '#c:raw_materials/iron'],
    ['crushed_raw_iron', 'create:crushed_raw_iron'],
    ['iron_dust', '#c:dusts/iron']
  ]

  burdenInputs.forEach(([name, iron]) => {
    event.shaped(Item.of('kubejs:iron_smelting_burden', 2), [
      'IRI',
      ' C '
    ], {
      I: iron,
      R: '#kubejs:fluxes/iron_smelting',
      C: 'minecraft:charcoal'
    }).id(`kubejs:progression/basic_metallurgy/iron_smelting_burden_from_${name}`)
  })

  event.custom({
    type: 'productivemetalworks:item_melting',
    ingredient: {
      item: 'kubejs:iron_smelting_burden'
    },
    maximum_temperature: 0,
    minimum_temperature: 1000,
    result: [
      {
        amount: 90,
        id: 'productivemetalworks:molten_iron'
      }
    ]
  }).id('kubejs:progression/basic_metallurgy/iron_smelting_burden_melting')

  event.custom({
    type: 'create:splashing',
    ingredients: [
      {
        item: 'create:crushed_raw_iron'
      }
    ],
    results: [
      {
        count: 1,
        id: 'alltheores:iron_dust'
      },
      {
        chance: 0.75,
        id: 'minecraft:redstone'
      }
    ]
  }).id('kubejs:progression/basic_metallurgy/crushed_raw_iron_splashing')
})
