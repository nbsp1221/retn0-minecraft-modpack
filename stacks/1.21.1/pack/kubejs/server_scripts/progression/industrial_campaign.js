// Physical handoffs between the installed industries. No campaign tokens.
// Baseline IDs and serializer fields were checked against the runtime export.
ServerEvents.recipes(event => {
  // This compatibility alloy made five steel from four iron/nickel with no
  // carbon. Keep IE's coke blast furnace and carbon-fed electric arc route.
  event.remove({ id: 'alltheores:arcfurnace/steel/ingot' })

  event.remove({ id: 'ae2:network/blocks/inscribers' })
  event.shaped('ae2:inscriber', ['IPI', 'CEC', 'IPI'], {
    I: '#c:ingots/steel', P: 'minecraft:piston',
    C: '#c:plates/copper', E: 'create:electron_tube'
  }).id('kubejs:campaign/inscriber')

  event.remove({ id: 'mekanism:metallurgic_infuser' })
  event.shaped('mekanism:metallurgic_infuser', ['ICI', 'FHF', 'OBO'], {
    I: '#c:ingots/steel', C: 'immersiveengineering:capacitor_lv', F: 'minecraft:furnace',
    H: 'immersiveengineering:heavy_engineering', O: '#c:ingots/osmium',
    B: 'create:brass_casing'
  }).id('kubejs:campaign/metallurgic_infuser')

  // IE owns the first factory grid. Competing generators and transmission
  // become legitimate upgrades after that grid has powered Mekanism's first
  // infusion orders, rather than replacing the electrical era at the bench.
  // The infuser also accepts fuel in its energy slot. Keep redstone as an
  // infusion reagent, but not as a substitute for the first electrical supply.
  event.remove({ id: 'mekanism:energy_conversion/redstone' })
  event.remove({ id: 'mekanism:energy_conversion/redstone_block' })

  // The amulet can charge a portable capacitor without a generator. Preserve
  // its original materials and later charging role after the first infusion.
  event.remove({ id: 'createaddition:crafting/electrum_amulet' })
  event.shaped('createaddition:electrum_amulet', ['AWW', 'EZW', 'GE '], {
    A: 'mekanism:alloy_infused', E: '#c:ingots/electrum',
    G: '#c:dusts/diamond', W: '#c:wires/electrum', Z: '#c:plates/zinc'
  }).id('kubejs:campaign/electrum_amulet')

  event.remove({ id: 'mekanismgenerators:generator/heat' })
  event.shaped('mekanismgenerators:heat_generator', ['IAI', 'WOW', 'CFC'], {
    I: '#c:ingots/iron', A: 'mekanism:alloy_infused', W: '#minecraft:planks',
    O: '#c:ingots/osmium', C: '#c:ingots/copper', F: 'minecraft:furnace'
  }).id('kubejs:campaign/heat_generator')

  event.remove({ id: 'mekanism:transmitter/universal_cable/basic' })
  event.shaped(Item.of('mekanism:basic_universal_cable', 8), ['SAS'], {
    S: '#c:ingots/steel', A: 'mekanism:alloy_infused'
  }).id('kubejs:campaign/basic_universal_cable')

  event.remove({ id: 'createaddition:mechanical_crafting/alternator' })
  event.custom({
    type: 'create:mechanical_crafting', accept_mirrored: true,
    pattern: ['  A  ', ' ISI ', 'ISMSI', ' ISI ', '  A  '],
    key: {
      A: { item: 'create:andesite_alloy' }, I: { tag: 'c:plates/iron' },
      S: { item: 'createaddition:copper_spool' }, M: { item: 'mekanism:alloy_infused' }
    },
    result: { id: 'createaddition:alternator', count: 1 }
  }).id('kubejs:campaign/alternator')

  event.remove({ id: 'createaddition:crafting/connector' })
  event.shapeless(Item.of('createaddition:connector', 3), [
    'mekanism:alloy_infused', '#c:rods/copper', '#c:slime_balls'
  ]).id('kubejs:campaign/createaddition_connector')

  event.remove({ id: 'createaddition:crafting/large_connector' })
  event.shapeless(Item.of('createaddition:large_connector', 2), [
    'mekanism:alloy_infused', 'mekanism:alloy_infused',
    '#createaddition:large_connector_usable_rods', '#c:slime_balls'
  ]).id('kubejs:campaign/createaddition_large_connector')

  event.remove({ id: 'stellaris:misc/coal_generator' })
  event.shaped('stellaris:coal_generator', ['#C#', '#X#', '###'], {
    '#': '#c:ingots/steel', C: 'mekanism:basic_control_circuit',
    X: 'minecraft:blast_furnace'
  }).id('kubejs:campaign/stellaris_coal_generator')

  event.remove({ id: 'stellaris:misc/radioactive_generator' })
  event.shaped('stellaris:radioactive_generator', ['#C#', '#U#', '###'], {
    '#': '#c:ingots/steel', C: 'mekanism:basic_control_circuit',
    U: '#c:ingots/uranium'
  }).id('kubejs:campaign/stellaris_radioactive_generator')

  event.remove({ id: 'stellaris:misc/solar_panel' })
  event.shaped('stellaris:solar_panel', ['AAA', '#C#', '#R#'], {
    A: 'minecraft:amethyst_block', '#': '#c:ingots/steel',
    C: 'mekanism:basic_control_circuit', R: 'minecraft:redstone_block'
  }).id('kubejs:campaign/stellaris_solar_panel')

  // Repeated machine demand retains both the steelworks and processor line.
  event.remove({ id: 'mekanism:steel_casing' })
  event.shaped('mekanism:steel_casing', ['SCS', 'GOG', 'SCS'], {
    S: 'immersiveengineering:component_steel', C: 'ae2:calculation_processor',
    G: '#c:glass_blocks/cheap', O: '#c:ingots/osmium'
  }).id('kubejs:campaign/steel_casing')

  // The nose houses guidance and an encapsulated radioisotope power source.
  // It is an abstraction of onboard power, not a fissile chemical propellant.
  event.remove({ id: 'stellaris:misc/rocket_nose_cone' })
  event.shaped('stellaris:rocket_nose_cone', [' E ', 'SPS', 'LSL'], {
    E: 'ae2:engineering_processor', S: '#c:plates/steel',
    P: 'mekanism:pellet_plutonium', L: '#c:plates/lead'
  }).id('kubejs:campaign/rocket_nose_cone')

  event.remove({ id: 'stellaris:misc/rocket_engine' })
  event.shaped('stellaris:rocket_engine', ['UHU', 'CBC', 'S S'], {
    U: 'mekanism:ultimate_control_circuit', H: 'mekanism:hdpe_sheet',
    C: 'immersiveengineering:component_steel', B: '#c:storage_blocks/heavy_metal',
    S: '#c:plates/steel'
  }).id('kubejs:campaign/rocket_engine')

  // Preserve the native station, complete rocket, fuels, travel and upgrades.
  // Metal pressing makes the repeated fins a steelworks production job.
  event.remove({ id: 'stellaris:misc/rocket_fin' })
  event.custom({
    type: 'immersiveengineering:metal_press', energy: 2400,
    input: { basePredicate: { tag: 'c:plates/steel' }, count: 4 },
    mold: 'immersiveengineering:mold_plate',
    result: { id: 'stellaris:rocket_fin', count: 1 }
  }).id('kubejs:campaign/rocket_fin')

  // Native Ender Storage otherwise offers automated cross-world bulk transfer
  // from Nether materials before the rail workshop. Retain it as later
  // convenience, using the installed teleportation component in all endpoints.
  const enderStorageEndpoints = ['ender_chest', 'ender_tank', 'ender_pouch']
  enderStorageEndpoints.forEach(name => {
    const pouch = name === 'ender_pouch'
    const key = pouch ? {
      B: { item: 'minecraft:blaze_powder' }, L: { tag: 'c:leathers' }
    } : {
      B: { item: 'minecraft:blaze_rod' }, O: { tag: 'c:obsidians' },
      C: name === 'ender_chest' ? { tag: 'c:chests/wooden' } : { item: 'minecraft:cauldron' }
    }
    key.P = { item: 'mekanism:teleportation_core' }
    key.W = { tag: 'c:wools' }
    // Keep the native serializer: it derives the initial channel from wool.
    // Generic replaceInput does not traverse this custom recipe in this build.
    event.remove({ id: `enderstorage:${name}` })
    event.custom({
      type: 'enderstorage:create_recipe', key: key,
      pattern: pouch ? ['BLB', 'LPL', 'BWB'] : ['BWB', 'OCO', 'BPB'],
      result: { id: `enderstorage:${name}`, count: 1 }
    }).id(`enderstorage:${name}`)
  })
})
