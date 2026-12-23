ClientEvents.generateAssets('after_mods', event => {
  const clay = event.loadTexture('productivemetalworks:block/fire_clay')
  const cast = event.loadTexture('productivemetalworks:item/ingot_cast')
  if (!clay.width || clay.width !== cast.width || clay.height !== cast.height) {
    throw new Error('Expected matching fire clay and ingot cast textures')
  }

  // KubeJS mask() also multiplies the colors. Keep the clay RGB unchanged.
  const mold = clay.copy()
  for (let i = 0; i < mold.pixels.length; i++) {
    mold.pixels[i] = (clay.pixels[i] & 0x00ffffff) | (cast.pixels[i] & 0xff000000)
  }
  event.texture('kubejs:item/ingot_fire_clay_mold', mold)
})
