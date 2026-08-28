# Transitional pack roots

Each child directory is an independent packwiz root. Its `pack.toml`, `index.toml`, `.packwizignore`, metadata records, and runtime overrides must be usable without reading files from another pack root.

The repository is migrating product and deployment units to `stacks/<stack-name>/`, where the packwiz root lives under `pack/`. Existing roots remain here only until their compatibility line moves; do not add compatibility links or make a pack depend on another root. See [`stacks/README.md`](../stacks/README.md) for the target layout.

The directory name normally matches the pack's Minecraft compatibility line. The authoritative Minecraft and loader versions remain inside `pack.toml`. If two loader variants for the same Minecraft version must coexist, decide a new naming scheme before adding either variant instead of silently overloading the version directory.

Do not copy worlds, player data, logs, caches, launcher libraries, or server runtime state into a pack root. Read [the pack reproducibility policy](../docs/pack-reproducibility.md) before reconstructing, moving, or retiring a line.
