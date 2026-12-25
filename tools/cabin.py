"""Detailed cockpits. Everything is laid out around the driver's eye, measured in game at (.34, .93, -.10) in model units.
Styles: 'jet' (Tempesta: hexagons, toggle switches), 'race' (Strale: stripped, roll cage), 'lux' (Corvus: two-tone, polished metal)."""
from carlib import *
from mathutils import Euler
EYE = Vector((.34, .932, -.10)); TILT = 18            # steering column rake, degrees
WHEEL = (-.170, -.285); CLUSTER = (-.030, -.062, 15); SCREEN = (-.050, -.090, 17, -13)   # (dy, dz[, tilt[, yaw]]) from the dash anchor; gen.py uses the same numbers

def place(o, c, tilt=0, yaw=0, roll=0):
    m = Euler((math.radians(tilt), math.radians(yaw), math.radians(roll))).to_matrix()
    for v in o.data.vertices: v.co = m @ v.co + Vector(c)
    return o
def half(o):
    """Cut at the car's centre line, so mirrored halves meet without a groove."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces), plane_co=(0,0,0), plane_no=(1,0,0), clear_inner=True); bm.to_mesh(o.data); bm.free(); return o
def loft(name, secs, m, caps=True, mats=None):
    """Skin a list of equal-length closed sections (3-D points). mats: one material per section edge."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in s] for s in secs]; n = len(R[0]); names = []
    for a, b in zip(R[:-1], R[1:]):
        for i in range(n):
            f = bm.faces.new((a[i], a[(i+1)%n], b[(i+1)%n], b[i]))
            if mats:
                q = mats[i]; names.append(q) if q not in names else None; f.material_index = names.index(q)
    if caps: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = to_obj(bm, name, None if mats else m)
    for q in names: o.data.materials.append(mat(q))
    return o
