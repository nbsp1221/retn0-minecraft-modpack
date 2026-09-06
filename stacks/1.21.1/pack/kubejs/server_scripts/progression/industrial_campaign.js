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
  event.shaped('mekanism:metallurgic_infuser', ['IRI', 'FHF', 'OCO'], {
    I: '#c:ingots/steel', R: 'minecraft:redstone', F: 'minecraft:furnace',
    H: 'immersiveengineering:heavy_engineering', O: '#c:ingots/osmium',
    C: 'create:brass_casing'
  }).id('kubejs:campaign/metallurgic_infuser')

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
