"""Replays Immersive Vehicles' sound rules for a start / rev / stop cycle. usage: check_sounds.py <jsondefs dir>"""
import json, sys, math, glob
def val(a, V):
    v = float(a['variable'][1:]) if a['variable'][0] == '#' else V.get(a['variable'], 0)
    if 'axis' not in a: return v
    v = v*a['axis'][1]+a.get('offset',0); lo, hi = a.get('clampMin',0), a.get('clampMax',0)
    return lo if lo and v < lo else hi if hi and v > hi else v
bad = 0
for f in sorted(glob.glob(sys.argv[1]+'/parts/engine_*.json')):
    d = json.load(open(f)); snd = d['rendering']['sounds']; idle, mx = d['engine']['idleRPM'], d['engine']['maxSafeRPM']
    for dist in (1.18, 5, 20):
        armed, starts, quiet, lo = set(), {}, 0, 9
        for t in range(400):
            run = 60 <= t < 340; r = 0 if t < 60 else idle if t < 100 else idle+(mx-idle)*min(1,(t-100)/160)
            V = dict(engine_running=run, engine_powered=run, engine_starter=40 <= t < 60, engine_rpm=r, engine_clutch_upshift=t in (180,181,220,221), electric_power=12); loop = 0
            for i, s in enumerate(snd):
                on = all(a['clampMin'] <= val(a, V) <= a['clampMax'] for a in s['activeAnimations'])
                if not s.get('looping') and not s.get('forceSound'):
                    if on: on = i in armed; armed.discard(i)
                    else: armed.add(i)
                on = on and s.get('minDistance',0) <= dist < s.get('maxDistance',32)
                if not on: continue
                if s.get('looping'):
                    va = s.get('volumeAnimations'); v = max(0, min(1, sum(val(a, V) for a in va))) if va else 1; v *= 1-dist/s.get('maxDistance',32); loop += v*('_' in s['name'])
                else: starts[s['name'].split(':')[1]] = starts.get(s['name'].split(':')[1],0)+1
            if run: quiet += loop < .05; lo = min(lo, loop)
        ok = not quiet and all(n <= 2 for n in starts.values()); bad += not ok
        print('ok ' if ok else 'BAD', f.split('/')[-1][:-5], f'{dist} blocks: silent {quiet}/280 running ticks, lowest engine level {lo:.2f}, one-shots started {starts}')
sys.exit(bad > 0)
