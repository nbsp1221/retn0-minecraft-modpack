package io.github.nbsp1221.retn0fixes;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.biome.Biome;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

@Mixin(targets = "flaxbeard.immersivepetroleum.common.world.FeatureReservoir", remap = false)
abstract class ReservoirBiomeMixin {
    @Redirect(method = "scanChunkForNewReservoirs", at = @At(value = "INVOKE",
        target = "Lnet/minecraft/server/level/ServerLevel;getBiome(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/core/Holder;"),
        require = 1, allow = 1)
    private static Holder<Biome> reservoirBiome(ServerLevel world, BlockPos pos) {
        // The worker holds the reservoir lock. Asking ServerLevel for a chunk here
        // can block the same chunk generation that the server thread is waiting on.
        return world.getBiomeManager().withDifferentSource(world::getUncachedNoiseBiome).getBiome(pos);
    }
}
