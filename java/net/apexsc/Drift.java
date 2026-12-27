package net.apexsc;

import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;

/**
 * Drifting. Immersive Vehicles' tyres always win against the steering, so a car never slides by itself. Here the handbrake together with
 * steering breaks the tail loose. From then on the steering sets how far the car hangs sideways, and its path bends with that angle.
 * Everything follows from the synced controls, so the server and the player's game agree about it.
 */
public final class Drift {
    static final String HANDBRAKE = "apexsc_handbrake";

    /** True when the car slid this tick, so the normal tyres must not pull it straight. */
    public static boolean steer(EntityVehicleF_Physics car) {
        Ride.State state = Ride.ours(car) ? Ride.state(car) : null; if (state == null) return false;
        if (state.flying) return state.drift != 0;       // keep the angle over a jump
        double mx = car.motion.x, mz = car.motion.z, speed = Math.hypot(mx, mz), steer = -car.rudderInputVar.currentValue / EntityVehicleF_Physics.MAX_RUDDER_ANGLE;
        boolean hand = car.getOrCreateVariable(HANDBRAKE).isActive, grip = car.groundDeviceCollective.groundedGroundDevices.size() >= 3;
        if (car.towedByConnection != null || car.goingInReverse || !grip) { state.drift = 0; return false; }
        if (state.drift == 0) {
            if (!hand) return false;
            if (speed > .5 && Math.abs(steer) > .2) state.drift = steer > 0 ? 1 : -1;
            else { double keep = Math.max(0, speed - .025) / Math.max(speed, 1e-6); car.motion.x *= keep; car.motion.z *= keep; return false; }       // straight on: just brakes
        }
        double path = Math.toDegrees(Math.atan2(mx, mz)), slip = wrap(car.orientation.angles.y - path), gas = Math.min(1, car.throttleVar.currentValue), in = steer * state.drift;
        if (in < -.6 && gas > .3 && speed > .5 && slip * state.drift < 4) { state.drift = -state.drift; in = -in; }       // steering all the way over links into the next drift
        if (speed < .3 || Math.abs(slip) > 100 || !hand && in < .15 && Math.abs(slip) < 5) { state.drift = 0; return false; }
        double hang = state.drift * (hand ? Math.max(38, in * 45) : in > 0 ? in * (22 + 16 * gas) : in * 12);
        double bend = clamp(slip / 30, 1.3) * 2.6 * Math.min(1, 1.1 / speed);
        car.rotation.angles.y += bend + clamp((hang - slip) * .12, 4);
        double keep = 1 - Math.min(1, Math.abs(slip) / 40) * (.005 + .006 * speed) - Math.min(.5, (car.brakeVar.currentValue * .03 + (hand ? .006 : 0)) / speed);
        double to = Math.toRadians(path + bend); car.motion.x = Math.sin(to) * speed * keep; car.motion.z = Math.cos(to) * speed * keep;
        car.slipping = car.world.isClient();       // smoke and squeal
        return true;
    }

    private static double wrap(double a) { return ((a + 180) % 360 + 360) % 360 - 180; }
    private static double clamp(double a, double most) { return Math.max(-most, Math.min(most, a)); }
}
