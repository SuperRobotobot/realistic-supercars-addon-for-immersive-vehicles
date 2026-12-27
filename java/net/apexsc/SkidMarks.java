package net.apexsc;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.logging.LogUtils;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import mcinterface261.WrapperWorld;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import minecrafttransportsimulator.entities.instances.PartGroundDevice;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;
import net.neoforged.neoforge.common.NeoForge;

/** Rubber left on the road by sliding wheels. The marks stay until you leave the world, the block under them goes, or the oldest make room for new ones. */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class SkidMarks {
    private static final int MOST = 6000;
    private static final double LONGEST = 1.2, FAR = 110;
    private static final ArrayDeque<Piece> PIECES = new ArrayDeque<>();
    private static final Map<PartGroundDevice, Trail> TRAILS = new HashMap<>();
    private static RenderType type;
    private static Level level;
    private static int tick;
    private static boolean broken;

    /** One straight bit of a mark, from edge a to edge b. */
    private static final class Piece { Edge a, b, from; int grew; BlockPos on; }       // from: where the end was before the last tick
    private record Edge(double x, double y, double z, double sx, double sz, float v, float dark) { }
    private static final class Trail { Edge last; Piece open; double dx, dz; int seen; float dark; }

    public SkidMarks(IEventBus modBus) {
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> { if (!broken) try { tick(); } catch (Throwable t) { fail(t); } });
        NeoForge.EVENT_BUS.addListener(SubmitCustomGeometryEvent.class, e -> { if (!broken && !PIECES.isEmpty()) try { draw(e); } catch (Throwable t) { fail(t); } });
    }
    private static void fail(Throwable t) { broken = true; PIECES.clear(); TRAILS.clear(); LogUtils.getLogger().error("Apex Supercars: skid marks switched off", t); }

    private static void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level != level) { level = mc.level; PIECES.clear(); TRAILS.clear(); }
        if (level == null || mc.isPaused()) return;
        tick++;
        for (EntityVehicleF_Physics car : WrapperWorld.getWrapperFor(level).getEntitiesOfType(EntityVehicleF_Physics.class)) {
            if (!Ride.ours(car) || !car.slipping) continue;
            for (PartGroundDevice w : car.groundDeviceCollective.groundedGroundDevices) if (w.definition.ground != null && w.definition.ground.isWheel) mark(w, w.localOffset.z < 0 ? .85F : .5F);
        }
        for (Iterator<Trail> i = TRAILS.values().iterator(); i.hasNext(); ) {       // wheel gripped again or left the ground: the mark runs out
            Trail t = i.next(); if (t.seen == tick) continue;
            if (t.open != null) { Edge b = t.open.b; t.open.b = new Edge(b.x, b.y, b.z, b.sx, b.sz, b.v, 0); }
            i.remove();
        }
        while (PIECES.size() > MOST) PIECES.removeFirst();
        for (int n = Math.min(PIECES.size(), 60); n > 0; n--) {       // look at some every tick: is the road still there?
            Piece p = PIECES.removeFirst(); if (!level.isLoaded(p.on) || !level.getBlockState(p.on).getCollisionShape(level, p.on).isEmpty()) PIECES.addLast(p);
        }
    }

    private static void mark(PartGroundDevice w, float dark) {
        double x = w.position.x, z = w.position.z, y = 0; BlockPos on = null;
        for (int d = 0; d < 3 && on == null; d++) {       // the surface right under the wheel
            BlockPos p = BlockPos.containing(x, w.position.y - d, z); VoxelShape s = level.getBlockState(p).getCollisionShape(level, p); if (s.isEmpty()) continue;
            y = p.getY() + s.max(net.minecraft.core.Direction.Axis.Y); on = p;
        }
        if (on == null || Math.abs(w.position.y - w.getHeight() / 2 - y) > .45) return;
        Trail t = TRAILS.computeIfAbsent(w, k -> new Trail()); t.seen = tick;
        double half = w.definition.ground.width * .5;
        if (t.last == null) { t.last = new Edge(x, y, z, 0, 0, 0, 0); return; }
        double dx = x - t.last.x, dz = z - t.last.z, run = Math.hypot(dx, dz); if (run < .05) return;
        if (Math.abs(y - t.last.y) > .02 || run > 4) { t.last = new Edge(x, y, z, 0, 0, t.last.v, 0); t.open = null; t.dark = Math.min(t.dark, dark * .5F); return; }       // up or down a step
        dx /= run; dz /= run; double sx = -dz * half, sz = dx * half; t.dark = Math.min(dark, t.dark + dark * .12F);
        Edge now = new Edge(x, y, z, sx, sz, t.last.v + (float) run * .4F, t.dark);
        if (t.open == null) {
            t.open = new Piece(); t.open.a = t.last.sx == 0 && t.last.sz == 0 ? new Edge(t.last.x, t.last.y, t.last.z, sx, sz, t.last.v, t.last.dark) : t.last; t.open.on = on; t.dx = dx; t.dz = dz; PIECES.addLast(t.open);
        }
        t.open.from = t.open.b == null ? t.open.a : t.open.b; t.open.b = now; t.open.grew = tick;
        if (run > LONGEST || dx * t.dx + dz * t.dz < .9994) { t.last = now; t.open = null; }
    }

    private static void draw(SubmitCustomGeometryEvent e) {
        if (type == null) type = RenderTypes.entityShadow(Identifier.parse("apexsc:textures/particles/skid.png"));
        Vec3 eye = e.getLevelRenderState().cameraRenderState.pos; PoseStack pose = e.getPoseStack(); float part = Minecraft.getInstance().getDeltaTracker().getGameTimeDeltaPartialTick(false);
        e.getSubmitNodeCollector().submitCustomGeometry(pose, type, (at, out) -> {
            for (Piece p : PIECES) {
                if (Math.abs(p.a.x - eye.x) > FAR || Math.abs(p.a.z - eye.z) > FAR) continue;
                Edge end = p.grew == tick ? between(p.from, p.b, part) : p.b;       // grows smoothly with the wheel
                corner(at, out, eye, p.a, 1); corner(at, out, eye, end, 1); corner(at, out, eye, end, -1); corner(at, out, eye, p.a, -1);
            }
        });
    }
    private static Edge between(Edge a, Edge b, float f) { return new Edge(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.z + (b.z - a.z) * f, b.sx, b.sz, a.v + (b.v - a.v) * f, a.dark + (b.dark - a.dark) * f); }
    private static void corner(PoseStack.Pose at, VertexConsumer out, Vec3 eye, Edge q, int side) {
        out.addVertex(at, (float) (q.x + q.sx * side - eye.x), (float) (q.y + .012 - eye.y), (float) (q.z + q.sz * side - eye.z)).setColor(0F, 0F, 0F, q.dark).setUv(side > 0 ? 0 : 1, q.v).setOverlay(OverlayTexture.NO_OVERLAY).setLight(0xF000F0).setNormal(at, 0, 1, 0);
    }
}
