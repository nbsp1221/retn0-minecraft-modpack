// In 1.21.1 stopServer gives processUnloads an unlimited time budget.
// A queued generation task may be needed to make a retried chunk saveable.
// Give both queues turns before vanilla performs its final save and close.
if (Platform.isClientEnvironment()) {
  NativeEvents.onEvent('lowest', 'net.neoforged.neoforge.event.server.ServerStoppingEvent', event => {
    try {
      let server = event.server
      if (server.isRunning() || server.getPlayerCount() !== 0) return

      let sources = []
      for (let level of server.getAllLevels()) {
        let source = level.getChunkSource()
        if (source.chunkMap.hasWork()) sources.push(source)
      }

      // Limit this extra work even if a mod keeps requesting more chunks.
      let started = Date.now()
      for (let pass = 0; sources.length && pass < 4096 && Date.now() - started < 3500; pass++) {
        for (let i = sources.length - 1; i >= 0; i--) {
          let source = sources[i]
          source.removeTicketsOnClosing()
          let budget = 1024
          source.tick(() => --budget >= 0, false) // No gameplay ticks.
          for (let task = 0; task < 256; task++) {
            if (!source.pollTask()) break
          }
          if (!source.chunkMap.hasWork()) sources.splice(i, 1)
        }
      }
      console.info('Integrated shutdown: ' + sources.length + ' chunk sources still busy after ' +
        (Date.now() - started) + ' ms')
    } catch (error) {
      // A failure here must never interrupt Minecraft's own shutdown.
      console.error('Integrated shutdown: leaving remaining work to Minecraft. ' + error)
    }
  })
}
