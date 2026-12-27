package net.apexsc;

import com.mojang.logging.LogUtils;
import java.util.Arrays;
import minecrafttransportsimulator.baseclasses.BoundingBox;
import minecrafttransportsimulator.baseclasses.Point3D;
import minecrafttransportsimulator.baseclasses.RotationMatrix;
import minecrafttransportsimulator.entities.instances.APart;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import minecrafttransportsimulator.entities.instances.PartGroundDevice;
import minecrafttransportsimulator.jsondefs.JSONCollisionGroup;
import net.apexsc.mixin.WorldAccessor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Suspension for the pack's cars. Immersive Vehicles waits until a wheel is inside a block and then lifts and tilts the car in fixed steps.
 * This reads the ground ahead of and behind every wheel instead and drives over blocks as if they were ramps. The result depends only on
 * where the car is, so the server and the player's game agree about it.
 */
public final class Ride {
    public interface Holder { State apexsc$state(); }
    /** What the addon remembers about one car; kept in its wheel collection. */
    public static final class State {
        public boolean held, clear, flying;      // carried by this class, next move checked against the walls, all wheels off the ground
        double rise, climbed;                    // height change in the last tick, height gained since the road last went level
        final double[] rises = new double[4]; int tick;
        int drift;                               // direction of the slide, 0 for none
    }
    static State state(EntityVehicleF_Physics car) { return car.groundDeviceCollective instanceof Holder h ? h.apexsc$state() : null; }

    private static final double STEP = 1.1, DROP = 1.6, CONE = 1.25, D = 1 / 16D;       // highest step up, deepest step down, reach of one ramp, sample spacing (blocks)
    private static final double FALL = .022;       // blocks per tick, every tick
    private static final double WALL = 1e9, NONE = -1e9;
    private static boolean broken;

    /** Moves the car along the ground. False when nothing is close enough below it, or when it isn't ours: then the normal physics apply. */
    public static boolean follow(EntityVehicleF_Physics car) {
        State state = state(car); if (state == null) return false;
        state.held = state.clear = false;
        if (!ours(car) || broken || car.towedByConnection != null) { state.flying = false; return false; }
        try { Level level = ((WorldAccessor)car.world).apexsc$level(); state.clear = slide(car, level); state.held = carry(car, level, state); } catch (Throwable t) { broken = true; state.held = state.clear = false; LogUtils.getLogger().error("Apex Supercars: smooth ride switched off", t); }
        if (!state.held) { state.flying = false; state.rise = state.climbed = 0; Arrays.fill(state.rises, 0); }
        return state.held;
    }
    static boolean ours(EntityVehicleF_Physics car) { return car.definition.packID.equals("apexsc"); }

    /** True when the next move was already checked against the walls. */
    public static boolean clear(EntityVehicleF_Physics car) { State s = state(car); return s != null && s.clear; }

    /** The height was only a correction of the position: don't let it turn into speed. */
    public static void settle(EntityVehicleF_Physics car) { State s = state(car); if (s != null && s.held) car.motion.y = 0; }

    /** Wheels rolling up or down a ramp still drive, brake and steer. */
    public static void ground(EntityVehicleF_Physics car, boolean down) {
        if (!down) { car.groundDeviceCollective.groundedGroundDevices.clear(); return; }       // no grip in the air
        for (APart p : car.allParts) if (p instanceof PartGroundDevice w && !w.isSpare) car.groundDeviceCollective.groundedGroundDevices.add(w);
    }

