# Fact evidence contract

## Source order

Use the narrowest exact source that answers the question:

1. selected pack's `pack.toml` and exact `.pw.toml` artifact records;
2. matching runtime registry and EMI-derived recipe export;
3. graph supplements backed by exact JAR, server data, runtime behavior, or matching upstream source;
4. exact installed JAR resources or source code for uncovered behavior;
5. official project documentation for semantics that runtime data cannot express.

Community descriptions and model memory may suggest a search term, but cannot establish a pack fact.

## Matching a graph

A graph is usable only when its manifest identifies the selected pack and the relevant inputs. Compare at least the pack path, Minecraft and loader identity when recorded, and the recorded `pack.toml` or `index.toml` fingerprints. A quest-only index change may leave recipe semantics unchanged, but this must be stated as a bounded inference rather than silently called an exact match.

Never choose a graph only because its directory name contains `final`, `latest`, or a recent timestamp.

## Evidence grades

- `exact`: the selected runtime, exact JAR, or exact matching source establishes identity and quantities.
- `structural`: inputs and outputs are established, but quantities, chance, time, energy, environmental conditions, or dynamic behavior are not fully numeric.
- `partial`: only part of a process family or route is represented.
- `unknown`: available evidence cannot support the claim.

Treat tags and alternatives as sets, not single concrete resources. Treat catalysts separately from consumed inputs. Treat world acquisition, mob drops, structure loot, trading, environmental transformations, and multiblock operation as processes only when evidence represents them.

## Consequential unknowns

Continue independent investigation and unaffected work, but do not silently decide an affected question when missing evidence can change any of these:

- whether a required capability is reachable;
- which prior technology is required;
- whether a cheaper or earlier bypass exists;
- the material burden or output yield used for balance;
- whether a process consumes or merely requires a resource;
- whether a resource is renewable, finite, dimensional, or multiplayer-sensitive.

Prefer more exact evidence or a conservative reversible choice. Treat only the affected decision as blocked when neither is available. Do not block unrelated work on orphan resources or cosmetic items merely to chase nominal completeness.
