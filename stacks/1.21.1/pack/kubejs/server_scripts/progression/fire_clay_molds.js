const BLANK_FIRE_CLAY_MOLD = 'kubejs:blank_fire_clay_mold'
const INGOT_FIRE_CLAY_MOLD = 'kubejs:ingot_fire_clay_mold'

BlockEvents.rightClicked('productivemetalworks:casting_table', event => {
  const castingTable = event.block.entity
  if (!castingTable) return

  if (event.item.id === 'productivemetalworks:fire_clay' && castingTable.canAcceptCast()) {
    castingTable.castInv.setStackInSlot(0, Item.of(BLANK_FIRE_CLAY_MOLD))
    if (!event.player.isCreative()) event.item.shrink(1)
    castingTable.sync(event.block.level)
    event.cancel()
  }

  const installedMold = castingTable.castInv.getStackInSlot(0)
  const isIngotPattern = event.item.id === 'minecraft:brick' || event.item.hasTag('c:ingots')

  if (installedMold.id === BLANK_FIRE_CLAY_MOLD && isIngotPattern) {
    castingTable.castInv.setStackInSlot(0, Item.of(INGOT_FIRE_CLAY_MOLD))
    castingTable.sync(event.block.level)
    event.cancel()
  }
})

ServerEvents.recipes(event => {
  const ingotCastingRecipes = [
    ['aluminum', 'c:molten_aluminum', 'alltheores:aluminum_ingot'],
    ['brass', 'c:molten_brass', 'alltheores:brass_ingot'],
    ['bronze', 'c:molten_bronze', 'alltheores:bronze_ingot'],
    ['constantan', 'c:molten_constantan', 'alltheores:constantan_ingot'],
    ['copper', 'c:molten_copper', 'minecraft:copper_ingot'],
    ['electrum', 'c:molten_electrum', 'alltheores:electrum_ingot'],
    ['enderium', 'c:molten_enderium', 'alltheores:enderium_ingot'],
    ['gold', 'c:molten_gold', 'minecraft:gold_ingot'],
    ['invar', 'c:molten_invar', 'alltheores:invar_ingot'],
    ['iridium', 'c:molten_iridium', 'alltheores:iridium_ingot'],
    ['iron', 'c:molten_iron', 'minecraft:iron_ingot'],
    ['lead', 'c:molten_lead', 'alltheores:lead_ingot'],
    ['lumium', 'c:molten_lumium', 'alltheores:lumium_ingot'],
    ['netherite', 'c:molten_netherite', 'minecraft:netherite_ingot'],
    ['nickel', 'c:molten_nickel', 'alltheores:nickel_ingot'],
    ['osmium', 'c:molten_osmium', 'alltheores:osmium_ingot'],
    ['platinum', 'c:molten_platinum', 'alltheores:platinum_ingot'],
    ['refined_glowstone', 'c:molten_refined_glowstone', 'mekanism:ingot_refined_glowstone'],
    ['refined_obsidian', 'c:molten_refined_obsidian', 'mekanism:ingot_refined_obsidian'],
    ['signalum', 'c:molten_signalum', 'alltheores:signalum_ingot'],
    ['silver', 'c:molten_silver', 'alltheores:silver_ingot'],
    ['steel', 'c:molten_steel', 'alltheores:steel_ingot'],
    ['tin', 'c:molten_tin', 'alltheores:tin_ingot'],
    ['uranium', 'c:molten_uranium', 'alltheores:uranium_ingot'],
    ['zinc', 'c:molten_zinc', 'alltheores:zinc_ingot']
  ]

  ingotCastingRecipes.forEach(([name, fluidTag, result]) => {
    event.custom({
      type: 'productivemetalworks:item_casting',
      cast: {
        item: INGOT_FIRE_CLAY_MOLD
      },
      consume_cast: true,
      fluid: {
        amount: 90,
        tag: fluidTag
      },
      result: {
        count: 1,
        id: result
      }
    }).id(`kubejs:progression/basic_metallurgy/fire_clay_mold/${name}`)
  })
})
