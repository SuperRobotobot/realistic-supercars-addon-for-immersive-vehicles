"""Renders the exported OBJ/PNG files the way Minecraft lights them. Used for icons and visual checks."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector, Matrix
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'apexsc')
def load(kind, model, tex, at=(0,0,0), roty=0, skip=(), only=None, xf={}, lit={}):
    vs, ts, ns, obs = [], [], [], {}
    for l in open(f'{A}/objmodels/{kind}/{model}.obj'):
        p = l.split()
        if p[0] == 'o': cur = obs.setdefault(p[1], [])
        elif p[0] == 'v': vs.append([float(x) for x in p[1:]])
        elif p[0] == 'vt': ts.append([float(x) for x in p[1:]])
        elif p[0] == 'vn': ns.append([float(x) for x in p[1:]])
        else: cur.append([[int(i)-1 for i in q.split('/')] for q in p[1:]])
    vs, ts, ns = map(np.array, (vs, ts, ns)); R = np.array(Matrix.Rotation(math.radians(roty), 3, 'Y')); im = bpy.data.images.load(f'{A}/textures/{kind}/{tex}.png', check_existing=True)
    for n, F in obs.items():
        if n in skip or (n.startswith('light_turn') and n not in lit) or (only and n not in only): continue
        F = np.array(F); V, N = vs[F[:,:,0]], ns[F[:,:,2]]
        if n in xf: c, M = xf[n]; M = np.array(M); V = (V-c)@M.T+c; N = N@M.T
        V = V@R.T+np.array(at); N = N@R.T
        me = bpy.data.meshes.new(n); me.from_pydata(V.reshape(-1,3).tolist(), [], np.arange(len(V)*3).reshape(-1,3).tolist()); me.uv_layers.new(name='UV').data.foreach_set('uv', ts[F[:,:,1]].astype('f').ravel())
        a = np.array([.2,1,-.7]); a = a/np.linalg.norm(a); b = np.array([-.2,1,.7]); b = b/np.linalg.norm(b)
        L = np.minimum(1, .4+.6*(np.maximum(N@a,0)+np.maximum(N@b,0))).reshape(-1); L = np.where(n in lit, 1, L)
        ca = me.color_attributes.new('L', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', np.stack([L,L,L,L*0+1],1).astype('f').ravel())
        m = bpy.data.materials.new(n); nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = 'Closest'; v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'L'
        x = nt.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); g = nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2
        nt.links.new(v.outputs[0], g.inputs[0]); nt.links.new(t.outputs[0], x.inputs[0]); nt.links.new(g.outputs[0], x.inputs[1]); nt.links.new(x.outputs[0], e.inputs[0]); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        if n in lit: e.inputs[0].default_value = (*lit[n],1); nt.links.remove(e.inputs[0].links[0]); e.inputs[1].default_value = 1.3
        geo = nt.nodes.new('ShaderNodeNewGeometry'); mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY_ADD'; al = t.outputs[1]          # back faces culled
        s = nt.nodes.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1; nt.links.new(geo.outputs['Backfacing'], s.inputs[1]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(s.outputs[0], mu.inputs[0]); nt.links.new(al, mu.inputs[1])
        nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); me.materials.append(m)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(n, me))
def shoot(path, views, res, lens=50, transparent=False, samples=8, ortho=None):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 24; sc.cycles.max_bounces = 0; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.19,.36,.75,1)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; c.lens = lens; c.clip_start = .02; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.film_transparent = transparent
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    if not transparent:
        me = bpy.data.meshes.new('g'); me.from_pydata([(-60,0,-60),(-60,0,60),(60,0,60),(60,0,-60)], [], [(0,1,2,3)]); m = bpy.data.materials.new('g'); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); nt = m.node_tree; e = nt.nodes.new('ShaderNodeEmission'); ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs[1].default_value = (.115,.115,.12,1); ck.inputs[2].default_value = (.10,.10,.105,1); ck.inputs[3].default_value = 1; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], ck.inputs[0]); nt.links.new(ck.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('g', me))
    for i, (p, t) in enumerate(views):
        p, t = Vector(p), Vector(t); z = (p-t).normalized(); x = Vector((0,1,0)).cross(z).normalized(); y = z.cross(x); co.matrix_world = Matrix.Translation(p) @ Matrix((x,y,z)).transposed().to_4x4()
        sc.render.filepath = f'{path}_{i}.png'; bpy.ops.render.render(write_still=True)
G = dict(tempesta=(.34,1.30,-1.40), strale=(.335,1.28,-1.32), corvus=(.355,1.36,-1.35)); ENG = dict(tempesta=('v12',.47,-1.10), strale=('v8',.47,-1.06), corvus=('w16',.50,-1.10)); SC = 1.1
def car(n, sub, rim='_black', seat='_orange', steer=0, skip=(), xf={}, lit={}):
    load('vehicles', n, n+sub, skip=skip, xf=xf, lit=lit); y, zf, zr = G[n]
    for z, x in ((zf,.83),(zr,.865)):
        for s in (1,-1): load('parts', 'wheel_'+n, f'wheel_{n}{rim}', (s*x*SC, y*SC, z*SC), (0 if s > 0 else 180)+(steer if z > 0 else 0))
    for s in (1,-1): load('parts', 'seat_sport', 'seat_sport'+seat, (s*.34*SC, .282*SC, -.10*SC))
    e, ey, ez = ENG[n]; load('parts', 'engine_'+e, 'engine_'+e, (0, ey*SC, ez*SC))
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); n, sub, out = sys.argv[1:4]; which = [int(i) for i in sys.argv[4].split(',')] if len(sys.argv) > 4 else [0,1,2,3]
    car(n, sub, *(sys.argv[5:7])); V = [((4.4,1.6,5.6),(0,.5,.1)),((-4.2,2.0,-5.6),(0,.5,-.1)),((9.0,.95,0),(0,.55,0)),((.374,1.08,-.26),(.36,.90,.6)),((2.2,1.3,3.9),(.5,.5,1.4)),((1.6,2.2,-3.6),(0,.8,-1.3)),((.2,.8,7.2),(0,.5,1)),((-.2,.9,-7.2),(0,.5,-1))]
    shoot(out, [V[i] for i in which], (900,540), 50 if which != [3] else 18)
    from PIL import Image
    im = [Image.open(f'{out}_{i}.png').convert('RGB') for i in range(len(which))]; r = -(-len(im)//2); Mo = Image.new('RGB', (1800 if len(im) > 1 else 900, 540*r))
    for i, m in enumerate(im): Mo.paste(m, ((i%2)*900, (i//2)*540))
    Mo.save(out+'.png')
