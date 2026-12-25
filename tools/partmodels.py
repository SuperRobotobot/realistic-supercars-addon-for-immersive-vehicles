"""Wheels, seat and engines."""
from carbuild import *
R_T = .34; HW = .145            # tyre radius / half width (before the global scale)
def spoke(name, a, pts, w, d, m):
    """Spoke from hub to rim: pts [(radius, x)], width list, rotated by a about X."""
    bm = bmesh.new(); rings = []
    for (r, x), ww in zip(pts, w):
        rings.append([bm.verts.new(q) for q in ((x, r, -ww), (x + d*.0, r, ww), (x - d, r, ww*.8), (x - d, r, -ww*.8))])
    for p, q in zip(rings[:-1], rings[1:]):
        for j in range(4): bm.faces.new((p[j], p[(j+1) % 4], q[(j+1) % 4], q[j]))
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_length() > .03], offset=.0035, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    from mathutils import Matrix
    bm.transform(Matrix.Rotation(a, 4, 'X')); return to_obj(bm, name, m)
def twist(o, a):
    from mathutils import Matrix
    o.data.transform(Matrix.Rotation(a, 4, 'X')); return o
def wheel(style):
    reset(); r = R_T; h = HW; rr = .262; O = []
    tread = [(r-.004,-h+.018),(r,-h+.035)]
    for g in (-.075,-.025,.025,.075): tread += [(r,g-.006),(r-.009,g-.005),(r-.009,g+.005),(r,g+.006)]
    tread += [(r,h-.035),(r-.004,h-.018)]
    prof = [(rr,-h+.012),(rr+.006,-h+.002),(rr+.04,-h),(r-.022,-h+.006)] + tread + [(r-.022,h-.006),(rr+.04,h),(rr+.006,h-.002),(rr,h-.012)]
    O.append(lathe('tyre', prof, 'x', (0,0,0), 'tyre', 40))
    keep(O[0], lambda m,c,n: math.hypot(c.y,c.z) > .05)                               # drop end caps
    O.append(lathe('rim', [(rr+.001,-h+.006),(rr-.012,-h+.012),(rr-.024,-h+.04),(rr-.022,h-.03),(rr-.014,h-.012),(rr-.008,h-.006),(rr+.004,h-.006),(rr+.004,h-.016)], 'x', (0,0,0), ['rimin','rimin','rimin','rim','rimlip','rimlip','rimlip'], 40))
    bm = bmesh.new(); bm.from_mesh(O[1].data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context='FACES')
    for f in bm.faces:                                                                 # barrel must face the axle
        c = f.calc_center_median()
        if Vector((0,c.y,c.z)).normalized().dot(f.normal) > .3: f.normal_flip()
    bm.to_mesh(O[1].data); bm.free()
    O.append(lathe('disc', [(.075,-.030),(.198,-.030),(.198,-.002),(.075,-.002)], 'x', (0,0,0), ['disc'], 36)); O.append(lathe('bell', [(.082,-.002),(.080,.016),(.03,.02)], 'x', (0,0,0), 'rimin', 20))
    fx = h - .030
    if style == 'tempesta':
        for i in range(5):
            a = 2*math.pi*i/5
            O.append(spoke('s', a, [(.045,fx-.028),(.13,fx-.010)], [.026,.022], .022, 'rim'))
            for s in (1,-1): O.append(spoke('s', a + s*.20, [(.105,fx-.014),(.185,fx+.000),(rr-.012,fx+.010)], [.016,.013,.017], .020, 'rim')); 
            for s in (1,-1): O.append(spoke('s', a + s*.36, [(.150,fx-.012),(rr-.012,fx+.006)], [.004,.010], .014, 'rim'))
    elif style == 'strale':
        for i in range(10):
            a = 2*math.pi*i/10
            O.append(spoke('s', a, [(.045,fx-.030),(.12,fx-.012),(.19,fx+.002),(rr-.012,fx+.010)], [.013,.011,.011,.020], .022, 'rim'))
    else:
        for i in range(8):
            a = 2*math.pi*i/8
            for s in (1,-1): O.append(spoke('s', a + s*.115, [(.05,fx-.030),(.14,fx-.010),(rr-.012,fx+.010)], [.009,.009,.010], .020, 'rim'))
            O.append(spoke('s', a, [(.196,fx-.004),(rr-.012,fx+.006)], [.026,.024], .010, 'rimlip'))
    O.append(lathe('hub', [(.066,fx-.050),(.064,fx-.018),(.052,fx-.010),(.034,fx-.008),(.030,fx+.008),(.018,fx+.010),(.0,fx+.006)], 'x', (0,0,0), ['rim','rim','rim','accent','accent','chrome'], 24))
    O.append(twist(box('valve', (fx-.0,rr-.026,0), (.03,.006,.006), 'chrome', .002), .31))
    for o in O: finish(o, None, 35)
    return [('wheel', join(O, 'wheel'), 'one')]