    /** A glancing hit scrapes along the wall and straightens the car. False for hard and head-on hits: those are left to the normal crash physics. */
    private static boolean slide(EntityVehicleF_Physics car, Level level) {
        double sf = car.speedFactor, mx = car.motion.x * sf, mz = car.motion.z * sf, turn = car.rotation.angles.y, all = Math.hypot(mx, mz);
        if (all < .0004 || free(car, level, mx, mz, turn, .01)) return true;
        if (free(car, level, mx, mz, 0, 0)) {       // only the turn itself swings a corner into the wall: make room for it
            for (double yaw : new double[] {turn, turn / 2}) for (double off = 0; off < .25; off += .03) for (int k = 0; k < 4; k++) {
                double ox = k < 2 ? off * (1 - 2 * k) : 0, oz = k > 1 ? off * (5 - 2 * k) : 0; if (!free(car, level, mx + ox, mz + oz, yaw, .02)) continue;
                car.motion.x = (mx + ox) / sf; car.motion.z = (mz + oz) / sf; car.rotation.angles.y = yaw; return true;
            }
            car.rotation.angles.y = 0; return true;
        }
        boolean x = free(car, level, mx, 0, 0, -.03), z = free(car, level, 0, mz, 0, -.03); if (!x && !z) return false;
        if (x && z) x = Math.abs(mx) > Math.abs(mz);
        double along = x ? mx : mz, into = x ? mz : mx;
        if (Math.abs(into) > Math.abs(along) * 1.2 || Math.abs(into) / sf * 20 > car.definition.motorized.crashSpeedMin) return false;
        double wall = x ? along > 0 ? 90 : -90 : along > 0 ? 0 : 180; if (car.goingInReverse) wall += 180;
        double straighten = turn(wall - car.orientation.angles.y, 4); along *= .996 - .15 * Math.abs(into) / all;
        for (double yaw : new double[] {straighten, straighten / 3, 0}) for (double off = 0; off < .4; off += .03) {       // the tail swings towards the wall: move out as far as it needs
            double o = -Math.signum(into) * off; if (!free(car, level, x ? along : o, x ? o : along, yaw, .02)) continue;
            car.motion.x = (x ? along : o) / sf; car.motion.z = (x ? o : along) / sf; car.rotation.angles.y = yaw; return true;
        }
        return false;
    }

    /** Whether the car's body and wheels fit at the moved and turned position, with some room around them. */
    private static boolean free(EntityVehicleF_Physics car, Level level, double dx, double dz, double turn, double room) { return free(car, level, dx, dz, turn, room, 0); }
    private static boolean free(EntityVehicleF_Physics car, Level level, double dx, double dz, double turn, double room, double dy) {
        double a = Math.toRadians(turn), sin = Math.sin(a), cos = Math.cos(a);
        for (BoundingBox b : car.allCollisionBoxes) if (b.collisionTypes.contains(JSONCollisionGroup.CollisionType.BLOCK)
            && !fits(car, level, b.globalCenter, b.globalCenter.y - b.heightRadius + dy, b.globalCenter.y + b.heightRadius + dy, b.widthRadius + room, dx, dz, sin, cos)) return false;
        for (APart p : car.allParts) if (p instanceof PartGroundDevice w && !w.isSpare) {
            double low = w.position.y - w.getHeight() / 2 + dy;       // anything lower than this is a step to drive up
            if (!fits(car, level, w.position, low + STEP + .05, low + 1.6, w.getWidth() / 2 + room, dx, dz, sin, cos)) return false;
        }
        return true;
    }

    private static boolean fits(EntityVehicleF_Physics car, Level level, Point3D at, double low, double high, double r, double dx, double dz, double sin, double cos) {
        double x = at.x - car.position.x, z = at.z - car.position.z, cx = car.position.x + dx + x * cos + z * sin, cz = car.position.z + dz - x * sin + z * cos;
        return level.noBlockCollision(null, new AABB(cx - r, low, cz - r, cx + r, high, cz + r));
    }

