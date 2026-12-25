"""Drives each car with the mod's own force equations (24.x source) to check 0-100, top speed and shifting."""
import math
SPEC = dict(
 tempesta=dict(mass=1575, axle=3.40, cd=.0723, h=.748, drv=4, mu=1.0, maxr=9400, safe=8700, idle=1000, fc=.54, sc=0, eff=0, g=[-2.9,0,4.03,3.2,2.5,1.94,1.5,1.16,.89]),
 strale=dict(mass=1390, axle=3.55, cd=.0505, h=.748, drv=2, mu=1.3, maxr=8700, safe=8000, idle=950, fc=.402, sc=.128, eff=1.0, g=[-2.9,0,3.95,3.12,2.44,1.91,1.49,1.16,.9]),
 corvus=dict(mass=1960, axle=2.90, cd=.0949, h=.748, drv=4, mu=1.15, maxr=7400, safe=6800, idle=800, fc=.774, sc=.348, eff=1.0, g=[-1.6,0,1.83,1.49,1.25,1.06,.91,.78,.67]))
def run(s, secs=60, shift=4, clutch=2):
    v = 0; g = 1; rpm = s['idle']; cool = cl = 0; T = {}; n = len(s['g'])-2; up = s['safe']*.86; dn = s['safe']*.42; mx = 0; spin = 0
    for t in range(secs*20):
        r = s['g'][g+1]*s['axle'] if cl == 0 else 0; tgt = s['maxr']; w = v/(math.pi*s['h']); F = 0
        if r: rpm += (w*1200*r-rpm)/s.get('rev', 8); rpm = max(rpm, s['idle']-150)
        else: rpm += (tgt-rpm)/30
        if r:
            F = (tgt-rpm)/s['maxr']*r*(s['fc']+s['sc']*s['eff'])*18; fr = s['drv']*s['mu']
            if abs(F/300) > fr: spin += 1; F *= s['mass']/1e5*fr/abs(F/300)
        v += (F-.5*1.225*v*v*5*s['cd'])/s['mass']; k = v*72; mx = max(mx, k)
        for q in (100, 200, 300):
            if k >= q and q not in T: T[q] = round(t/20, 1)
        cool = max(0, cool-1); cl = max(0, cl-1)
        if cool == 0 and cl == 0:
            if g < n and rpm > up: g += 1; cool = shift; cl = clutch
            elif g > 1 and rpm < dn: g -= 1; cool = shift; cl = clutch
        if t in (20*5, 20*10, 20*20, 20*40): T[f'g@{t//20}s'] = (g, round(rpm), round(k))
    return round(mx), T, g, round(rpm), 'spin', spin
if __name__ == '__main__':
    for n, s in SPEC.items(): print(n, *run(s))