def rrect(w, h, r, n=3):
    P = []
    for cx, cy, a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        P += [(cx+r*math.cos(math.radians(a0+90*i/n)), cy+r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
    return P
def plate(name, w, h, r, d, m, c, tilt=0, yaw=0, bev=.002, n=3): return place(prism(name, rrect(w,h,r,n), 'z', -d/2, d/2, m, bev), c, tilt, yaw)
def ring(name, outer, inner, d, m, c, tilt=0, yaw=0):
    """Frame between two equal-length outlines."""
    S = []
    for P, z in ((outer,d/2),(outer,-d/2),(inner,-d/2),(inner,d/2)): S.append([(x,y,z) for x,y in P])
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in s] for s in S]; k = len(R[0])
    for a in range(4):
        for i in range(k): bm.faces.new((R[a][i], R[a][(i+1)%k], R[(a+1)%4][(i+1)%k], R[(a+1)%4][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return place(to_obj(bm, name, m), c, tilt, yaw)
hexa = lambda r, sx=1, a0=0: [(r*sx*math.cos(math.radians(a0+60*i)), r*math.sin(math.radians(a0+60*i))) for i in range(6)]
circ = lambda r, n=18: [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]

def knob(c, r, h, m='metal', cap='trim', n=16):
    """Knurled rotary knob on a horizontal panel."""
    return lathe('knob', [(r*1.18,0),(r*1.18,.002),(r,.003),(r*.94,h),(r*.80,h+.0015),(.0,h+.001)], 'y', c, [m,m,m,m,cap], n)
def toggle(c, up=1, m='metal'):
    """Aircraft toggle switch with guard bars."""
    x, y, z = c; o = [lathe('tb', [(.0065,0),(.0065,.003),(.003,.0045)], 'y', c, m, 8), tube('tl', [(x,y+.003,z),(x,y+.021,z+.010*up)], [.0016,.0030], m, 6)]
    return join(o, 'tg')
def lever(style, c):
    x, y, z = c
    if style == 'jet':                                  # thumb-operated selector with a red trigger guard
        o = [prism('g', [(z-.045,y),(z+.040,y),(z+.026,y+.040),(z-.012,y+.050),(z-.045,y+.030)], 'x', x-.021, x+.021, 'trim', .006), prism('g2', [(z-.040,y+.032),(z-.010,y+.052),(z+.022,y+.042),(z+.016,y+.047),(z-.010,y+.058),(z-.044,y+.037)], 'x', x-.015, x+.015, 'accent', .002)]
        o += [box('p', (x+s*.030,y+.010,z), (.007,.022,.060), 'metal', .002) for s in (1,-1)]; return o
    if style == 'race':                                 # open metal gate with a ball-topped stick
        o = [plate('gate', .085, .100, .008, .004, 'metal', (x,y+.003,z), 90)] + [box('sl', (x+dx,y+.0056,z), (.007,.002,.074), 'dark', .0005) for dx in (-.022,0,.022)] + [box('sl', (x,y+.0056,z), (.050,.002,.007), 'dark', .0005)]
        return o + [tube('st', [(x,y,z),(x+.003,y+.055,z-.006),(x+.004,y+.098,z-.012)], [.0055,.0045,.0050], 'metal', 8), lathe('ball', [(.0,-.021),(.012,-.018),(.0205,-.004),(.0205,.005),(.013,.017),(.0,.021)], 'y', (x+.004,y+.113,z-.012), ['metal','gloss','gloss','gloss','gloss'], 14)]
    o = [plate('gp', .070, .105, .018, .005, 'metal', (x,y+.003,z), 90), lathe('gb', [(.022,0),(.019,.012),(.012,.020)], 'y', (x,y+.004,z), 'leather', 14)]      # polished T-lever in a leather boot
    return o + [tube('gs', [(x,y+.015,z),(x,y+.060,z-.008)], .006, 'chrome', 8), loft('gt', [[(x+a*.024*k, y+.070+b*.013*k, zz) for a, b in circ(1,10)] for zz, k in ((z-.036,.55),(z-.028,.95),(z+.004,1),(z+.022,.6))], 'leather2'), lathe('gc', [(.0105,0),(.0105,.002),(0,.003)], 'y', (x,y+.0815,z-.010), 'chrome', 12)]

def steering_wheel(c, style):
    R = .150; O = []; ln = {'jet':('leather','carbon','accent'),'race':('suede','carbon','accent'),'lux':('leather','metal','leather2')}[style]
    P = []; k = 40
    for i in range(k):
        a = 2*math.pi*i/k; x, y = R*1.06*math.cos(a), R*math.sin(a); y = max(y, -R*.76); y = min(y, R*(.90 if style == 'jet' else 2)); P.append((x,y,0))
    r = [.0135+.0035*(abs(p[1]) < R*.42) + (.0015 if p[1] < -R*.7 else 0) for p in P]; P.append(P[0]); r.append(r[0])
    rim = tube('rim', P, r, ln[0], 10)
    bm = bmesh.new(); bm.from_mesh(rim.data); rim.data.materials.append(mat(ln[2]))                                       # colour marker at twelve o'clock, contrast grips on the luxury car
    for f in bm.faces:
        q = f.calc_center_median(); f.material_index = 1 if (q.y > R*.7 and abs(q.x) < .013) or (style == 'lux' and abs(q.y) < R*.44) else 0
    bm.to_mesh(rim.data); bm.free(); O.append(rim)
    hub = {'jet':[(q[0]*1.0,q[1]) for q in hexa(.047,1.15)], 'race':rrect(.105,.074,.018), 'lux':circ(.044,20)}[style]
    O.append(prism('hub', hub, 'z', -.026, .010, 'leather' if style != 'race' else 'trim', .007)); O.append(prism('bdg', [(x*.30,y*.30) for x, y in hub], 'z', -.0295, -.024, 'chrome', .0015))
    for s in (1,-1):                                    # spokes with button pods and paddles
        O.append(prism('sp', [(s*.036,.018),(s*.095,.026),(s*.148,.024),(s*.150,-.008),(s*.090,-.016),(s*.036,-.022)], 'z', -.010, .004, ln[1], .003))
        O.append(prism('pod', [(s*.058,.018),(s*.098,.022),(s*.102,-.008),(s*.060,-.014)], 'z', -.015, -.008, 'gloss', .002))
        for i, (bx, by) in enumerate(((.069,.009),(.069,-.004),(.088,.012),(.088,-.002))): O.append(box('b', (s*bx,by,-.0155), (.0125,.0085,.004), 'button' if (i or s < 0) else 'red', .0012, seg=1))
        O.append(prism('pd', [(s*.060,.030),(s*.112,.078),(s*.128,.070),(s*.122,.020),(s*.112,-.030),(s*.080,-.030)], 'z', .016, .020, 'carbon' if style != 'lux' else 'metal', .0015))
    if style == 'lux': O.append(prism('sp3', [(-.016,-.030),(.016,-.030),(.022,-.112),(-.022,-.112)], 'z', -.008, .004, 'metal', .003))
    else:
        for s in (1,-1): O.append(prism('sp3', [(s*.012,-.034),(s*.030,-.032),(s*.046,-.112),(s*.028,-.112)], 'z', -.007, .004, ln[1], .003))
    if style != 'lux': O.append(lathe('mode', [(.0115,.0),(.0115,-.010),(.009,-.012),(0,-.012)], 'z', (-.030,-.052,-.006), 'red', 14)); O.append(lathe('mode2', [(.0115,.0),(.0115,-.010),(.009,-.012),(0,-.012)], 'z', (.030,-.052,-.006), 'metal', 14))
    return place(join(O, 'steering_wheel'), c, TILT)

def vent(style, c, tilt=8):
    x, y, z = c
    if style == 'jet':
        o = [ring('v', hexa(.040,1.12), hexa(.032,1.12), .022, 'gloss', c, tilt), ring('v2', hexa(.0335,1.12), hexa(.0305,1.12), .024, 'accent', c, tilt), place(prism('vb', hexa(.034,1.12), 'z', .008, .010, 'dark'), c, tilt)]
        return o + [plate('f', 2*1.12*(.031-abs(i)*.009), .0025, .001, .016, 'trim', (x,y+i*.0115,z), tilt+14, bev=0, n=1) for i in (-2,-1,0,1,2)]
    if style == 'race':
        o = [lathe('v', [(.029,.012),(.029,-.008),(.034,-.012),(.038,-.008),(.038,.012)], 'z', c, ['dark','metal','metal','metal'], 20), lathe('vb', [(.030,.009),(0,.009)], 'z', c, 'dark', 16)]
        return o + [box('f', (x,y,z), (.056,.003,.012), 'trim', .001, (20,0,0), 1), box('f', (x,y,z), (.003,.056,.012), 'trim', .001, seg=1), lathe('vk', [(.007,-.004),(.006,-.010),(0,-.010)], 'z', c, 'accent', 10)]
    o = [ring('v', rrect(.128,.050,.012), rrect(.116,.038,.008), .022, 'chrome', c, tilt), plate('vb', .118, .040, .008, .002, 'dark', (x,y,z+.009), tilt, bev=0)]
    return o + [box('f', (x+i*.0145,y,z+.001), (.002,.038,.014), 'metal', 0, (tilt,18,0), 1) for i in range(-3,4)] + [box('f', (x,y,z-.003), (.112,.003,.012), 'metal', .001, (tilt,0,0), 1)]

def door_card(C, inx, add, st):
    """Sculpted panel that follows the inside of the door; moves with it."""
    D = C['door']; W = C['window']; belt = min(p[1] for p in W)-.022; y0 = min(p[1] for p in D)+.022
    def zr(y):
        X = [a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a, b in zip(D, D[1:]+D[:1]) if (a[1]-y)*(b[1]-y) < 0]; return min(X)+.035, max(X)-.035
    def patch(name, ya, yb, off, m, nu=18, nv=5, za=None, zb=None, lip=.02, pick=None):
        """ya/yb: lower/upper edge as functions of z. off(u,v): distance from the door skin."""
        bm = bmesh.new(); G = []; names = [m]
        for i in range(nu+1):
            r = []
            for j in range(nv+1):
                u, v = i/nu, j/nv; a, b = zr(np.clip((ya(0)+yb(0))/2, y0+.001, belt-.001)); a = za if za is not None else a; b = zb if zb is not None else b
                z = a+(b-a)*u; lo, hi = ya(z), yb(z); y = lo+(hi-lo)*v; q0, q1 = zr(min(max(y, y0), belt)); z = min(max(z, q0), q1); r.append(bm.verts.new((inx(z,y)-off(u,v), y, z)))
            G.append(r)
        for i in range(nu):
            for j in range(nv):
                f = bm.faces.new((G[i][j], G[i][j+1], G[i+1][j+1], G[i+1][j]))
                if pick:
                    q = pick((i+.5)/nu, (j+.5)/nv)
                    if q not in names: names.append(q)
                    f.material_index = names.index(q)
        bm.normal_update()
        if sum(f.normal.x for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        B = [G[i][0] for i in range(nu+1)]+[G[nu][j] for j in range(1,nv+1)]+[G[i][nv] for i in range(nu-1,-1,-1)]+[G[0][j] for j in range(nv-1,0,-1)]; K = [bm.verts.new((p.co.x+lip, p.co.y, p.co.z)) for p in B]; n = len(B); c = sum((p.co for p in B), Vector())/n
        for i in range(n):
            f = bm.faces.new((B[i], B[(i+1)%n], K[(i+1)%n], K[i])); f.normal_update(); d = (f.calc_center_median()-c); d.x = 0
            if f.normal.dot(d) < 0: f.normal_flip()
        o = to_obj(bm, name, names[0])
        for q in names[1:]: o.data.materials.append(mat(q))
        return o
    A = lambda o: add('door', o, 'pair'); mid = (y0+belt)/2; arm = lambda z: mid+.020+.045*smooth(-.1,.75,z)                                       # arm-rest line climbs towards the dash
    dome = lambda h, e=.12: (lambda u, v: .006+h*min(1, min(u,1-u)/.06)**.5*min(1, min(v,1-v)/e)**.5)
    lowm, upm = {'jet':('leather','suede'),'race':('carbon','trim'),'lux':('leather2','leather')}[st]
    A(patch('lo', lambda z: y0, lambda z: arm(z)-.028, dome(.012), lowm, 20, 6)); A(patch('up', lambda z: arm(z)+.030, lambda z: belt, dome(.016,.2), upm, 20, 5))
    A(patch('band', lambda z: arm(z)-.028, lambda z: arm(z)+.030, lambda u, v: .010, {'jet':'carbon','race':'carbon','lux':'metal'}[st], 20, 1))
    if st != 'race':                                    # quilted insert framed by piping
        m = 'quilt' if st == 'jet' else 'quilt2'; a, b = (-.34,.30) if st == 'jet' else (-.36,.44)
        A(patch('ins', lambda z: arm(z)+.052, lambda z: belt-.030, dome(.030,.3), m, 14, 4, a, b, .03))
        for k in (0,1): A(tube('pip', [(inx(z,y)-.024, y, z) for z in np.linspace(a,b,10) for y in [(arm(z)+.050) if k == 0 else belt-.028]], .0032, 'accent' if st == 'jet' else 'chrome', 6))
        S = []                                          # arm rest
        for z in np.linspace(-.40,.40,9):
            t = (z+.40)/.80; d = .070*min(1, (min(t,1-t)/.10)**.5+.12); x, y = inx(z, arm(z)), arm(z); S.append([(x+.01,y-.030,z),(x-d*.72,y-.026,z),(x-d,y-.010,z),(x-d,y+.006,z),(x-d*.88,y+.014,z),(x+.01,y+.016,z)])
        A(loft('arm', S, None, mats=['leather','leather','accent' if st == 'jet' else 'leather2','quilt' if st == 'jet' else 'leather2','quilt' if st == 'jet' else 'leather2','leather']))
        z = .30; y = arm(z)+.017; x = inx(z,y)-.034; A(plate('sw', .040, .105, .008, .006, 'gloss', (x,y,z), 90, 0))
        for i in range(4): A(box('wb', (x+(.009 if i%2 else -.009), y+.005, z+(.022 if i > 1 else -.012)), (.013,.006,.024), 'button', .0015, (8,0,0), 1))
        zc = .50; pts = [(zc-.10,.050),(zc-.075,.030),(zc,.026),(zc+.075,.030),(zc+.10,.050)] ; yh = arm(zc)+.075
        A(tube('pull', [(inx(q,yh)-(.072-d*1.05), yh+.10*(q-zc), q) for q, d in pts], .0075, 'metal' if st == 'jet' else 'chrome', 8))
        A(plate('hb', .016, .060, .006, .004, 'dark', (inx(zc,yh)-.018,yh,zc), 0, 90)); 
    else:                                               # race: woven pull strap, bare latch rod, exposed carbon
        yh = arm(.1)+.050; sec = lambda z, d, y: [(inx(z,y)-d,y-.014,z),(inx(z,y)-d-.003,y-.014,z),(inx(z,y)-d-.003,y+.014,z),(inx(z,y)-d,y+.014,z)]
        A(loft('strap', [sec(z,d,yh+.05*(z-.1)) for z, d in ((-.02,.012),(0,.030),(.04,.050),(.10,.058),(.16,.050),(.20,.030),(.22,.012))], 'accent'))
        for z in (-.02,.22): yy = yh+.05*(z-.1); A(lathe('bt', [(.013,.006),(.013,-.018),(.010,-.021),(0,-.021)], 'x', (inx(z,yy),yy,z), 'metal', 10))
        A(tube('rod', [(inx(z,arm(z))-.024, arm(z), z) for z in np.linspace(-.36,.60,8)], .0045, 'metal', 6)); z = .42; A(tube('lt', [(inx(z,arm(z))-.024,arm(z),z),(inx(z,arm(z))-.050,arm(z)+.018,z+.03)], .006, 'red', 6))
        for z in (-.30,.0,.30,.55):
            for y in (y0+.035, belt-.028): A(lathe('riv', [(.0055,.004),(.0055,-.016),(.003,-.0185),(0,-.0185)], 'x', (inx(z,y),y,z), 'metal', 8))
    zz, yy = (.44, y0+.100); xx = inx(zz,yy)            # speaker
    if st == 'jet': A(place(prism('spk', hexa(.062), 'z', -.004, .010, 'mesh', .002), (xx-.016,yy,zz), 0, 90)); A(ring('spr', hexa(.068), hexa(.060), .014, 'accent', (xx-.018,yy,zz), 0, 90))
    else: A(lathe('spk', [(.060,.0),(.060,-.020),(.0,-.023)], 'x', (xx,yy,zz), 'mesh', 20)); A(lathe('spr', [(.060,.0),(.060,-.024),(.066,-.024),(.067,.0)], 'x', (xx,yy,zz), 'metal' if st == 'race' else 'chrome', 24))
    for f in (lambda z: arm(z)+.034,) if st == 'race' else (lambda z: arm(z)+.034, lambda z: y0+.020):
        add('light_ambd', tube('amb', [(inx(z,f(z))-.0145, f(z), z) for z in np.linspace(-.38,.56,12)], .0026, 'glow', 5), 'pair')
    if st != 'race': A(tube('st', [(inx(z,belt-.010)-.0225, belt-.010, z) for z in np.linspace(-.36,.60,12)], .0016, 'stitch', 4))

def interior(C, S, add):
    I = C['interior']; st = I['style']; dx, z, y, w = I['dx'], I['dash_z'], I['dash_y'], I['w']; cav = C['cavS']
    def inx(zz, yy): h = cav.b.ray_cast(Vector((.2, yy, zz)), Vector((1,0,0))); return h[0].x if h[0] else .82
    def roof(x, zz): h = cav.b.ray_cast(Vector((max(x,.002), .8, zz)), Vector((0,1,0))); return h[0].y if h[0] else S.top(x,zz,-.05)
    fascia = {'jet':'carbon','race':'suede','lux':'metal'}[st]; l2 = {'jet':'leather','race':'carbon','lux':'leather2'}[st]; J = lambda name, objs, mode='one': [add(name, o, mode) for o in objs]
    # ---- dashboard: padded top, recessed fascia, knee bolster, trim lines
    X = -.05; top = 'suede' if st != 'lux' else 'leather'
    add('dash', half(prism('top', [(z+.30,y-.03),(z+.30,y+.004),(z+.12,y+.012),(z+.01,y-.002),(z-.028,y-.020),(z-.036,y-.036),(z-.022,y-.048),(z+.10,y-.05)], 'x', X, w, top, .007)))
    add('dash', half(prism('fas', [(z+.10,y-.045),(z-.012,y-.045),(z-.020,y-.118),(z+.10,y-.12)], 'x', X, w-.006, fascia, .003)))
    add('dash', half(prism('knee', [(z+.10,y-.112),(z-.030,y-.112),(z-.052,y-.128),(z-.056,y-.165),(z-.020,y-.225),(z+.06,y-.30),(z+.10,y-.30)], 'x', X, w, l2, .009)))
    add('dash', half(prism('fire', [(z+.10,y-.06),(z+.10,.19),(z+.34,.19),(z+.34,y-.06)], 'x', X, w, 'carpet')))
    kx = inx(.87,.30)+.022; add('dash', box('kick', ((kx+.5)/2, .33, .905), (kx-.5, .32, .06), 'carpet', .004, seg=1))          # closes the gap into the front wheel well
    line = 'chrome' if st == 'lux' else 'accent'
    for yy, zz in ((y-.0495,z-.0185),(y-.1145,z-.0275)): add('dash', tube('ln', [(0,yy,zz),(w*.5,yy,zz),(w-.01,yy,zz)], .0028, line, 6))
    add('dash', tube('st', [(0,y-.0125,z-.0195),(w*.5,y-.0125,z-.0195),(w-.012,y-.0125,z-.0195)], .0016, 'stitch', 4)); add('dash', tube('st2', [(0,y-.1375,z-.0575),(w-.012,y-.1375,z-.0575)], .0016, 'stitch', 4))
    add('light_amb', tube('amb', [(0,y-.1205,z-.0445),(w*.5,y-.1205,z-.0445),(w-.02,y-.1205,z-.0445)], .0028, 'glow', 5))
    J('dash', vent(st, (.625,y-.082,z-.026)), 'sym')
    if st == 'lux': J('dash', vent(st, (-.36,y-.082,z-.026)))
    # glovebox outline, badge plate and grab handle for the passenger
    for a, b in (((-.52,y-.150),(-.20,y-.150)),((-.52,y-.225),(-.20,y-.225)),((-.52,y-.150),(-.52,y-.225)),((-.20,y-.150),(-.20,y-.225))):
        f = lambda yy: z-.0565+(max(0, y-.165-yy))*.60; add('dash', tube('gl', [(a[0],a[1],f(a[1])),(b[0],b[1],f(b[1]))], .0022, 'dark', 4), 'one')
    add('dash', plate('glh', .060, .014, .005, .010, 'metal', (-.36,y-.172,z-.054), -20), 'one')
    if st == 'jet':
        for i in range(5): add('dash', place(prism('hx', hexa(.0125,1.0,30), 'z', -.003, .003, 'accent' if i == 2 else 'gloss', .001), (-.36+.026*(i-2),y-.082,z-.0185), 6), 'one')
    if st == 'race': add('dash', loft('strap', [[(x,y-.075+a,z-.018-d-b) for a, b in ((-.011,0),(.011,0),(.011,.003),(-.011,.003))] for x, d in ((-.46,.002),(-.44,.022),(-.36,.034),(-.28,.022),(-.26,.002))], 'accent'), 'one')
    # ---- instrument binnacle
    cy, cz, ct = y+CLUSTER[0], z+CLUSTER[1], CLUSTER[2]; cw, ch = .345, .104
    add('cluster', plate('cl', cw, ch, .010, .012, 'gloss', (dx,cy-.0015,cz+.009), ct), 'one'); add('cluster', ring('clr', rrect(cw+.016,ch+.016,.016), rrect(cw-.004,ch-.004,.009), .020, 'trim' if st != 'lux' else 'chrome', (dx,cy-.0005,cz+.006), ct), 'one')
    H = []                                              # visor: thin arched shell
    for x in np.linspace(-1,1,9):
        e = abs(x)**3; yt = cy+.064-.022*e; x0 = dx+x*(cw/2+.022); H.append([(x0,yt,cz-.028+.012*e),(x0,yt+.007,cz-.024+.012*e),(x0,yt+.011,cz+.05),(x0,y-.005,z+.10),(x0,y-.03,z+.10),(x0,yt-.002,cz+.04)])
    add('cluster', loft('hood', H, None, mats=['chrome' if st == 'lux' else 'accent',top,top,top,'trim','trim']), 'one')
    for s in (1,-1): add('cluster', prism('cs', [(cz+.05,cy+.043),(cz-.012,cy+.043),(cz-.002,cy-.060),(cz+.05,cy-.062)], 'x', dx+s*(cw/2+.010), dx+s*(cw/2+.024), 'trim', .003), 'one')
    # ---- steering column and wheel
    sw = C['wheel_c'] = (dx, y+WHEEL[0], z+WHEEL[1]); q = Euler((math.radians(TILT),0,0)).to_matrix(); at = lambda d, x=0, yy=0: tuple(Vector(sw)+q@Vector((x,yy,d)))
    add('steering_wheel', steering_wheel(sw, st), 'one'); add('column', loft('col', [[at(d, a*k, b*k-.004) for a, b in rrect(.075,.060,.016,2)] for d, k in ((.026,.62),(.045,.95),(.12,1.05),(.29,1.1))], 'trim'), 'one')
    for s in (1,-1): add('column', tube('stk', [at(.055,s*.03),at(.050,s*.075,.006),at(.046,s*.118,.012)], [.0045,.0045,.0065], 'trim', 6), 'one')
    # ---- centre screen, angled to the driver
    sy, sz, tl, yw = y+SCREEN[0], z+SCREEN[1], SCREEN[2], SCREEN[3]; m = Euler((math.radians(tl),math.radians(yw),0)).to_matrix(); on = lambda a, b, d=0: tuple(Vector((0,sy,sz))+m@Vector((a,b,d)))
    add('console', plate('scr', .246, .146, .012, .014, 'gloss', on(0,0,.009), tl, yw), 'one'); add('console', ring('scf', rrect(.252,.152,.014), rrect(.236,.136,.008), .018, 'metal' if st != 'jet' else 'trim', on(0,0,.008), tl, yw), 'one')
    add('console', prism('scs', [(sz+.045,sy+.020),(z+.08,y-.02),(z+.08,y-.10),(sz+.030,sy-.040)], 'x', -.07, .07, 'trim', .008), 'one')
    # ---- console: leather sides, inlay deck, controls
    tz = lambda zz: float(np.interp(zz, [z-.62,z-.34,z-.20,z-.06], [.418,.432,.462,y-.215]))                  # deck height
    prof = [(z+.10,.19),(z+.10,y-.19),(z-.05,y-.215),(z-.20,.462),(z-.34,.432),(z-.62,.418),(z-.62,.19)]; body = prism('con', prof, 'x', X, .108, 'leather' if st != 'race' else 'trim', .010); add('console', half(body))
    dz = [z-.605,z-.48,z-.34,z-.27,z-.20,z-.13,z-.065]; deck = loft('deck', [[(-.086,tz(q)+.0045,q),(.086,tz(q)+.0045,q),(.090,tz(q)-.004,q),(-.090,tz(q)-.004,q)] for q in dz], {'jet':'carbon','race':'metal','lux':'gloss'}[st]); add('console', deck, 'one')
    for s in (1,-1): add('console', tube('de', [(s*.090,tz(q)+.0040,q) for q in dz], .0030, 'accent' if st == 'jet' else 'chrome', 6), 'one'); add('light_amb', tube('amb2', [(s*.1085,tz(q)-.030,q) for q in dz], .0024, 'glow', 5), 'one')
    p = lambda x, q, h=.0045: (x, tz(q)+h, q); K = []
    if st != 'race':                                    # climate row on the slope
        for i in range(6): q = z-.150; K.append(box('kb', (-.062+.0248*i, tz(q)+.007, q), (.021,.006,.024), 'button', .0015, (-52,0,0), 1))
        for x in (-.050,.050): q = z-.205; K.append(place(knob((0,0,0), .0170, .015), (x,tz(q)+.004,q), -32))
        add('light_amb', tube('ambk', [(-.072,tz(z-.170)+.0065,z-.170),(.072,tz(z-.170)+.0065,z-.170)], .0018, 'glow', 4), 'one')
    if st == 'jet':
        q = z-.262; K += [plate('sb', .048, .048, .006, .006, 'dark', p(0,q,.007), 90-10), lathe('start', [(.0165,0),(.0165,.006),(.013,.0085),(0,.009)], 'y', p(0,q,.009), 'red', 14)]            # missile-style start button under a raised red cover
        K += [box('cv', (0,tz(q)+.036,q+.032), (.042,.046,.003), 'red', .001, (-18,0,0), 1)] + [box('cvs', (s*.020,tz(q)+.031,q+.026), (.003,.036,.012), 'red', .001, (-18,0,0), 1) for s in (1,-1)]
        for i in range(3):
            for s in (1,-1): K.append(toggle(p(s*(.040+.0165*i),q-.002), 1 if (i+s) % 2 else -1))
        lv = z-.355
    elif st == 'race':
        q = z-.150; K += [lathe('start', [(.022,0),(.022,.004),(.016,.005),(.016,.010),(.012,.012),(0,.012)], 'y', (0,0,0), ['metal','metal','red','red','red'], 18)]; place(K[-1], (.0,tz(q)+.004,q), -52)
        for x in (-.062,-.040,.040,.062): K.append(place(toggle((0,0,0), 1 if x > 0 else -1), (x,tz(q)+.004,q), -52))
        for x in (-.052,0,.052): q = z-.215; K.append(place(knob((0,0,0), .0150, .014, 'metal', 'red' if x == 0 else 'trim'), (x,tz(q)+.004,q), -25))
        lv = z-.330; K += [lathe('ext', [(.030,-.075),(.034,-.070),(.034,.070),(.022,.082),(.010,.086),(.010,.10)], 'z', (0,.475,z-.50), ['red','red','red','metal','metal'], 18)] + [box('exb', (0,.460,z-.50+s*.045), (.076,.050,.010), 'metal', .002) for s in (1,-1)]      # fire extinguisher
    else:
        q = z-.262; K += [lathe('start', [(.026,0),(.026,.004),(.021,.005),(.020,.010),(.017,.0115),(0,.012)], 'y', p(0,q), ['chrome','chrome','metal','metal','metal'], 22)]; add('light_amb', lathe('sr', [(.0205,.0045),(.0235,.0050)], 'y', p(0,q), 'glow', 20), 'one')
        for s in (1,-1): K.append(knob(p(s*.058,q), .0135, .012, 'chrome', 'gloss'))
        lv = z-.360
    K += [o for o in lever(st, p(0,lv,.004))]
    if st != 'race':                                    # cup holders, then a padded lid
        for x in (-.041,.041): c = p(x, z-.455, .0052); K += [lathe('cup', [(.039,.0),(.039,.004),(.034,.0045),(.033,.0010),(.0,.0008)], 'y', c, ['chrome','chrome','dark','dark'], 20)]
        L = [[(a*.092, tz(zz)+.006+h*(1-(a*.9)**4), zz) for a in (-1,-.6,0,.6,1)]+[(.092,tz(zz)-.004,zz),(-.092,tz(zz)-.004,zz)] for zz, h in ((z-.510,.010),(z-.525,.030),(z-.60,.034),(z-.66,.034),(z-.675,.016))]
        add('console', loft('lid', L, 'quilt' if st == 'jet' else 'quilt2'), 'one')
        add('console', prism('back', [(z-.62,.19),(z-.62,.424),(z-.90,.424),(z-.90,.19)], 'x', -.108, .108, 'leather', .010), 'one')
    J('console', [k for k in K if k])
    # ---- floor: mats with piping, pedals, foot rest, sill plates
    fy = .171
    for zz0, zz1 in ((.02,.60),):
        xs = (.150,.600); M_ = box('mat', ((xs[0]+xs[1])/2,fy+.006,(zz0+zz1)/2), (xs[1]-xs[0],.010,zz1-zz0), 'carpet' if st != 'race' else 'metal', .004, seg=1); add('floor', M_)
        c = [(xs[0],zz0),(xs[1],zz0),(xs[1],zz1),(xs[0],zz1),(xs[0],zz0)]; add('floor', tube('mp', [(a,fy+.0105,b) for a, b in c], .0042, 'accent' if st != 'lux' else 'leather2', 5))
    add('floor', plate('heel', .200, .140, .012, .003, 'ribs', (.36,fy+.0125,.40), 90)); add('floor', box('sill', (inx(.1,.215)-.030,.2015,.14), (.055,.008,.95), 'metal', .003, (0,0,14), 1)); add('light_amb', tube('fw', [(.20,y-.292,z+.02),(.56,y-.292,z+.02)], .0035, 'glow', 5))
    def pedal(x, w_, h_, yy, zz, a):
        o = [plate('ped', w_, h_, .006, .008, 'metal', (x,yy,zz), a), tube('arm', [(x,yy+.01,zz+.006),(x,yy+.12,zz+.075),(x,yy+.24,zz+.10)], .006, 'trim', 6)]; mm = Euler((math.radians(a),0,0)).to_matrix(); ny = max(2, int(h_/.024))
        for i in range(ny):
            for j in (-1,0,1) if w_ > .06 else (-.5,.5): o.append(box('rb', tuple(Vector((x,yy,zz))+mm@Vector((j*w_*.29,(i-(ny-1)/2)*.0225,-.0055))), (w_*.19,.013,.004), 'dark', .001, (a,0,0), 1))
        return join(o, 'ped')
    add('pedal', pedal(dx-.105,.050,.130,.268,z-.015,22), 'one'); add('pedal_brake', pedal(dx-.012,.078,.072,.292,z-.020,20), 'one'); add('floor', pedal(dx+.115,.070,.150,.250,z+.005,34), 'one')
    # ---- rear bulkhead, roof, visors, pillars, mirror
    bz = C['cabin'][0]+.05; add('bulkhead', half(box('bulk', (.30,.47,bz), (.72,.60,.05), {'jet':'leather','race':'carbon','lux':'leather'}[st], .012)))
    if st != 'race': add('bulkhead', half(box('bq', (.30,.56,bz+.026), (.68,.30,.020), 'quilt' if st == 'jet' else 'quilt2', .008)))
    vis = [[(x,roof(x,.10)-.012,.045),(x,roof(x,.10)-.022,.045),(x,roof(x,.17)-.024,.150),(x,roof(x,.17)-.014,.150)] for x in (.135,.150,.30,.430,.445)]; add('roof', loft('visor', vis, 'suede'))
    add('roof', tube('vp', [(.455,roof(.44,.16)-.016,.153),(.10,roof(.10,.16)-.016,.153)], .0038, 'metal', 6))
    if st == 'jet':                                     # overhead switch panel
        yo = roof(.03,-.06)-.014; add('roof', box('oh', (0,yo,-.075), (.120,.022,.170), 'gloss', .006), 'one')
        for i in range(4):
            for x in (-.036,-.012,.012,.036): o = toggle((0,0,0), 1 if (i*3+int(x*100)) % 2 else -1, 'metal'); add('roof', place(o, (x,yo-.010,-.135+.040*i), 180), 'one')
        add('light_amb', tube('ol', [(-.05,yo-.0115,-.155),(.05,yo-.0115,-.155)], .0022, 'glow', 4), 'one')
    if st == 'lux':
        yo = roof(.03,-.02)-.008; add('roof', plate('dl', .110, .080, .016, .012, 'chrome', (0,yo,-.04), 90), 'one'); add('light_amb', plate('dl2', .085, .055, .010, .014, 'glow', (0,yo-.0005,-.04), 90), 'one')
    if st == 'race':                                    # roll cage
        h = bz+.075; R_ = .019; pts = [(.70,.18,h),(.70,.55,h),(.66,.80,h)]; k = roof(.40,h)-.030; pts += [(.53,k-.045,h),(.42,k,h),(.20,k+.004,h),(0,k+.005,h)]
        add('cage', tube('hoop', curve_pts(pts, 16), R_, 'cage', 10)); add('cage', tube('diag', [(-.66,.30,h),(.44,k-.02,h)], R_*.9, 'cage', 10), 'one'); add('cage', tube('bar', [(0,.55,h),(.69,.55,h)], R_*.9, 'cage', 10))
        xa = lambda zz: min(.50, .50); rail = [(.47,k-.022,h),(.485,roof(.485,-.25)-.024,-.25),(.485,roof(.485,-.02)-.024,-.02),(.500,roof(.50,.12)-.026,.12)]; add('cage', tube('rail', rail, R_*.9, 'cage', 10))
        add('cage', tube('dbar', [(.735,.33,h+.02),(.745,.36,.0),(.745,.33,.50)], R_*.9, 'cage', 10))
    W = C['windscreen']; b, t = W[2 if st == 'jet' else 3], W[3 if st == 'jet' else 4]; P0 = []                # pillar covers hide the raw windscreen cut
    for f in np.linspace(.02,.98,9):
        zz = b[1]+(t[1]-b[1])*f; xx = b[0]+(t[0]-b[0])*f; yy = S.top(xx,zz); P0.append([(xx-.004,yy-.014,zz),(xx+.050,S.top(xx+.05,zz,-.022),zz),(xx+.062,S.top(xx+.05,zz,-.075),zz),(xx+.016,yy-.070,zz),(xx-.012,yy-.040,zz)])
    add('body_trim', loft('pil', P0, 'suede'))
    my, mz = I['mir']; add('mirror_in', place(prism('mi', rrect(.215,.062,.022) if st != 'jet' else [(-.105,.012),(-.085,.031),(.085,.031),(.105,.012),(.088,-.030),(-.088,-.030)], 'z', -.008, .010, 'gloss', .004), (0,my,mz), 6, -14), 'one')
    add('mirror_in', place(prism('mg', rrect(.200,.049,.017) if st != 'jet' else [(-.096,.010),(-.079,.0255),(.079,.0255),(.096,.010),(.081,-.0245),(-.081,-.0245)], 'z', -.0095, -.007, 'mirrorin'), (0,my,mz), 6, -14), 'one')
    add('mirror_in', tube('ms', [(0,my+.02,mz+.010),(0,my+.05,mz+.028),(0,S.top(.0,mz+.02,-.020),mz+.025)], .0065, 'trim', 7), 'one')
    door_card(C, inx, add, st)
