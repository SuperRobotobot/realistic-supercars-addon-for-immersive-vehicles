"""Digital instruments: driver display (one per engine), centre screen and bottom-of-screen panel.
Immersive Vehicles 26.1 draws HUD instruments behind the visible depth range and always shows its own plain metal plate, so the
bottom panel is made only of text components with a custom font: text is the one element whose depth a pack can set.
Picture components on the dashboard are no use either (drawn before the body without writing depth, so the dash paints over them).
Everything here is therefore text: artwork is cut into full-cell glyphs, live values and the pointer are glyphs on top."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
F = '/usr/share/fonts/opentype/inter/InterDisplay-%s.otf'; Q = 2                 # sheet pixels per unit
fnt = lambda px, w='Bold': ImageFont.truetype(F % w, float(px))
THEME = dict(v12=dict(acc=(255,112,20), hot=(255,40,24), name='TEMPESTA', sub='VR-12', max=10, safe=8.7), v8=dict(acc=(255,48,36), hot=(255,200,40), name='STRALE', sub='GT-8', max=9, safe=8), w16=dict(acc=(110,190,255), hot=(255,60,44), name='CORVUS', sub='W-16', max=8, safe=6.8))
CW, CH = 525, 150; SW, SH = 342, 190;        # multiples of the tile size
PX = 48; CT, ST = 37.5, 38; PAGE = dict(v12=1, v8=2, w16=3, nav=4, v12_a=5, v8_a=6, w16_a=7); BAR = 118; HUDZ = 700                       # HUDZ lifts the panel into the visible range
def pol(cx, cy, r, a): a = math.radians(a-90); return cx+r*math.cos(a), cy+r*math.sin(a)
A0, A1 = -130, 130
def cluster(t, accent=False):
    """The neutral artwork, or (accent) the white parts that the game tints in the car's colour."""
    s = 4; I = Image.new('RGBA', (CW*s,CH*s), (5,6,9,255)); d = ImageDraw.Draw(I); hot = t['hot']; J = Image.new('RGBA', I.size, (255,255,255,0)); e = ImageDraw.Draw(J); T = lambda x, y, q, px, col=(226,232,240), w='Bold', a='mm': d.text((x*s,y*s), q, font=fnt(px*s,w), fill=col+(255,), anchor=a)
    yy, xx = np.mgrid[0:CH*s,0:CW*s]; g = np.exp(-(((xx/s-CW/2)/150)**2+((yy/s-CH*.5)/95)**2)); a = np.array(I).astype('f'); a[...,:3] += g[...,None]*np.array((150,165,185))*.13; I = Image.fromarray(a.clip(0,255).astype('u1'),'RGBA'); d = ImageDraw.Draw(I)
    cx, cy, R = CW/2, CH/2+3, 70
    for sg in (1,-1):                                   # frame lines running out of the dial
        e.line([((cx+sg*64)*s,12*s),((cx+sg*96)*s,12*s),((cx+sg*108)*s,24*s),((cx+sg*250)*s,24*s)], fill=(96,96,96,255), width=int(1.6*s)); e.line([((cx+sg*64)*s,140*s),((cx+sg*96)*s,140*s),((cx+sg*108)*s,128*s),((cx+sg*250)*s,128*s)], fill=(96,96,96,255), width=int(1.6*s))
    bb = lambda r: [(cx-r)*s,(cy-r)*s,(cx+r)*s,(cy+r)*s]; an = lambda v: A0+(A1-A0)*v/t['max']
    d.ellipse(bb(R+2), fill=(9,10,14,255), outline=(70,74,84,255), width=int(1.5*s)); d.arc(bb(R-2), A0-90, A1-90, fill=(48,52,60,255), width=5*s); d.arc(bb(R-2), an(t['safe'])-90, A1-90, fill=hot+(255,), width=5*s); d.ellipse(bb(33), fill=(13,15,20,255)); e.ellipse(bb(33), outline=(255,)*4, width=int(1.8*s))
    for i in range(t['max']*5+1):
        v = i/5; M = i%5 == 0; col = hot if v >= t['safe'] else (232,238,246); d.line([tuple(q*s for q in pol(cx,cy,R-4,an(v))), tuple(q*s for q in pol(cx,cy,R-(14 if M else 9),an(v)))], fill=col+(255,), width=int((2.2 if M else 1.0)*s))
        if M: x, y = pol(cx,cy,R-22,an(v)); T(x, y, str(int(v)), 12.5, col)
    T(cx, cy+50, 'x1000', 6.5, (150,158,170), 'Medium')
    T(92, 104, 'km/h', 15, (150,158,170), 'SemiBold'); [e.text((x*s,14*s), q, font=fnt(11*s,'Black'), fill=(255,)*4, anchor='mm') for x, q in ((92,t['name']),(428,t['sub']))]
    for y, q in ((46,'FUEL'),(88,'TEMP')): T(370, y, q, 11, (200,206,216), 'SemiBold', 'lm'); d.rounded_rectangle([367*s,(y+9)*s,(367+BAR+6)*s,(y+25)*s], 4*s, outline=(80,86,98,255), width=int(1.2*s))
    return J if accent else I
