"""Writes every JSON definition, the instrument sheet and the HUD of the pack."""
import json, os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from perf import SPEC
import dash
WHEEL, CLUSTER, SCREEN, TILT = (-.170,-.285), (-.030,-.062,15), (-.050,-.090,17,-13), 18            # same numbers as cabin.py
ID = 'apexsc'; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'); A = f'{ROOT}/assets/{ID}'; SC = 1.10
r4 = lambda v: [round(float(x), 4) for x in v]
def dump(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(d, open(p, 'w'), indent=1)
def vis(v, a=1, b=1, **k): return dict(animationType='visibility', variable=v, clampMin=a, clampMax=b, **k)
def tr(v, axis, off=0, lo=0, hi=0, **k): return dict(animationType='translation', variable=v, axis=r4(axis), offset=off, clampMin=lo, clampMax=hi, **k)
def rot(v, c, axis, off=0, lo=0, hi=0, **k): return dict(animationType='rotation', variable=v, centerPoint=r4(c), axis=r4(axis), offset=off, clampMin=lo, clampMax=hi, **k)
def objs(kind, n):
    V, O = [], {}
    for l in open(f'{A}/objmodels/{kind}/{n}.obj'):
        p = l.split()
        if p[0] == 'v': V.append([float(x) for x in p[1:]])
        elif p[0] == 'o': cur = O.setdefault(p[1], set())
        elif p[0] == 'f': cur.update(int(q.split('/')[0])-1 for q in p[1:])
    V = np.array(V); return {k: V[list(v)] for k, v in O.items()}

# ------------------------------------------------------------------ vehicles
CARS = dict(
 tempesta=dict(glow='FF7A24', name='Tempesta VR-12', desc='Naturally aspirated V12 wedge with scissor doors and all-wheel drive.', eng='v12', ey=.47, ez=-1.10, wells=(1.30,-1.40), ay=.34, dx=.34, dash=(.62,.735),
  hinge=(.93,.62,.84), door=(74,-5,-4), plate=(.655,-2.341), ex=[(.075,.525,-2.42)], seat='_orange', rim='_black', cube='minecraft:gold_ingot:4', drive=[2,3,4,5], wing=(.075,9), wh=1.06,
  subs=dict(_orange=('Arancio','orange_dye'),_verde=('Verde','lime_dye'),_yellow=('Giallo','yellow_dye'),_white=('Bianco','white_dye'),_black=('Nero','black_dye'),_purple=('Viola','purple_dye')), steer=-.10),
 strale=dict(glow='FF3A24', name='Strale GT-8', desc='Lightweight twin-turbo V8 berlinetta. Rear-wheel drive, butterfly doors.', eng='v8', ey=.47, ez=-1.06, wells=(1.28,-1.32), ay=.335, dx=.335, dash=(.62,.745),
  hinge=(.88,.62,.80), door=(58,-30,-16), plate=(.60,-2.181), ex=[(.36,.45,-2.18),(.47,.45,-2.18)], seat='_red', rim='_silver', cube='minecraft:iron_ingot:8', drive=[4,5], wing=(.055,7), wh=1.09,
  subs=dict(_red=('Rosso','red_dye'),_yellow=('Giallo','yellow_dye'),_blue=('Blu Racing','blue_dye'),_silver=('Argento','light_gray_dye'),_white=('Bianco','white_dye'),_racing=('British Racing Green','green_dye')), steer=-.06),
 corvus=dict(glow='6EC4FF', name='Corvus W-16', desc='Quad-turbo W16 grand-touring hypercar. Built to pass 400 km/h.', eng='w16', ey=.50, ez=-1.10, wells=(1.36,-1.35), ay=.355, dx=.34, dash=(.62,.785),
  hinge=(.93,.62,.84), door=(4,-62,0), plate=(.655,-2.241), ex=[(.085,.385,-2.25),(.235,.385,-2.23)], seat='_blue', rim='_silver', cube='minecraft:diamond:4', drive=[2,3,4,5], wing=(.085,10), wh=1.14,
  subs=dict(_blue=('Azure / Midnight','blue_dye'),_carbon=('Silver / Carbon','light_gray_dye'),_red=('Red / Carbon','red_dye'),_pearl=('Pearl / Royal Blue','white_dye'),_gold=('Gold / Carbon','yellow_dye'),_black=('Nocturne','black_dye')), steer=-.12))
# cabin lights and driver display follow the paint
GLOW = dict(tempesta=dict(_orange='FF7A24',_verde='6CFF2E',_yellow='FFD21F',_white='F2F6FF',_black='FF7A24',_purple='A64DFF'),
 strale=dict(_red='FF3A24',_yellow='FFD21F',_blue='3F8CFF',_silver='DCE8F6',_white='F2F6FF',_racing='2FD673'),
 corvus=dict(_blue='4FA8FF',_carbon='DCE8F6',_red='FF3A24',_pearl='5C8CFF',_gold='FFB52E',_black='FF3A24'))
SEAT = dict(tempesta=dict(_orange='orange',_verde='green',_yellow='yellow',_white='white',_black='orange',_purple='purple'),
 strale=dict(_red='red',_yellow='yellow',_blue='blue',_silver='silver',_white='white',_racing='racing'), corvus=dict(_blue='blue',_carbon='silver',_red='red',_pearl='blue',_gold='gold',_black='red'))
SEATS = dict(red=('Red','red'), orange=('Orange','orange'), blue=('Blue','blue'), tan=('Tan','brown'), green=('Green','lime'), yellow=('Yellow','yellow'), white=('White','white'), silver=('Silver','light_gray'), purple=('Purple','purple'), gold=('Gold','orange'), racing=('Racing Green','green'))
tint = lambda v, c: dict(animationType='rotation', variable=v, centerPoint=[0,0,0], axis=list(c))              # on a light: adds this colour
def ambient(n):
    """One switch per paint: every paint sets its own constant, which adds its colour to the light."""
    on = [tr('running_light',(0,1,0)), tr('headlight',(0,1,0),hi=1)]                  # below full brightness the strip isn't drawn
    return on+[tint(f'apexsc_paint{k}', [round(int(h[i:i+2],16)/255,4) for i in (0,2,4)]) for k, h in GLOW[n].items()]
def doors(C, s):
    a = np.array(C['door'], float)*[1, s, s]; h = np.array(C['hinge'])*[s, 1, 1]*SC; side = 'left' if s > 0 else 'right'
    return [rot('door_'+side, h, a, duration=22, forwardsEasing='easeoutquad', reverseEasing='easeinquad', forwardsStartSound=f'{ID}:door_open', reverseEndSound=f'{ID}:door_close')]
def light(o, color, anim, comps=None, covered=False):
    d = dict(objectName=o, emissive=True, covered=covered, isElectric=True, color=color, brightnessAnimations=anim)
    if comps: d['blendableComponents'] = comps
    return d
def flare(p, ax, size, beam=None):
    d = dict(pos=r4(p), axis=ax, flareHeight=size, flareWidth=size)
    if beam: d.update(beamDiameter=beam[0], beamLength=beam[1])
    return d
def vehicle(n, C):
    s = SPEC[n]; O = objs('vehicles', n); cen = lambda o: O[o].mean(0); front = lambda o: [cen(o)[0], cen(o)[1], O[o][:,2].max()+.03]; back = lambda o: [cen(o)[0], cen(o)[1], O[o][:,2].min()-.03]
    anim, lights = [], []
    for side, sg in (('left',1),('right',-1)):
        anim += [dict(objectName='door_'+side, animations=doors(C, sg)), dict(objectName=f'glass_door_{side}_translucent', applyAfter='door_'+side, animations=[])]
        blink = [vis(side+'_turn_signal'), vis('0_9_9_cycle')]
        for q, f in (('light_turnf_',front),('light_turnr_',back)):
            o = q+side; assert o in O, (n, o)
            anim.append(dict(objectName=o, animations=blink)); lights.append(light(o, 'FF8A00', blink, [flare(f(o), [0,0,1 if 'nf' in o else -1], .45)]))
        o = 'light_drl_'+side; lights.append(light(o, 'F2F7FF', [tr('running_light',(0,1,0)), tr('headlight',(0,1,0),hi=1)], [flare(front(o), [0,0,1], .35)]))
        o = 'light_head_'+side; lights.append(light(o, 'F4F8FF', [vis('headlight')], [flare(front(o), [0,0,1], .9)]))
        o = 'light_tail_'+side; lights.append(light(o, 'FF1408', [tr('running_light',(0,1,0)), tr('headlight',(0,1,0)), tr('brake',(0,1,0),hi=1), tint('running_light',(.34,.02,.01)), tint('headlight',(.16,.01,.005)), tint('brake',(1,.08,.03))], [flare(back(o), [0,0,-1], .5)]))
        o = 'light_brake_core_'+side
        if o in O: lights.append(light(o, 'FF1408', [tr('brake',(0,1,0),hi=1)], [flare(back(o), [0,0,-1], .55)]))
    for o in O:
        if o.startswith('light_reverse'): lights.append(light(o, 'FFFFFF', [vis('engine_gear_1',-1,-1)], [flare(back(o), [0,0,-1], .5)]))
    zc, yc = C['dash']; sw = np.array([C['dx'], yc+WHEEL[0], zc+WHEEL[1]])*SC; ta = math.radians(TILT)
    anim += [dict(objectName='steering_wheel', animations=[rot('input_rudder', sw, (0,-2.6*math.sin(ta),2.6*math.cos(ta)))]),
             dict(objectName='pedal', animations=[rot('throttle', cen('pedal')+[0,.05,0], (18,0,0))]), dict(objectName='pedal_brake', animations=[rot('brake', cen('pedal_brake')+[0,.05,0], (18,0,0))]),
             dict(objectName='wing', animations=[tr('velocity_scaled', (0,C['wing'][0]/28,0), off=-C['wing'][0]*.55, lo=.0001, hi=C['wing'][0]),        # rises between ~55 and ~155 km/h
                                                 rot('velocity_scaled', O['wing'].mean(0), (-C['wing'][1]/28,0,0), off=C['wing'][1]*.55, lo=-C['wing'][1], hi=-.0001),
                                                 rot('brake', O['wing'].mean(0), (-16,0,0), duration=5)]),                                             # air brake
             dict(objectName='wiper', animations=[vis('rain_strength',0,0)] if False else [])]
    amb = ambient(n); lights.append(light('light_amb', C['glow'], amb))      # cabin lighting comes on with the lamps
    for side in ('left','right'): anim.append(dict(objectName='light_ambd_'+side, applyAfter='door_'+side, animations=[])); lights.append(light('light_ambd_'+side, C['glow'], amb))
    for o in O:                                                    # translucent pieces need no animation; listed implicitly
        pass
    W = lambda i: C['wells'][i]*SC; parts = [dict(pos=r4((0,C['ey']*SC,C['ez']*SC)), types=['engine_car'], minValue=.1, maxValue=1.2, linkedParts=C['drive'], defaultPart=f'{ID}:engine_{C["eng"]}')]
    for i in (0,1):
        for sg in (1,-1):
            w = dict(pos=r4((sg*(.83,.865)[i]*SC, C['ay']*SC, W(i))), types=['ground_wheel'], minValue=.70, maxValue=.80, defaultPart=f'{ID}:wheel_{n}{C["rim"]}')
            if i == 0: w['turnsWithSteer'] = True
            parts.append(w)
    for sg, side in ((1,'left'),(-1,'right')):
        p = dict(pos=r4((sg*.34*SC, .282*SC, -.10*SC)), types=['seat'], dismountPos=r4((sg*1.65,0,.1)), playerScale=[.78,.78,.78], defaultPart=f'{ID}:seat_sport{C["seat"]}', toneIndex=1, interactableVariables=[['door_'+side]])
        if sg > 0: p['isController'] = True
        parts.append(p)
    hw, L0, L1 = .98, -2.15, 2.15; cols = []; low = []
    for z in np.linspace(L0, L1, 7):
        for x in (-.66, 0, .66): cols.append(dict(pos=r4((x, .58, z)), width=.72, height=.62))
    for z in (-1.9,-.95,0,.95,1.9):
        for x in (-.45,.45): low.append(dict(pos=r4((x, 1.30, z)), width=.9, height=.10))  # must stay above 1 block (+ body pitch): any block contact here stops the car before a wheel can climb
    cabin = [dict(pos=r4((x, .98, z)), width=.62, height=.40) for x in (-.3,.3) for z in (-.65,-.1,.42)]
    groups = [dict(collisionTypes=['block'], collisions=low), dict(collisionTypes=['entity','vehicle','attack','bullet'], collisions=cols+cabin)]
    for sg, side in ((1,'left'),(-1,'right')):
        groups.append(dict(collisionTypes=['click'], applyAfter='door_'+side, collisions=[dict(pos=r4((sg*.93, .66, z)), width=.42, height=.78, action=dict(action='toggle', variable='door_'+side)) for z in (-.38,.0,.38,.72)]))
    e = C['eng']; big = lambda t, y_, w, u: round(w*SC/u*16, 6); at = lambda x, q, d: r4(np.array([x, yc+q[0]+math.sin(math.radians(q[2]))*d, zc+q[1]-math.cos(math.radians(q[2]))*d])*SC); yw = math.radians(SCREEN[3])
    ins = [dict(pos=at(C['dx'], CLUSTER, .0012), rot=[CLUSTER[2],0,0], scale=big(0,0,.330,dash.CW), hudX=200, hudY=35, hudScale=.0001, optionalPartNumber=1, defaultInstrument=f'{ID}:tach_{e}'),       # driver display
           dict(pos=at(math.sin(-yw)*math.cos(math.radians(SCREEN[2]))*.0012, SCREEN, .0012), rot=[SCREEN[2],SCREEN[3],0], scale=big(0,0,.236,dash.SW), hudX=200, hudY=35, hudScale=.0001, optionalPartNumber=1, defaultInstrument=f'{ID}:speedo'),       # centre screen
           dict(pos=r4(np.array([C['dx'], yc-.2, zc])*SC), rot=[0,0,0], scale=.00001, hudX=200, hudY=35, hudScale=1, optionalPartNumber=1, defaultInstrument=f'{ID}:gauges')]                              # bottom-of-screen panel
    py, pz = C['plate']; ex = C['ex'][0] if len(C['ex']) == 1 else C['ex'][-1]; parts_ = []
    for sg in (1,-1):
        p = r4((sg*ex[0]*SC, ex[1]*SC, ex[2]*SC)); base = dict(spawningOrientation='entity', renderingOrientation='player', pos=p, initialVelocity=[0,0,-.06], spreadRandomness=[.01,.01,.02])
        parts_ += [dict(base, type='smoke', distance=0, spawnEveryTick=True, quantity=1, duration=14, transparency=.10, toTransparency=.0001, scale=.10, toScale=.45, color='C8C8D0', activeAnimations=[vis('engine_running_1'), vis('engine_rpm_1',1,2600), vis('0_1_3_cycle')]),
                   dict(base, type='flame', quantity=5, duration=5, scale=.35, toScale=.8, transparency=.95, isBright=True, color='FF9A3C', initialVelocity=[0,0,-.16], activeAnimations=[vis('engine_backfired_1')]),
                   dict(base, type='flame', quantity=2, duration=3, scale=.22, toScale=.45, transparency=.9, isBright=True, color='6FA8FF', initialVelocity=[0,0,-.14], activeAnimations=[vis('engine_clutch_upshift_1'), vis('engine_rpm_1',4200,99999)])]
    d = dict(general=dict(name=C['name'], description=C['desc'], health=400, materialLists=[['minecraft:iron_block:6','minecraft:glass_pane:6','minecraft:leather:6','minecraft:redstone:12',C['cube']]], repairMaterialLists=[['minecraft:iron_ingot:6']]),
     motorized=dict(emptyMass=s['mass'], fuelCapacity=9000, defaultFuelQty=4500, axleRatio=s['axle'], dragCoefficient=s['cd'], brakingFactor=1.35, steeringForceFactor=C['steer'], overSteer=.35 if n == 'strale' else .12, underSteer=.05 if n == 'strale' else .15,
      hasRunningLights=True, hasHeadlights=True, hasTurnSignals=True, halfHUDOnly=True, litVariable='running_light', panel='mts:default_car', hudTexture=f'{ID}:textures/hud.png', panelTextColor='E8ECF2', panelLitTextColor='FFB060', gearSequenceDuration=0, climbSpeed=.125, crashSpeedMin=22, crashSpeedMax=22.2, crashSpeedDestroyed=22.2),
     definitions=[dict(subName=k, name=f'{C["name"]} - {t}', extraMaterialLists=[[f'minecraft:{dye}:2']], partTones=['_'+SEAT[n][k]], constants=[f'apexsc_paint{k}'], secondaryTextColors=[GLOW[n][k]]) for k, (t, dye) in C['subs'].items()],
     parts=parts, collisionGroups=groups, instruments=ins,
     customKeybinds=[dict(name='Left Door', keyIndex=1, action=dict(action='toggle', variable='door_left')), dict(name='Right Door', keyIndex=2, action=dict(action='toggle', variable='door_right'))],
     rendering=dict(modelType='obj', customVariables=['door_left','door_right'], animatedObjects=anim, lightObjects=lights,
      textObjects=[dict(pos=r4((0, py*SC+.037, pz*SC-.006)), rot=[0,180,0], scale=.145, wrapWidth=6, autoScale=True, fieldName='License Plate', defaultText='APEX 001', maxLength=8, color='15181C')],
      sounds=[dict(name=f'{ID}:horn_{n}', looping=True, activeAnimations=[vis('horn')]), dict(name=f'{ID}:blinker', isInterior=True, activeAnimations=[vis('left_turn_signal'), vis('0_9_9_cycle')]), dict(name=f'{ID}:blinker', isInterior=True, activeAnimations=[vis('right_turn_signal'), vis('0_9_9_cycle')])], particles=parts_))
    dump(f'{A}/jsondefs/vehicles/{n}.json', d); return d

# ------------------------------------------------------------------ parts
ENG = dict(v12=dict(name='6.5L V12', car='tempesta', mass=265, desc='Naturally aspirated 60-degree V12. Screams to 8,700 rpm.', loops=(1100,4000,7800), mat='minecraft:iron_block:3'),
           v8=dict(name='3.9L Twin-Turbo V8', car='strale', mass=190, desc='Flat-plane twin-turbo V8. Light, sharp and loud.', loops=(950,3600,7200), mat='minecraft:iron_block:2'),
           w16=dict(name='8.0L Quad-Turbo W16', car='corvus', mass=420, desc='Sixteen cylinders and four turbochargers. Enormous torque.', loops=(800,3000,6000), mat='minecraft:iron_block:5'))
def engine(e, E):
    s = SPEC[E['car']]; a, b, c = E['loops']; m = s['maxr']; far = dict(maxDistance=80)  # never set minDistance: IV mutes a sound closer than that, and the driver sits ~1.2 blocks from the engine
    on = [vis('engine_powered')]; pitch = lambda q: [tr('engine_rpm', (0,1/q,0), lo=.5, hi=2)]
    up = lambda r0, r1: tr('engine_rpm', (0,1/(r1-r0),0), off=-r0/(r1-r0), lo=.0001, hi=1); down = lambda r0, r1: tr('engine_rpm', (0,-1/(r1-r0),0), off=r0/(r1-r0), lo=-1, hi=-.0001)
    x1, x2 = (a+b)/2*.75, (b+c)/2*.86; w1, w2 = x1*1.55, x2*1.35; S = f'{ID}:{e}_'
    snd = [dict(name=S+'start', activeAnimations=[vis('engine_running')]), dict(name=S+'stop', activeAnimations=[vis('engine_running',0,0)]), dict(name=f'{ID}:crank', looping=True, activeAnimations=[vis('engine_starter')], pitchAnimations=[tr('electric_power',(0,.06,0),off=.35,hi=1.1)]),
           dict(name=S+'backfire', activeAnimations=[vis('engine_backfired')], forceSound=True), dict(name=f'{ID}:shift', isInterior=True, activeAnimations=[vis('engine_gearshift',-99,-.5)] if False else [vis('engine_clutch_upshift')]),
           dict(name=S+'idle', looping=True, activeAnimations=on, volumeAnimations=[tr('#1',(0,.85,0)), down(x1,w1)], pitchAnimations=pitch(a)),
           dict(name=S+'mid', looping=True, activeAnimations=on, volumeAnimations=[up(x1,w1), down(x2,w2)], pitchAnimations=pitch(b)),
           dict(name=S+'high', looping=True, activeAnimations=on, volumeAnimations=[up(x2,w2)], pitchAnimations=pitch(c))]
    for q in snd: q.update(far)
    if s['sc']: snd.append(dict(name=f'{ID}:blowoff', activeAnimations=[vis('engine_clutch_upshift'), vis('engine_rpm',3500,99999)], maxDistance=40))
    g = s['g']; n = len(g); u = int(s['safe']*.86); dn = int(s['safe']*.42)
    dump(f'{A}/jsondefs/parts/engine_{e}.json', dict(
     general=dict(name=E['name'], description=E['desc'], materialLists=[[E['mat'],'minecraft:copper_ingot:8','minecraft:redstone:8','minecraft:piston:4']], health=200),
     generic=dict(type='engine_car', width=.8, height=.7, mass=E['mass'], mustBeRemovedByScrewdriver=False),
     engine=dict(type='normal', fuelType='gasoline', isAutomatic=True, starterPower=60, shiftSpeed=4, clutchTime=2, revResistance=8, maxRPM=m, maxSafeRPM=s['safe'], idleRPM=s['idle'], startRPM=int(s['idle']*.5), stallRPM=int(s['idle']*.4), revlimitRPM=s['safe']+150, revlimitBounce=6,
      engineWearFactor=.25, engineWinddownRate=12, fuelConsumption=s['fc'], superchargerFuelConsumption=s['sc'], superchargerEfficiency=s['eff'], gearRatios=g, upShiftRPM=[u]*n, downShiftRPM=[dn]*n),
     definitions=[dict(subName='', extraMaterialLists=[[]])], rendering=dict(modelType='obj', sounds=snd)))
def wheel(n, mu, nm):
    smoke = lambda v: dict(type='generic', spawningOrientation='world', renderingOrientation='player', spawnEveryTick=True, quantity=1, duration=95, durationRandomness=35, transparency=.30, toTransparency=.0001, fadeInTransparencyTime=4, scale=5.0, toScale=34.0, ignoreCollision=True,
        textureList=[f'{ID}:textures/particles/smoke_{i}.png' for i in range(6)], randomTexture=True, color='F2F2F4', pos=[0,-.22,0], initialVelocity=[0,.22,0], spreadRandomness=[.35,.12,.35], relativeInheritedVelocityFactor=[.22,0,.22], movementDuration=70, movementVelocity=[0,.0003,0], activeAnimations=[vis(v), vis('ground_onground')])
    dump(f'{A}/jsondefs/parts/wheel_{n}.json', dict(general=dict(name=nm+' Wheel', description='Forged alloy with carbon-ceramic disc and semi-slick tyre.', materialLists=[['minecraft:iron_ingot:3','minecraft:black_wool:2','minecraft:leather:2']], health=100),
     generic=dict(type='ground_wheel', width=.32, height=.748, mass=22), ground=dict(isWheel=True, width=.32, height=.748, flatHeight=.60, climbHeight=1.5, motiveFriction=mu, lateralFriction=1.15, wetFrictionPenalty=-.10, frictionModifiers=dict(snow=-.25, ice=-.45, sand=-.10, gravel=-.08)),
     definitions=[dict(subName='_'+k, name=f'{nm} Wheel - {k.title()}', extraMaterialLists=[[f'minecraft:{q}:1']]) for k, q in (('black','black_dye'),('silver','iron_nugget'),('bronze','copper_ingot'))], rendering=dict(modelType='obj', particles=[smoke('ground_skidding'), smoke('ground_slipping')])))
def seat():
    dump(f'{A}/jsondefs/parts/seat_sport.json', dict(general=dict(name='Carbon Bucket Seat', description='Carbon shell, leather bolsters, four-point belts.', materialLists=[['minecraft:leather:3','minecraft:iron_ingot:1']], health=50), generic=dict(type='seat', width=.5, height=.5, mass=14), seat=dict(),
     definitions=[dict(subName='_'+k, name=f'Carbon Bucket Seat - {t}', extraMaterialLists=[[f'minecraft:{q}_dye:{2 if k == "gold" else 1}']]) for k, (t, q) in SEATS.items()], rendering=dict(modelType='obj')))

# ------------------------------------------------------------------ gauges + HUD
def font(px, b=True):
    import glob
    c = glob.glob(f'/usr/share/fonts/**/DejaVuSans{"-Bold" if b else ""}.ttf', recursive=True) + glob.glob(f'/usr/share/fonts/**/*{"Bold" if b else "Regular"}*.ttf', recursive=True); return ImageFont.truetype(c[0], px)
Q = 4
def instruments():
    Image.new('RGBA', (16,16), (10,12,16,255)).save(f'{A}/textures/instruments.png'); fd = f'{A}/textures/fonts/apex'; dash.font_page(fd+'/unicode_page_00.png'); dash.pages(fd); dash.nav_glyphs(f'{A}/textures/nav_glyphs.png')
    def out(n, name, desc, comps): dump(f'{A}/jsondefs/instruments/{n}.json', dict(general=dict(name=name, description=desc, materialLists=[['minecraft:iron_ingot:1','minecraft:glass_pane:1','minecraft:redstone:2']]), textureName='instruments.png', components=comps))
    for i, e in enumerate(('v12','v8','w16')): out('tach_'+e, f'Driver Display ({ENG[e]["name"]})', 'Digital cluster: revs, gear, speed, fuel and temperature.', dash.cluster_def(i, e))
    out('speedo', 'Centre Screen', 'Navigation screen with live speed, fuel and engine temperature.', dash.screen_def()); out('gauges', 'Driving Panel', 'Shown along the bottom of the screen while driving.', dash.hud_def())
    # HUD strip (400x140 inside a 512x256 image; only the top 70 px show, half-HUD)
    for lit in (0,1):
        W, H = 400*Q, 140*Q; yy, xx = np.mgrid[0:H,0:W]; s = 5*Q; k = ((xx//s+yy//s) % 4 < 2); g = np.where(k, 34, 22)+6*np.sin(xx/s*np.pi)**2*k; g = g*(1.25-.5*yy/H); a = np.stack([g,g*1.01,g*1.05,g*0+255],-1).clip(0,255).astype('u1'); h = Image.fromarray(a,'RGBA'); m = Image.new('L',(W,H),0)
        ImageDraw.Draw(m).polygon([(62*Q,H),(70*Q,20*Q),(92*Q,6*Q),(152*Q,6*Q),(166*Q,0),(234*Q,0),(248*Q,6*Q),(308*Q,6*Q),(330*Q,20*Q),(338*Q,H)], fill=255); h.putalpha(m); d = ImageDraw.Draw(h); col = (255,130,40,255) if lit else (150,154,162,255)
        d.line([(63*Q,H),(71*Q,21*Q),(92.5*Q,7*Q),(152*Q,7*Q),(166*Q,1*Q),(234*Q,1*Q),(248*Q,7*Q),(307.5*Q,7*Q),(329*Q,21*Q),(337*Q,H)], fill=col, width=int(1.5*Q)); h = h.resize((400,140), Image.LANCZOS); o = Image.new('RGBA',(512,256),(0,0,0,0)); o.paste(h,(0,0)); o.save(f'{A}/textures/hud{"_lit" if lit else ""}.png')

def all_items():
    """(registry name, class, file name, kind, model, texture)"""
    R = []
    for n, C in CARS.items(): R += [(n+k, 'vehicles', n, k) for k in C['subs']]
    for e in ENG: R.append(('engine_'+e, 'parts', 'engine_'+e, ''))
    for n in CARS: R += [(f'wheel_{n}_{k}', 'parts', 'wheel_'+n, '_'+k) for k in ('black','silver','bronze')]
    R += [(f'seat_sport_{k}', 'parts', 'seat_sport', '_'+k) for k in SEATS]
    R += [(k, 'instruments', k, '') for k in ('tach_v12','tach_v8','tach_w16','speedo','gauges')]; return R
if __name__ == '__main__':
    for n, C in CARS.items(): vehicle(n, C)
    for e, E in ENG.items(): engine(e, E)
    for n in CARS: wheel(n, SPEC[n]['mu'], CARS[n]['name'].split()[0])
    seat(); instruments()
    for reg, cls, _, _ in all_items():
        dump(f'{ROOT}/assets/mts/models/item/{ID}.{reg}.json', dict(parent='minecraft:item/generated', textures=dict(layer0=f'{ID}:item/{cls}/{reg}'))); dump(f'{ROOT}/assets/mts/items/{ID}.{reg}.json', dict(model=dict(type='minecraft:model', model=f'mts:item/{ID}.{reg}')))
    dump(f'{A}/packdefinition.json', dict(packID=ID, packName='Apex Supercars', packItem='tempesta_orange', fileStructure=0)); print('items', len(all_items()))
