package net.apexsc;

import java.lang.reflect.Field;
import java.util.HashMap;
import java.util.Map;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.logging.LogUtils;
import mcinterface261.InterfaceRender;
import net.minecraft.client.renderer.ShaderDefines;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.RegisterRenderPipelinesEvent;

/**
 * Immersive Vehicles draws glowing text (dash screens, lit number plates) without skipping its empty pixels. Those hide whatever is drawn
 * behind them later, so the world shows through around every letter. This makes that one shader skip them, as its other ones already do.
 */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class LitText {
    public LitText(IEventBus modBus) {
        modBus.addListener(EventPriority.HIGHEST, RegisterRenderPipelinesEvent.class, e -> {       // before any shader is compiled
            try {
                Field f = InterfaceRender.class.getDeclaredField("MTS_ENTITY_EMISSIVE"); f.setAccessible(true);
                RenderPipeline p = (RenderPipeline)f.get(null); ShaderDefines d = p.getShaderDefines();
                if (d.values().containsKey("ALPHA_CUTOUT")) return;                               // fixed in Immersive Vehicles itself
                Map<String, String> v = new HashMap<>(d.values()); v.put("ALPHA_CUTOUT", "0.4");
                Field s = RenderPipeline.class.getDeclaredField("shaderDefines"); s.setAccessible(true);
                s.set(p, new ShaderDefines(Map.copyOf(v), d.flags()));
            } catch (Throwable t) {
                LogUtils.getLogger().warn("Apex Supercars: could not fix see-through lit text", t);
            }
        });
    }
}
