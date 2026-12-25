"""Procedural car-body toolkit: lofted skins, CSG cutting, normal transfer.
Coordinates follow Immersive Vehicles: +Z forward, +Y up, +X = car's left. Units are metres."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import PchipInterpolator

MATS = {}
def mat(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    return m

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

class Loft:
    """Half body (x>=0). keys: name -> {z: value}; corners C0..C7 run from floor centre to roof centre."""
    def __init__(self, k):
        self.k = k
        self.f = {}
        for n, d in k['curves'].items():
            zs = sorted(d); q = PchipInterpolator(zs, [d[z] for z in zs], extrapolate=True); g = np.linspace(zs[0]-.3, zs[-1]+.3, 600)
            from scipy.ndimage import gaussian_filter1d; self.f[n] = PchipInterpolator(g, gaussian_filter1d(q(g), .045/(g[1]-g[0]), mode='nearest'), extrapolate=True)
        self.z0, self.z1 = k['zmin'], k['zmax']

    def corners(self, z, inset=0.0):
        g = lambda n: float(self.f[n](z)); i = inset
        c = [(0, g('yb') + i), (g('x1') - i, g('yb') + i), (g('x2') - i, g('y2') + i * .3), (g('x3') - i, g('y3')),
             (g('x4') - i, g('y4') - i * .8), (g('x5') - i, g('y5') - i), (g('x6') - i * .8, g('y6') - i), (0, g('y7') - i)]
        return [np.array(p, float) for p in c]

    def section(self, z, inset=0.0, seg=4, cor=4):
        c = self.corners(z, inset); n = len(c); rad = self.k['radius']; bul = self.k['bulge']
        cut = []                                     # rounded-corner trim distances
        for i in range(n):
            if i in (0, n - 1): cut.append(0.0); continue
            la = np.linalg.norm(c[i] - c[i-1]); lb = np.linalg.norm(c[i+1] - c[i])
            cut.append(min(rad[i], la * .42, lb * .42))
        pts, tag = [], []
        for i in range(n - 1):
            a, b = c[i], c[i+1]; d = b - a; L = np.linalg.norm(d) + 1e-9; u = d / L
            s, e = a + u * cut[i], b - u * cut[i+1]
            nrm = np.array([u[1], -u[0]])
            for j in range(seg + 1):
                t = j / seg
                pts.append(s + (e - s) * t + nrm * bul[i] * min(1, (L / .42) ** 1.5) * 4 * t * (1 - t)); tag.append(i)
            if i < n - 2:
                p0, p1, p2 = e, b, b + (c[i+2] - b) / (np.linalg.norm(c[i+2] - b) + 1e-9) * cut[i+1]
                for j in range(1, cor):
                    t = j / cor
                    pts.append((1-t)**2 * p0 + 2*t*(1-t) * p1 + t*t * p2); tag.append(i)
        return np.array(pts), tag

    def warp(self, x, y, z):
        w = self.k['warp']
        f = smooth(w['fz'], self.z1, z); r = smooth(-w['rz'], -self.z0, -z)
        z = z - f * (w['fsweep'] * np.abs(x) ** w.get('fpow', 2) + w['flean'] * (y - .15))
        z = z + r * (w['rsweep'] * np.abs(x) ** 2 + w['rlean'] * (y - .3))
        return x, y, z

    def mesh(self, name, material, inset=0.0, zr=None, ns=96, floor=None, seg=5, cor=4):
        z0, z1 = zr or (self.z0 + inset, self.z1 - inset)
        # denser stations toward the ends, where curvature is highest
        t = np.linspace(0, 1, ns); t = .75 * t + .25 * (0.5 - 0.5 * np.cos(np.pi * t))
        zs = z0 + (z1 - z0) * t; er = self.k.get('edge', .035); q = np.array([0, .12, .35, .65, 1.0]) * er
        zs = np.concatenate([z0 + q, zs[(zs > z0 + er * 1.15) & (zs < z1 - er * 1.15)], z1 - q[::-1]])      # rounded nose and tail edges
        bm = bmesh.new(); rings = []
        for z in zs:
            e = max(0, 1 - min(z - z0, z1 - z) / er); p, _ = self.section(z, inset + er * .9 * (1 - math.sqrt(1 - e * e)), seg, cor)
            if floor is not None: p[:, 1] = np.maximum(p[:, 1], floor)
            x, y, zz = self.warp(p[:, 0], p[:, 1], np.full(len(p), z))
            x = np.maximum(x, 0)
            rings.append([bm.verts.new((x[i], y[i], zz[i])) for i in range(len(p))])
        n = len(rings[0])
        for a, b in zip(rings[:-1], rings[1:]):
            for i in range(n - 1): bm.faces.new((a[i], a[i+1], b[i+1], b[i]))
        ends = {}
        for z, r0, flip in ((z0, rings[0], 1), (z1, rings[-1], 0)):          # end caps as strips, so they follow the sweep
            p, _ = self.section(z, inset + er * .9, seg, cor)
            if floor is not None: p[:, 1] = np.maximum(p[:, 1], floor)
            ym = (p[0, 1] + p[-1, 1]) / 2; last = r0; chain = []
            for k in (.25, .5, .75, .94):
                y = p[:, 1] + (ym - p[:, 1]) * k; X, Y, Z = self.warp(p[:, 0], y, np.full(len(p), z)); X = np.maximum(X, 0)
                new = [bm.verts.new((X[i], Y[i], Z[i])) for i in range(n)]
                for i in range(n - 1): bm.faces.new((last[i], last[i+1], new[i+1], new[i]))
                chain.append((new[0], new[n-1])); last = new
            bm.faces.new(last); ends[id(r0)] = chain
        for a, b in zip(rings[:-1], rings[1:]):                                 # x=0 wall, sharing every cap vertex
            ca, cb = ends.get(id(a), []), ends.get(id(b), [])
            bm.faces.new([a[0]] + [b[0]] + [c[0] for c in cb] + [c[1] for c in cb[::-1]] + [b[n-1], a[n-1]] + [c[1] for c in ca] + [c[0] for c in ca[::-1]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return to_obj(bm, name, material)

def to_obj(bm, name, material):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if material: me.materials.append(mat(material))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o

AX = {'x': (2, 1, 0), 'y': (0, 2, 1), 'z': (0, 1, 2)}   # (u, v, extrude axis)
def prism(name, poly, axis, a, b, material, bevel=0, top_shift=(0, 0), top_scale=1.0):
    """Polygon extruded along an axis from a to b. poly uses (z,y) for x, (x,z) for y, (x,y) for z."""
    u, v, w = AX[axis]; bm = bmesh.new(); r = []
    c = np.mean(np.array(poly, float), axis=0)
    for lvl, s, sc in ((a, (0, 0), 1), (b, top_shift, top_scale)):
        ring = []
        for p in poly:
            q = [0, 0, 0]; q[u] = c[0] + (p[0] - c[0]) * sc + s[0]; q[v] = c[1] + (p[1] - c[1]) * sc + s[1]; q[w] = lvl
            ring.append(bm.verts.new(q))
        r.append(ring)
    n = len(poly); bm.faces.new(r[0]); bm.faces.new(r[1][::-1])
    for i in range(n): bm.faces.new((r[0][i], r[0][(i+1) % n], r[1][(i+1) % n], r[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=.6)
    return to_obj(bm, name, material)

def box(name, c, s, material, bevel=.006, rot=(0, 0, 0), seg=2):
    from mathutils import Euler
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(s) * .45), segments=seg, affect='EDGES', profile=.6)
    e = Euler([math.radians(a) for a in rot]).to_matrix()
    for v in bm.verts: v.co = e @ v.co + Vector(c)
    return to_obj(bm, name, material)

def lathe(name, prof, axis, c, material, n=32, closed=False):
    """prof: [(radius, along)] revolved round an axis through c. material may be a list, one per profile segment."""
    bm = bmesh.new(); w = 'xyz'.index(axis); u, v = [(1, 2), (2, 0), (0, 1)][w]; rings = []
    for r, h in prof:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n; q = [0, 0, 0]
            q[u] = r * math.cos(a) + c[u]; q[v] = r * math.sin(a) + c[v]; q[w] = h + c[w]; ring.append(bm.verts.new(q))
        rings.append(ring)
    ml = material if isinstance(material, list) else None; names = []
    pairs = list(zip(rings[:-1], rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for si, (a, b) in enumerate(pairs):
        mi = 0
        if ml:
            nm = ml[min(si, len(ml)-1)]
            if nm not in names: names.append(nm)
            mi = names.index(nm)
        for i in range(n):
            f = bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])); f.material_index = mi
    if not closed:
        if prof[0][0] > 1e-4: bm.faces.new(rings[0][::-1])
        if prof[-1][0] > 1e-4: f = bm.faces.new(rings[-1]); f.material_index = mi
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = to_obj(bm, name, None if ml else material)
    for nm in names: o.data.materials.append(mat(nm))
    return o

def tube(name, pts, r, material, n=10):
    """Round tube through a list of 3-D points."""
    pts = [Vector(p) for p in pts]; bm = bmesh.new(); rings = []
    rr = r if isinstance(r, (list, tuple)) else [r] * len(pts); prev = None
    for i, p in enumerate(pts):
        t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        a = prev if prev else (Vector((0, 1, 0)) if abs(t.y) < .9 else Vector((1, 0, 0)))
        a = (a - t * a.dot(t)).normalized(); prev = a; b = t.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(2*math.pi*j/n) + b * math.sin(2*math.pi*j/n)) * rr[i]) for j in range(n)])
    for a, b in zip(rings[:-1], rings[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j+1) % n], b[(j+1) % n], b[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return to_obj(bm, name, material)

def curve_pts(ctrl, n=12):
    ctrl = np.array(ctrl, float); t = np.linspace(0, 1, len(ctrl))
    from scipy.interpolate import CubicSpline
    return CubicSpline(t, ctrl)(np.linspace(0, 1, n)).tolist()

def _vol(o):
    bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume(signed=True); n = sum(not e.is_manifold for e in bm.edges); bm.free(); return v, n
def boolean(a, b, op='DIFFERENCE', **k):
    """Exact boolean with a sanity check; retries with a tiny nudge of the cutter when the solver misbehaves."""
    v0, _ = _vol(a); vb, _ = _vol(b); src = a.data.copy(); keepb = b.data.copy(); best = None
    for t in range(9):
        if t:
            a.data = src.copy(); d = Vector((.00021*(t % 3 - 1), .00013*(1 + t//2)*(-1)**t, .00017*t))
            b.data = keepb.copy()
            for v in b.data.vertices: v.co += d
        if t >= 5:                                         # last resort: weld slivers first
            bm = bmesh.new(); bm.from_mesh(a.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5 * (t - 3)); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bm.to_mesh(a.data); bm.free()
        try: r = _boolean(a, b, op, solver='MANIFOLD' if t in (2, 4, 6, 8) else 'EXACT', **k)
        except Exception as e: print('bool', e); continue
        v1, nm = _vol(a); lost = v0 - v1
        if op == 'DIFFERENCE': ok = v1 > .02*v0 and -3e-4 <= lost <= abs(vb)*1.02 + 1e-5
        else: ok = 0 < v1 <= min(abs(vb), v0)*1.02 + 1e-6
        if ok and nm == 0: break
        score = (0 if ok else 1, nm)
        if best is None or score < best[0]: best = (score, a.data.copy())
    else:
        a.data = best[1]
        if best[0][0]: print('BOOLEAN FAILED', a.name, b.name, op, 'v0 %.4f v1 %.4f vb %.4f' % (v0, _vol(a)[0], vb), flush=True)
    b.data = keepb; return r
def _boolean(o, cutters, op='DIFFERENCE', solver='EXACT'):
    """Apply boolean with one or many cutters. Cutters are kept (delete with rm)."""
    for c in (cutters if isinstance(cutters, (list, tuple)) else [cutters]):
        if solver != 'EXACT':                              # this solver copies slot numbers, so give both meshes the same slots
            A, Bm = o.data.materials, c.data; names = [x.name for x in A]; mp = {}
            for i, x in enumerate(list(Bm.materials)):
                if x.name not in names: A.append(x); names.append(x.name)
                mp[i] = names.index(x.name)
            idx = [mp.get(p.material_index, 0) for p in Bm.polygons]; Bm.materials.clear()
            for x in A: Bm.materials.append(x)
            Bm.polygons.foreach_set('material_index', idx); Bm.update()
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = c; m.solver = solver
        m.material_mode = 'TRANSFER' if solver == 'EXACT' else m.material_mode
        dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
        o.modifiers.clear(); old = o.data; o.data = me; bpy.data.meshes.remove(old)
    return o

def dup(o, name):
    n = o.copy(); n.data = o.data.copy(); n.name = name; bpy.context.scene.collection.objects.link(n); return n
def rm(*os):
    for o in os:
        for q in (o if isinstance(o, (list, tuple)) else [o]): bpy.data.objects.remove(q, do_unlink=True)

def keep(o, fn):
    """Keep only faces for which fn(material_name, centre, normal) is true."""
    bm = bmesh.new(); bm.from_mesh(o.data); ms = [m.name for m in o.data.materials]
    bad = [f for f in bm.faces if not fn(ms[f.material_index] if ms else '', f.calc_center_median(), f.normal)]
    bmesh.ops.delete(bm, geom=bad, context='FACES'); bm.to_mesh(o.data); bm.free(); return o

def recolor(o, name):
    o.data.materials.clear(); o.data.materials.append(mat(name))
    for p in o.data.polygons: p.material_index = 0
    return o
def offset_n(o, d):
    """Move vertices along their normals."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    for v in bm.verts: v.co += v.normal * d
    bm.to_mesh(o.data); bm.free(); return o

