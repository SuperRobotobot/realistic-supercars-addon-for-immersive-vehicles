package net.apexsc.mixin;

import mcinterface261.WrapperWorld;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(value = WrapperWorld.class, remap = false)
public interface WorldAccessor {
    @Accessor("world") Level apexsc$level();
}
