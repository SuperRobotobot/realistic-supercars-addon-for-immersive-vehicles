package p;
import net.neoforged.fml.common.Mod; import net.neoforged.neoforge.common.NeoForge; import net.neoforged.neoforge.client.event.ClientTickEvent; import net.minecraft.client.Minecraft; import net.minecraft.world.level.*; import net.minecraft.world.level.levelgen.*; import java.nio.file.*; import java.util.*;
import minecrafttransportsimulator.entities.instances.*; import minecrafttransportsimulator.baseclasses.Point3D; import minecrafttransportsimulator.items.instances.ItemVehicle; import minecrafttransportsimulator.packloading.PackParser; import mcinterface261.*;
@Mod("cprobe") public class CProbe {
 static Path F=Path.of("cmd.txt"); static int wait=40; static Deque<String> q=new ArrayDeque<>(); static boolean made; static volatile EntityVehicleF_Physics sv; static float ly,lp; static boolean hold; static int boomT;
 public CProbe(){ NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class,e->{ try{tick();}catch(Throwable t){System.out.println("CP EX "+t);t.printStackTrace(System.out);wait=20;} }); }
 static void log(String s){System.out.println("CP "+s);}
 static EntityVehicleF_Physics cv(){ var w=WrapperWorld.getWrapperFor(Minecraft.getInstance().level); EntityVehicleF_Physics r=null; for(var v:w.getEntitiesOfType(EntityVehicleF_Physics.class)) r=v; return r; }
 static void tick() throws Exception { var mc=Minecraft.getInstance();
  if(hold&&mc.player!=null){ mc.player.setXRot(lp); mc.player.setYRot(ly); mc.player.setYHeadRot(ly);}
  if(wait-->0) return; wait=0;
  if(mc.level==null){ if(!made&&mc.screen instanceof net.minecraft.client.gui.screens.TitleScreen){ made=true; log("creating"); 
     var ds=new LevelSettings.DifficultySettings(net.minecraft.world.Difficulty.PEACEFUL,false,false);
     mc.createWorldOpenFlows().createFreshLevel("t"+System.currentTimeMillis(), new LevelSettings("t",GameType.CREATIVE,ds,true,WorldDataConfiguration.DEFAULT), new WorldOptions(1,Files.exists(Path.of("normal")),false), Files.exists(Path.of("normal"))?net.minecraft.world.level.levelgen.presets.WorldPresets::createNormalWorldDimensions:net.minecraft.world.level.levelgen.presets.WorldPresets::createFlatWorldDimensions, mc.screen);} return; }
  if(mc.player==null) return;
  if(q.isEmpty()){ if(Files.exists(F)){ q.addAll(Files.readAllLines(F)); Files.delete(F); log("cmds "+q.size()); } else {wait=5;return;} }
  String[] a=q.poll().trim().split(" +"); if(a[0].isEmpty()) return; log(String.join(" ",a)); var srv=mc.getSingleplayerServer(); 
  switch(a[0]){
   case "wait": wait=Integer.parseInt(a[1]); break;
   case "cmd": mc.player.connection.sendCommand(String.join(" ",Arrays.copyOfRange(a,1,a.length))); wait=5; break;
   case "place": srv.execute(()->{ try{ var p=srv.getPlayerList().getPlayers().get(0); var w=WrapperPlayer.getWrapperFor(p); ItemVehicle it=null; for(var i:PackParser.getAllItemsForPack("apexsc",true)) if(i.getRegistrationName().contains(a[1])) it=(ItemVehicle)i;
      if(sv!=null) sv.remove(); p.stopRiding(); var W=WrapperWorld.getWrapperFor(p.level()); sv=null; it.onBlockClicked(W,w,new Point3D(p.getX()+Integer.parseInt(a.length>2?a[2]:"0"),Math.floor(p.getY())-1,p.getZ()),null); for(var v:W.getEntitiesOfType(EntityVehicleF_Physics.class)) sv=v; log("placed "+sv+" parts "+(sv==null?0:sv.parts.size())); }catch(Throwable t){t.printStackTrace(System.out);} }); wait=40; break;
   case "sit": srv.execute(()->{ var w=WrapperPlayer.getWrapperFor(srv.getPlayerList().getPlayers().get(0)); for(var x:sv.allParts) if(x instanceof PartSeat s&&s.placementDefinition.isController) log("sit "+s.setRider(w,true)); }); wait=30; break;
   case "look": hold=true; ly=Float.parseFloat(a[1]); lp=Float.parseFloat(a[2]); wait=8; break;
   case "free": hold=false; break;
   case "yaw": log("yaw "+mc.player.getYRot()+" veh "+cv().orientation.angles); break;
   case "var": srv.execute(()->sv.getOrCreateVariable(a[1]).setTo(Double.parseDouble(a[2]),true)); wait=10; break;
   case "get": { var v=cv(); for(int i=1;i<a.length;i++) log(a[i]+" = "+v.getOrCreateVariable(a[i]).computeValue(0)); break; }
   case "engine": srv.execute(()->{ for(var x:sv.allParts) if(x instanceof PartEngine e){ e.autoStartEngine(); } }); wait=60; break;
   case "cam": mc.options.setCameraType(net.minecraft.client.CameraType.values()[Integer.parseInt(a[1])]); wait=5; break;
   case "fov": mc.options.fov().set(Integer.parseInt(a[1])); break;
   case "tp": mc.player.connection.sendCommand("tp @s "+a[1]+" "+a[2]+" "+a[3]+" "+a[4]+" "+a[5]); wait=20; break;
   case "gui": mc.options.hideGui=a[1].equals("0"); break;
   case "guis": for(var g:minecrafttransportsimulator.guis.components.AGUIBase.activeGUIs) log("gui "+g.getClass().getSimpleName()); break;
   case "key": { var k=com.mojang.blaze3d.platform.InputConstants.getKey(a[1]); net.minecraft.client.KeyMapping.set(k,a[2].equals("1")); break; }
   case "eye": { var v=cv(); var c=mc.gameRenderer.getMainCamera().position(); var d=new Point3D(c.x,c.y,c.z).subtract(v.position).reOrigin(v.orientation); log("eye "+d+" fov "+mc.options.fov().get()); break; }
   case "nav": { var c=Class.forName("net.apexsc.NavMap"); var f=c.getDeclaredField("nanos"); var d=c.getDeclaredField("draws"); f.setAccessible(true); d.setAccessible(true); log("nav draws "+d.getInt(null)+" ms per draw "+f.getLong(null)/1e6/Math.max(1,d.getInt(null))); f.setLong(null,0); d.setInt(null,0); break; }
   case "mark": { var v=cv(); for(Object[] m:new Object[][]{{0,30,"gold_block"},{-30,0,"diamond_block"},{0,-20,"redstone_block"}}){ var d=new Point3D((Integer)m[0],0,(Integer)m[1]).rotate(v.orientation); int x=(int)Math.floor(v.position.x+d.x), z=(int)Math.floor(v.position.z+d.z); mc.player.connection.sendCommand("fill "+(x-3)+" 180 "+(z-3)+" "+(x+3)+" 180 "+(z+3)+" minecraft:"+m[2]); }
      int X=(int)Math.floor(v.position.x), Z=(int)Math.floor(v.position.z)-40; mc.player.connection.sendCommand("fill "+(X-3)+" 180 "+(Z-3)+" "+(X+3)+" 180 "+(Z+3)+" minecraft:emerald_block"); wait=70; break; }
   case "dump": { var f=Class.forName("net.apexsc.NavMap").getDeclaredField("texture"); f.setAccessible(true); ((net.minecraft.client.renderer.texture.DynamicTexture)f.get(null)).getPixels().writeToFile(Path.of("screenshots",a[1]+"_p.png")); break; }
   case "reload": mc.reloadResourcePacks(); wait=100; break;
   case "break": { var f=Class.forName("net.apexsc.NavMap").getDeclaredField("offsets"); f.setAccessible(true); f.set(null,new int[0]); wait=20; break; }
   case "tex": log("tex "+mc.getTextureManager().getTexture(net.minecraft.resources.Identifier.fromNamespaceAndPath("apexsc","textures/fonts/apex/unicode_page_04.png")).getClass().getSimpleName()); break;
   case "boom": { if(sv!=null&&sv.isValid&&boomT++<400){ q.addFirst("boom "+a[1]); return; } log("boom after "+boomT+" ticks valid "+sv.isValid+" pos "+sv.position+" v "+sv.velocity*72); boomT=0; for(int i=5;i>=0;i--) q.addFirst("shot "+a[1]+i); break; }
   case "hp": log("hp "+mc.player.getHealth()+" dead "+mc.player.isDeadOrDying()+" screen "+(mc.screen==null?"-":mc.screen.getClass().getSimpleName())); break;
   case "lights": { int n=0,srvn=0; var P=mc.player.blockPosition(); for(var b:net.minecraft.core.BlockPos.betweenClosed(P.offset(-50,-20,-50),P.offset(50,20,50))) { if(mc.level.getBlockState(b).is(net.minecraft.world.level.block.Blocks.LIGHT)) n++; if(srv.getLevel(mc.level.dimension()).getBlockState(b).is(net.minecraft.world.level.block.Blocks.LIGHT)) srvn++; } log("lights client "+n+" server "+srvn); break; }
   case "keep": srv.execute(()->sv=null); wait=5; break;
   case "cars": { for(var v:WrapperWorld.getWrapperFor(mc.level).getEntitiesOfType(minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics.class)) log("client car "+v.definition.systemName+" "+v.position+" valid "+v.isValid); for(var v:WrapperWorld.getWrapperFor(srv.getLevel(mc.level.dimension())).getEntitiesOfType(minecrafttransportsimulator.entities.instances.EntityVehicleF_Physics.class)) log("server car "+v.definition.systemName+" "+v.position+" valid "+v.isValid); break; }
   case "plate": cv().text.replaceAll((k,v)->a[1]); wait=5; break;
   case "pos": { var v=cv(); log("pos "+v.position+" ang "+v.orientation.angles); break; }
   case "fps": log("fps "+mc.getFps()); break;
   case "shot": net.minecraft.client.Screenshot.grab(mc.gameDirectory,a[1]+".png",mc.getMainRenderTarget(),1,c->{}); wait=2; break;
   case "quit": mc.stop(); break; }
 } }
