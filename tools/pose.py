import sys, bpy, numpy as np, mcview, gen
from mathutils import Matrix, Vector
bpy.ops.wm.read_factory_settings(use_empty=True); n, sub, out = sys.argv[1:4]; C = gen.CARS[n]; xf = {}
for s, side in ((1,'left'),(-1,'right')):
    a = gen.doors(C, s)[0]; v = Vector(a['axis']); M = Matrix.Rotation(np.radians(v.length), 3, v.normalized())
    for o in ('door_'+side, f'glass_door_{side}_translucent'): xf[o] = (np.array(a['centerPoint']), M)
lit = {}
for l in gen.objs('vehicles', n):
    if l.startswith(('light_drl','light_head')): lit[l] = (.9,.95,1)
    if l.startswith(('light_tail','light_brake')): lit[l] = (1,.02,.01)
    if l.startswith('light_turn') and 'left' in l: lit[l] = (1,.30,0)
mcview.car(n, sub, C['rim'], C['seat'], steer=20, xf=xf, lit=lit)
mcview.shoot(out, [((4.6,1.9,4.6),(0,.6,.1)), ((3.6,1.5,-5.2),(0,.6,-.4))], (900,540), 42)
