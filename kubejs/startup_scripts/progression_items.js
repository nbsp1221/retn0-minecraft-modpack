StartupEvents.registry('item', event => {
  event.create('incomplete_kinetic_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('incomplete_industrial_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('incomplete_electrical_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('incomplete_chemical_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('incomplete_nuclear_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('incomplete_orbital_mechanism', 'create:sequenced_assembly')
    .texture('create:item/incomplete_precision_mechanism')

  event.create('kinetic_mechanism')
    .texture('create:item/precision_mechanism')

  event.create('industrial_mechanism')
    .texture('immersiveengineering:item/material_component_steel')

  event.create('electrical_mechanism')
    .texture('immersiveengineering:item/material_component_electronic_adv')

  event.create('chemical_mechanism')
    .texture('mekanism:item/advanced_control_circuit')

  event.create('nuclear_mechanism')
    .texture('mekanism:item/ultimate_control_circuit')

  event.create('orbital_mechanism')
    .texture('creatingspace:item/engine_blueprint')
})
