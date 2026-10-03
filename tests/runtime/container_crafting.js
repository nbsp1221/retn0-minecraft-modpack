// Test-only, ignored probe. No inventories, blocks, players, or world data are changed.
// The integration driver installs this after startup and triggers /reload.
// A tick callback runs after the reload recipe callback, on the server thread.
let containerProbePending = false;
ServerEvents.recipes(event => { containerProbePending = true; });
ServerEvents.loaded(event => { containerProbePending = true; });
ServerEvents.tick(event => {
  if (!containerProbePending) return;
  containerProbePending = false;
  var report = {
    probe: 'rc8-all-fluid-container-crafting-v2',
    selection: 'RecipeManager.byKey on server tick after recipes reload; exact installed recipes',
    world_mutation: false,
    passed: false,
    rows: []
  };
  try {
    var probeCraftingInput = Java.loadClass('net.minecraft.world.item.crafting.CraftingInput');
    var probeArrayList = Java.loadClass('java.util.ArrayList');
    var probeResourceLocation = Java.loadClass('net.minecraft.resources.ResourceLocation');
    var probeRegistries = Java.loadClass('net.minecraft.core.registries.BuiltInRegistries');
    var server = event.getServer();
    var manager = server.getRecipeManager();
    var level = server.overworld();
    var registryAccess = server.registryAccess();
    var stackView = stack => ({item: String(probeRegistries.ITEM.getKey(stack.getItem())), count: Number(stack.getCount()), empty: Boolean(stack.isEmpty())});
    var cases = [
  {
    "name": "immersiveengineering/crafting/capacitor_hv",
    "recipe": "immersiveengineering:crafting/capacitor_hv",
    "width": 3,
    "height": 2,
    "items": [
      "alltheores:aluminum_ingot",
      "immersiveengineering:redstone_acid_bucket",
      "alltheores:aluminum_ingot",
      "alltheores:aluminum_plate",
      "immersiveengineering:basic_engineering",
      "immersiveengineering:plate_hop_graphite"
    ],
    "fluidSlots": {
      "1": "immersiveengineering:redstone_acid_bucket"
    },
    "output": "immersiveengineering:capacitor_hv",
    "count": 1,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/concrete_reinforced",
    "recipe": "immersiveengineering:crafting/concrete_reinforced",
    "width": 3,
    "height": 3,
    "items": [
      "alltheores:netherite_rod",
      "alltheores:netherite_rod",
      "alltheores:netherite_rod",
      "alltheores:netherite_rod",
      "immersiveengineering:concrete_bucket",
      "alltheores:netherite_rod",
      "alltheores:netherite_rod",
      "alltheores:netherite_rod",
      "alltheores:netherite_rod"
    ],
    "fluidSlots": {
      "4": "immersiveengineering:concrete_bucket"
    },
    "output": "immersiveengineering:concrete_reinforced",
    "count": 4,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/torch",
    "recipe": "immersiveengineering:crafting/torch",
    "width": 3,
    "height": 2,
    "items": [
      "minecraft:black_wool",
      "immersiveengineering:creosote_bucket",
      "minecraft:air",
      "immersiveengineering:stick_treated",
      "immersiveengineering:stick_treated",
      "immersiveengineering:stick_treated"
    ],
    "fluidSlots": {
      "1": "immersiveengineering:creosote_bucket"
    },
    "output": "minecraft:torch",
    "count": 12,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/capacitor_lv",
    "recipe": "immersiveengineering:crafting/capacitor_lv",
    "width": 3,
    "height": 2,
    "items": [
      "minecraft:copper_ingot",
      "immersiveengineering:redstone_acid_bucket",
      "minecraft:copper_ingot",
      "alltheores:lead_plate",
      "immersiveengineering:basic_engineering",
      "alltheores:lead_plate"
    ],
    "fluidSlots": {
      "1": "immersiveengineering:redstone_acid_bucket"
    },
    "output": "immersiveengineering:capacitor_lv",
    "count": 1,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/hempcrete",
    "recipe": "immersiveengineering:crafting/hempcrete",
    "width": 3,
    "height": 3,
    "items": [
      "biomesoplenty:black_sand",
      "minecraft:clay_ball",
      "biomesoplenty:black_sand",
      "immersiveengineering:hemp_fabric",
      "minecraft:water_bucket",
      "immersiveengineering:hemp_fabric",
      "biomesoplenty:black_sand",
      "minecraft:clay_ball",
      "biomesoplenty:black_sand"
    ],
    "fluidSlots": {
      "4": "minecraft:water_bucket"
    },
    "output": "immersiveengineering:hempcrete",
    "count": 8,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/capacitor_mv",
    "recipe": "immersiveengineering:crafting/capacitor_mv",
    "width": 3,
    "height": 2,
    "items": [
      "alltheores:electrum_ingot",
      "immersiveengineering:redstone_acid_bucket",
      "alltheores:electrum_ingot",
      "alltheores:nickel_plate",
      "immersiveengineering:basic_engineering",
      "alltheores:iron_plate"
    ],
    "fluidSlots": {
      "1": "immersiveengineering:redstone_acid_bucket"
    },
    "output": "immersiveengineering:capacitor_mv",
    "count": 1,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/lead_white",
    "recipe": "immersiveengineering:crafting/lead_white",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:ethanol_bucket",
      "minecraft:rotten_flesh",
      "minecraft:rotten_flesh",
      "minecraft:rotten_flesh",
      "alltheores:lead_dust",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air"
    ],
    "fluidSlots": {
      "0": "immersiveengineering:ethanol_bucket"
    },
    "output": "minecraft:white_dye",
    "count": 16,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/concrete",
    "recipe": "immersiveengineering:crafting/concrete",
    "width": 3,
    "height": 3,
    "items": [
      "biomesoplenty:black_sand",
      "minecraft:clay_ball",
      "biomesoplenty:black_sand",
      "immersiveengineering:slag_gravel",
      "minecraft:water_bucket",
      "immersiveengineering:slag_gravel",
      "biomesoplenty:black_sand",
      "minecraft:clay_ball",
      "biomesoplenty:black_sand"
    ],
    "fluidSlots": {
      "4": "minecraft:water_bucket"
    },
    "output": "immersiveengineering:concrete",
    "count": 8,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/fiberboard",
    "recipe": "immersiveengineering:crafting/fiberboard",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:phenolic_resin_bucket",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood"
    ],
    "fluidSlots": {
      "4": "immersiveengineering:phenolic_resin_bucket"
    },
    "output": "immersiveengineering:fiberboard",
    "count": 8,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/fertilizer",
    "recipe": "immersiveengineering:crafting/fertilizer",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:dust_saltpeter",
      "immersiveengineering:slag",
      "alltheores:sulfur",
      "minecraft:water_bucket",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air"
    ],
    "fluidSlots": {
      "3": "minecraft:water_bucket"
    },
    "output": "immersiveengineering:fertilizer",
    "count": 3,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/radiator",
    "recipe": "immersiveengineering:crafting/radiator",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:sheetmetal_steel",
      "alltheores:constantan_plate",
      "immersiveengineering:sheetmetal_steel",
      "alltheores:constantan_plate",
      "minecraft:water_bucket",
      "alltheores:constantan_plate",
      "immersiveengineering:sheetmetal_steel",
      "alltheores:constantan_plate",
      "immersiveengineering:sheetmetal_steel"
    ],
    "fluidSlots": {
      "4": "minecraft:water_bucket"
    },
    "output": "immersiveengineering:radiator",
    "count": 4,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/treated_wood_horizontal",
    "recipe": "immersiveengineering:crafting/treated_wood_horizontal",
    "width": 3,
    "height": 3,
    "items": [
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks",
      "immersiveengineering:creosote_bucket",
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks",
      "architects_palette:twisted_planks"
    ],
    "fluidSlots": {
      "4": "immersiveengineering:creosote_bucket"
    },
    "output": "immersiveengineering:treated_wood_horizontal",
    "count": 8,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/paper_from_sawdust",
    "recipe": "immersiveengineering:crafting/paper_from_sawdust",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "immersiveengineering:dust_wood",
      "minecraft:water_bucket",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air"
    ],
    "fluidSlots": {
      "4": "minecraft:water_bucket"
    },
    "output": "minecraft:paper",
    "count": 2,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/toolupgrade_drill_fortune",
    "recipe": "immersiveengineering:crafting/toolupgrade_drill_fortune",
    "width": 3,
    "height": 3,
    "items": [
      "immersiveengineering:redstone_acid_bucket",
      "alltheores:steel_plate",
      "minecraft:air",
      "alltheores:steel_plate",
      "immersiveengineering:redstone_acid_bucket",
      "alltheores:steel_plate",
      "immersiveengineering:fluid_pipe",
      "immersiveengineering:fluid_pipe",
      "immersiveengineering:component_steel"
    ],
    "fluidSlots": {
      "0": "immersiveengineering:redstone_acid_bucket",
      "4": "immersiveengineering:redstone_acid_bucket"
    },
    "output": "immersiveengineering:toolupgrade_drill_fortune",
    "count": 1,
    "buckets": 2
  },
  {
    "name": "immersiveengineering/crafting/toolupgrade_drill_lube",
    "recipe": "immersiveengineering:crafting/toolupgrade_drill_lube",
    "width": 3,
    "height": 3,
    "items": [
      "minecraft:air",
      "alltheores:iron_plate",
      "minecraft:air",
      "alltheores:iron_plate",
      "immersiveengineering:plantoil_bucket",
      "alltheores:iron_plate",
      "minecraft:air",
      "alltheores:iron_plate",
      "immersiveengineering:fluid_pipe"
    ],
    "fluidSlots": {
      "4": "immersiveengineering:plantoil_bucket"
    },
    "output": "immersiveengineering:toolupgrade_drill_lube",
    "count": 1,
    "buckets": 1
  },
  {
    "name": "immersiveengineering/crafting/redstone_acid",
    "recipe": "immersiveengineering:crafting/redstone_acid",
    "width": 3,
    "height": 3,
    "items": [
      "minecraft:redstone",
      "minecraft:redstone",
      "minecraft:redstone",
      "minecraft:redstone",
      "minecraft:water_bucket",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air",
      "minecraft:air"
    ],
    "fluidSlots": {
      "4": "minecraft:water_bucket"
    },
    "output": "immersiveengineering:redstone_acid_bucket",
    "count": 1,
    "buckets": 0
  }
];
    cases.forEach(test => {
      var optional = manager.byKey(probeResourceLocation.parse(test.recipe));
      if (!optional.isPresent()) throw new Error('Missing recipe ' + test.recipe);
      var recipe = optional.get().value();
      var makeInput = ids => {
        var stacks = new probeArrayList();
        ids.forEach(id => stacks.add(Item.of(id)));
        return probeCraftingInput.of(test.width, test.height, stacks);
      };
      var input = makeInput(test.items);
      var matches = Boolean(recipe.matches(input, level));
      var output = stackView(recipe.assemble(input, registryAccess));
      var rawRemainders = recipe.getRemainingItems(input);
      var remainders = [];
      let buckets = 0;
      let unexpected = false;
      for (let slot = 0; slot < rawRemainders.size(); slot++) {
        var stack = stackView(rawRemainders.get(slot));
        remainders.push({slot: slot, item: stack.item, count: stack.count, empty: stack.empty});
        if (!stack.empty) {
          if (stack.item === 'minecraft:bucket') buckets += stack.count;
          else unexpected = true;
          if (!test.fluidSlots[String(slot)]) unexpected = true;
        }
      }
      var wrongItems = test.items.slice();
      var fluidSlot = Number(Object.keys(test.fluidSlots)[0]);
      wrongItems[fluidSlot] = test.fluidSlots[String(fluidSlot)] === 'minecraft:water_bucket' ? 'minecraft:lava_bucket' : 'minecraft:water_bucket';
      var wrongMatches = Boolean(recipe.matches(makeInput(wrongItems), level));
      var passed = matches && !output.empty && output.item === test.output && output.count === test.count && buckets === test.buckets && !unexpected && !wrongMatches;
      report.rows.push({name: test.name, recipe: test.recipe, input: test.items, width: input.width(), height: input.height(), matches: matches, output: output, remainders: remainders, expectedEmptyBuckets: test.buckets, actualEmptyBuckets: buckets, wrongFluid: wrongItems[fluidSlot], wrongFluidMatches: wrongMatches, passed: passed});
    });
    report.passed = report.rows.length === 16 && report.rows.every(row => row.passed);
  } catch (error) {
    report.error = String(error);
    console.error('CONTAINER_PROBE_FAIL: ' + error);
  }
  JsonIO.write('kubejs/export/container-probe.json', report);
  console.info('CONTAINER_PROBE_COMPLETE');
  if (!report.passed) console.error('CONTAINER_PROBE_FAIL: inspect kubejs/export/container-probe.json');
});
