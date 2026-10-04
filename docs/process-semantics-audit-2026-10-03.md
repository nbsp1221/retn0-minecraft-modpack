# Process semantics: conditional models and historical evidence

This is evidence for A4, not a change to product intent or pack behavior. The selected runtime is `.cache/stage4-fix/runtime/` and graph is `.cache/stage4-fix/graph/graph.json`, with detailed historical fingerprints retained in `f7d3327:docs/staged-remediation.md` (Stage 4) and the recorded provenance. The [current evidence ledger](staged-remediation.md) explains their applicability limits. Those fingerprints describe the Stage 4 capture, not the current pack. Reuse requires verifying applicability against the current implementation and recorded inputs. Separate investigators inspected exact AE2 and Stellaris artifacts; the main investigation inspected IE and NeoForge fluid/container code. No server was started for this inspection.

The seven dynamic graph records do not mean seven unknown sets of game rules. Their installed implementations establish considerably more than the original graph expresses. Conversely, several records labelled `exact` omit conditions that can change actual yields. Stage 5b below applies these findings as conditional qualifications; a new in-world process probe remains pending. Do not use either graph for unconditional material-cost or complete reachability claims.

## AE2 condenser: achievable ratios, state-dependent losses

AE2 `19.2.17` matches both packwiz SHA-1 and the runtime manifest SHA-256. Captured configuration gives output thresholds of 256 power for one matter ball and 256,000 for one singularity. The selected output mode must be enabled; the constructor defaults to trash mode.

An eligible storage component supplies condenser credit capacity `C = 8 × component bytes` and is not consumed. Minimum component sizes are therefore 32 bytes and 32,000 bytes, respectively. Among the built-in AE2 components, the smallest adequate sizes are 1k and 64k. This is not an enumeration of third-party storage components. The graph's `storageComponentCapacityAtLeast` is only correct if interpreted in condenser credit units, not component bytes.

Let `P` be stored credit, `T` the selected output threshold, and `r` the compatible output slot's available item capacity. On an accepted insertion, credit `q` depends on the handler:

| Insertion route | Credit added before capacity clamping | Important behavior |
| --- | --- | --- |
| Direct item handler or ME item insertion | Number of accepted items | Item identity is unrestricted; output blockage rejects insertion. |
| Direct fluid handler | `A / 125`, using floating-point division | Accepts at most 1,000 mB per call; preserves fractional credit; does not precheck output blockage. |
| ME fluid insertion | `floor(A / 125)` per call | Accepts and destroys the complete offered amount, including the remainder below 125 mB. |

The implementation first computes `P1 = max(0, min(C, P + q))`, then produces `k = min(floor(P1 / T), r)` items and retains `P2 = P1 - k × T`, for a nonempty output mode and positive threshold. Clamping occurs before production. An oversized ME transfer can therefore lose material credit even if enough output space would otherwise exist. Output blockage and component/mode changes also affect state.

The four existing graph ratios—256 or 256,000 items, or 32,000 or 32,000,000 mB, per output—are attainable with zero initial credit, adequate capacity/output space and transfers that avoid losses. They are not guaranteed costs for arbitrary insertion batches. ME fluid batches divisible by 125 avoid rounding loss; direct fluid insertion has different behavior. Mixed item/fluid feeds share the credit pool. These methods do not consume electrical energy; separate transport machinery may.

The graph's `time=1` is a normalization placeholder, not proven processing duration. Conversion is synchronous with calls/state changes; effective throughput depends on transfer and extraction. Generic ME key extensions, including third-party chemical keys, remain outside this bounded item/fluid investigation. Resolving eligibility does not prove a renewable input supply.

Evidence: `.cache/stage5-semantics/ae2/report.txt`, `provenance-checks.json`, `source-hashes.json`, selected graph records and bounded `javap` dumps. The future graph representation must distinguish handlers, units, output state and losses; a generic fixed recipe cannot fully represent this state machine.

## Stellaris: explicit recipe data with conditional coproduct recovery

Stellaris `1.4.25` matches the selected packwiz artifact. Exact serializers, machine execution, storage implementations and captured recipes recover the following behavior. Energy units are FE through the installed Potentials NeoForge wrapper; fluid quantities are mB through the installed Architectury NeoForge delegation.

| Process | Full-yield operation | Operating condition |
| --- | --- | --- |
| Rocket assembly | 1 nose cone + 8 steel ingots from the selected tag + 4 fins + 1 engine → 1 rocket | Fourteen ordered ingredient slots in a rocket station, with space for the output; no assembly FE cost. |
| Fuel refining | 10 mB oil + 100 FE → 5 mB fuel + 5 mB diesel | Both output fluids compatible; fuel and diesel amounts each strictly below 9,995 mB before processing. |
| Water separation | 5 mB water + 50 FE → 10 mB hydrogen + 5 mB oxygen | Hydrogen at most 5,990 mB and oxygen at most 5,995 mB before processing, in the normal compatible output tanks. |

For refining, let `F` and `D` be output tank amounts after item transfers. Set `a = 1` if `F + 5 < 10000`, otherwise zero; similarly `b` for diesel. If either is one, the machine consumes the full 10 mB oil and 100 FE and produces `5a` fuel and `5b` diesel. A blocked coproduct is lost. If neither fits, processing stops. The comparison is strict: exactly filling a tank is rejected. Both output identities must be compatible even when only one receives product.

