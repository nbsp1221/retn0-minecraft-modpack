# IE bootstrap and material-cycle audit

This audit follows the exact rc8 runtime capture in Stage 3 of [the remediation record](staged-remediation.md). It separates recipe arithmetic, installed machine behavior and product-design judgments. Gameplay intent comes from [the product contract](product-contract.md); the historical solver report is evidence, not a requirement to eliminate every positive material cycle.

## IE electricity handoff

The previous infuser recipe required an IE LV capacitor, heavy engineering and a brass casing. Those are real material prerequisites, but their manual recipes do not establish that the player generated or distributed electricity. Two independent routes could produce the first infused alloy without IE power:

| Route | Exact evidence | Consequence |
| --- | --- | --- |
| Redstone in the infuser's energy slot | Runtime `mekanism:energy_conversion/redstone` and `redstone_block` provide 10,000 and 90,000 J. Installed Mekanism `10.7.19.85` infuser calls `EnergyInventorySlot.fillOrConvert` / `fillContainerOrConvert`. | One first alloy unlocks the already-modified heat generator or alternator. The quest dependency does not enforce the physical handoff. |
| Electrum amulet charging a portable capacitor | Installed Create Addition `1.7.0` code charges an FE-capable item held in the opposite hand. Its generated server config enables the amulet with rate 2; a probabilistic nominal 600 FE insertion is limited to 500 FE by the capacitor. The capacitor can extract that stored energy into the infuser. | This route survives removing redstone fuel. The original amulet and capacitor ingredients have manual preparation routes. A slow initial charge still unlocks a scalable generator. |

The facts are recorded in `.cache/stage4-audit/ie-route-evidence.json`, exact bytecode excerpts, `createaddition-common.toml` copied from the stopped Stage 3 container, and the matching raw recipe export. These establish code/recipe/config behavior; they are not a newly filmed player interaction or a measured sustained charging rate.

An independent reviewer, without the author's proposed fix before its initial verdict, returned **REVISE**. It distinguished the two non-IE sources from legitimate IE water/wind dynamo and thermoelectric choices, manual steel parts and component loot. It did not recommend forcing a specific grid layout, operating every IE machine, removing village loot or adding quest prerequisites. Its initial verdict and subsequent proposal review are retained in `.cache/stage4-audit/ie-design-review.md`.

### Implemented correction

- Remove only the two redstone energy-conversion recipes. Redstone remains the infusion reagent for ordinary chemistry.
- Retain every original electrum-amulet ingredient and its output, adding one `mekanism:alloy_infused` in the previously empty upper-left slot. Passive portable charging remains available after the first powered infusion.
- Preserve portable capacitor recipes, all existing IE generation choices, manual component recipes, protected metallurgy and protected quests.

The reviewer accepted this specific direction after its independent initial verdict. Removing raw-redstone fuel also removes its later emergency-charging convenience; charged items and generators remain. This bounded tradeoff closes the demonstrated shortcut without adding a campaign token or a ceremonial machine. Existing crafted amulets are not deleted or disabled, and existing worlds were not migrated or reset. The new crafting prerequisite concerns the new-campaign bootstrap.

`validate-campaign.py` now verifies the amended amulet's complete material counts and sole production recipe, absence of all three superseded recipes, and retention of infusion chemistry and both native capacitor crafting recipes. Source inspection caught and corrected a nonexistent unsuffixed capacitor recipe ID before runtime verification.

## Seven material-positive witnesses

The current graph reproduced all seven prior witnesses. Independent fact checking replaced fractional solver weights with integer recipe chains and inspected relevant installed JAR behavior. An independent design reviewer returned **ACCEPT preservation** for each: no reviewed witness established a core-era bypass or loss of required industrial work sufficient to justify a new general conservation policy.

| Witness | Integer material result | Operating requirements and disposition |
| --- | --- | --- |
| Red rock / glass | 3 red rock → 6; retain 3 and process the surplus into 3000 mB molten glass | Slabs, stonecutting, powered enriching, rotational crushing and hot melting. Preserve; this is a bulk feedstock route, not a demonstrated machinery/era unlock. |
| Ice | 1 ice → 1 packed ice → 9 ice | Water fan processing and compacting storage. Preserve machine-based renewal. |
| Nether wart | 4 wart → one block → 9 wart | Quark compression and an IE crusher recipe with raw energy 1600. Preserve; downstream biomass/biofuel exists, but total energy balance and practical throughput are not established by the material witness. |
| Unobtanium | 4 items → block → 5 items | Decorative crafting gain. The captured graph has a netherite-to-unobtanium seed route, but no reverse route establishing netherite multiplication. Preserve. |
| Dacite | Restore 3 starting stone while producing 6 chiseled slabs | Slab/stonecutting conversions, powered enriching and smelting. Preserve renewable building material. |
| White dacite | Same integer result through its own recipe family | Same infrastructure and fuel qualifications. Preserve. |
| Tree bark | Restore a stripped twisted log while producing one bark | Warping occurs on entry into the Nether through the teleport hook, not simply by dropping an item there. Ordinary cutting damages the axe. Preserve; omitted tool wear and dimension handling prevent describing the witness as free operation. |

Detailed recipe IDs, quantities, JAR entries and limitations are in `.cache/stage4-audit/cycle-evidence.json` and `cycle-bytecode/`; the first independent verdict is `cycle-design-review.md`. The reviewer examined actual CABIN renewable sky-stone/seed processing and StaTech renewable bulk-input guidance, plus protected and rejected local quest baselines. These references support comparing the role of production infrastructure; they do not authorize copying recipes or establish this pack's balance.

The result is a scoped disposition of these seven cases, not an assertion that their ratios are physically realistic, intentionally authored, optimally balanced or universally harmless. Reopen a case if evidence establishes a consequential progression shortcut, lost required process or harmful economy interaction. No yield or protected-metallurgy change was made during this increment.

## Evidence limits and remaining work

The solver reports one positive witness per strongly connected component and omits certain dynamic/energy/extraction processes. Its report is not an exhaustive enumeration of every possible exploit. It still identifies four AE2 condenser and three Stellaris dynamic processes for separate review. Nominal fidelity labels do not resolve these semantics.

The power investigation excluded the simple AE2 hand-crank-to-generic-FE-capacitor suggestion using the actual charger/item adapters. Bounded loot JSON searches did not find the named portable energy items; IE steel-component loot does exist. Dynamic trades, structure NBT and every possible energy integration are not exhaustively closed. The correction closes the two demonstrated routes; it does not claim all-world bypass closure or prove that a particular wiring layout is mandatory.

Quest observation, full bilingual/native-client presentation, comparative difficulty, actual team pacing and final distribution qualification remain separate work. Recipe and server checks cannot prove those outcomes. Exact post-change validation and resource measurements are recorded in Stage 4 of the remediation record.
