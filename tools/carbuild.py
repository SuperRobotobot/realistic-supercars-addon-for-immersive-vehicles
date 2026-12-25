"""Turns a car config into finished half-model pieces. Modes: 'sym' = mirrored into one object,
'pair' = mirrored into *_left/*_right objects, 'one' = used as is."""
from carlib import *
import random

class Surf:
    def __init__(s, o):
        me = o.data; s.b = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
    def top(s, x, z, d=0):
        h = s.b.ray_cast(Vector((max(x, .002), 3, z)), Vector((0, -1, 0)))
        return h[0].y + d if h[0] else 0.5
    def side(s, z, y, d=0):
        h = s.b.ray_cast(Vector((3, y, z)), Vector((-1, 0, 0)))
        return h[0].x + d if h[0] else 0.8
    def front(s, x, y, d=0, sg=1):
        h = s.b.ray_cast(Vector((max(x, .002), y, 5 * sg)), Vector((0, 0, -sg)))
        return h[0].z + d * sg if h[0] else 2.2 * sg

def build(C):
    reset(); L = Loft(C['shape']); P = []
    add = lambda name, o, mode='sym', skin=False, angle=32: P.append([name, o, mode, skin, angle])
    skin = L.mesh('skin', 'paint', ns=C.get('ns', 84)); ref = dup(skin, 'ref'); S = Surf(ref)
    # colour-split regions of the body (two-tone cars)
    B = dup(skin, 'body'); T = []                           # T = temporary cutters
    def cut(c, *tg):
        T.append(c)
        for t in tg: boolean(t, c)
    cz0, cz1 = C['cabin']
    cav = L.mesh('cav', 'interior', inset=.05, zr=(cz0, cz1), floor=.17, ns=48, seg=4, cor=3)
    C['cavS'] = Surf(cav)
    def skin_patch(name, prism_o, material, off=0, back=True, fil=lambda n: True):
        g = dup(skin, name); boolean(g, prism_o, 'INTERSECT'); keep(g, lambda m, c, n: m == 'paint' and fil(n))
        finish(g, ref, 30, ('paint',)); recolor(g, material)
        if off: offset_n(g, off)
        if back:                                            # add reversed copy: IV culls back faces
            r = dup(g, 'r'); bm = bmesh.new(); bm.from_mesh(r.data); bmesh.ops.reverse_faces(bm, faces=bm.faces)
            for v in bm.verts: v.co -= v.normal * -.004
            bm.to_mesh(r.data); bm.free(); g2 = join([g, r], name); return g2
        return g
    # --- doors
    dp = prism('dp', C['door'], 'x', .40, 1.4, 'jamb'); dp2 = prism('dp2', C['door'], 'x', .40, 1.4, 'jamb')
    offset_n(dp2, -.0035)
    door = dup(skin, 'door'); boolean(door, dp2, 'INTERSECT'); boolean(door, cav)
    wp = prism('wp', C['window'], 'x', .25, 1.4, 'trim'); boolean(door, wp)
    boolean(B, dp); boolean(B, cav); boolean(B, wp)
    T += [dp, dp2, wp]
    P.append(['door', door, 'pair', True, 32])
    add('glass_door_translucent', skin_patch('gd', wp, 'glass', -.012), 'pair')
    # --- windscreen
    ws = prism('ws', C['windscreen'], 'y', C.get('ws_y', .66), 1.5, 'trim'); boolean(B, ws); T.append(ws)
    wsd = dup(ws, 'wsd'); offset_n(wsd, .010); boolean(door, wsd); T.append(wsd)      # the door shell must not reach across the screen
    add('glass_front_translucent', skin_patch('gf', ws, 'glass', -.012, fil=lambda n: n.y > .1))
    for i, q in enumerate(C.get('quarter', [])):
        qp = prism('q', q, 'x', .25, 1.4, 'trim'); boolean(B, qp); T.append(qp)
        add(f'glass_quarter{i}_translucent', skin_patch('gq', qp, 'glass', -.010))
    # --- wheel wells
    for z, r, w0 in C['wells']:
        well = lathe('well', [(r, w0), (r, 1.5)], 'x', (0, C['axle_y'], z), 'well', 40); boolean(B, well); T.append(well)
    # --- pockets that follow the skin (lamps, inlays)
    ins = {}
    def inlay_cutter(poly, axis, a, b, depth, material):
        if depth not in ins: ins[depth] = L.mesh('ins', material, inset=depth, ns=60); T.append(ins[depth])
        p = prism('p', poly, axis, a, b, material); q = dup(p, 'q'); boolean(p, ins[depth]); recolor(p, material); return p, q
    for i, h in enumerate(C['headlights']):
        p, q = inlay_cutter(h['poly'], h.get('axis', 'y'), *h['range'], h.get('depth', .045), 'lampdark')
        boolean(B, p); T += [p, q]
        ax = h.get('axis', 'y')
        add(f'lens_head{i}_translucent', skin_patch('lh', q, 'lens', -.002, back=False, fil=lambda n: (n.y if ax == 'y' else n.z) > .02))
    for c in C['cuts']:                                     # generic intakes / vents
        k = prism('k', c['poly'], c['axis'], *c['range'], c.get('mat', 'mesh'), top_scale=c.get('taper', 1), top_shift=c.get('shift', (0, 0)))
        boolean(B, k)
        if c.get('door'): boolean(door, k)
        T.append(k)
    keep(B, lambda m, c, n: c.x > 1e-4 or abs(n.x) < .99)
    keep(door, lambda m, c, n: c.x > 1e-4)
    P.insert(0, ['body', B, 'sym', True, 32])
    C['extras'](C, S, add, L)
    rm([c for c in T if c.name in bpy.data.objects]); rm(cav)
    out = []
    for name, o, mode, sk, ang in P:
        finish(o, ref if sk else None, ang, ('paint',) if sk else ())
        out.append((name, o, mode))
    rm(skin); C['ref'] = ref; ref.hide_render = True
    return out

