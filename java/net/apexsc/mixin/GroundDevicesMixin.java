package net.apexsc.mixin;

import minecrafttransportsimulator.baseclasses.Point3D;
import minecrafttransportsimulator.baseclasses.VehicleGroundDeviceCollection;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import net.apexsc.Ride;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** While {@link Ride} carries the car, the original pitch and roll steps stay off and wheels on a ramp still count as touching the ground. */
@Mixin(value = VehicleGroundDeviceCollection.class, remap = false)
public class GroundDevicesMixin implements Ride.State {
    @Shadow @Final private EntityVehicleF_Physics vehicle;
    @Unique private boolean apexsc$held;
    @Override public boolean apexsc$held() { return apexsc$held; }
    @Override public void apexsc$held(boolean held) { apexsc$held = held; }

    @Unique private boolean apexsc$clear;
    @Override public boolean apexsc$clear() { return apexsc$clear; }
    @Override public void apexsc$clear(boolean clear) { apexsc$clear = clear; }

    @Inject(method = "performPitchCorrection", at = @At("HEAD"), cancellable = true)
    private void apexsc$pitch(Point3D groundMotion, CallbackInfo ci) { if (apexsc$held) ci.cancel(); }

    @Inject(method = "performRollCorrection", at = @At("HEAD"), cancellable = true)
    private void apexsc$roll(Point3D groundMotion, CallbackInfo ci) { if (apexsc$held) ci.cancel(); }

    @Inject(method = "updateCollisions", at = @At("RETURN"))
    private void apexsc$grounded(boolean updateTreads, CallbackInfo ci) { if (apexsc$held) Ride.ground(vehicle); }
}
