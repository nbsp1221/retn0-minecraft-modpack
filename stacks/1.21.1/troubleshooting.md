# Troubleshooting 1.21.1

Check the client and server against the same Git commit before changing any files. Test fixes on a copy of the world.

## Installation and startup

| Symptom | What to check |
| --- | --- |
| Export fails a download hash check | Discard the failed export. If the packwiz cache is incomplete, move the entire `.cache/packwiz-export/` directory aside and rerun `pnpm run export`. If it fails again, check the upstream file and pinned hash. |
| Startup fails while registering game rules | Compare the installed JAR with the [pinned build](pack/mods/the-twilight-forest.pw.toml). Older builds can lack the [registration fix](https://github.com/TeamTwilight/twilightforest/commit/4a980892653ce3195847e38547a00fb504a82bb8). |
| Reload reports missing `railways:blocks/track_*` entries | Check that the [compatibility script](pack/kubejs/server_scripts/railways_compat.js) loaded. After an [upstream fix](https://github.com/Porters-of-Railways/Railway-1.21.1/issues/302), verify reload and track drops without the script. |

## Server stops responding during terrain generation

With Immersive Petroleum 4.5.0-39, inspect the thread dump in the watchdog report. If it shows `FeatureReservoir.scanChunkForNewReservoirs` waiting on a chunk while other workers wait on its lock, check the [upstream issue](https://github.com/TwistedGate/ImmersivePetroleum/issues/249). A slow first visit alone does not identify this problem.

The [dedicated server](server/) builds a [version-specific fix](server/fixes/src/main/resources/META-INF/neoforge.mods.toml). Check for `data/mods/retn0-fixes.jar` and run `docker compose up -d --build` from the server directory if the fix is missing. The patch does not run in single-player.

When restoring a version without this fix, stop the server and move any leftover `retn0-fixes.jar` out of `data/mods/`. Verify new terrain in several dimensions, save, restart and check that reservoir data persists.

## Client and saves

| Symptom | What to check |
| --- | --- |
| Single-player hangs on Save and Quit | Check the [shutdown script](pack/kubejs/server_scripts/integrated_shutdown.js) and `multi_threaded_generation = false` in the [shared configuration](pack/config/moonlight-common.toml). |
| Client freezes more often after reconnecting | Restart the client from Prism. The dedicated server can stay up. |
| Client crashes on disconnect near trains | Try disconnecting out of sight of the train. Check the installed [core version](pack/mods/universal-mod-core.pw.toml) against the [upstream fix](https://github.com/TeamOpenIndustry/UniversalModCore/commit/5823e2be53ced3c8f313d07c0c2aa9e073a80985). |
| A newly placed train stands vertically | Check that the [placement script](pack/kubejs/server_scripts/ir_placement.js) loaded on the server. Retest placement across both track axes. Existing vehicles are unaffected by the script. |
| Hotbar disappears while holding rolling stock | Restore [`hud_batching: false`](pack/config/immediatelyfast.json). Switch slots with a vehicle in hand to verify the fix. |
| Tooltips show a literal LF symbol | Check that the [client tooltip fix](pack/mods/alwayswraptooltipline.pw.toml) is installed. Recheck a multiline tooltip with enough screen space for a single line. |
| Cockpit disappears after takeoff | If using IV 25 with IFS 2.1.2, restore the [pinned vehicle version](pack/mods/immersive-vehicles.pw.toml). Test both camera views in flight before upgrading. |
| Vehicle loading fails on `roller2` | Check that `doLegacyLightCompats.value` is false in [mtsconfig.json](pack/config/mtsconfig.json). |
| Quest titles stay in the previous language | Reconnect after changing language. To refresh definitions on the server, use `/ftbquests reload quests`. The unqualified reload can overwrite unsaved team progress. |
| A chapter shows 100% but stays incomplete | Check required links to quests in other chapters. Linked objectives can count toward completion without affecting the displayed percentage. |