def caliper(x, y, z, side):
    """Six-piston caliper hugging the disc; static on the car, visible through the spokes."""
    poly = [(math.sin(a)*q, math.cos(a)*q) for q, aa in ((.215,np.linspace(-.55,.55,7)), (.120,np.linspace(.62,-.62,7))) for a in aa]
    poly = [(z + side*(p[1]), y + p[0]) for p in poly]
    return prism('cal', poly, 'x', x-.052, x+.026, 'caliper', .006)
def seat():
    """Carbon-shelled bucket: quilted centre, deep bolsters, piping, winged head rest, four-point belts."""
    from cabin import loft, rrect, place
    reset(); O = []; A = O.append
    # spine: (z, y, half width, bolster depth, normal angle) from the front of the cushion up to the shoulders
    SP = [(.255,.060,.150,.012,90),(.250,.100,.158,.030,60),(.200,.118,.162,.045,96),(.10,.108,.162,.058,95),(.00,.098,.160,.062,94),(-.085,.095,.156,.066,70),(-.130,.135,.152,.074,30),(-.150,.220,.152,.084,14),(-.176,.340,.158,.082,13),(-.205,.450,.166,.066,14),(-.238,.545,.160,.040,16),(-.262,.610,.128,.016,16)]
    def sec(z, y, w, b, a, k=0):
        n = Vector((0, math.sin(math.radians(a)), math.cos(math.radians(a)))); P = []
        for x, h in ((-w-.052,.010),(-w-.046,b*.80),(-w-.026,b),(-w-.004,b*.78),(-w+.022,.012),(-w*.56,.002),(0,-.001),(w*.56,.002),(w-.022,.012),(w+.004,b*.78),(w+.026,b),(w+.046,b*.80),(w+.052,.010),(w+.040,-.030),(-w-.040,-.030)): P.append(Vector((x,y,z))+n*h)
        return P
    from scipy.interpolate import PchipInterpolator; t = np.arange(len(SP)); f = PchipInterpolator(t, np.array(SP)); S = [sec(*f(q)) for q in np.linspace(0, len(SP)-1, 27)]
    A(loft('pad', S, None, mats=['leather','leather','leather','leather','leather2','quilt','quilt','leather2','leather','leather','leather','leather','trim','trim','trim']))
    for s in (1,-1):                                    # accent piping where the centre panel meets the bolsters, thread on the bolster crest
        A(tube('pip', [S[i][8 if s > 0 else 4]+Vector((0,0,0)) for i in range(1,26,1)], .0036, 'accent', 5)); A(tube('st', [S[i][10 if s > 0 else 2]*1.0+(S[i][10 if s > 0 else 2]-S[i][13 if s > 0 else 14]).normalized()*.0006 for i in range(2,25)], .0016, 'stitch', 4))
    H = []                                              # head rest
    for y, w, d, z in ((.605,.075,.020,-.268),(.622,.098,.036,-.270),(.665,.112,.044,-.283),(.735,.112,.042,-.300),(.775,.094,.032,-.310),(.790,.066,.014,-.314)):
        H.append([(x*w, y+.0*x, z+(q*d)) for x, q in ((-1,-.7),(-1,.55),(-.72,1.05),(-.3,.92),(.3,.92),(.72,1.05),(1,.55),(1,-.7))])
    A(loft('head', H, None, mats=['leather','leather','leather','suede','leather','leather','leather','trim'])); A(prism('logo', [(-.026,.690),(.026,.690),(.018,.716),(-.018,.716)], 'z', -.250, -.2445, 'accent', .001))
    A(prism('shell', [(.262,.000),(.268,.055),(.10,.068),(-.10,.056),(-.170,.090),(-.196,.330),(-.262,.560),(-.312,.700),(-.322,.790),(-.352,.790),(-.350,.690),(-.300,.520),(-.232,.250),(-.200,.040),(-.140,.000)], 'x', -.115, .115, 'carbon', .008))
    for s in (1,-1):
        A(prism('wing', [(.250,.004),(.256,.092),(.06,.110),(-.09,.128),(-.110,.300),(-.150,.460),(-.215,.560),(-.262,.545),(-.232,.300),(-.196,.050),(-.140,.004)], 'x', s*.190, s*.212, 'carbon', .005)); A(prism('fl', [(-.196,.050),(-.262,.545),(-.285,.560),(-.216,.040)], 'x', s*.100, s*.205, 'carbon', .004))
        A(prism('rail', [(.22,-.030),(.22,.006),(-.20,.006),(-.20,-.030)], 'x', s*.14-.015, s*.14+.015, 'metal', .003))
        P = [(s*.052,.632,-.300),(s*.055,.640,-.250),(s*.064,.570,-.205),(s*.074,.440,-.152),(s*.080,.320,-.115),(s*.078,.215,-.075),(s*.052,.150,-.018),(s*.016,.142,.030)]     # shoulder strap over the pad and down to the buckle
        A(strap(P, .021, 'accent')); A(strap([(s*.214,.090,-.110),(s*.206,.165,-.088),(s*.180,.192,-.072),(s*.146,.176,-.054),(s*.095,.136,-.022),(s*.020,.142,.030)], .019, 'accent')); A(place(prism('adj', rrect(.054,.030,.005,2), 'z', -.004, .004, 'metal', .001), (s*.070,.480,-.158), 18))
    A(place(prism('buc', [(.026*math.cos(a), .026*math.sin(a)) for a in np.linspace(0,2*math.pi,17)[:-1]], 'z', -.008, .006, 'metal', .002), (0,.150,.036), 72)); A(place(prism('buk', [(.014*math.cos(a), .014*math.sin(a)) for a in np.linspace(0,2*math.pi,13)[:-1]], 'z', .004, .010, 'red', .002), (0,.152,.037), 72+180))
    for o in O: finish(o, None, 42)
    return [('seat', join(O, 'seat'), 'one')]
