# Electricity redesign — 0.2.0-rc8

Historical implementation report: the audit subsequently found power bypasses and limits in the original graph, container and visual evidence. Use [the staged remediation record](staged-remediation.md) for current status and [the process semantics audit](process-semantics-audit-2026-10-03.md) for conditional yields and container limitations. Claims below describe the original report and are not current qualification of the amended candidate; its final archive/client qualification remains pending.

Open [Modpack Workbench](http://localhost:52830/) and select `retn0 · 0.2.0-rc8`. The current Korean and English questbook can be inspected beside rc6, rc5, CABIN, StaTech Industry and ATM10. This document records the implemented result and its evidence; [the product contract](product-contract.md) remains the product authority.

## Player progression

Immersive Engineering is now the required bridge from mechanical production to powered industry. The player first builds an improved blast furnace and lays out an unpowered metal press. In the electricity chapter, one of the installed IE starter generators feeds IE wiring and an LV capacitor. The first live order commissions the metal press, and the same grid then powers a blast-furnace preheater. Running both loads and observing capacitor recovery establishes whether the factory has enough generation for another customer.

That proven grid opens the next chapter. The AE2 processor workshop and Mekanism metallurgic infuser both require the completed power-budget job. The infuser itself consumes an IE LV capacitor and heavy-engineering block, together with Create brass and steel, so Mekanism begins as an extension of the existing factory rather than a disconnected replacement. Its infused alloys and control circuits then unlock Mekanism generation, cables and the relevant Create Crafts & Additions and Stellaris power equipment.

The layout separates the required factory-electrification route from the optional biodiesel plant. Generation choice remains meaningful inside IE, while the main route visibly joins generation, transmission, storage, a real press order, steel throughput and recovery before chemistry. Optional diagnosis and load-shedding jobs branch from the equipment they actually investigate.

## Recipe and bypass decisions

The default metallurgic-infuser recipe was replaced with the cross-era recipe described above. Cheap competing entry points that could erase the IE era were moved behind the first infused alloy or basic control circuit: Mekanism's heat generator and basic universal cable, Create Crafts & Additions' alternator and connectors, and Stellaris' coal, radioactive and solar generators. These are delayed upgrades, not removed systems.

No world generation, installed mod, protected quest chapter or approved early-metallurgy process changed. Bounty Hunter and Twilight Forest remain untouched. The redesign does not require the optional rail project or biodiesel plant to enter chemistry.

## Verification

The generated questbook contains 14 chapters and 305 quests. Deterministic quest compilation, typed round trips, IDs, tasks, rewards, dependencies, localized references, installed items and advancement references pass. Campaign validation proves 200 main-campaign quests, 237 explained dependencies, 34 legal player routes, 44 external quest references, 414 runtime resources, 10 advancements and 17 recipe handoffs.

The exact rc8 server export contains 19,171 recipes. Its normalized graph contains 41,157 processes before the two evidenced fluid-container relations and 41,159 afterward. The supplement patches three runtime chemical-output classifications and leaves no unresolved supplement evidence. The redesigned IE-to-Mekanism handoffs are reachable. Seven reported positive-yield cycles and seven unresolved dynamic processes are pre-existing, unrelated systems; none was introduced by this redesign.

The changed chapters were visually inspected in Korean and English at overview and working-detail zoom. Their final dependency layouts have no node overlap, edge crossing or edge-through-node diagnostics. Remaining informational notices are missing web icon fallbacks and legitimate cross-chapter dependencies, not quest-graph defects.

The final Modrinth archive contains all 144 managed artifacts and 212 overrides with the declared side assignments. A fresh isolated dedicated server installed the exact archive, reached ready state with no classified findings, serialized all 14 chapters, 305 quests, 432 tasks, 156 rewards and 316 dependency edges, shut down normally, and restarted the same data successfully. Test servers and their temporary volumes were removed after validation; the Workbench remains available for review.

## Evidence boundary

This work proves the implemented gate, recipe reachability, quest integrity, rendered structure and server viability. It does not prove fun, explanation comprehension, difficulty above CABIN, a month of team play, long-term fatigue or multiplayer rhythm. Those remain playtest hypotheses. No Minecraft client session was used to verify exact in-game pixels or hands-on machine operation; the Workbench is the current visual-review surface.
