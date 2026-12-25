package net.apexsc;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;

import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.buffers.Std140Builder;
import com.mojang.blaze3d.buffers.Std140SizeCalculator;
import com.mojang.blaze3d.pipeline.ColorTargetState;
import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.pipeline.RenderTarget;
import com.mojang.blaze3d.shaders.UniformType;
import com.mojang.blaze3d.systems.CommandEncoder;
import com.mojang.blaze3d.systems.RenderPass;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.textures.FilterMode;
import com.mojang.blaze3d.textures.GpuTexture;
import com.mojang.blaze3d.textures.GpuTextureView;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.mojang.logging.LogUtils;
import mcinterface261.WrapperWorld;
import minecrafttransportsimulator.baseclasses.Point3D;
import minecrafttransportsimulator.baseclasses.RotationMatrix;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import minecrafttransportsimulator.jsondefs.JSONLight;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.MappableRingBuffer;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterRenderPipelinesEvent;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.common.NeoForge;
import org.joml.Matrix4f;

/**
 * Headlamps that light the road. One extra pass per frame brightens what is in front of each car (shaders/core/headlamps),
 * so the light glides with the car instead of jumping from block to block. Nothing in the world is changed.
 */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class HeadLamps {
    private static final int CARS = 4, RAYS = 8, REACH = 45, SLOPE = 4;
    private static final double RANGE = 96;
    private static final RenderPipeline PIPELINE = RenderPipeline.builder().withLocation(Identifier.fromNamespaceAndPath("apexsc", "pipeline/headlamps"))
        .withVertexShader(Identifier.fromNamespaceAndPath("apexsc", "core/headlamps")).withFragmentShader(Identifier.fromNamespaceAndPath("apexsc", "core/headlamps"))
        .withSampler("SceneSampler").withSampler("DepthSampler").withUniform("Projection", UniformType.UNIFORM_BUFFER).withUniform("HeadLampInfo", UniformType.UNIFORM_BUFFER)
        .withColorTargetState(new ColorTargetState(Optional.empty(), ColorTargetState.WRITE_COLOR)).withVertexFormat(DefaultVertexFormat.EMPTY, VertexFormat.Mode.TRIANGLES).build();

    /** One car's lamps: brightness and reach now and one tick ago, so frames in between can be blended. */
    private static final class Lamp {
        final Point3D nose = new Point3D(); double half;
        float power, lastPower; float[] reach, lastReach;
    }
    private static final Map<EntityVehicleF_Physics, Lamp> lamps = new HashMap<>();
    private static ClientLevel level;
    private static MappableRingBuffer info;
    private static GpuTexture scene;
    private static GpuTextureView sceneView;
    private static boolean broken;

    public HeadLamps(IEventBus modBus) {
        modBus.addListener(RegisterRenderPipelinesEvent.class, e -> e.registerPipeline(PIPELINE));
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> guard(HeadLamps::tick));
        NeoForge.EVENT_BUS.addListener(RenderLevelStageEvent.AfterOpaqueFeatures.class, e -> guard(() -> draw(e)));
    }
    private static void guard(Runnable r) {
        if (broken) return;
        try {
            r.run();
        } catch (Throwable t) {                         // includes linkage errors after a game or mod update
            broken = true;
            LogUtils.getLogger().error("Apex Supercars: headlamps no longer light the road", t);
        }
    }

    private static void tick() {
        Minecraft mc = Minecraft.getInstance();
        if (level != mc.level) { lamps.clear(); level = mc.level; }
        if (level == null || mc.player == null || mc.isPaused()) return;
        for (EntityVehicleF_Physics car : WrapperWorld.getWrapperFor(level).getEntitiesOfType(EntityVehicleF_Physics.class))
            if (car.isValid && "apexsc".equals(car.definition.packID) && car.getOrCreateVariable("headlight").computeValue(0) > 0 && !lamps.containsKey(car)) {
                Lamp l = find(car);
                if (l != null) lamps.put(car, l);
            }
        lamps.entrySet().removeIf(e -> {
            EntityVehicleF_Physics car = e.getKey(); Lamp l = e.getValue();
            boolean on = car.isValid && car.getOrCreateVariable("headlight").computeValue(0) > 0;
            if (!car.isValid || !on && l.power < .01F) return true;
            Point3D nose = l.nose.copy().rotate(car.orientation).add(car.position);
            BlockPos b = BlockPos.containing(nose.x, nose.y+1, nose.z);
            float day = level.getBrightness(LightLayer.SKY, b)/15F*(1-Math.min(11, level.getSkyDarken())/11F);
            l.lastPower = l.power; l.power += ((on ? 1-.88F*day : 0)-l.power)*.45F;
            l.lastReach = l.reach == null ? null : l.reach.clone();
            float[] now = new float[RAYS];
            for (int i = 0; i < RAYS; i++) now[i] = ray(car, nose, ((double)i/(RAYS-1)-.5)*1.4);
            if (l.reach == null) { l.reach = now; l.lastReach = now.clone(); }
            else for (int i = 0; i < RAYS; i++) l.reach[i] += (now[i]-l.reach[i])*.35F;
            return false;
        });
    }
    /** Where the lamps are, taken from the glow drawn on each one. */
    private static Lamp find(EntityVehicleF_Physics car) {
        Lamp l = new Lamp(); int n = 0;
        for (JSONLight d : car.definition.rendering.lightObjects)
            if (d.objectName.startsWith("light_head_") && d.blendableComponents != null)
                for (JSONLight.JSONLightBlendableComponent c : d.blendableComponents) { l.nose.add(0, c.pos.y, c.pos.z); l.half += Math.abs(c.pos.x); n++; }
        if (n == 0) return null;
        l.nose.scale(1D/n); l.half /= n; return l;
    }
    /** Distance to the first thing too tall to shine over, following the ground up and down hills. */
    private static float ray(EntityVehicleF_Physics car, Point3D nose, double angle) {
        Point3D dir = new Point3D(Math.sin(angle), 0, Math.cos(angle)).rotate(car.orientation);
        int lift = 0;
        for (int d = 1; d < REACH; d++) {
            BlockPos b = BlockPos.containing(nose.x+dir.x*d, nose.y+.4+dir.y*d+lift, nose.z+dir.z*d);
            if (!level.isLoaded(b)) return d;
            int up = 0, down = 0;
            while (up <= SLOPE && !free(b)) { b = b.above(); up++; }
            if (up > SLOPE) return d;
            while (up == 0 && down < SLOPE && free(b.below())) { b = b.below(); down++; }
            lift += up-down;
        }
        return REACH;
    }
    private static boolean free(BlockPos b) { return level.getBlockState(b).getCollisionShape(level, b).isEmpty(); }

    private static void draw(RenderLevelStageEvent e) {
        if (lamps.isEmpty() || level != Minecraft.getInstance().level) return;
        Minecraft mc = Minecraft.getInstance(); RenderTarget main = mc.getMainRenderTarget();
        Vec3 cam = e.getLevelRenderState().cameraRenderState.pos; float part = mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
        Point3D eye = new Point3D(cam.x, cam.y, cam.z);
        List<Map.Entry<EntityVehicleF_Physics, Lamp>> near = new ArrayList<>(lamps.entrySet());
        near.removeIf(c -> !c.getKey().isValid || c.getKey().position.distanceTo(eye) > RANGE);
        if (near.isEmpty() || main.getDepthTextureView() == null) return;
        near.sort(Comparator.comparingDouble(c -> c.getKey().position.distanceTo(eye)));
        int n = Math.min(CARS, near.size());
        float[][][] v = new float[5][CARS][4];
        for (int i = 0; i < n; i++) {
            EntityVehicleF_Physics car = near.get(i).getKey(); Lamp l = near.get(i).getValue();
            RotationMatrix turn = new RotationMatrix(); car.getInterpolatedOrientation(turn, part);     // exactly where the car itself is drawn
            Point3D at = car.prevPosition.copy().interpolate(car.position, part).add(l.nose.copy().rotate(turn)).subtract(eye);
            Point3D ahead = new Point3D(0, 0, 1).rotate(turn), up = new Point3D(0, 1, 0).rotate(turn);
            v[0][i] = new float[]{(float)at.x, (float)at.y, (float)at.z, mix(l.lastPower, l.power, part)};
            v[1][i] = new float[]{(float)ahead.x, (float)ahead.y, (float)ahead.z, (float)l.half};
            v[2][i] = new float[]{(float)up.x, (float)up.y, (float)up.z, 0};
            for (int k = 0; k < RAYS; k++) v[3+k/4][i][k%4] = mix(l.lastReach[k], l.reach[k], part);
        }
        if (info == null) {
            Std140SizeCalculator size = new Std140SizeCalculator().putMat4f().putVec4();
            for (int i = 0; i < 5*CARS; i++) size.putVec4();
            info = new MappableRingBuffer(() -> "Apex headlamps", GpuBuffer.USAGE_UNIFORM|GpuBuffer.USAGE_MAP_WRITE, size.get());
        }
        GpuTexture colour = main.getColorTexture(); int w = colour.getWidth(0), h = colour.getHeight(0);
        if (scene == null || scene.getWidth(0) != w || scene.getHeight(0) != h) {
            if (scene != null) { sceneView.close(); scene.close(); }
            scene = RenderSystem.getDevice().createTexture("Apex headlamps scene", GpuTexture.USAGE_COPY_DST|GpuTexture.USAGE_TEXTURE_BINDING, colour.getFormat(), w, h, 1, 1);
            sceneView = RenderSystem.getDevice().createTextureView(scene);
        }
        CommandEncoder gpu = RenderSystem.getDevice().createCommandEncoder();
        try (GpuBuffer.MappedView m = gpu.mapBuffer(info.currentBuffer(), false, true)) {
            Std140Builder b = Std140Builder.intoBuffer(m.data()).putMat4f(new Matrix4f(e.getModelViewMatrix()).invert()).putVec4(n, RenderSystem.getDevice().isZZeroToOne() ? 1 : 0, 0, 0);
            for (float[][] a : v) for (float[] f : a) b.putVec4(f[0], f[1], f[2], f[3]);
        }
        gpu.copyTextureToTexture(colour, scene, 0, 0, 0, 0, 0, w, h);
        try (RenderPass pass = gpu.createRenderPass(() -> "Apex headlamps", main.getColorTextureView(), OptionalInt.empty())) {
            pass.setPipeline(PIPELINE);
            RenderSystem.bindDefaultUniforms(pass);
            pass.setUniform("HeadLampInfo", info.currentBuffer());
            pass.bindTexture("SceneSampler", sceneView, RenderSystem.getSamplerCache().getClampToEdge(FilterMode.NEAREST));
            pass.bindTexture("DepthSampler", main.getDepthTextureView(), RenderSystem.getSamplerCache().getClampToEdge(FilterMode.NEAREST));
            pass.draw(0, 3);
        }
        info.rotate();
    }
    private static float mix(float a, float b, float t) { return a+(b-a)*t; }
}
