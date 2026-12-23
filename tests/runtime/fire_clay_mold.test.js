const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const vm = require('node:vm')

test('pressed clay retains the blank RGB and only takes alpha from the metal cast', () => {
  const pack = path.join(__dirname, '../../stacks/1.21.1/pack')
  const spec = JSON.parse(fs.readFileSync(path.join(pack, 'sources/visual-assets/fire_clay_molds.json')))
  const script = fs.readFileSync(path.join(pack, spec.generator), 'utf8')
  const clay = {
    width: 2, height: 2,
    pixels: Int32Array.of(0xff916842, 0xff947255, 0xff997766, 0xffa27661),
    copy() { return { ...this, pixels: this.pixels.slice() } }
  }
  const cast = { width: 2, height: 2, pixels: Int32Array.of(0xff111111, 0, 0x80223344, 0xff444444) }
  const original = clay.pixels.slice()
  let result
  vm.runInNewContext(script, {
    ClientEvents: {
      generateAssets(stage, generate) {
        assert.equal(stage, 'after_mods')
        generate({
          loadTexture(id) { return { [spec.rgb]: clay, [spec.alpha]: cast }[id] },
          texture(id, sprite) {
            assert.equal(id, spec.texture)
            result = sprite.pixels
          }
        })
      }
    }
  })
  assert.deepEqual(result, Int32Array.of(0xff916842, 0x00947255, 0x80997766, 0xffa27661))
  assert.deepEqual(clay.pixels, original)
})
