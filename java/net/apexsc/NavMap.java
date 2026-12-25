package net.apexsc;

import java.io.InputStream;
import java.util.Arrays;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.logging.LogUtils;
import mcinterface261.WrapperPlayer;
import minecrafttransportsimulator.baseclasses.Point3D;
import minecrafttransportsimulator.entities.instances.PartSeat;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Live map on the centre screen. Immersive Vehicles draws the screen from a font page (see tools/dash.py); this swaps that page's
 * texture for one redrawn from the terrain around the car the player sits in. On any failure the painted picture is put back.
 */
@Mod(value = "apexsc", dist = Dist.CLIENT)
public class NavMap {
    private static final Identifier PAGE = Identifier.fromNamespaceAndPath("apexsc", "textures/fonts/apex/unicode_page_04.png");
    private static final Identifier GLYPHS = Identifier.fromNamespaceAndPath("apexsc", "textures/nav_glyphs.png");
    // screen layout in pixels, must match tools/dash.py
    private static final int TILE = 48, COLS = 9, FIRST = 0x20, X0 = 8, Y0 = 31, W = 262, H = 184, CX = W/2, CY = 113, BAR = 27;
    private static final String CHARS = "0123456789-XZNSEW ";
    private static final int GW = 13, GH = 20;
    private static final double BLOCKS_PER_PIXEL = .5;
    private static final int REACH = 88, SIZE = 256, MASK = SIZE-1, NEW_PER_TICK = 1500, REFRESH_PER_TICK = 500;
    private static final int EMPTY = 0xFF0D141D, LINE = 0xFF1C2836;

    private static final int[] color = new int[SIZE*SIZE], keyX = new int[SIZE*SIZE], keyZ = new int[SIZE*SIZE];
    private static int[] offsets;                       // columns around the car, nearest first
    private static ClientLevel level;
    private static DynamicTexture texture;
    private static int[] base, glyphs;
    private static int tick, refresh;
    private static boolean broken;
    static long nanos; static int draws;                // cost counters, read by the test rig