def mirror(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    g = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))['geom']
    for e in g:
        if isinstance(e, bmesh.types.BMVert): e.co.x *= -1
    bmesh.ops.reverse_faces(bm, faces=[e for e in g if isinstance(e, bmesh.types.BMFace)])
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if abs(v.co.x) < 2e-4], dist=3e-4)
    bm.to_mesh(o.data); bm.free(); return o
def flip(o, name):
    n = dup(o, name); bm = bmesh.new(); bm.from_mesh(n.data)
    for v in bm.verts: v.co.x *= -1
    bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(n.data); bm.free(); return n

def join(objs, name):
    objs = [o for o in objs if o]; base = bpy.data.meshes.new(name); bm = bmesh.new(); mats = []
    for o in objs:
        t = bmesh.new(); t.from_mesh(o.data); idx = []
        for m in o.data.materials:
            if m.name not in mats: mats.append(m.name)
            idx.append(mats.index(m.name))
        for f in t.faces: f.material_index = idx[f.material_index] if idx else 0
        tmp = bpy.data.meshes.new('t'); t.to_mesh(tmp); t.free(); bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    bm.to_mesh(base); bm.free()
    for m in mats: base.materials.append(mat(m))
    o = bpy.data.objects.new(name, base); bpy.context.scene.collection.objects.link(o); rm(objs); return o

