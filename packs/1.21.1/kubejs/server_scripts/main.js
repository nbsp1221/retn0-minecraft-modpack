// Keep the recipe event active so `kubejs export debug` can serialize the
// runtime recipe manager. This listener must never modify recipes.
ServerEvents.recipes(() => {})
