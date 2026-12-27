package net.apexsc;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.logging.LogUtils;
import mcinterface261.WrapperPlayer;
import minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics;
import minecrafttransportsimulator.entities.instances.PartSeat;
import minecrafttransportsimulator.mcinterface.InterfaceManager;
import minecrafttransportsimulator.packets.instances.PacketEntityVariableSet;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.settings.IKeyConflictContext;
import net.neoforged.neoforge.common.NeoForge;

/** The handbrake key. It only does something for the driver of one of our cars. */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class DriftKey {
    private static final IKeyConflictContext DRIVING = new IKeyConflictContext() {
        @Override public boolean isActive() { return Minecraft.getInstance().screen == null && car() != null; }
        @Override public boolean conflicts(IKeyConflictContext other) { return other == this; }
    };
    private static final KeyMapping KEY = new KeyMapping("key.apexsc.handbrake", DRIVING, InputConstants.Type.KEYSYM, InputConstants.KEY_SPACE, KeyMapping.Category.GAMEPLAY);
    private static EntityVehicleF_Physics pulled;
    private static boolean broken;

    public DriftKey(IEventBus modBus) {
        modBus.addListener(RegisterKeyMappingsEvent.class, e -> e.register(KEY));
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> {
            if (broken) return;
            try {
                EntityVehicleF_Physics car = KEY.isDown() ? car() : null; if (car == pulled) return;
                if (pulled != null && pulled.isValid) send(pulled, 0);
                if (car != null) send(car, 1);
                pulled = car;
            } catch (Throwable t) { broken = true; LogUtils.getLogger().error("Apex Supercars: handbrake key switched off", t); }
        });
    }

    private static void send(EntityVehicleF_Physics car, double value) { InterfaceManager.packetInterface.sendToServer(new PacketEntityVariableSet(car.getOrCreateVariable(Drift.HANDBRAKE), value)); }

    private static EntityVehicleF_Physics car() {
        Minecraft mc = Minecraft.getInstance(); if (mc.player == null || !mc.player.isPassenger()) return null;
        return WrapperPlayer.getWrapperFor(mc.player).getEntityRiding() instanceof PartSeat s && s.placementDefinition.isController && s.vehicleOn != null && Ride.ours(s.vehicleOn) ? s.vehicleOn : null;
    }
}
