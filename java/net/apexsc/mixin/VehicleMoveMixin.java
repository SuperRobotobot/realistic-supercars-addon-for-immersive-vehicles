package net.apexsc.mixin;

import minecrafttransportsimulator.baseclasses.VehicleGroundDeviceCollection;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import net.apexsc.Drift;
import net.apexsc.Ride;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.Redirect;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(targets = "minecrafttransportsimulator.entities.instances.AEntityVehicleD_Moving", remap = false)       // not a public class
public class VehicleMoveMixin {
    /** A drifting car steers and slides by its own rules. */
    @Inject(method = "performGroundOperations", at = @At("HEAD"), cancellable = true)
    private void apexsc$drift(CallbackInfo ci) { if (Drift.steer((EntityVehicleF_Physics)(Object)this)) ci.cancel(); }

    /** The point where Immersive Vehicles asks how deep the wheels are in the ground, to lift the car out of it. */
    @Redirect(method = "moveVehicle", at = @At(value = "INVOKE", target = "Lminecrafttransportsimulator/baseclasses/VehicleGroundDeviceCollection;getMaxCollisionDepth()D"))
    private double apexsc$ride(VehicleGroundDeviceCollection wheels) {
        return Ride.follow((EntityVehicleF_Physics)(Object)this) ? 0 : wheels.getMaxCollisionDepth();
    }

    @Inject(method = "isCollisionBoxCollided", at = @At("HEAD"), cancellable = true)
    private void apexsc$walls(CallbackInfoReturnable<Boolean> ci) { if (Ride.clear((EntityVehicleF_Physics)(Object)this)) ci.setReturnValue(false); }

    @Inject(method = "moveVehicle", at = @At("TAIL"))
    private void apexsc$settle(CallbackInfo ci) { Ride.settle((EntityVehicleF_Physics)(Object)this); }
}
