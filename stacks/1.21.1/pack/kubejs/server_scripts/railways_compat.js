// Steam 'n' Rails 0.2.1 ships loot for absent wood types (upstream #302).
// Leave registered tracks to the mod, including packs that add these woods later.
ServerEvents.generateData('after_mods', event => {
  const woods = {
    blue_skies: 'bluebright dusk frostbright lunar maple starlit',
    create_dd: 'rose rubber smoked spirit',
    hexcasting: 'edified',
    natures_spirit: 'aspen cypress fir ghaf joshua maple olive palo_verde redwood sugi willow wisteria',
    tfc: 'acacia ash aspen birch blackwood chestnut douglas_fir hickory kapok mangrove maple oak palm pine rosewood sequoia spruce sycamore white_cedar willow'
  }
  const gauges = ['', '_narrow', '_wide']
  Object.keys(woods).forEach(mod => {
    woods[mod].split(' ').forEach(wood => {
      gauges.forEach(gauge => {
        const track = 'track_' + mod + '_' + wood + gauge
        if (!Item.exists('railways:' + track)) {
          event.json('railways:loot_table/blocks/' + track, { type: 'minecraft:block', pools: [] })
        }
      })
    })
  })
})