    private static boolean carry(EntityVehicleF_Physics car, Level level, State state) {
        double sf = car.speedFactor, mx = car.motion.x * sf, mz = car.motion.z * sf, move = Math.hypot(mx, mz);
        double yaw = Math.toRadians(car.orientation.angles.y + car.rotation.angles.y), sin = Math.sin(yaw), cos = Math.cos(yaw);       // heading is (sin, cos), left is (cos, -sin)
        double pitch = Math.toRadians(car.orientation.angles.x), roll = Math.toRadians(car.orientation.angles.z), smooth = Math.max(.5, Math.min(1.6, move * 3));
        double[] h = new double[4], n = new double[4]; double zf = 0, zr = 0, xl = 0, xr = 0, bottom = 0, support = NONE; int[] on = new int[2]; int wheels = 0, found = 0;
        for (APart p : car.allParts) if (p instanceof PartGroundDevice w && !w.isSpare) {
            double lx = w.localOffset.x, lz = w.localOffset.z, low = w.localOffset.y - w.getHeight() / 2;
            double now = car.position.y + low - Math.sin(pitch) * lz + Math.sin(roll) * lx;       // where this wheel touches at the moment
            double cz = lz * Math.cos(pitch), cx = lx;       // not narrowed by the roll: a wheel right on an edge would flip on and off
            double g = ramp(level, car.position.x + mx + cx * cos + cz * sin, car.position.z + mz - cx * sin + cz * cos, sin, cos, now, smooth);
            if (g != NONE) { found++; on[lz > 0 ? 0 : 1]++; support = Math.max(support, g - now); } else g = now - .05 - move * .2;       // over an edge: that corner sinks
            int front = lz > 0 ? 0 : 2, side = lx > 0 ? 0 : 1; h[front + side] += g; n[front + side]++;
            if (lz > 0) zf = lz; else zr = lz; if (lx > 0) xl = lx; else xr = lx; bottom += low; wheels++;
        }
        if (n[0] * n[1] * n[2] * n[3] == 0) return false;
        for (int i = 0; i < 4; i++) h[i] /= n[i];
        double f = (h[0] + h[1]) / 2, r = (h[2] + h[3]) / 2, l = (h[0] + h[2]) / 2, t = (h[1] + h[3]) / 2, mid = r + (f - r) * -zr / (zf - zr);
        double dy = mid - bottom / wheels - car.position.y;
        if (dy > .12 + move * 1.1) dy = .12 + move * 1.1; else if (dy < -.12 - move) dy = -.12 - move;
        double pitchBy = turn(-Math.toDegrees(Math.atan2(f - r, zf - zr)) - car.orientation.angles.x, 6), rollBy = turn(Math.toDegrees(Math.atan2(l - t, xl - xr)) - car.orientation.angles.z, 5);
        // Off the end of a ramp or a cliff: the ground falls away faster than the car does, so it flies.
        double up = state.rise; for (double q : state.rises) up = Math.max(up, q);
        if (!state.flying && move > .2 && (on[0] == 0 || state.climbed > 1.3 && up > .1 && dy < up - .045)) { state.flying = true; state.rise = on[0] == 0 && state.climbed <= 1.3 ? Math.min(state.rise, 0) : up * 1.3; }
        if (found == 0 && !state.flying) { state.flying = true; state.rise = Math.min(state.rise, 0); }
        if (state.flying) {
            double fall = Math.max(state.rise - FALL, -1.5);
            if (on[0] > 0 && on[1] > 0 && dy >= fall && support >= fall) { state.flying = false; state.climbed = 0; Arrays.fill(state.rises, 0); state.rise = 0; }       // touchdown
            else {
                dy = Math.max(fall, support);
                if (dy > 0 && !free(car, level, mx, mz, 0, 0, dy)) dy = Math.min(0, fall);       // bumped the ceiling
                pitchBy = clamp(-Math.toDegrees(Math.atan2(dy, Math.max(move, .3))) * .6 - car.orientation.angles.x, 1.2); rollBy = clamp(-car.orientation.angles.z, 1.2);
            }
        }
        if (!state.flying) { state.climbed = dy > .02 ? state.climbed + dy : dy < -.02 ? 0 : state.climbed * .8; state.rises[state.tick++ & 3] = dy; }
        state.rise = dy; car.motion.y = dy / sf;
        // The turn is applied in the car's own tilted frame. Work it out exactly, or the tilt would slowly steer the car.
        Point3D now = car.orientation.angles;
        RotationMatrix want = new RotationMatrix(); want.angles.set(now.x + pitchBy, now.y + car.rotation.angles.y, now.z + rollBy); want.updateToAngles();
        car.rotation.angles.set(between(car.orientation, want));
        return true;
    }

