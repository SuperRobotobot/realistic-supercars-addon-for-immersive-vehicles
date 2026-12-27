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
public class GroundDevicesMixin implements Ride.Holder {
    @Shadow @Final private EntityVehicleF_Physics vehicle;
    @Unique private final Ride.State apexsc$state = new Ride.State();
    @Override public Ride.State apexsc$state() { return apexsc$state; }

    @Inject(method = "performPitchCorrection", at = @At("HEAD"), cancellable = true)
    private void apexsc$pitch(Point3D groundMotion, CallbackInfo ci) { if (apexsc$state.held) ci.cancel(); }

    @Inject(method = "performRollCorrection", at = @At("HEAD"), cancellable = true)
    private void apexsc$roll(Point3D groundMotion, CallbackInfo ci) { if (apexsc$state.held) ci.cancel(); }

    @Inject(method = "updateCollisions", at = @At("RETURN"))
    private void apexsc$grounded(boolean updateTreads, CallbackInfo ci) { if (apexsc$state.held) Ride.ground(vehicle, !apexsc$state.flying); }
}