def screen():
    s = 4; I = Image.new('RGBA', (SW*s,SH*s), (7,10,15,255)); d = ImageDraw.Draw(I); T = lambda x, y, q, px, col=(226,232,240), w='SemiBold', a='mm': d.text((x*s,y*s), q, font=fnt(px*s,w), fill=col+(255,), anchor=a); rng = np.random.default_rng(4)
    m = Image.new('RGBA', (208*s,146*s), (13,20,29,255)); e = ImageDraw.Draw(m); L = lambda P, w, c: e.line([(x*s,y*s) for x, y in P], fill=c+(255,), width=int(w*s), joint='curve')
    e.polygon([(x*s,y*s) for x, y in ((0,96),(40,88),(74,104),(96,146),(0,146))], fill=(12,42,70,255)); e.polygon([(x*s,y*s) for x, y in ((126,0),(208,0),(208,46),(150,40))], fill=(16,46,30,255))
    for i in range(9): L([(-10+26*i,-10),(6+26*i,160)], 1.6, (34,46,60)); L([(-10,-4+20*i),(210,-22+20*i)], 1.6, (34,46,60))
    R = [(98,150),(98,112),(104,92),(126,78),(132,56),(120,34),(126,-6)]; L([(-10,70),(40,62),(98,66),(150,86),(210,82)], 5, (62,78,98)); L(R, 7, (18,78,150)); L(R, 4.4, (54,168,255)); e.polygon([(x*s,y*s) for x, y in ((98,100),(106,120),(98,115),(90,120))], fill=(255,255,255,255), outline=(20,60,110,255))
    I.paste(m, (6*s,24*s)); d.rounded_rectangle([5*s,23*s,215*s,171*s], 5*s, outline=(52,66,84,255), width=int(1.6*s)); T(10, 12, 'APEX', 12, (255,255,255), 'Black', 'lm'); T(50, 12, 'NAVIGATION', 8.5, (120,180,240), 'SemiBold', 'lm')
    for i, (q, u, c) in enumerate((('SPEED','km/h',(120,190,255)),('FUEL','%',(255,176,60)),('ENGINE','\u00b0C',(255,96,72)))):
        y = 23+i*50; d.rounded_rectangle([222*s,y*s,336*s,(y+46)*s], 5*s, fill=(15,20,28,255), outline=(46,56,70,255), width=int(1.2*s)); d.rectangle([222*s,(y+7)*s,224.5*s,(y+39)*s], fill=c+(255,)); T(231, y+9, q, 8.5, (150,160,174), 'SemiBold', 'lm'); T(330, y+35, u, 9.5, (170,178,190), 'SemiBold', 'rm')
    for i, q in enumerate(('MAP','MEDIA','CLIMATE','DRIVE','CAR')): T(30+i*67.5, 181, q, 8.5, (255,255,255) if i == 0 else (120,130,144), 'Bold'); 
    d.line([(18*s,187.5*s),(42*s,187.5*s)], fill=(54,168,255,255), width=int(2*s)); return I
