package net.apexsc;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import com.mojang.logging.LogUtils;
import mcinterface261.WrapperWorld;
import minecrafttransportsimulator.baseclasses.Point3D;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LightBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Headlamps that light the ground. Invisible light blocks are put in the air ahead of the car, on this client's copy of the world only:
 * the server and the saved world never see them. Only air is replaced, and it is put back when the light moves on.
 */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class HeadLamps {
    private static final double[] AHEAD = {5, 10, 16, 23};  // blocks from the middle of the car
    private static final int[] LEVEL = {13, 15, 15, 13};
    private static final double STEP = 1.6, RANGE = 80;  // a light moves once it is this far off, which keeps chunk redraws down
    private static final int SLOPE = 4;

    private record Key(EntityVehicleF_Physics car, int lamp) { }
    private static final class Lamp { Point3D at; BlockPos pos; BlockState air, light; boolean used; }

    private static final Map<Key, Lamp> lamps = new HashMap<>();
    private static ClientLevel level;
    private static boolean broken;

    public HeadLamps() {
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> {
            if (broken) return;
            try {
                tick();
            } catch (Throwable t) {                     // includes linkage errors after a game or mod update
                broken = true;
                LogUtils.getLogger().error("Apex Supercars: headlamps no longer light the ground", t);
                try { lamps.values().forEach(HeadLamps::remove); } catch (Throwable ignored) { }
                lamps.clear();
            }
        });
    }

    private static void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (level != mc.level) { lamps.clear(); level = mc.level; }     // the old copy of the world is gone, lights included
        if (level == null || mc.player == null) return;
        lamps.values().forEach(l -> l.used = false);
        for (EntityVehicleF_Physics car : WrapperWorld.getWrapperFor(level).getEntitiesOfType(EntityVehicleF_Physics.class)) {
            if (!car.isValid || !"apexsc".equals(car.definition.packID) || car.getOrCreateVariable("headlight").computeValue(0) <= 0) continue;
            if (mc.player.distanceToSqr(car.position.x, car.position.y, car.position.z) > RANGE*RANGE) continue;
            Point3D dir = new Point3D(0, 0, 1).rotate(car.orientation);
            int lift = 0;
            for (int d = 3, n = 0; n < AHEAD.length; d++) {             // follow the ground ahead until something tall blocks the light
                Point3D p = dir.copy().scale(d).add(car.position);
                BlockPos b = BlockPos.containing(p.x, p.y+1.2+lift, p.z);
                if (!level.isLoaded(b)) break;
                int up = 0, down = 0;
                while (up <= SLOPE && !free(b)) { b = b.above(); up++; }
                if (up > SLOPE) break;
                while (up == 0 && down < SLOPE && free(b.below()) && free(b.below(2))) { b = b.below(); down++; }
                lift += up-down;
                if (d >= AHEAD[n]) { put(new Key(car, n), p, b, LEVEL[n]); n++; }
            }
        }
        for (Iterator<Lamp> i = lamps.values().iterator(); i.hasNext();) {
            Lamp l = i.next();
            if (!l.used) { remove(l); i.remove(); }
        }
    }
    private static boolean free(BlockPos b) {
        return level.getBlockState(b).getCollisionShape(level, b).isEmpty() && level.getFluidState(b).isEmpty();
    }
    private static void put(Key k, Point3D at, BlockPos b, int bright) {
        Lamp l = lamps.get(k);
        if (l != null && l.at.distanceTo(at) < STEP && level.getBlockState(l.pos) == l.light) { l.used = true; return; }
        for (int n = 0; n < 3 && !level.getBlockState(b).isAir(); n++) b = b.above();      // grass and flowers stay
        BlockState air = level.getBlockState(b);
        if (!air.isAir()) { if (l != null) l.used = level.getBlockState(l.pos) == l.light; return; }
        Lamp f = new Lamp();
        f.at = at; f.pos = b.immutable(); f.air = air; f.used = true;
        f.light = Blocks.LIGHT.defaultBlockState().setValue(LightBlock.LEVEL, bright);
        level.setBlock(f.pos, f.light, 18);             // new one first, so the road never goes dark in between
        lamps.put(k, f);
        if (l != null && !l.pos.equals(f.pos)) remove(l);
    }
    private static void remove(Lamp l) {
        if (level != null && level.getBlockState(l.pos) == l.light) level.setBlock(l.pos, l.air, 18);
    }
}
