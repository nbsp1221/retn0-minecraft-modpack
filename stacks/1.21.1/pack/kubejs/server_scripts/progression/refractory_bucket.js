ServerEvents.recipes(event => {
  event.remove({ id: 'ceramicbucket:unfired_clay_bucket' })
  event.shaped('ceramicbucket:unfired_clay_bucket', [
    'C C',
    ' C '
  ], {
    C: 'productivemetalworks:fire_clay'
  }).id('kubejs:progression/unfired_refractory_bucket')
})
