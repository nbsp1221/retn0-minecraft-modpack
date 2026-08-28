# Minecraft stacks

Each immediate child is one independently understandable Minecraft deployment stack. A stack co-locates the pack definition and any server deployment policy that belongs to the same compatibility line.

The packwiz root lives at `stacks/<stack-name>/pack/`. Its `pack.toml` remains authoritative for the Minecraft version, mod loader, and pack metadata; the stack directory name is only an organizational key.

A stack may also contain an authored server deployment definition and documentation. Runtime state must remain separate from committed definitions:

- commit packwiz metadata, intentional pack configuration, and reviewed server policy;
- do not commit worlds, player data, credentials, logs, caches, crash reports, or backups;
- keep local stack runtime data under `stacks/<stack-name>/runtime/`, which Git ignores, or in an external backup location;
- do not make one stack depend on files from another stack.

During the layout migration, legacy pack roots may still exist directly under `packs/`. New stack-aware tooling accepts both `packs/<compatibility-line>/` and `stacks/<stack-name>/pack/` until all maintained lines have moved.
