StartupEvents.registry('item', event => {
  event.create('iron_smelting_burden')
    .texture('minecraft:item/raw_iron')

  event.create('blank_fire_clay_mold')
    .maxStackSize(16)

  event.create('ingot_fire_clay_mold')
    .maxStackSize(16)
    .color(0, '#FFCEAC')
})
