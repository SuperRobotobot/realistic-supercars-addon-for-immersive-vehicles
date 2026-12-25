"""UV unwrap -> rasterise position/normal -> bake AO -> shade materials -> write OBJ + PNG."""
from carlib import *
import os
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'apexsc')
DENS = dict(leather2=.75, suede=.6, quilt=1.05, quilt2=1.05, stitch=1.6, metal=.7, carpet=.32, ribs=.9, button=1.2, cage=.35, mirrorin=1.1, glow=.2, paint=1, glass=.45, lens=.6, carbon=.7, gloss=.55, trim=.55, mesh=.6, dark=.3, well=.22, jamb=.35, interior=.35, leather=.65, accent=.7, soot=.3, rimin=.45, tyre=.75)

def flatten(parts):
    """Join everything into one mesh; remember the source object of every face."""
    groups = {}
    for name, o, mode in parts: groups.setdefault((name, mode), []).append(o)
    keys, objs = [], []
    for k, os_ in groups.items():
        o = join(os_, 'g_' + k[0]) if len(os_) > 1 else os_[0]
        nn = [Vector(c.vector) for c in o.data.corner_normals]
        a = o.data.attributes.new('oid', 'INT', 'FACE'); a.data.foreach_set('value', [len(keys)] * len(o.data.polygons)); keys.append(k); objs.append(o)
    return keys, objs

def raw(o):
    """Pull arrays: tri verts, custom normals, materials."""
    me = o.data; n = len(me.polygons)
    co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    vi = np.empty(n*3, int); me.loops.foreach_get('vertex_index', vi)
    nr = np.array([c.vector[:] for c in me.corner_normals]); mi = np.empty(n, int); me.polygons.foreach_get('material_index', mi)
    return co[vi].reshape(n,3,3), nr.reshape(n,3,3), np.array([me.materials[i].name.split('.')[0] for i in mi])

def unwrap(tris, mats, margin):
    """Smart-project then repack with per-material texel density."""
    me = bpy.data.meshes.new('uv'); v = tris.reshape(-1,3); q = np.round(v, 5); u, inv = np.unique(q, axis=0, return_inverse=True)
    f = inv.reshape(-1,3); me.vertices.add(len(u)); me.vertices.foreach_set('co', u.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3)); me.polygons.foreach_set('loop_total', np.full(len(f), 3))
    me.update(calc_edges=True); me.uv_layers.new(name='UV'); o = bpy.data.objects.new('uv', me); bpy.context.scene.collection.objects.link(o)
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.3, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(f.size*2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1,3,2)
    uv = uv * np.array([DENS.get(m, .6) for m in mats])[:,None,None]; me.uv_layers[0].data.foreach_set('uv', uv.ravel())
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=margin, shape_method='AABB')
    bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(f.size*2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv)
    return o, uv.reshape(-1,3,2).astype(float)

def raster(uv, attrs, size):
    """Barycentric interpolation of per-corner attributes (n,3,k) into a size x size map."""
    k = attrs.shape[2]; img = np.zeros((size,size,k), 'f'); idx = np.full((size,size), -1, int); p = uv*size
    for t in range(len(uv)):
        a, b, c = p[t]; x0, y0 = np.floor(p[t].min(0)-.5).astype(int); x1, y1 = np.ceil(p[t].max(0)+.5).astype(int)
        x0, y0 = max(x0,0), max(y0,0); x1, y1 = min(x1,size), min(y1,size)
        if x1 <= x0 or y1 <= y0: continue
        d = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0,x1)+.5, np.arange(y0,y1)+.5)
        w0 = ((b[1]-c[1])*(X-c[0]) + (c[0]-b[0])*(Y-c[1]))/d; w1 = ((c[1]-a[1])*(X-c[0]) + (a[0]-c[0])*(Y-c[1]))/d; w2 = 1-w0-w1
        m = (w0 >= -.02) & (w1 >= -.02) & (w2 >= -.02)
        if not m.any(): continue
        img[y0:y1,x0:x1][m] = w0[m][:,None]*attrs[t,0] + w1[m][:,None]*attrs[t,1] + w2[m][:,None]*attrs[t,2]; idx[y0:y1,x0:x1][m] = t
    return img, idx

