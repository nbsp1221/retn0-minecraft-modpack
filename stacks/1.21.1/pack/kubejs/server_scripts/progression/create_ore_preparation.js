ServerEvents.recipes(event => {
  const metals = [
    {
      id: 'copper',
      oreAmount: 3,
      oreBonus: 0.5,
      byproduct: CreateItem.of('minecraft:clay_ball', 0.5)
    },
    { id: 'tin' },
    { id: 'lead' },
    {
      id: 'iron',
      byproduct: CreateItem.of('minecraft:redstone', 0.75)
    },
    {
      id: 'gold',
      byproduct: CreateItem.of('minecraft:quartz', 0.5)
    },
    { id: 'silver' },
    {
      id: 'zinc',
      byproduct: CreateItem.of('minecraft:gunpowder', 0.25)
    }
  ]

  const processingTypes = [
    'create:milling',
    'create:crushing'
  ]
  const furnaceTypes = [
    'minecraft:smelting',
    'minecraft:blasting'
  ]

  metals.forEach(metal => {
    const crushed = `create:crushed_raw_${metal.id}`
    const dust = `alltheores:${metal.id}_dust`
    const rawTag = `#c:raw_materials/${metal.id}`
    const rawBlockTag = `#c:storage_blocks/raw_${metal.id}`
    const oreTag = `#c:ores/${metal.id}`
    const rawIngredient = Ingredient.of(rawTag)
    const rawBlockIngredient = Ingredient.of(rawBlockTag)
    const oreIngredient = Ingredient.of(oreTag)

    processingTypes.forEach(type => {
      event.remove({ type: type, input: rawTag })
      event.remove({ type: type, input: rawBlockTag })
      event.remove({ type: type, input: oreTag })
    })

    event.remove({ type: 'create:splashing', input: crushed })

    furnaceTypes.forEach(type => {
      event.remove({ type: type, input: crushed })
      event.remove({ type: type, input: `#c:dusts/${metal.id}` })
    })

    const rawOutputs = [Item.of(crushed)]
    const rawBlockOutputs = [Item.of(crushed, 9)]
    const oreOutputs = [Item.of(crushed, metal.oreAmount || 1)]
    if (metal.oreBonus) {
      oreOutputs.push(CreateItem.of(crushed, metal.oreBonus))
    }

    event.recipes.create.milling(rawOutputs, rawIngredient)
      .processingTime(400)
      .id(`kubejs:progression/create_ore_preparation/milling/${metal.id}_raw`)
    event.recipes.create.milling(rawBlockOutputs, rawBlockIngredient)
      .processingTime(1200)
      .id(`kubejs:progression/create_ore_preparation/milling/${metal.id}_raw_block`)
    event.recipes.create.milling(oreOutputs, oreIngredient)
      .processingTime(500)
      .id(`kubejs:progression/create_ore_preparation/milling/${metal.id}_ore`)

    event.recipes.create.crushing(rawOutputs, rawIngredient)
      .processingTime(200)
      .id(`kubejs:progression/create_ore_preparation/crushing/${metal.id}_raw`)
    event.recipes.create.crushing(rawBlockOutputs, rawBlockIngredient)
      .processingTime(600)
      .id(`kubejs:progression/create_ore_preparation/crushing/${metal.id}_raw_block`)
    event.recipes.create.crushing(oreOutputs, oreIngredient)
      .processingTime(250)
      .id(`kubejs:progression/create_ore_preparation/crushing/${metal.id}_ore`)

    const washingOutputs = [
      Item.of(dust),
      CreateItem.of(dust, 1 / 3)
    ]
    if (metal.byproduct) {
      washingOutputs.push(metal.byproduct)
    }

    event.recipes.create.splashing(washingOutputs, crushed)
      .id(`kubejs:progression/create_ore_preparation/splashing/${metal.id}_concentrate`)
  })
})
