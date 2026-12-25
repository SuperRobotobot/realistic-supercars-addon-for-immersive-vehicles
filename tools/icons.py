import sys, os, bpy
from PIL import Image
import mcview, gen
A = gen.A; job, of = int(sys.argv[1]), int(sys.argv[2]); T = os.environ.get('TMPDIR', '/tmp') + f'/_ic{job}'
V = dict(vehicles=((5.0,2.3,6.0),(0,.50,.05),5.05), wheel=((3,.7,1.6),(0,0,0),.86), seat=((2.2,1.4,2.6),(0,.28,-.08),1.12), engine=((2.0,1.8,2.2),(0,.10,-.05),1.25))
for i, (reg, cls, model, sub) in enumerate(gen.all_items()):
    if i % of != job: continue
    if cls == 'instruments':
        k = ['tach_v12','tach_v8','tach_w16','speedo','gauges'].index(reg); import dash; im = Image.new('RGBA', (300,300), (0,0,0,0))
        if k < 3: p = dash.cluster(dash.THEME[reg[5:]]); im.paste(p.crop((int((dash.CW/2-75)*4),0,int((dash.CW/2+75)*4),600)).resize((300,300), Image.LANCZOS), (0,0))
        elif k == 3: im.paste(dash.screen().resize((300,167), Image.LANCZOS), (0,66))
        else: p = dash.plate(); im.paste(p.resize((300,round(300*p.height/p.width)), Image.LANCZOS), (0,123))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if cls == 'vehicles': c = gen.CARS[model]; mcview.car(model, sub, c['rim'], c['seat']); v = V['vehicles']
        else: mcview.load('parts', model, model+sub); v = V[model.split('_')[0]]
        mcview.shoot(T, [v[:2]], (256,256), transparent=True, samples=16, ortho=v[2]); im = Image.open(T+'_0.png').convert('RGBA')
    im = im.resize((64,64), Image.LANCZOS)
    for d in ('item','items'): os.makedirs(f'{A}/textures/{d}/{cls}', exist_ok=True); im.save(f'{A}/textures/{d}/{cls}/{reg}.png')