def bake_ao(o, uvobj_uv, occl, size, samples, dist):
    """Bake cosine-weighted AO with Cycles into an image."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = dist
    im = bpy.data.images.new('ao', size, size, float_buffer=True); o.data.uv_layers[0].data.foreach_set('uv', uvobj_uv.astype('f').ravel())
    m = bpy.data.materials.new('bake'); o.data.materials.clear(); o.data.materials.append(m); n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; n.select = True
    for x in bpy.data.objects: x.select_set(False); x.hide_render = x is not o and x not in occl
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', margin=0)
    a = np.empty(size*size*4, 'f'); im.pixels.foreach_get(a); return a.reshape(size,size,4)[:,:,0]

# ---------------- shading ----------------
nrmz = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
def env(R):
    """Synthetic studio-sky environment."""
    e = R[...,1]; sky = np.array([.42,.58,.90])*np.clip(.72-.38*e,0,1)[...,None] + np.array([1,.97,.92])*np.exp(-(e/.14)**2)[...,None]*.75
    g = np.array([.10,.095,.09])*(1+.8*np.clip(e+1,0,1))[...,None]; t = smooth(-.035,.035,e)[...,None]; c = sky*t + g*(1-t)
    az = np.arctan2(R[...,0], R[...,2]); box_ = smooth(.42,.50,e)*(1-smooth(.68,.76,e))*(.6+.4*np.cos(az*2)); sun = np.exp(-((1-(R*nrmz(np.array([.45,.80,.40]))).sum(-1))/.012))
    return c + box_[...,None]*1.3 + sun[...,None]*2.5
def seg_dist(p, poly):
    d = np.full(p.shape[:-1], 9., 'f')
    for a, b in zip(poly[:-1], poly[1:]):
        a, b = np.array(a,float), np.array(b,float); t = np.clip(((p-a)@(b-a))/((b-a)@(b-a)+1e-12),0,1); d = np.minimum(d, np.linalg.norm(p-(a+t[...,None]*(b-a)), axis=-1))
    return d
def inside(p, poly):
    x, y = p[...,0], p[...,1]; r = np.zeros(x.shape, bool); n = len(poly)
    for i in range(n):
        (x1,y1),(x2,y2) = poly[i], poly[(i+1)%n]
        if y1 == y2: continue
        r ^= ((y1>y) != (y2>y)) & (x < (x2-x1)*(y-y1)/(y2-y1)+x1)
    return r
def h3(P, s): q = np.floor(P*s); v = np.sin(q@np.array([127.1,311.7,74.7]))*43758.5453; return v-np.floor(v)
def uvw(P, N):
    a = np.abs(N); k = a.argmax(-1); return np.where((k==0)[...,None], P[...,[2,1]], np.where((k==1)[...,None], P[...,[0,2]], P[...,[0,1]]))
SOLID = dict(glow=((.50,.53,.56),.2), button=((.075,.077,.082),.25), cage=((.42,.43,.44),.35), gloss=((.018,.018,.020),.55), trim=((.030,.030,.032),.12), dark=((.012,.012,.013),0), well=((.020,.020,.021),0), jamb=((.030,.030,.032),.08), interior=((.074,.072,.075),0), chrome=((.42,.43,.45),1.1),
 led=((.62,.66,.70),.35), lampglass=((.55,.62,.70),.8), lampdark=((.022,.023,.026),.4), tailred=((.36,.010,.012),.5), plate=((.72,.73,.74),.05), mirror=((.30,.36,.42),1.0), red=((.55,.02,.02),.2), soot=((.010,.009,.009),0),
 rimlip=((.55,.56,.58),.8), rimin=((.055,.056,.060),.25), disc=((.30,.30,.31),.6), alloy=((.33,.335,.345),.45), heat=((.30,.21,.15),.6))
DEFAULT_LINES = dict(side=[[(1.70,.13),(1.745,.40),(1.86,.60)], [(-1.84,.36),(-1.93,.66),(-1.97,.92)], [(.86,.215),(-.50,.215)]],
 top=[[(0,1.985),(.33,1.955),(.42,1.86),(.545,1.36),(.62,.985)], [(.47,-.60),(.475,-1.86),(0,-1.93)], [(.455,.155),(.445,-.60)]])
AMBER = ((.62,.20,.010),.4); SOLID['amber'] = AMBER
def shade(M, P, N, ao, col, C):
    """M: material name map; P/N: position/normal (half-space, metres). col: dict paint, tone2, accent, rim, caliper."""
    if C.get('cabin'):
        z0, z1 = C['cabin']; cab = (P[...,2] > z0-.02) & (P[...,2] < z1+.02) & (P[...,1] > .16) & np.isin(M, ('interior','leather','leather2','suede','quilt','quilt2','stitch','metal','carpet','ribs','button','cage','mirrorin','glow','gloss','dark','accent','trim','jamb','mirror','screen','carbon','chrome','red')) & (np.abs(P[...,0]) < .86)
        ao = np.where(cab, .56+.44*ao, ao)
    H, W = ao.shape; out = np.zeros((H,W,3),'f'); alpha = np.ones((H,W),'f')
    view = nrmz(np.stack([P[...,0]*1.1+N[...,0]*1.3, .55+.25*np.abs(N[...,1]), P[...,2]*.45+N[...,2]*1.6], -1)); nv = np.clip((N*view).sum(-1),.02,1)
    R = 2*(N*view).sum(-1)[...,None]*N-view; E = env(R); F = (.045+.955*(1-nv)**5)
    dif = (.42+.38*np.clip(N[...,1],-.4,1)+.20*np.clip((N*nrmz(np.array([.5,.6,.6]))).sum(-1),0,1)); lit = dif*(.18+.82*ao**1.15); spec_ao = smooth(.12,.75,ao)
    T = uvw(P,N)
    def put(m, c, refl=0, a=None):
        out[m] = (np.broadcast_to(c, out.shape)[m]*lit[m][:,None]*1.12 + E[m]*(refl*(.10+.9*F[m]*1.2)*spec_ao[m])[:,None])
        if a is not None: alpha[m] = a[m] if isinstance(a, np.ndarray) else a
    for name in np.unique(M[M != '']):
        m = M == name
        if name == 'paint':
            c = np.broadcast_to(np.array(col['paint'],'f'), out.shape).copy()
            if C.get('tone2_side') and 'tone2' in col:
                s = inside(P[...,[2,1]], C['tone2_side']) | ((P[...,0] < .055) & (P[...,1] > .5) & (N[...,1] > .25)); c[s] = col['tone2']
            if col.get('stripe') is not None:
                x = P[...,0]; s = (N[...,1] > .2) & (P[...,1] > .45) & (((x > .06) & (x < .20)) | ((x > .225) & (x < .24))); c[s] = col['stripe']
            fl = h3(P, 900); c = c*(1+.16*(fl-.5))[...,None] + (fl > .985)[...,None]*.05*(c+.1)        # metallic flake
            c = c*(1.06-.34*(1-nv)[...,None])
            if C.get('door'):
                L = C.get('lines', DEFAULT_LINES); g = np.ones((H,W),'f')
                sd = np.minimum.reduce([seg_dist(P[...,[2,1]], q) for q in L['side']] + [seg_dist(P[...,[2,1]], C['door']+C['door'][:1])]); w = np.abs(N[...,0]) > .45
                tp = np.minimum.reduce([seg_dist(P[...,[0,2]], q) for q in L['top']]); d = np.where(w, sd, np.where(N[...,1] > .4, tp, 9.))
                hz, hy = C.get('handle', (-.34,.66)); q = np.maximum(np.abs(P[...,2]-hz)-.055, np.abs(P[...,1]-hy-(P[...,2]-hz)*.1)-.011); d = np.where(w, np.minimum(d, np.abs(q)), d)
                g = (.12+.88*smooth(.0010,.0036,d))*(.80+.20*smooth(.003,.022,d)); lt = np.exp(-((d-.0055)/.0016)**2)*.10
                put(m, c, .62); out[m] = out[m]*g[m][:,None] + lt[m][:,None]
            else: put(m, c, .62)
        elif name == 'carbon':
            s = 1/.012; u, v = T[...,0]*s, T[...,1]*s; k = (np.floor(u)+np.floor(v)*1) % 4 < 2; q = np.where(k, np.abs((u%1)-.5), np.abs((v%1)-.5))
            c = np.where(k, .050, .022)*(1.25-1.1*q); put(m, c[...,None]*np.array([1,1.01,1.04]), .55)
        elif name == 'mesh':
            s = 1/.026; u, v = T[...,0]*s, T[...,1]*s*1.1547; u = u+.5*(np.floor(v)%2); d = np.maximum(np.abs(u%1-.5), np.abs(v%1-.5)*1.05); put(m, np.where(d > .36, .060, .006)[...,None]*np.ones(3), .0)
        elif name in ('leather','accent'):
            n = h3(P, 260)*.5+h3(P, 520)*.5; c = np.array(col['accent'] if name == 'accent' else (.088,.081,.079)); put(m, c*(.86+.28*n)[...,None], .10)
        elif name in ('leather2','suede'):
            n = h3(P, 260)*.5+h3(P, 520)*.5 if name == 'leather2' else h3(P, 700); put(m, (np.array(col.get('hide2', (.075,.070,.068)) if name == 'leather2' else col.get('suede', (.070,.071,.077)))*(.88+.24*n)[...,None]), .10 if name == 'leather2' else 0)
        elif name in ('quilt','quilt2'):                                                # padded cells, sunken seams, contrast thread
            u, v = T[...,0], T[...,1]; base = np.array((.100,.093,.091) if name == 'quilt' else col.get('hide2', (.09,.085,.08)), 'f')
            if name == 'quilt': s = .034; q = np.stack([u, v/1.7320508], -1)/s; f0 = q-np.round(q); f1 = q-.5-np.round(q-.5); k = np.array([1,1.7320508]); hx = lambda f: np.maximum(np.abs(f[...,0]), np.abs(f[...,0])*.5+np.abs(f[...,1])*1.7320508*.8660254); d = (.5-np.minimum(hx(f0), hx(f1)))*s; run = np.arctan2(f0[...,1]*1.732, f0[...,0])*5.5
            else: s = .040; a_, b_ = (u+v)/s, (u-v)/s; da, db = np.abs(a_-np.round(a_)), np.abs(b_-np.round(b_)); d = np.minimum(da, db)*s/1.41; run = np.where(da < db, b_, a_)*6
            c = base*(.42+.72*smooth(0,.0075,d))[...,None]*(.92+.16*h3(P,300))[...,None]; th = (d < .0014) & ((run % 1) < .62); c = np.where(th[...,None], np.array(col.get('thread', tuple(np.clip(np.array(col['accent'])*1.25,0,.9)))), c); put(m, c, .10)
        elif name == 'stitch':
            r = (P[...,0]*.9+P[...,1]*.5+P[...,2])/.0085; c = np.where(((r % 1) < .64)[...,None], np.array(col.get('thread', tuple(np.clip(np.array(col['accent'])*1.25,0,.9)))), np.array((.022,.021,.021))); put(m, c, 0)
        elif name == 'metal':
            n = h3(P*np.array([1,1,.02]), 900); put(m, (np.array((.235,.240,.250))*(.86+.28*n)[...,None]), .75)
        elif name == 'carpet': n = h3(P, 420)*.6+h3(P, 160)*.4; put(m, (np.array(col.get('floor', (.050,.049,.052)))*(.62+.76*n)[...,None]), 0)
        elif name == 'ribs': r = (P[...,2]/.014) % 1; put(m, np.where(r < .55, .22, .045)[...,None]*np.array([1,1.01,1.04]), .35)
        elif name == 'mirrorin':                                                        # painted view through the rear window
            x, y0_ = P[...,0]/.098, (P[...,1]-C['interior']['mir'][0])/.0245; c = np.where(y0_[...,None] > .05, np.array([.20,.36,.62])*(1.35-.45*y0_)[...,None], np.array([.085,.135,.050])*(1.1+.4*y0_)[...,None]); hill = (y0_ > .05) & (y0_ < .20+.12*np.sin(x*7)+.07*np.sin(x*17)); c[hill] = (.050,.085,.045); road = (y0_ < .05) & (np.abs(x+.05) < .10+.42*(.05-y0_)); c[road] = (.095,.095,.10)
            fr = np.maximum(np.abs(x)/.80, np.abs(y0_-.06)/.70) > 1; c[fr] = (.020,.020,.022); hr = (((np.abs(x)-.50)/.16)**2+((y0_+.62)/.42)**2) < 1; c[hr] = (.028,.027,.028); out[m] = c[m]*1.1
        elif name == 'tyre':
            r = np.hypot(P[...,1],P[...,2]); a = np.arctan2(P[...,1],P[...,2]); c = np.full((H,W),.026,'f'); t = r > .325; x = P[...,0]
            br = ((a*22/np.pi + np.abs(x)*9) % 1); c = np.where(t & (br < .10) & (np.abs(x) > .028), .008, np.where(t, .032+.010*h3(P,150), c)); c = np.where(r < .322, c*(1+.35*np.sin(r*900)*(r > .305)), c)
            ring = (np.abs(r-.292) < .0012)|(np.abs(r-.276) < .001); c = np.where(ring & ~t, .055, c); tx = (np.abs(r-.300) < .006) & (np.abs(((a+.3)%np.pi)-.45) < .30) & (((a*38)%1) < .62); c = np.where(tx, .22, c); put(m, c[...,None]*np.ones(3), .05)
        elif name == 'disc':
            r = np.hypot(P[...,1],P[...,2]); a = np.arctan2(P[...,1],P[...,2]); c = .26+.05*np.sin(r*2600); k = 24/(2*np.pi); u = ((a+r*4)*k)%1; hole = np.hypot((u-.5)*r/k, ((r-.09)%.030)-.015) < .0038; put(m, np.where(hole,.02,c)[...,None]*np.array([1,.99,.97]), .5)
        elif name == 'rim': put(m, np.array(col['rim']), .85)
        elif name == 'caliper': put(m, np.array(col['caliper']), .5)
        elif name == 'screen':
            u, v = P[...,0], P[...,1]; c = np.zeros((H,W,3),'f')+np.array([.012,.020,.032]); g = (np.abs((u*42)%1-.5) > .46)|(np.abs((v*60)%1-.5) > .45); c[g] = (.03,.10,.16)
            rd = np.abs(u-.022*np.sin(v*70)) < .003; c[rd] = (.05,.55,.95); put(m, c, .25); out[m] += c[m]*1.6
        elif name == 'glass':
            inn = ((P-np.array([0,.75,.0]))*N).sum(-1) < 0; put(m, np.array([.010,.013,.016]), 1.0, np.where(inn, .16, np.clip(.50+.55*F+.12*E.mean(-1)*.5,0,.92))); q = m & inn; out[q] = (.012,.016,.018)
        elif name == 'lens': put(m, np.array([.40,.44,.48]), 1.1, np.clip(.10+.8*F+.10*E.mean(-1),0,.7))
        else: c, r = SOLID[name]; put(m, np.array(c), r)
    a = .055; o = np.clip(out,0,None); o = np.where(o > .75, .75+(1-np.exp(-(o-.75)*2.2))*.25, o); o = np.where(o <= .0031308, 12.92*o, (1+a)*np.power(np.maximum(o,1e-6),1/2.4)-a)
    return np.clip(o,0,1), alpha

def write_obj(path, keys, oid, tris, nrm, uv, scale):
    """One OBJ object per animated piece; sym/pair pieces are mirrored and share UVs."""
    os.makedirs(os.path.dirname(path), exist_ok=True); F = {}
    for i, (name, mode) in enumerate(keys):
        s = oid == i; T, N, U = tris[s]*scale, nrm[s], uv[s]
        if mode == 'one': F.setdefault(name, []).append((T,N,U)); continue
        flipx = np.array([-1,1,1]); Mi = ((T*flipx)[:,::-1], (N*flipx)[:,::-1], U[:,::-1])
        if mode == 'sym': F.setdefault(name, []).extend([(T,N,U), Mi])
        else: F.setdefault(name.replace('_translucent','')+'_left'+('_translucent' if '_translucent' in name else ''), []).append((T,N,U)); F.setdefault(name.replace('_translucent','')+'_right'+('_translucent' if '_translucent' in name else ''), []).append(Mi)
    vb = tb = nb = 1; n = 0
    with open(path,'w') as f:
        for name, L in F.items():
            T, N, U = (np.concatenate([l[k] for l in L]) for k in range(3)); n += len(T); idx = []
            f.write(f'o {name}\n')
            for tag, A, fmt in (('v',T,'%.4f'),('vt',U,'%.5f'),('vn',N,'%.3f')):
                A = A.reshape(-1,A.shape[-1]); A = np.round(A, 5 if tag == 'vt' else 4 if tag == 'v' else 3); u, inv = np.unique(A, axis=0, return_inverse=True); idx.append(inv.reshape(-1,3))
                f.write(''.join(tag+' '+' '.join(fmt%x for x in r)+'\n' for r in u))
            f.write(''.join('f '+' '.join(f'{a+vb}/{b+tb}/{c+nb}' for a,b,c in zip(*r))+'\n' for r in zip(*idx)))
            vb += idx[0].max()+1; tb += idx[1].max()+1; nb += idx[2].max()+1
    return n, list(F)

def process(kind, name, parts, variants, C, size=2048, scale=1.1, samples=48, ground=True, dist=.8):
    for q in parts:
        if not len(q[1].data.polygons): print('EMPTY PIECE', name, q[0], flush=True)
    parts = [q for q in parts if len(q[1].data.polygons)]; keys, objs = flatten(parts); data = [raw(o) for o in objs]; oid = np.concatenate([np.full(len(d[0]), i, int) for i, d in enumerate(data)])
    tris, nrm, mats = (np.concatenate([d[k] for d in data]) for k in range(3))
    see = np.isin(mats, ('glass','lens')); uvo, uv = unwrap(tris, mats, .0022 if size > 1024 else .0015)
    # occluders: mirrored half plus ground; glass must not shadow the cabin
    for x in list(bpy.data.objects):
        if x is not uvo: bpy.data.objects.remove(x, do_unlink=True)
    keepf = ~see; bm = bmesh.new(); bm.from_mesh(uvo.data); occ = []
    modes = np.array([keys[i][1] != 'one' for i in oid]); mk = bpy.data.meshes.new('mir'); mt = (tris*np.array([-1,1,1]))[keepf & modes]
    if len(mt): mk.from_pydata(mt.reshape(-1,3).tolist(), [], np.arange(len(mt)*3).reshape(-1,3).tolist()); mo = bpy.data.objects.new('mir', mk); bpy.context.scene.collection.objects.link(mo); occ.append(mo)
    bm.free(); full_uv = uv.copy(); bk = bpy.data.meshes.new('bk'); tk = tris[keepf]; bk.from_pydata(tk.reshape(-1,3).tolist(), [], np.arange(len(tk)*3).reshape(-1,3).tolist()); bk.uv_layers.new(name='UV'); bo = bpy.data.objects.new('bk', bk); bpy.context.scene.collection.objects.link(bo)
    if ground: occ.append(lathe('gr', [(0,-.012),(6,-.012)], 'y', (0,0,0), 'g', 24))
    asz = size//2; ao = bake_ao(bo, uv[keepf], occ, asz, samples, dist)
    img, idx = raster(uv, np.concatenate([tris, nrm], 2), size); has = idx >= 0
    lo, li = raster(uv, tris[:,:,:1]*0, asz); hz = li >= 0; hz &= ~see[np.maximum(li,0)]
    ii = distance_transform_edt(~hz, return_distances=False, return_indices=True); ao = ao[ii[0],ii[1]]
    ao = np.asarray(Image.fromarray(gaussian_filter(ao,.6)).resize((size,size), Image.BILINEAR)); M = np.where(has, mats[np.maximum(idx,0)], ''); ao = np.where(np.isin(M,('glass','lens')), 1, ao)
    P, N = img[...,:3], nrmz(img[...,3:]); fd, fi = distance_transform_edt(~has, return_indices=True); tdir = os.path.join(OUT,'textures',kind); os.makedirs(tdir, exist_ok=True)
    for sub, col in variants.items():
        rgb, al = shade(M,P,N,ao,col,C); rgb, al = rgb[fi[0],fi[1]], al[fi[0],fi[1]]; al = np.where(fd > 8, 1, al)
        a = np.dstack([rgb,al]); Image.fromarray((a[::-1]*255+.5).astype('u1'), 'RGBA').save(os.path.join(tdir, name+sub+'.png'), optimize=False, compress_level=9)
    n, names = write_obj(os.path.join(OUT,'objmodels',kind,name+'.obj'), keys, oid, tris, nrm, uv, scale); print('WROTE', name, 'tris', n, 'uv-use %.2f' % has.mean(), names, flush=True)
