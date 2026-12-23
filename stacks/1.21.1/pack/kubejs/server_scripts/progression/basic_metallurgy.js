ServerEvents.recipes(event => {
  const initialMetals = [
    'copper',
    'tin',
    'lead',
    'iron',
    'gold',
    'silver',
    'zinc'
  ]

  const atoHammerMetals = [
    'aluminum',
    'copper',
    'gold',
    'iridium',
    'iron',
    'lead',
    'nickel',
    'osmium',
    'platinum',
    'silver',
    'tin',
    'uranium',
    'zinc'
  ]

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
      event.remove({ type: type, output: `#c:ingots/${metal}` })
      event.remove({ type: type, output: `#c:storage_blocks/${metal}` })
    })
  })

  const removeIds = [
    'productivemetalworks:crafting/black_foundry_controller',
    'productivemetalworks:crafting/liquid_heating_coil',
    'immersiveengineering:alloysmelter/bronze',
    'alltheores:alloysmelter/bronze/ingot',
    'alltheores:crafting/bronze/alloy_blending_from_dust',
    'immersiveengineering:alloysmelter/brass',
    'alltheores:alloysmelter/brass/ingot',
    'alltheores:crafting/brass/alloy_blending_from_dust',
    'alltheores:alloysmelter/constantan/ingot',
    'alltheores:crafting/constantan/alloy_blending_from_dust',
    'alltheores:alloysmelter/electrum/ingot',
    'alltheores:crafting/electrum/alloy_blending_from_dust',
    'alltheores:alloysmelter/steel/ingot',
    'alltheores:crafting/steel/alloy_blending_from_dust',
    'alltheores:arcfurnace/uranium/from_raw',
    'alltheores:arcfurnace/uranium/from_raw_block',
    'immersiveengineering:arcfurnace/raw_ore_uranium',
    'immersiveengineering:arcfurnace/raw_block_uranium',
    'immersiveengineering:arcfurnace/ore_uranium',
    'immersiveengineering:arcfurnace/dust_uranium'
  ]

  // Keep IE's matching per-ore and bulk arc costs for metals supplied by both mods.
  // Iridium has no matching IE route. Uranium goes to Mekanism as dust instead.
  const sharedArcMetals = ['aluminum', 'lead', 'nickel', 'osmium', 'platinum', 'silver', 'tin', 'zinc']
  sharedArcMetals.forEach(metal => {
    removeIds.push(`alltheores:arcfurnace/${metal}/from_raw`)
    removeIds.push(`alltheores:arcfurnace/${metal}/from_raw_block`)
  })

  // Preserve the enrichment chamber and its normal yield without casting a metal first.
  event.remove({ id: 'mekanism:processing/uranium/yellow_cake_uranium' })
  event.custom({
    type: 'mekanism:enriching',
    input: { tag: 'c:dusts/uranium', count: 1 },
    output: { id: 'mekanism:yellow_cake_uranium', count: 2 }
  }).id('kubejs:progression/basic_metallurgy/yellow_cake_from_dust')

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

  removeIds.forEach(id => event.remove({ id: id }))

  atoHammerMetals.forEach(metal => {
    const routes = [
      { source: 'ore', ingredient: `#c:ores/${metal}` },
      { source: 'raw', ingredient: `#c:raw_materials/${metal}` }
    ]

    routes.forEach(route => {
      event.remove({ id: `alltheores:crafting/hammer/${metal}/dust_from_${route.source}` })
      event.shapeless(`alltheores:${metal}_dust`, [
        '#alltheores:ore_hammers',
        route.ingredient
      ]).id(`kubejs:progression/basic_metallurgy/ore_hammer/${metal}_from_${route.source}`)
    })
  })

  initialMetals.forEach(metal => {
    event.remove({ id: `immersiveengineering:crafting/hammercrushing_${metal}` })
    event.remove({ id: `immersiveengineering:crafting/raw_hammercrushing_${metal}` })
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

  const addFoundryMelting = (metal, source, ingredient, amount) => {
    event.custom({
      type: 'productivemetalworks:item_melting',
      ingredient: ingredient,
      maximum_temperature: 0,
      minimum_temperature: 1000,
      result: [
        {
          amount: amount,
          id: `productivemetalworks:molten_${metal}`
        }
      ]
    }).id(`kubejs:progression/basic_metallurgy/foundry/${source}/${metal}`)
  }

  initialMetals.forEach(metal => {
    removePrimaryFoundryRoutes(metal)
    event.remove({ id: `productivemetalworks:melting/dusts/${metal}` })

    addFoundryMelting(metal, 'raw_material', { tag: `c:raw_materials/${metal}` }, 45)
    addFoundryMelting(metal, 'crushed_raw', { item: `create:crushed_raw_${metal}` }, 60)
    addFoundryMelting(metal, 'dust', { tag: `c:dusts/${metal}` }, 90)
  })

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