For water separation, let `H` and `O` be output amounts after transfers/distribution. If either is below 6,000 mB, the machine consumes the full 5 mB water and 50 FE. It produces up to `min(10, 6000-H)` hydrogen and `min(5, 6000-O)` oxygen in their respective nonfull tanks. Full tanks receive zero; partially available space truncates the corresponding product. If both are full, processing stops. A fixed two-output equation is only exact within the full-yield region above.

All three methods process at most once per tick-method invocation and have no recipe progress counter. Rocket execution is server-side. The global tick registration/frequency for the two fluid machines was not traced, so no measured per-second throughput is claimed. Rocket assembly says nothing about launch fuel, destination or survival requirements. No selected recipe I/O quantity remains unknown, but machine state changes the recovered outputs.

Evidence: `.cache/stage5-semantics/stellaris/report.txt`, `input-hashes.json`, `evidence-sha256.json`, raw recipe copies and installed bytecode dumps. The current three opaque graph records understate available evidence. Their replacement must preserve positional rocket inputs and either represent the fluid machines' branches or explicitly restrict a full-yield relation to the unsaturated operating region.

## IE fluid ingredients and containers

IE `12.4.2-194` matches the current runtime manifest. NeoForge `21.1.248`'s universal JAR was copied from the stopped source container used for Stage 4; its local hash and source path are recorded. IE registers `FluidBucketWrapper` for its fluid buckets. That wrapper reports 1,000 mB capacity/content; draining at least 1,000 mB from a single filled bucket returns that fluid and changes the container to a vanilla empty bucket. IE also declares the empty bucket as its bucket item's crafting remainder.

The current redstone-acid fluid tag contains `immersiveengineering:redstone_acid`. The LV capacitor's custom ingredient requires a container whose contained fluid matches that tag and has at least 1,000 mB. Thus the redstone-acid bucket is a code-backed witness for the ingredient; registry membership alone was not enough to establish its quantity. The manual acid recipe consumes a water bucket and four redstone dust and produces the acid bucket while suppressing the original container return.

Fifteen captured recipes use `immersiveengineering:fluid_stack`. IE fluid-aware recipe types use `IFluidAwareRecipe.getRemainingItems` and `IngredientFluidStack.getExtractedStack` to drain the requested amount from a copied input container. Other listed recipes use vanilla shaped/shapeless serializers, so arbitrary container remainder behavior must not be assumed identical across all fifteen. The supplied bucket's declared remainder supports the specific bucket case, but larger/custom containers need their own dispatch and behavior evidence.

The graph currently reduces those custom ingredients to an amount of an untyped `tag:` resource and omits container state and returns. The old two-relation supplement partly connected resources but did not model these crafting choices generally. In particular, crafting with a fluid-containing item and feeding bulk fluid to a Create spout are different operations even if their normalized tag names match. The old supplement remains excluded from the current graph. A replacement should separate fluid-tag identity from item/container state, preserve per-slot requirements, and support an explicitly evidenced bucket route without implying every container is equivalent.

Evidence: `.cache/stage5-semantics/fluids/evidence.json` hashes the exact IE/NeoForge artifacts, captured recipes/tags, the fifteen-recipe inventory and four bytecode extracts. This establishes capacity and the specific bucket witness by installed code; no new physical crafting interaction was performed.

## Remaining verification

Apply these facts to reproducible graph representation with provenance and tests covering rounding, overflow, blocked/partially full output tanks and container returns. Then run focused guarded runtime probes where handler integration or serializer dispatch matters. Preserve distinction between conditional exact behavior and partial process coverage; do not turn this audit into a zero-unknown or no-exploit claim. Twilight reverse crafting, extension key types, broader acquisition routes and the separately scoped quest/client review remain open. No gameplay recipe or protected progression was changed in this investigation.

## Stage 5b implementation

`scripts/process_semantics.py` now qualifies the exact audited Stage 4 capture, verifies current pack fingerprints, relevant installed artifacts, AE2 configuration, all captured recipe hashes and pinned evidence inventories/payloads, and refuses different input graphs/captures. A new pack or capture requires renewed qualification rather than silent reuse. The output report binds input/output/tool/evidence fingerprints. Archived local evidence must be retained to reproduce this version.

The overlay replaces Stellaris opaque I/O with explicit conditional full-yield quantities and positional rocket slots, gives AE2 capacity units and handler/state constraints, and downgrades fifteen custom-fluid recipes from exact to structural. It provides executable condenser/refinery/separator transition models. Ten tests cover rounding, pre-output clamping, empty transfers, blocked and partially full tanks, tampered evidence inventories/payloads, preserved unrelated graph content and explicit recipe constraints. Independent technical review found and resolved the empty-transfer and evidence-binding defects.

The selected qualified graph is `.cache/stage5-graph/graph-final.json`, SHA-256 `42b759a8af12d08eb7416b47108cfc7b992c0f9424af4ab2c30b55e4e22326d5`, with 41,155 processes and 15,453 resources. Its `.qualification.json` records the evidence chain; the original Stage 4 graph is preserved. Structural audit, campaign checks and the actual Workbench handler probe pass. The cycle solver reproduces the same seven witnesses, with 22 explicit review items instead of seven.

This qualification is not a new complete simulator. The Workbench cycle solver excludes the seven dynamic processes and does not execute the Python transition models. It still numerically includes the fifteen fluid recipes despite their review flag; those coefficients omit container accounting. Therefore any witness using them requires manual container validation. Full container-route representation, focused in-world handler/serializer probes and broader domain coverage remain required. `time=1` is explicitly a placeholder for these dynamic records, not a throughput estimate. No game recipe, saved world or protected content changed.
