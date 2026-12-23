// IR 1.11.0 can place stock vertically when the player looks across the rails.
// Only repair the degenerate pitch when both bogies agree on the track direction.
// Retest both track axes before removing this after upstream PR #1719.
function alignNewStock(event) {
  const stock = event.entity.getSelf()
  if (!stock || !stock.newlyPlaced) return
  if (Math.abs(stock.getRotationPitch() % 180) !== 90) return
  const yaw = stock.getFrontYaw()
  if (yaw !== stock.getRearYaw()) return

  stock.setRotationYaw(yaw)
  stock.setRotationPitch(0)
}

for (const type of ['carfreight', 'carpassenger', 'cartank', 'handcar', 'locomotivediesel', 'locomotivesteam', 'tender']) {
  EntityEvents.spawned('immersiverailroading:' + type, alignNewStock)
}
