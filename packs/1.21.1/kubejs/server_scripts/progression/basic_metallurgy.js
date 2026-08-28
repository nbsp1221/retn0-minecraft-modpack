ServerEvents.recipes(event => {
  const furnaceRestrictedMetals = [
    'aluminum',
    'brass',
    'bronze',
    'constantan',
    'electrum',
    'enderium',
    'gold',
    'invar',
    'iridium',
    'iron',
    'lumium',
    'netherite',
    'nickel',
    'osmium',
    'platinum',
    'signalum',
    'silver',
    'steel',
    'uranium',
    'zinc'
  ]

  const furnaceRecipeTypes = [
    'minecraft:smelting',
    'minecraft:blasting'
  ]

  furnaceRestrictedMetals.forEach(metal => {
    furnaceRecipeTypes.forEach(type => {
      event.remove({ type, output: `#c:ingots/${metal}` })
      event.remove({ type, output: `#c:storage_blocks/${metal}` })
    })
  })

  const removeIds = [
    'productivemetalworks:crafting/black_foundry_controller',
    'productivemetalworks:crafting/liquid_heating_coil',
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
    'alltheores:crafting/hammer/copper/dust_from_raw',
    'alltheores:crafting/hammer/copper/dust_from_ore',
    'alltheores:crafting/hammer/tin/dust_from_raw',
    'alltheores:crafting/hammer/tin/dust_from_ore',
    'alltheores:crafting/hammer/lead/dust_from_raw',
    'alltheores:crafting/hammer/lead/dust_from_ore',
    'immersiveengineering:alloysmelter/brass',
    'alltheores:alloysmelter/brass/ingot',
    'alltheores:crafting/brass/alloy_blending_from_dust',
    'alltheores:alloysmelter/constantan/ingot',
    'alltheores:crafting/constantan/alloy_blending_from_dust',
    'alltheores:alloysmelter/electrum/ingot',
    'alltheores:crafting/electrum/alloy_blending_from_dust',
    'alltheores:alloysmelter/steel/ingot',
    'alltheores:crafting/steel/alloy_blending_from_dust',
    'immersiveengineering:crafting/hammercrushing_nickel',
    'immersiveengineering:crafting/raw_hammercrushing_nickel',
    'alltheores:arcfurnace/uranium/from_raw',
    'alltheores:arcfurnace/uranium/from_raw_block',
    'immersiveengineering:arcfurnace/raw_ore_uranium',
    'immersiveengineering:arcfurnace/raw_block_uranium',
    'immersiveengineering:arcfurnace/ore_uranium',
    'immersiveengineering:arcfurnace/dust_uranium'
  ]

  const oreHammerRestrictedMetals = [
    'aluminum',
    'gold',
    'iridium',
    'iron',
    'nickel',
    'osmium',
    'platinum',
    'silver',
    'uranium',
    'zinc'
  ]

  oreHammerRestrictedMetals.forEach(metal => {
    removeIds.push(`alltheores:crafting/hammer/${metal}/dust_from_raw`)
    removeIds.push(`alltheores:crafting/hammer/${metal}/dust_from_ore`)
  })

  const foundryForbiddenAlloys = [
    'brass',
    'constantan',
    'electrum',
    'enderium',
    'invar',
    'lumium',
    'netherite',
    'refined_glowstone',
    'refined_obsidian',
    'signalum',
    'steel'
  ]

  foundryForbiddenAlloys.forEach(alloy => {
    removeIds.push(`productivemetalworks:alloying/molten_${alloy}`)
    removeIds.push(`productivemetalworks:melting/dusts/${alloy}`)
  })

  removeIds.forEach(id => event.remove({ id }))

  const foundryPrimaryMetals = [
    ['copper', 'productivemetalworks:molten_copper', 120],
    ['tin', 'productivemetalworks:molten_tin', 120],
    ['lead', 'productivemetalworks:molten_lead', 120],
    ['iron', 'productivemetalworks:molten_iron', 90],
    ['gold', 'productivemetalworks:molten_gold', 90],
    ['silver', 'productivemetalworks:molten_silver', 90]
  ]

  foundryPrimaryMetals.forEach(([metal, fluid, amountPerInput]) => {
    const foundrySources = [
      [`productivemetalworks:melting/ores/${metal}`, `#c:ores/${metal}`, amountPerInput, 'ore'],
      [`productivemetalworks:melting/raw_materials/${metal}`, `#c:raw_materials/${metal}`, amountPerInput, 'raw_material'],
      [`productivemetalworks:melting/storage_blocks/raw_${metal}`, `#c:storage_blocks/raw_${metal}`, amountPerInput * 9, 'raw_storage_block'],
      [`productivemetalworks:melting/create/crushed_raw_${metal}`, `create:crushed_raw_${metal}`, amountPerInput, 'crushed_raw']
    ]

    foundrySources.forEach(([originalId, ingredient, amount, source]) => {
      event.remove({ id: originalId })
      event.custom({
        type: 'productivemetalworks:item_melting',
        ingredient: ingredient.startsWith('#')
          ? { tag: ingredient.slice(1) }
          : { item: ingredient },
        maximum_temperature: 0,
        minimum_temperature: 1000,
        result: [
          {
            amount,
            id: fluid
          }
        ]
      }).id(`kubejs:progression/basic_metallurgy/${metal}_${source}_melting`)
    })
  })

  const primaryFoundryRecipePaths = [
    'ores',
    'raw_materials',
    'storage_blocks/raw_',
    'create/crushed_raw_'
  ]

  const removePrimaryFoundryRoutes = metal => {
    primaryFoundryRecipePaths.forEach(path => {
      const recipe = path.endsWith('_')
        ? `productivemetalworks:melting/${path}${metal}`
        : `productivemetalworks:melting/${path}/${metal}`
      event.remove({ id: recipe })
    })
  }

  removePrimaryFoundryRoutes('zinc')

  const foundryGatedMetals = [
    'nickel',
    'aluminum',
    'osmium',
    'uranium',
    'platinum',
    'iridium'
  ]

  foundryGatedMetals.forEach(metal => {
    removePrimaryFoundryRoutes(metal)
    if (metal !== 'nickel') {
      event.remove({ id: `productivemetalworks:melting/dusts/${metal}` })
    }
  })

  const createGatedMetals = [
    'nickel',
    'aluminum',
    'osmium',
    'uranium',
    'platinum'
  ]

  createGatedMetals.forEach(metal => {
    event.remove({ type: 'create:crushing', input: `#c:ores/${metal}` })
    event.remove({ type: 'create:crushing', input: `#c:raw_materials/${metal}` })
    event.remove({ type: 'create:crushing', input: `#c:storage_blocks/raw_${metal}` })
    event.remove({ type: 'create:splashing', input: `create:crushed_raw_${metal}` })
  })

  event.shapeless('alltheores:zinc_dust', [
    '#alltheores:ore_hammers',
    '#c:raw_materials/zinc'
  ]).id('kubejs:progression/basic_metallurgy/zinc_dust_from_raw')

  event.shapeless('alltheores:zinc_dust', [
    '#alltheores:ore_hammers',
    '#c:ores/zinc'
  ]).id('kubejs:progression/basic_metallurgy/zinc_dust_from_ore')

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

})
