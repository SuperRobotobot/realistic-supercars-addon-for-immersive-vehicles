import sys, importlib
from texpipe import *
import partmodels as pm
from carbuild import build
O,RD,Y,G,W,K,B,S = (.80,.17,.008),(.52,.008,.010),(.85,.52,.010),(.16,.52,.02),(.74,.75,.76),(.012,.012,.014),(.012,.075,.46),(.34,.35,.37)
CARS = dict(
 tempesta={'_orange':dict(paint=O,accent=(.62,.13,.01)),'_verde':dict(paint=G,accent=(.14,.42,.02)),'_yellow':dict(paint=Y,accent=(.70,.42,.01)),'_white':dict(paint=W,accent=(.45,.02,.02)),'_black':dict(paint=K,accent=(.62,.13,.01)),'_purple':dict(paint=(.17,.014,.36),accent=(.25,.04,.45))},
 strale={'_red':dict(paint=RD,accent=(.42,.012,.012)),'_yellow':dict(paint=Y,accent=(.05,.05,.05)),'_blue':dict(paint=B,accent=(.02,.09,.42),stripe=W),'_silver':dict(paint=S,accent=(.42,.012,.012)),'_white':dict(paint=W,accent=(.02,.09,.42)),'_racing':dict(paint=(.010,.085,.035),accent=(.38,.18,.06),stripe=(.75,.50,.02))},
 corvus={'_blue':dict(hide2=(0.26, 0.12, 0.05),thread=(0.6, 0.56, 0.48),paint=(.02,.17,.62),tone2=(.010,.016,.045),accent=(.03,.16,.50)),'_carbon':dict(hide2=(0.2, 0.018, 0.02),thread=(0.62, 0.6, 0.56),paint=S,tone2=K,accent=(.38,.18,.06)),'_red':dict(hide2=(0.42, 0.36, 0.28),thread=(0.3, 0.02, 0.02),paint=RD,tone2=K,accent=(.42,.012,.012)),'_pearl':dict(hide2=(0.022, 0.055, 0.17),thread=(0.7, 0.7, 0.72),paint=W,tone2=(.02,.12,.42),accent=(.38,.18,.06)),'_gold':dict(hide2=(0.26, 0.12, 0.05),thread=(0.7, 0.52, 0.22),paint=(.52,.29,.055),tone2=K,accent=(.40,.24,.05)),'_black':dict(hide2=(0.4, 0.34, 0.27),thread=(0.62, 0.6, 0.56),paint=(.030,.030,.034),tone2=K,accent=(.42,.012,.012))})
CAL = dict(tempesta=(.75,.42,.01), strale=(.60,.012,.012), corvus=(.02,.17,.62))
RIMS = {'_black':dict(rim=(.022,.022,.024),accent=(.4,.02,.02)),'_silver':dict(rim=(.42,.43,.45),accent=(.05,.05,.05)),'_bronze':dict(rim=(.30,.17,.07),accent=(.05,.05,.05))}
def car(n):
    C = importlib.import_module('car_'+n).CAR; parts = build(C); ay = C['axle_y']
    for tag,(z,r,_),x in zip('fr', C['wells'], (.83,.865)):
        o = pm.caliper(x, ay, z, -1 if tag == 'f' else 1); finish(o, None, 35); parts.append(('caliper_'+tag, o, 'pair'))
    for nm, src, thr in (('light_turnf','light_drl',0),('light_turnr','light_tail',dict(tempesta=.60,strale=.5,corvus=.42)[n])):   # amber copies shown only while blinking
        for o in [p[1] for p in parts if p[0] == src]:
            t = dup(o, nm); keep(t, lambda m, c, q: c.x > thr); recolor(t, 'amber'); offset_n(t, .003)
            if len(t.data.polygons): parts.append((nm, t, 'pair'))
    process('vehicles', n, parts, {k:dict(v,caliper=CAL[n]) for k,v in list(CARS[n].items())[:int(os.environ.get('NV', 9))]}, C, 2048)
if __name__ == '__main__':
    k, n = sys.argv[1], sys.argv[2]
    if k == 'car': car(n)
    if k == 'wheel': process('parts', 'wheel_'+n, pm.wheel(n), RIMS, {}, 1024, ground=False, dist=.15)
    if k == 'seat':
        P = pm.seat(); P[0][1].data.transform(__import__('mathutils').Matrix.Translation((0,-.097,0)))      # origin = where the rider sits
        process('parts', 'seat_sport', P, {'_red':dict(accent=(.42,.012,.012)),'_orange':dict(accent=(.62,.13,.01)),'_blue':dict(accent=(.02,.12,.45)),'_tan':dict(accent=(.38,.18,.06)),'_green':dict(accent=(.14,.42,.02)),
            '_yellow':dict(accent=(.70,.42,.01)),'_white':dict(accent=(.62,.63,.64)),'_silver':dict(accent=(.28,.29,.31)),'_purple':dict(accent=(.25,.04,.45)),'_gold':dict(accent=(.40,.24,.05)),'_racing':dict(accent=(.012,.12,.05))}, {}, 1024, ground=False, dist=.35)
    if k == 'engine': process('parts', 'engine_'+n, pm.engine({'v12':6,'v8':4,'w16':8}[n]), {'':dict(accent={'v12':(.62,.13,.01),'v8':(.50,.012,.012),'w16':(.02,.17,.62)}[n])}, {}, 1024, ground=False, dist=.25)