def tiles(img, cols, rows, path, first=0):
    P = Image.new('RGBA', (16*PX,16*PX), (0,0,0,0)); I = img.resize((cols*PX,rows*PX), Image.LANCZOS)
    for k in range(cols*rows): q = first+k; P.paste(I.crop((k%cols*PX,k//cols*PX,k%cols*PX+PX,k//cols*PX+PX)), (q%16*PX,q//16*PX))
    P.save(path)
FIRST = 0x20                                            # start of the tiles on their page (keeps clear of code 274, which the mod treats specially)
def tile_rows(page, cols, rows): return [''.join(chr(page*256+FIRST+r*cols+c) for c in range(cols)) for r in range(rows)]
def pages(folder):
    """Font pages 1-7 hold the screens; the rest are blank so the mod does not load its whole default font a second time."""
    for e in ('v12','v8','w16'): tiles(cluster(THEME[e]), 14, 4, f'{folder}/unicode_page_{PAGE[e]:02x}.png', FIRST); tiles(cluster(THEME[e], True), 14, 4, f'{folder}/unicode_page_{PAGE[e+"_a"]:02x}.png', FIRST)
    tiles(screen(), 9, 5, f'{folder}/unicode_page_{PAGE["nav"]:02x}.png', FIRST)
    for i in range(8, 255): Image.new('LA', (16,16), (0,0)).save(f'{folder}/unicode_page_{i:02x}.png')

def nav_glyphs(path):
    """Letters for the live map (java/net/apexsc/NavMap.java), one 13x20 cell each."""
    q = '0123456789-XZNSEW '; k = 8; O = Image.new('L', (13*len(q),20), 0)
    for i, c in enumerate(q):
        I = Image.new('L', (13*k,20*k), 0); ImageDraw.Draw(I).text((6.5*k,10*k), c, font=fnt((13 if c == 'W' else 17)*k,'Bold'), fill=255, anchor='mm'); O.paste(I.resize((13,20), Image.LANCZOS), (13*i,0))
    w = Image.new('L', O.size, 255); Image.merge('RGBA', (w,w,w,O)).save(path)

# ---- font: 16x16 cells. ASCII, panel tiles from 0xB0, bar segments at 0xE4-0xE6
C = 64; TILE = [chr(0xB0+i) for i in range(51)]; SEG = '\u00e4\u00e5'; DOT = '\u00e6'
HX, HY, HS = 408, 72, 24                                # panel size and tile size in screen units
def plate():
    k = 8; W, H = HX*k, HY*k; yy, xx = np.mgrid[0:H,0:W]; s = 3*k; w = ((xx//s+yy//s) % 4 < 2); g = np.where(w, 30, 17)*(1.25-.55*yy/H)+3*np.sin(xx/s*np.pi)**2; g += 26*np.exp(-((yy/k-2)/2.2)**2); I = Image.fromarray(np.stack([g,g*1.02,g*1.08,g*0+255],-1).clip(0,255).astype('u1'),'RGBA'); d = ImageDraw.Draw(I); u = lambda *p: [(x+HX/2)*k if i%2 == 0 else (x+HY/2)*k for i, x in enumerate(p)]
    T = lambda x, y, q, px, col=(150,158,170), w_='Bold', a='mm': d.text(((x+HX/2)*k,(y+HY/2)*k), q, font=fnt(px*k,w_), fill=col+(255,), anchor=a)
    d.polygon(u(-190,-19,-44,-19,-34,-12,-34,40,-190,40), fill=(6,7,10,255), outline=(74,80,92,255), width=k); d.polygon(u(190,-19,44,-19,34,-12,34,40,190,40), fill=(6,7,10,255), outline=(74,80,92,255), width=k)
    hx = [(31*math.cos(math.radians(60*i)), 27.5*math.sin(math.radians(60*i))+9) for i in range(6)]; d.polygon(u(*[c for p in hx for c in p]), fill=(10,12,16,255), outline=(225,230,238,255), width=int(1.4*k)); d.rounded_rectangle(u(-192,-32,192,-21.5), 3*k, fill=(6,7,10,255), outline=(74,80,92,255), width=int(.8*k))
    for i in range(24): x = -187+i*15.6; d.polygon(u(x+2,-30,x+14.6,-30,x+12.6,-23.6,x,-23.6), fill=(58,22,20,255) if i >= 21 else (34,37,44,255))
    T(-66, 16, 'km/h', 11, (190,198,210), 'SemiBold')
    for y, q in ((-9,'FUEL'),(13,'TEMP')):
        T(48, y, q, 8, (205,212,222), 'Bold', 'lm')
        for i in range(10): d.rounded_rectangle(u(78+i*10.6,y-4,86.4+i*10.6,y+4), k, fill=(32,35,42,255))
    d.line(u(-204,-35.5,204,-35.5), fill=(150,156,168,255), width=k); return I.resize((17*C,3*C), Image.LANCZOS)
def font_page(path):
    P = Image.new('RGBA', (16*C,16*C), (255,255,255,0)); d = ImageDraw.Draw(P); f = fnt(200,'Bold'); b = f.getbbox('0', anchor='ls'); px = 200*C*.875/(b[3]-b[1])
    while True:                                         # largest size whose zero is exactly 56 pixels tall
        f = fnt(px,'Bold'); t_ = Image.new('L', (C*2,C*2), 0); ImageDraw.Draw(t_).text((C,C+C//2), '0', font=f, fill=255, anchor='ms'); r = (np.array(t_) >= 40).any(1).nonzero()[0]
        if r[-1]+1-r[0] <= 56: break
        px -= .5
    base = C+C//2-r[0]+4
    for o in range(33,127):
        q = chr(o); w = f.getlength(q); fx = f
        if w > C-4: fx = fnt(px*(C-4)/w,'Bold'); w = fx.getlength(q)
        cell = Image.new('L', (C,C), 0); ImageDraw.Draw(cell).text((C/2,base), q, font=fx, fill=255, anchor='ms'); n = np.array(cell); n[n < 40] = 0
        P.paste(Image.merge('RGBA', [Image.new('L',(C,C),255)]*3+[Image.fromarray(n)]), ((o%16)*C,(o//16)*C))
    z = np.array(P)[3*C:4*C,0:C,3]; r = (z > 0).any(1).nonzero()[0]; assert r[0] == 4 and r[-1]+1-r[0] == 56, r            # the mod measures the zero to size the font
    pl = plate()
    for i, q in enumerate(TILE): o = ord(q); P.paste(pl.crop(((i%17)*C,(i//17)*C,(i%17+1)*C,(i//17+1)*C)), ((o%16)*C,(o//16)*C))
    k = 8; S = Image.new('RGBA', (2*C*k,C*k), (255,255,255,0)); e = ImageDraw.Draw(S); e.polygon([(2*C*k*a,C*k*b_) for a, b_ in ((.143,.04),(.985,.04),(.857,.96),(.015,.96))], fill=(255,)*4); S = np.array(S.resize((2*C,C), Image.LANCZOS)); S[...,3] = np.maximum(S[...,3], 2); S = Image.fromarray(S)
    D = np.zeros((C,C,4),'u1')+255; D[...,3] = 2; D[2:-2,2:-2,3] = 255
    for o, cell in ((ord(SEG[0]),S.crop((0,0,C,C))),(ord(SEG[1]),S.crop((C,0,2*C,C))),(ord(DOT),Image.fromarray(D))): P.paste(cell, ((o%16)*C,(o//16)*C))
    for i, e in enumerate(('v12','v8','w16')):                                     # pointers
        k = 8; N = Image.new('RGBA', (C*k,C*k), (255,255,255,0)); g = ImageDraw.Draw(N); m = C*k/2; g.polygon([(m-6*k,C*k-1),(m+6*k,C*k-1),(m+2*k,k),(m-2*k,k)], fill=(255,)*4); g.polygon([(m-4*k,.5*C*k),(m+4*k,.5*C*k),(m+2*k,k),(m-2*k,k)], fill=THEME[e]['hot']+(255,)); o = 0xE7+i; P.paste(N.resize((C,C), Image.LANCZOS), ((o%16)*C,(o//16)*C))
    os.makedirs(os.path.dirname(path), exist_ok=True); P.save(path)

# ---- JSON components
vis = lambda v, a, b: dict(animationType='visibility', variable=v, clampMin=a, clampMax=b)
def text(x, y, scale, var, factor=1, fmt='%.0f', color='FFFFFF', z=.5, align=0, anims=None, off=.0001):
    d = dict(xCenter=0, yCenter=0, scale=1, textureXCenter=1000, textureYCenter=1000, textureWidth=1, textureHeight=1, alwaysLit=True, textFactor=1, textObject=dict(pos=[round(x,3),round(y,3),z], scale=scale, fontName='apexsc:apex', variableName=var, variableFactor=factor, variableOffset=off, variableFormat=fmt, defaultText='0', maxLength=64, color=color, lightsUp=True, renderPosition=align))
    if anims: d['animations'] = anims
    return d
def gear(x, y, s, z=.5):
    v = 'engine_gear_1'; return [text(x,y,s,v,1,'R','FF5040',z,anims=[vis(v,-9,-1)]), text(x,y,s,v,1,'N','78E68C',z,anims=[vis(v,0,0)]), text(x,y,s,v,1,'%.0f','FFFFFF',z,anims=[vis(v,1,12)])]
def art(page, cols, rows, t, z=0, color='FFFFFF'):
    return [text(0, rows*t/2-r*t-.5*t/8, t/8, 'fuel', 1, q, color, z) for r, q in enumerate(tile_rows(page, cols, rows))]
def bar(x, y, pitch, sc, z, cols):
    """Ten live segments; cols(i) gives the colour, x/y the centre of the first one."""
    for (var, k, o), yy in zip((('fuel',1,0),('engine_temp_1',1/105,15)), y):
        for i in range(10): yield text(x+i*pitch, yy+4*sc-.5*sc, sc, 'fuel', 1, DOT, cols(var, i), z, anims=[vis(var, round((i+.02)/10/k+o, 4), 9999)])
def seg_col(var, i): return ('FF4030' if i < 2 else 'FFB03C') if var == 'fuel' else ('FF4030' if i >= 8 else '6EC8FF')
def cluster_def(i, e):
    t = THEME[e]; cy = 3; H = '%02X%02X%02X' % t['acc']; N = text(0, -cy+68-2, 4, 'fuel', 1, chr(0xE7+i), z=2.5, anims=[dict(animationType='rotation', variable='engine_rpm_1', centerPoint=[0,0,0], axis=[0,0,round((A1-A0)/(t['max']*1000),6)], offset=A0, clampMin=A0, clampMax=A1+6)]); N['yCenter'] = cy
    A = art(PAGE[e+'_a'], 14, 4, CT, .75, H)
    for q in A: q['textObject']['inheritedColorIndex'] = 1           # tinted by the paint (secondaryTextColors)
    return art(PAGE[e], 14, 4, CT)+A+list(bar(376-CW/2, (CH/2-63,CH/2-105), 11.7, 1.32, 1.5, seg_col))+[N, text(92-CW/2, CH/2-38, 6.6, 'velocity_scaled', 3.6, z=2)]+gear(0, -cy+17.5, 5.0, 3)
def screen_def():
    x = 306-SW/2; f = lambda i: SH/2-(23+i*50)-18; return art(PAGE['nav'], 9, 5, ST)+[text(x-2,f(0),3.0,'velocity_scaled',3.6,align=2,z=2), text(x+8,f(1),3.0,'fuel',100,align=2,z=2), text(x+2,f(2),3.0,'engine_temp_1',1,align=2,z=2)]
def hud_def():
    Z = lambda i: HUDZ+i*2; D = []
    for r in range(3): D.append(text(0, HY/2-r*HS-.5*3, 3, 'fuel', 1, ''.join(TILE[r*17:r*17+17]), 'FFFFFF', Z(0)))
    for i in range(24): D.append(text(-187+i*15.6+7.3, 30.2-.5*.90, .905, 'fuel', 1, SEG, 'FF3020' if i >= 21 else 'FFB428' if i >= 16 else 'EAF2FF', Z(1), anims=[vis('engine_rpm_percent_1', round((i+.35)/24,4), 99)]))
    D += [text(-132, 11, 4.4, 'velocity_scaled', 3.6, z=Z(2))]+gear(0, 9, 5.2, Z(2))
    D += list(bar(82.2, (9,-13), 10.6, .99, Z(1), seg_col))
    return D
