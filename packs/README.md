# Managed packs

Each child directory is an independent packwiz root. Its `pack.toml`, `index.toml`, `.packwizignore`, metadata records, and runtime overrides must be usable without reading files from another pack directory.

The directory name normally matches the pack's Minecraft compatibility line. The authoritative Minecraft and loader versions remain inside `pack.toml`. If two loader variants for the same Minecraft version must coexist, decide a new naming scheme before adding either variant instead of silently overloading the version directory.

Older lines remain first-class reproducible definitions even when maintenance is frozen. Do not copy worlds, player data, logs, caches, launcher libraries, or server runtime state into this directory. Read [the pack reproducibility policy](../docs/pack-reproducibility.md) before reconstructing or retiring a line.