    /** The angles of the rotation that takes one orientation to the other, seen from the first. */
    private static Point3D between(RotationMatrix a, RotationMatrix b) {
        RotationMatrix d = new RotationMatrix();
        d.m00 = a.m00 * b.m00 + a.m10 * b.m10 + a.m20 * b.m20; d.m01 = a.m00 * b.m01 + a.m10 * b.m11 + a.m20 * b.m21; d.m02 = a.m00 * b.m02 + a.m10 * b.m12 + a.m20 * b.m22;
        d.m10 = a.m01 * b.m00 + a.m11 * b.m10 + a.m21 * b.m20; d.m11 = a.m01 * b.m01 + a.m11 * b.m11 + a.m21 * b.m21; d.m12 = a.m01 * b.m02 + a.m11 * b.m12 + a.m21 * b.m22;
        d.m20 = a.m02 * b.m00 + a.m12 * b.m10 + a.m22 * b.m20; d.m21 = a.m02 * b.m01 + a.m12 * b.m11 + a.m22 * b.m21; d.m22 = a.m02 * b.m02 + a.m12 * b.m12 + a.m22 * b.m22;
        return d.convertToAngles();
    }

    private static double clamp(double a, double most) { return Math.max(-most, Math.min(most, a)); }
    private static double turn(double a, double most) { a = ((a + 180) % 360 + 360) % 360 - 180; if (Math.abs(a) > 4) a = Math.signum(a) * (4 + (Math.abs(a) - 4) * .4); return Math.max(-most, Math.min(most, a)); }

    /** Height of the ground under a wheel, with every step along the way turned into a rounded ramp. */
    private static double ramp(Level level, double x, double z, double sin, double cos, double now, double smooth) {
        double here = top(level, x, z, sin, cos, now); if (here == NONE) here = bridge(level, x, z, sin, cos, now); if (here == NONE) return NONE; if (here == WALL) here = now;
        int w = (int)Math.round(smooth / D), c = (int)(CONE / D), n = w + c; double[] g = new double[2 * n + 1]; g[n] = here;
        for (int s = -1; s <= 1; s += 2) {
            double at = here; boolean end = false;
            for (int i = 1; i <= n; i++) {
                if (!end) { double q = top(level, x + sin * i * D * s, z + cos * i * D * s, sin, cos, at); if (q == WALL || q == NONE) end = true; else at = q; }      // a wall or a cliff: neither is a ramp
                g[n + i * s] = at;
            }
        }
        double sum = 0;
        for (int i = -w; i <= w; i++) { double m = NONE; for (int j = -c; j <= c; j++) m = Math.max(m, g[n + i + j] - Math.abs(j) * D); sum += m; }
        return sum / (2 * w + 1);
    }

    /** Holes and ditches shorter than a car's stride don't swallow the wheel. */
    private static double bridge(Level level, double x, double z, double sin, double cos, double now) {
        double[] at = {NONE, NONE}, far = new double[2];
        for (int k = 0; k < 2; k++) for (double d = D; d < 2.3 && at[k] == NONE; d += D) { double q = top(level, x + sin * d * (1 - 2 * k), z + cos * d * (1 - 2 * k), sin, cos, now); if (q != WALL) { at[k] = q; far[k] = d; } }
        return at[0] == NONE || at[1] == NONE || far[0] + far[1] > 2.4 ? NONE : (at[0] * far[1] + at[1] * far[0]) / (far[0] + far[1]);
    }

    private static double top(Level level, double x, double z, double sin, double cos, double from) {
        double a = column(level, x + cos * .14, z - sin * .14, from), b = column(level, x - cos * .14, z + sin * .14, from);
        return a == WALL || b == WALL ? WALL : Math.max(a, b);
    }

    private static double column(Level level, double x, double z, double from) {
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        int bx = (int)Math.floor(x), bz = (int)Math.floor(z); double high = from + STEP;
        for (int y = (int)Math.floor(high); y >= Math.floor(from - DROP); y--) {
            VoxelShape s = level.getBlockState(p.set(bx, y, bz)).getCollisionShape(level, p); if (s.isEmpty()) continue;
            double t = y + s.max(Direction.Axis.Y, z - bz, x - bx);       // for Y the game takes z before x
            if (t == Double.NEGATIVE_INFINITY) continue;
            return t > high ? WALL : t < from - DROP ? NONE : t;
        }
        return NONE;
    }
}