def finish(o, ref=None, angle=32, skin=()):
    """Weld, triangulate, auto-smooth, then copy clean normals from the uncut skin so CSG cuts leave no shading artefacts."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bad = [f for f in bm.faces if f.calc_area() < 1e-9]
    bmesh.ops.delete(bm, geom=bad, context='FACES')
    for f in bm.faces: f.smooth = True
    bm.to_mesh(o.data); bm.free(); me = o.data
    me.set_sharp_from_angle(angle=math.radians(angle))
    if ref and skin:
        r = ref.data; r.set_sharp_from_angle(angle=math.radians(40))
        for p in r.polygons: p.use_smooth = True
        r.calc_loop_triangles()
        co = np.zeros(len(r.vertices) * 3); r.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        cn = np.array([c.vector[:] for c in r.corner_normals])
        tris = [t.vertices[:] for t in r.loop_triangles]; tl = [t.loops[:] for t in r.loop_triangles]
        bvh = BVHTree.FromPolygons([Vector(c) for c in co], tris)
        out = [Vector(c.vector) for c in me.corner_normals]; sid = {i for i, m in enumerate(me.materials) if m.name in skin}
        from mathutils.interpolate import poly_3d_calc
        for p in me.polygons:
            if p.material_index not in sid: continue
            for li in p.loop_indices:
                q = me.vertices[me.loops[li].vertex_index].co; q = q + (p.center - q) * .03
                s = -1 if q.x < 0 else 1; h = bvh.find_nearest(Vector((q.x * s, q.y, q.z)))
                if h[0] is None or h[3] > .02: continue
                w = poly_3d_calc([Vector(co[i]) for i in tris[h[2]]], h[0]); nn = sum((Vector(cn[l]) * k for l, k in zip(tl[h[2]], w)), Vector())
                nn.x *= s
                if nn.length > 1e-6 and nn.dot(p.normal) > .3: out[li] = nn.normalized()
        me.normals_split_custom_set(out)
    return o
