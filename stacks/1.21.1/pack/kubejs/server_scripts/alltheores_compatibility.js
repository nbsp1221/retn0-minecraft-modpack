// AllTheOres crushes these gems into more than one dust per gem. Its
// Mekanism enrichment recipes would turn every dust back into a full gem,
// creating a net-positive conversion loop.
ServerEvents.recipes(event => {
  [
    'alltheores:processing/cinnabar/from_dust',
    'alltheores:processing/peridot/from_dust',
    'alltheores:processing/ruby/from_dust',
    'alltheores:processing/sapphire/from_dust'
  ].forEach(id => event.remove({ id: id }))
})
