"""Fast untextured cockpit preview from the driver's real eye point. precab.py <car> <out> [yaw,pitch ...]"""
import sys, importlib, time
from carbuild import *; from cabin import EYE
COL = dict(paint=(.7,.2,.01),glass=(.02,.02,.03),lens=(.8,.8,.9),carbon=(.035,.035,.04),gloss=(.012,.012,.014),trim=(.03,.03,.032),jamb=(.03,.03,.03),interior=(.05,.05,.052),leather=(.06,.055,.052),leather2=(.36,.20,.10),suede=(.045,.045,.05),quilt=(.09,.08,.075),quilt2=(.40,.23,.12),
 accent=(.65,.16,.01),chrome=(.6,.6,.62),metal=(.36,.37,.39),stitch=(.6,.3,.1),glow=(.4,.9,1),dark=(.008,.008,.008),mesh=(.02,.02,.02),carpet=(.03,.03,.033),ribs=(.2,.2,.21),button=(.05,.05,.055),red=(.6,.02,.02),cage=(.5,.5,.52),mirrorin=(.4,.5,.6),mirror=(.4,.5,.6))
def main():
    t0 = time.time(); n, out = sys.argv[1:3]; V = [tuple(float(q) for q in a.split(',')) for a in sys.argv[3:]] or [(0,12)]; C = importlib.import_module('car_'+n).CAR
    if n != 'corvus': COL['leather2'] = COL['leather']
    parts = build(C); tot = {}
    for name, o, mode in parts:
        tot[name] = tot.get(name,0)+sum(len(p.vertices)-2 for p in o.data.polygons)*(1 if mode == 'one' else 2)
        if mode != 'one': mirror(o)
        if 'glass' in name or 'lens' in name: o.hide_render = True
    print('TRIS', sum(tot.values()), tot)
    for m in bpy.data.materials:
        c = COL.get(m.name.split('.')[0], (1,0,1)) if m.name.split('.')[0] in COL else (.1,.1,.1); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*c,1); b.inputs['Roughness'].default_value = .45
        if m.name == 'glow': b.inputs['Emission Color'].default_value = (*c,1); b.inputs['Emission Strength'].default_value = 1.5
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 10; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 3; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 1.6
    w = bpy.data.worlds.new('w'); sc.world = w; next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (.7,.8,1,1)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = 14.46; c.clip_start = .02; sc.render.resolution_x, sc.render.resolution_y = 1100, 620
    l = bpy.data.lights.new('l','POINT'); l.energy = 5; l.shadow_soft_size = .15; lo = bpy.data.objects.new('l', l); lo.location = (.1,1.0,-.05); sc.collection.objects.link(lo)
    for i, v in enumerate(V):
        yaw, pit = map(math.radians, v[:2]); e = Vector(v[2:5]) if len(v) > 4 else EYE; d = Vector((-math.sin(yaw)*math.cos(pit), -math.sin(pit), math.cos(yaw)*math.cos(pit))); z = -d; x = Vector((0,1,0)).cross(z).normalized(); y = z.cross(x); co.matrix_world = Matrix.Translation(e) @ Matrix((x,y,z)).transposed().to_4x4()
        sc.render.filepath = f'{out}_{i}.png'; bpy.ops.render.render(write_still=True)
    print('time', time.time()-t0)
from mathutils import Matrix
main()
