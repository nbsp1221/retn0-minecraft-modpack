// Run with node --test tests/runtime/integrated_shutdown.test.js.
// Queue scheduling only. Saving and reopening still need a real client.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const { test } = require('node:test')
const vm = require('node:vm')

const script = fs.readFileSync(path.join(__dirname,
  '../../stacks/1.21.1/pack/kubejs/server_scripts/integrated_shutdown.js'), 'utf8')

function shutdown(client, source, options = {}) {
  const server = {
    isRunning: () => options.running ?? false,
    getPlayerCount: () => options.players ?? 0,
    getAllLevels: () => [{ getChunkSource: () => source }]
  }
  let registered = false
  const errors = []
  vm.runInNewContext(script, {
    Platform: { isClientEnvironment: () => client },
    NativeEvents: {
      onEvent(priority, event, handle) {
        assert.equal(event, 'net.neoforged.neoforge.event.server.ServerStoppingEvent')
        registered = true
        handle({ server })
      }
    },
    console: { info() {}, error: message => errors.push(message) }
  }, { timeout: 2000 })
  return { registered, errors }
}

test('no work on a dedicated server or before the last local player leaves', () => {
  assert.equal(shutdown(false).registered, false)
  for (const options of [{ running: true }, { players: 1 }]) {
    assert.deepEqual(shutdown(true, undefined, options).errors, [])
  }
})

test('a retrying unload yields to the task that makes its chunk saveable', () => {
  let ready = false
  let saved = false
  let retries = 0
  const result = shutdown(true, {
    chunkMap: { hasWork: () => !saved },
    removeTicketsOnClosing() {},
    tick(more, gameplay) {
      assert.equal(gameplay, false)
      while (!ready && more()) retries++
      saved = ready
    },
    pollTask() {
      if (ready) return false
      ready = true
      return true
    }
  })
  assert.deepEqual(result.errors, [])
  assert.ok(retries > 0 && saved)
})

test('continuous chunk work eventually returns control to vanilla', () => {
  let polls = 0
  const result = shutdown(true, {
    chunkMap: { hasWork: () => true },
    removeTicketsOnClosing() {},
    tick() {},
    pollTask() {
      polls++
      return true
    }
  })
  assert.deepEqual(result.errors, [])
  assert.ok(polls > 0)
})

test('an unavailable chunk API cannot cancel vanilla shutdown', () => {
  const result = shutdown(true, { chunkMap: { hasWork() { throw Error('unavailable') } } })
  assert.match(result.errors[0], /unavailable/)
})