def strap(P, w, m, t=.0035):
    """Flat webbing along points; lies across the body axis."""
    from cabin import loft
    Q = [Vector(p) for p in curve_pts(P, 15)]; S = []
    for i, p in enumerate(Q):
        d = (Q[min(i+1,14)]-Q[max(i-1,0)]).normalized(); n = d.cross(Vector((1,0,0))); n = (n if n.length > .1 else Vector((0,1,0))).normalized(); n = -n if n.z+n.y < 0 else n; b = d.cross(n).normalized(); S.append([p+b*w+n*t, p-b*w+n*t, p-b*w, p+b*w])
    return loft('strap', S, m)
def engine(cyl):
    """cyl per bank: 6 = V12, 4 = V8, 8 = W16. Origin at crank centre, front towards +Z."""
    reset(); O = []; L = {6:.62,4:.44,8:.74}[cyl]; add = O.append; sp = L/cyl; acc = 'accent'
    add(prism('block', [(-.16,-.14),(.16,-.14),(.20,.02),(.235,.10),(.12,.20),(-.12,.20),(-.235,.10),(-.20,.02)], 'z', -L/2, L/2, 'alloy', .012))
    add(prism('sump', [(-.13,-.21),(.13,-.21),(.16,-.13),(-.16,-.13)], 'z', -L/2+.03, L/2-.03, 'gloss', .010))
    for i in range(int(L/.05)): add(box('rib', (0,-.03,-L/2+.03+i*.05), (.41,.10,.008), 'alloy', .002))
    for s in (1,-1):
        add(box('head', (s*.205,.185,0), (.15,.11,L*.98), 'alloy', .010, (0,0,-s*38))); add(box('cam', (s*.245,.238,0), (.135,.05,L*.96), acc, .014, (0,0,-s*38)))
        for i in range(cyl):
            z = -L/2 + sp*(i+.5)
            add(tube('run', curve_pts([(s*.155,.225,z),(s*.150,.31,z),(s*.06,.350,z)], 7), min(.024, sp*.34), 'alloy', 8))
            add(box('coil', (s*.262,.262,z), (.030,.022,.034), 'trim', .004, (0,0,-s*38)))
            add(tube('hdr', curve_pts([(s*.27,.14,z),(s*.35,.10,z*.9-.03),(s*.33,-.02,z*.55-.12)], 7), .018, 'heat', 7))
        add(tube('col', [(s*.33,-.01,L*.22-.12),(s*.33,-.03,-L*.3-.12),(s*.26,-.04,-L*.5-.16)], .034, 'heat', 12))
        if cyl != 6:
            for k in range(2 if cyl == 8 else 1):
                z = -L/2 - .02 + k*L*.9; add(lathe('turbo', [(.0,-.05),(.045,-.05),(.075,-.02),(.078,.02),(.045,.045),(.030,.05),(.030,.08),(.0,.08)], 'z', (s*.40,.10,z), ['alloy','alloy','heat','heat','alloy','alloy','dark'], 20))
                add(tube('ip', curve_pts([(s*.40,.17,z),(s*.33,.30,z*.8),(s*.10,.365,z*.55)], 8), .028, 'chrome', 10))
    for s in ((1,-1) if cyl == 6 else (0,)):
        add(lathe('plen', [(.0,-L*.46),(.04,-L*.46),(.055,-L*.40),(.055,L*.40),(.04,L*.46),(.0,L*.46)], 'z', (s*.062,.365,0), 'carbon', 18))
        for i in (-1,0,1): add(lathe('band', [(.0575,-.006),(.0575,.006)], 'z', (s*.062,.365,i*L*.28), 'chrome', 18))
    add(box('badge', (0,.422,0), (.07,.012,L*.5), acc, .004))
    for x, y, r in ((0,-.06,.075),(.12,.06,.045),(-.12,.06,.045),(0,.14,.035)): add(lathe('pul', [(.0,0),(r,0),(r,.008),(r-.008,.012),(r-.008,.018),(r,.022),(r,.03),(.0,.03)], 'z', (x,y,L/2+.01), 'trim' if r<.07 else 'alloy', 20))
    add(tube('belt', [(.0,-.135,L/2+.026),(.165,.05,L/2+.026),(.12,.105,L/2+.026),(0,.176,L/2+.026),(-.12,.105,L/2+.026),(-.165,.05,L/2+.026),(0,-.135,L/2+.026)], .007, 'trim', 5))
    add(lathe('gbx', [(.20,0),(.19,-.05),(.13,-.12),(.11,-.34),(.05,-.36),(.0,-.36)], 'z', (0,-.02,-L/2), 'alloy', 18))
    for o in O: finish(o, None, 38)
    return [('engine', join(O, 'engine'), 'one')]