    public NavMap() {
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> {
            if (broken) return;
            try {
                tick();
            } catch (Throwable t) {                     // includes linkage errors after a game or mod update
                broken = true;
                LogUtils.getLogger().error("Apex Supercars: live map switched off, showing the painted one", t);
                try { if (texture != null) Minecraft.getInstance().getTextureManager().release(PAGE); } catch (Throwable ignored) { }
            }
        });
    }

    private static void tick() throws Exception {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null) { level = null; return; }
        if (!mc.player.isPassenger() || !(WrapperPlayer.getWrapperFor(mc.player).getEntityRiding() instanceof PartSeat seat)
            || seat.vehicleOn == null || !"apexsc".equals(seat.vehicleOn.definition.packID)) return;
        long t0 = System.nanoTime();
        if (level != mc.level) { level = mc.level; Arrays.fill(keyX, Integer.MIN_VALUE); }
        Point3D at = seat.vehicleOn.position, dir = new Point3D(0, 0, 1).rotate(seat.vehicleOn.orientation);
        boolean open = !level.dimensionType().hasCeiling();
        if (open) scan((int) Math.floor(at.x), (int) Math.floor(at.z));
        if (++tick % 2 == 0) {
            draw(mc, at, dir, open);
            draws++;
        }
        nanos += System.nanoTime()-t0;
    }

    // ---- terrain
    private static void scan(int cx, int cz) {
        if (offsets == null) {
            offsets = java.util.stream.IntStream.range(0, (2*REACH+1)*(2*REACH+1)).filter(i -> dist(i) <= REACH*REACH).boxed()
                .sorted(java.util.Comparator.comparingInt(NavMap::dist)).mapToInt(Integer::intValue).toArray();
        }
        int left = NEW_PER_TICK;
        for (int o : offsets) {
            int x = cx+o%(2*REACH+1)-REACH, z = cz+o/(2*REACH+1)-REACH, i = (z&MASK)*SIZE+(x&MASK);
            if (keyX[i] == x && keyZ[i] == z) continue;
            if (sample(x, z, i) && --left == 0) return;
        }
        for (int n = 0; n < REFRESH_PER_TICK; n++) {    // pick up blocks that changed
            int o = offsets[refresh = (refresh+1)%offsets.length], x = cx+o%(2*REACH+1)-REACH, z = cz+o/(2*REACH+1)-REACH;
            sample(x, z, (z&MASK)*SIZE+(x&MASK));
        }
    }
    private static int dist(int i) { int x = i%(2*REACH+1)-REACH, z = i/(2*REACH+1)-REACH; return x*x+z*z; }

    private static boolean sample(int x, int z, int i) {
        LevelChunk c = chunk(x, z);
        if (c == null) return false;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        int y = top(c, x, z), min = level.getMinY();
        BlockState s;
        MapColor m;
        do { s = c.getBlockState(p.set(x, y, z)); m = s.getMapColor(level, p); } while (m == MapColor.NONE && --y >= min);
        int argb = m == MapColor.NONE ? EMPTY : m.calculateARGBColor(MapColor.Brightness.HIGH);
        float f = 1;
        if (!s.getFluidState().isEmpty()) {             // deeper water is darker
            int d = 0;
            while (d < 12 && y-d-1 >= min && !c.getBlockState(p.set(x, y-d-1, z)).getFluidState().isEmpty()) d++;
            f = .95F-d*.035F;
        } else {                                        // light from the north, as on a paper map
            LevelChunk n = (z&15) == 0 ? chunk(x, z-1) : c;
            if (n != null) f = Math.clamp(.86F+.07F*(y-top(n, x, z-1)), .62F, 1.1F);
        }
        color[i] = mul(argb, f*.92F); keyX[i] = x; keyZ[i] = z;
        return true;
    }
    /** Highest block, not counting the invisible light blocks of {@link HeadLamps}. */
    private static int top(LevelChunk c, int x, int z) {
        int y = c.getHeight(Heightmap.Types.WORLD_SURFACE, x&15, z&15), min = level.getMinY();
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        while (y > min && (c.getBlockState(p.set(x, y, z)).is(Blocks.LIGHT) || c.getBlockState(p).isAir())) y--;
        return y;
    }
    private static LevelChunk chunk(int x, int z) {
        return level.getChunkSource().getChunk(x>>4, z>>4, ChunkStatus.FULL, false);
    }

    // ---- picture
    private static void draw(Minecraft mc, Point3D at, Point3D dir, boolean open) throws Exception {
        if (base == null) {
            base = read(mc, PAGE, 16*TILE);
            glyphs = read(mc, GLYPHS, CHARS.length()*GW);
        }
        if (texture == null || mc.getTextureManager().getTexture(PAGE) != texture) {
            NativeImage im = new NativeImage(16*TILE, 16*TILE, false);
            for (int i = 0; i < base.length; i++) im.setPixel(i%(16*TILE), i/(16*TILE), base[i]);
            mc.getTextureManager().register(PAGE, texture = new DynamicTexture(() -> "apexsc live map", im));
        }
        NativeImage im = texture.getPixels();
        double len = Math.max(1e-6, Math.hypot(dir.x, dir.z)), fx = dir.x/len, fz = dir.z/len, rx = -fz, rz = fx;   // ahead and right on the ground
        for (int y = 0; y < H; y++) {
            double up = (CY-y)*BLOCKS_PER_PIXEL;
            for (int x = 0; x < W; x++) {
                if (corner(x, y)) continue;
                double r = (x-CX)*BLOCKS_PER_PIXEL, wx = at.x+fx*up+rx*r, wz = at.z+fz*up+rz*r;
                int bx = (int) Math.floor(wx), bz = (int) Math.floor(wz), i = (bz&MASK)*SIZE+(bx&MASK), c;
                if (open && keyX[i] == bx && keyZ[i] == bz) c = color[i];
                else c = (bx&15) == 0 || (bz&15) == 0 ? LINE : EMPTY;
                if (y >= H-BAR) c = mix(c, 0xFF070A0F, .78F);
                put(im, x, y, c);
            }
        }
        arrow(im);
        // north marker on the edge of the map: north is -Z
        double nx = -rz, ny = fz, k = Math.min((CX-14)/Math.max(1e-6, Math.abs(nx)), (ny < 0 ? CY-15 : H-BAR-15-CY)/Math.max(1e-6, Math.abs(ny)));
        int mx = CX+(int) Math.round(nx*k), my = CY+(int) Math.round(ny*k);
        for (int y = -12; y <= 12; y++) for (int x = -12; x <= 12; x++) blend(im, mx+x, my+y, 0xFFC8281E, Math.clamp(12-(float) Math.hypot(x, y), 0, 1));
        text(im, "N", mx-GW/2, my-GH/2);
        String[] names = {"S", "SW", "W", "NW", "N", "NE", "E", "SE"};
        String h = names[(int) Math.round(Math.toDegrees(Math.atan2(-fx, fz))/45+8)%8];
        text(im, h, W-8-h.length()*GW, H-BAR+4);
        text(im, "X"+(int) Math.floor(at.x)+" Z"+(int) Math.floor(at.z), 8, H-BAR+4);
        texture.upload();
    }
    private static void arrow(NativeImage im) {
        for (int y = -18; y <= 16; y++) for (int x = -14; x <= 14; x++) {
            float out = 0, in = 0;
            for (int s = 0; s < 16; s++) {
                float px = Math.abs(x+(s%4+.5F)/4-.5F), py = y+(s/4+.5F)/4-.5F;
                if (px < (py+17)*.42F && py < 14-(12-px)*.5F) out++;
                if (px < (py+12)*.42F && py < 10-(9-px)*.5F) in++;
            }
            blend(im, CX+x, CY+y, 0xFF0F3C78, out/16); blend(im, CX+x, CY+y, 0xFFFFFFFF, in/16);
        }
    }
    private static void text(NativeImage im, String s, int x0, int y0) {
        for (int n = 0; n < s.length(); n++) {
            int g = CHARS.indexOf(s.charAt(n));
            if (g < 0) continue;
            for (int y = 0; y < GH; y++) for (int x = 0; x < GW; x++) blend(im, x0+n*GW+x, y0+y, 0xFFFFFFFF, (glyphs[y*CHARS.length()*GW+g*GW+x]>>>24)/255F);
        }
    }
    private static boolean corner(int x, int y) {
        int a = Math.min(x, W-1-x), b = Math.min(y, H-1-y);
        return a < 4 && b < 4 && (4-a)*(4-a)+(4-b)*(4-b) > 16;
    }
    /** Screen pixels are spread over the font page tile by tile. */
    private static void put(NativeImage im, int x, int y, int argb) {
        x += X0; y += Y0;
        int q = FIRST+y/TILE*COLS+x/TILE;
        im.setPixel(q%16*TILE+x%TILE, q/16*TILE+y%TILE, argb);
    }
    private static void blend(NativeImage im, int x, int y, int argb, float a) {
        if (a <= 0 || x < 0 || y < 0 || x >= W || y >= H || corner(x, y)) return;
        int sx = x+X0, sy = y+Y0, q = FIRST+sy/TILE*COLS+sx/TILE;
        put(im, x, y, mix(im.getPixel(q%16*TILE+sx%TILE, q/16*TILE+sy%TILE), argb, a));
    }
    private static int mix(int a, int b, float t) {
        int r = 0xFF;
        for (int s = 16; s >= 0; s -= 8) r = r<<8|Math.round((a>>s&255)*(1-t)+(b>>s&255)*t);
        return r;
    }
    private static int mul(int a, float f) {
        int r = 0xFF;
        for (int s = 16; s >= 0; s -= 8) r = r<<8|Math.min(255, Math.round((a>>s&255)*f));
        return r;
    }
    private static int[] read(Minecraft mc, Identifier id, int width) throws Exception {
        try (InputStream in = mc.getResourceManager().open(id); NativeImage im = NativeImage.read(in)) {
            if (im.getWidth() != width) throw new IllegalStateException(id+" is "+im.getWidth()+" px wide, expected "+width);
            return im.getPixels();
        }
    }
}
