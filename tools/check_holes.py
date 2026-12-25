"""Looks around from inside each car and reports where the first thing in sight is the back of a panel (the game does not draw backs)."""
import bpy, sys, os, numpy as np, collections
from mathutils.bvhtree import BVHTree
from mathutils import Vector
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'apexsc', 'objmodels')
EYE = 1.0254, -.11        # height and distance from the middle, measured in the game
def load(path, at=(0,0,0)):
    V, F, N = [], [], []; o = ''
    for l in open(path):
        if l[:2] == 'v ': V.append(tuple(float(a)+b for a, b in zip(l.split()[1:4], at)))
        elif l[:2] == 'o ': o = l[2:].strip()
        elif l[:2] == 'f ':
            i = [int(t.split('/')[0])-1 for t in l.split()[1:]]
            for k in range(1, len(i)-1): F.append((i[0], i[k], i[k+1])); N.append(o)
    return V, F, N
def scene(car):
    V, F, N = load(f'{A}/vehicles/{car}.obj')
    for x in (.374, -.374):
        v, f, _ = load(f'{A}/parts/seat_sport.obj', (x, .3102, -.11)); b = len(V); V += v; F += [tuple(i+b for i in t) for t in f]; N += ['seat']*len(f)
    keep = [i for i, n in enumerate(N) if 'translucent' not in n]
    return BVHTree.FromPolygons(V, [F[i] for i in keep], all_triangles=True), [N[i] for i in keep]
def sphere(n):
    i = np.arange(n)+.5; y = 1-2*i/n; a = np.pi*(1+5**.5)*i; r = np.sqrt(1-y*y); return [Vector(v) for v in np.stack([r*np.cos(a), y, r*np.sin(a)], 1).tolist()]
def look(tree, names, eye, dirs):
    """(direction, object, distance, distance to the next thing that is drawn or None) for every hole."""
    out = []; near = collections.Counter()
    for d in dirs:
        p, n, i, t = tree.ray_cast(eye, d)
        if p is None: continue
        if t < .06: near[names[i]] += 1
        if n.dot(d) <= 1e-4: continue
        o = names[i]; first = t; q = p; tot = t; seen = None
        for _ in range(12):
            q = q+d*1e-4; q, n, i, t = tree.ray_cast(q, d)
            if q is None: break
            tot += t+1e-4
            if n.dot(d) < 0: seen = tot; break
        if seen is None or seen-first > .004: out.append((d, o, first, seen, names[i] if seen else 'OUTSIDE'))
    return out, near
if __name__ == '__main__':
    dirs = sphere(int(sys.argv[2]) if len(sys.argv) > 2 else 30000); total = 0
    for car in (sys.argv[1].split(',') if len(sys.argv) > 1 else ('tempesta', 'strale', 'corvus')):
        tree, names = scene(car)
        for who, x in (('driver', .374), ('passenger', -.374)):
            for dy in (0, -.08, .05):
                H, near = look(tree, names, Vector((x, EYE[0]+dy, EYE[1])), dirs)
                C = collections.defaultdict(list)
                for d, o, a, b, s in H: C[(o, s)].append((d, a, b))
                print(car, who, f'height {dy:+.2f}', 'holes %.2f%%' % (100*len(H)/len(dirs)), 'too near', dict(near)); total += len(H)
                for (o, s), L in sorted(C.items(), key=lambda k: -len(k[1]))[:8]:
                    m = np.array([l[0] for l in L]).mean(0); m /= np.linalg.norm(m)
                    print('   %5.2f%%  %s -> %s   at %.2f m, looking right %.0f up %.0f' % (100*len(L)/len(dirs), o, s, np.median([l[1] for l in L]), -np.degrees(np.arctan2(m[0], m[2])), np.degrees(np.arcsin(m[1]))))
    sys.exit(total > 0)
