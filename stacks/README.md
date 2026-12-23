# Restore a version

Use the Git commit recorded with your world backup. The same pack version can refer to different builds. Keep the client and server on the same commit.

| Minecraft | Client | Server |
| --- | --- | --- |
| [1.21.1](1.21.1/) | [Prism ZIP](1.21.1/README.md#build-the-client) | [Setup and backups](1.21.1/server/) |
| [1.16.5](1.16.5/) | [Modrinth pack](#build-an-mrpack) | [Setup and restore](1.16.5/README.md#server) |

## Requirements

Use Linux with Git, Python 3.12 or 3.13, [uv](https://docs.astral.sh/uv/) and [packwiz](https://packwiz.infra.link/installation/) on your PATH. Builds need internet access to the original downloads.

To install the packwiz revision used in CI with Go, run `go install github.com/packwiz/packwiz@170b22d78595`. Check that `packwiz --help` works.

## Build an mrpack

Run from the repository root. Set `ref` to the backup commit and `version` to `1.16.5` or `1.21.1`. This creates a separate directory containing the committed files and a fresh download cache.

```bash
ref=HEAD
version=1.16.5
(
  set -euo pipefail
  commit=$(git rev-parse --verify "$ref^{commit}")
  restore=$(mktemp -d "$PWD/../minecraft-${version}.XXXXXXXX")
  echo "$restore"
  git archive "$commit" | tar -x -C "$restore"
  cd "$restore"
  pack="stacks/$version/pack"
  uv run --locked python scripts/validate-pack.py "$pack"
  index=$(sha256sum "$pack/index.toml" "$pack/pack.toml")
  output="$restore/$version-$commit.mrpack"
  (cd "$pack" && packwiz --cache "$restore/.cache/export" modrinth export -o "$output")
  printf '%s\n' "$index" | sha256sum --check
  uv run --locked python scripts/validate-export.py "$pack" "$output"
  echo "$output"
)
```

Import the verified file into a new Prism Launcher instance. If a download is missing, check any replacement against the hash in the corresponding `.pw.toml` before using it.

## Third-party material

The [MIT license](../LICENSE) covers the original scripts, configuration, recipes, quests and documentation. The exported archives can contain third-party files. Check their terms before redistribution.

- Download sources and file hashes are in each stack's `pack/` directory. See the [client notices](1.21.1/MOD_NOTICES.txt) for bundled files and credits.
- [Korean localization](1.21.1/pack/kubejs/assets/) includes translations based on upstream language files and manuals. Keep the [third-party notices](1.21.1/pack/kubejs/THIRD_PARTY_NOTICES.txt) with the translations. Upstream terms still apply.
