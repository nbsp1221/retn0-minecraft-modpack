ServerEvents.recipes(event => {
  const mechanism = 'kubejs:chemical_mechanism'
  const incomplete = 'kubejs:incomplete_chemical_mechanism'

  event.recipes.create.sequenced_assembly([
    mechanism
  ], 'kubejs:electrical_mechanism', [
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:steel_casing']),
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:basic_control_circuit']),
    event.recipes.create.deploying(incomplete, [incomplete, 'mekanism:alloy_infused']),
    event.recipes.create.pressing(incomplete, incomplete)
  ])
    .transitionalItem(incomplete)
    .loops(1)
    .id('kubejs:progression/chemical_mechanism')

  event.replaceInput(
    { id: 'mekanism:control_circuit/advanced' },
    '#c:circuits/basic',
    mechanism
  )

  const enderStorageRecipes = [
    {
      id: 'enderstorage:ender_chest',
      base: { tag: 'c:chests/wooden' },
      output: 'enderstorage:ender_chest'
    },
    {
      id: 'enderstorage:ender_tank',
      base: { item: 'minecraft:cauldron' },
      output: 'enderstorage:ender_tank'
    }
  ]

  enderStorageRecipes.forEach(recipe => {
    event.remove({ id: recipe.id })
    event.custom({
      type: 'enderstorage:create_recipe',
      key: {
        B: { item: 'minecraft:blaze_rod' },
        C: recipe.base,
        M: { item: mechanism },
        O: { tag: 'c:obsidians' },
        P: { tag: 'c:ender_pearls' },
        W: { tag: 'c:wools' }
      },
      pattern: [
        'BWB',
        'OCO',
        'MPB'
      ],
      result: {
        count: 1,
        id: recipe.output
      }
    }).id(`kubejs:progression/${recipe.output.split(':')[1]}`)
  })

  event.remove({ id: 'enderstorage:ender_pouch' })
  event.custom({
    type: 'enderstorage:create_recipe',
    key: {
      B: { item: 'minecraft:blaze_powder' },
      L: { tag: 'c:leathers' },
      M: { item: mechanism },
      P: { tag: 'c:ender_pearls' },
      W: { tag: 'c:wools' }
    },
    pattern: [
      'BLB',
      'LPL',
      'MWB'
    ],
    result: {
      count: 1,
      id: 'enderstorage:ender_pouch'
    }
  }).id('kubejs:progression/ender_pouch')
})