# ---------- reusable detail pieces ----------
from cabin import interior

def side_mirror(add, S, z, y, reach=.17, m='paint'):
    x = S.side(z, y); X = x + reach
    add('door', tube('st', [(x-.02, y-.01, z), (x+reach*.45, y+.02, z-.02), (X-.02, y+.035, z-.03)], [.016, .013, .013], 'carbon', 8), 'pair')
    h = box('mh', (X+.035, y+.055, z-.03), (.17, .095, .10), m, .032, (0, 10, 4), 3)
    for v in h.data.vertices:
        f = (v.co.z - (z-.03)) / .05
        if f > 0: v.co.y = (y+.055) + (v.co.y - (y+.055)) * (1 - .45*f); v.co.x = X+.035 + (v.co.x - X-.035) * (1 - .25*f)
    add('door', h, 'pair'); add('door', box('mg', (X+.044, y+.053, z-.082), (.145, .072, .006), 'mirror', .002, (0, 10, 4)), 'pair')

def exhaust(add, c, r, ln=.18, n=24, mats=('chrome', 'soot'), mode='sym', sides=None):
    add('body_exhaust', lathe('ex', [(r*.86, .0), (r, -.0), (r, ln*-1), (r*.9, -ln-.004), (r*.82, -ln+.004), (r*.80, -.03), (0, -.03)], 'z', c,
        [mats[0], mats[0], mats[0], mats[0], mats[1], mats[1]], sides or n), mode, angle=40)

def wing(poly, x0, x1, y, material='carbon', bend=0, n=10):
    """Aerofoil: poly is (z, y-offset); lofted across x with optional droop at the tips."""
    bm = bmesh.new(); R = []
    for i in range(n + 1):
        t = i / n; x = x0 + (x1 - x0) * t
        R.append([bm.verts.new((x, y + p[1] * (1 - .25*t*t) - bend * t**3, p[0] + .06 * bend * 10 * t * t)) for p in poly])
    for a, b in zip(R[:-1], R[1:]):
        for j in range(len(poly)): bm.faces.new((a[j], a[(j+1) % len(poly)], b[(j+1) % len(poly)], b[j]))
    bm.faces.new(R[-1]); 
    if x0 > 1e-4: bm.faces.new(R[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return to_obj(bm, 'wing', material)
def foil(z, chord=.30, th=.030, n=9, camber=.02):
    up, lo = [], []
    for i in range(n):
        t = (1 - math.cos(math.pi * i / (n-1))) / 2; h = th * 5 * (.2969*t**.5 - .126*t - .3516*t*t + .2843*t**3 - .1015*t**4)
        c = -camber * math.sin(math.pi * t) + .05 * t * chord
        up.append((z - chord * t, c + h)); lo.append((z - chord * t, c - h))
    return up + lo[-2:0:-1]
