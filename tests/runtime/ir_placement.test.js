const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const vm = require('node:vm')

const handlers = new Map()
vm.runInNewContext(fs.readFileSync(path.join(__dirname,
  '../../stacks/1.21.1/pack/kubejs/server_scripts/ir_placement.js'), 'utf8'), {
  EntityEvents: { spawned: (id, fn) => handlers.set(id, fn) }
})

function place(type, pitch, front, rear, newlyPlaced = true) {
  const changes = {}
  const stock = {
    newlyPlaced,
    getRotationPitch: () => pitch,
    getFrontYaw: () => front,
    getRearYaw: () => rear,
    setRotationYaw: value => { changes.yaw = value },
    setRotationPitch: value => { changes.pitch = value }
  }
  handlers.get('immersiverailroading:' + type)({
    // The dedicated server's KubeJS wrapper does not expose getXRot().
    entity: { getSelf: () => stock }
  })
  return changes
}

test('cross-track placement uses both bogies on either axis', () => {
  assert.equal(handlers.size, 7)
  assert.deepEqual(place('carfreight', -90, 0, 0), { yaw: 0, pitch: 0 })
  assert.deepEqual(place('carfreight', -90, 270, 270), { yaw: 270, pitch: 0 })
  assert.deepEqual(place('locomotivediesel', 270, 270, 270), { yaw: 270, pitch: 0 })
})

test('skip stock still loading before reading the vehicle pitch', () => {
  const align = handlers.get('immersiverailroading:carfreight')
  for (const stock of [null, { newlyPlaced: false }]) {
    assert.doesNotThrow(() => align({ entity: { getSelf: () => stock } }))
  }
})

test('leave slopes, normal placement, disagreeing bogies and reloaded stock alone', () => {
  for (const pitch of [0, 360, 1.9, -2]) {
    assert.deepEqual(place('carfreight', pitch, 270, 270), {})
  }
  assert.deepEqual(place('carfreight', -90, 0, 12), {})
  assert.deepEqual(place('carfreight', -90, 0, 0, false), {})
})
