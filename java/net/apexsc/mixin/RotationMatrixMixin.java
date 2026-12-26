package net.apexsc.mixin;

import minecrafttransportsimulator.baseclasses.RotationMatrix;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Immersive Vehicles blends the last and the current orientation for every frame. When exactly one of them is a half turn (a car heading
 * exactly north that starts to steer) it divides by zero, the camera angles become NaN and Minecraft's view code then loops forever.
 */
@Mixin(value = RotationMatrix.class, remap = false)
public abstract class RotationMatrixMixin {
    @Shadow private void bypassAngles() {}

    @Inject(method = "interploate", at = @At("HEAD"), cancellable = true)
    private void apexsc$halfTurn(RotationMatrix a, RotationMatrix b, double t, CallbackInfo ci) {
        if (1 + a.m00 + a.m11 + a.m22 > 1e-7 && 1 + b.m00 + b.m11 + b.m22 > 1e-7) return;
        ci.cancel(); RotationMatrix r = (RotationMatrix)(Object)this; double s = 1 - t;
        double x0 = a.m00 * s + b.m00 * t, x1 = a.m10 * s + b.m10 * t, x2 = a.m20 * s + b.m20 * t, y0 = a.m01 * s + b.m01 * t, y1 = a.m11 * s + b.m11 * t, y2 = a.m21 * s + b.m21 * t;
        double l = Math.sqrt(x0 * x0 + x1 * x1 + x2 * x2); if (!(l > .1)) { r.set(b); return; } x0 /= l; x1 /= l; x2 /= l;       // blend two axes, make them square again
        double d = x0 * y0 + x1 * y1 + x2 * y2; y0 -= d * x0; y1 -= d * x1; y2 -= d * x2;
        l = Math.sqrt(y0 * y0 + y1 * y1 + y2 * y2); if (!(l > .1)) { r.set(b); return; } y0 /= l; y1 /= l; y2 /= l;
        r.m00 = x0; r.m10 = x1; r.m20 = x2; r.m01 = y0; r.m11 = y1; r.m21 = y2;
        r.m02 = x1 * y2 - x2 * y1; r.m12 = x2 * y0 - x0 * y2; r.m22 = x0 * y1 - x1 * y0;
        bypassAngles();
    }
}
