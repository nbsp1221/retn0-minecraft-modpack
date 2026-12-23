# Maintaining the pack

Use the [build requirements](../stacks/README.md#requirements), Node.js 24, [pnpm](../package.json) and Docker Compose v2 or later. Run commands from the repository root.

## Check a checkout

```sh
uv sync --locked
pnpm install --frozen-lockfile
tools/check
```

[The checks](check) validate both stacks, run the tests and lint the Compose files. They do not start Minecraft.

## Update a stack

```sh
pack=stacks/1.21.1/pack
packwiz --pack-file "$pack/pack.toml" list --version
```

Edit the [source files](../stacks/1.21.1/pack/sources/) for authored content. Regenerate the installed files before refreshing the index. Use `uv run --locked python scripts/quest_tool.py --help` for quest commands.

```sh
(cd "$pack" && packwiz refresh)
git diff -- "$pack"
tools/check
```

After a download change, [export the client](../stacks/1.21.1/README.md#build-the-client) and check the installed files against the recorded hashes. Update the [notices](../stacks/1.21.1/MOD_NOTICES.txt) if the bundled files change.

## Test the server

Check available memory and free space on both the workspace and Docker filesystems. This command tests a fresh volume without exposing host ports. It verifies a save and restart before removing the test volume.

```sh
stack=stacks/1.21.1
uv run --locked python scripts/server-smoke-test.py \
  --pack "$stack/pack" --server-root "$stack/server" \
  --fresh-volume --restart --destroy-fresh-volume
```

Inspect any retained state after a failure. Check ownership and stop the test services before cleanup. Keep production data separate. See `uv run --locked python scripts/server-smoke-test.py --help` for resource limits and runtime capture options.
