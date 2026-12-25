import sys, importlib, tempfile
from carbuild import *; from clay import *
COL=dict(paint=(.75,.22,.01,.25),glass=(.02,.025,.03,.05),lens=(.8,.85,.9,.05),mesh=(.012,.012,.012,.6),dark=(.02,.02,.02,.7),well=(.01,.01,.01,.9),carbon=(.03,.03,.035,.3),gloss=(.01,.01,.01,.15),
 trim=(.02,.02,.02,.5),jamb=(.03,.03,.03,.6),interior=(.03,.03,.032,.8),leather=(.04,.035,.035,.6),accent=(.7,.2,.01,.5),chrome=(.6,.6,.62,.2),led=(1,1,1,.3),lampglass=(.8,.9,1,.1),lampdark=(.02,.02,.02,.4),tailred=(.8,.01,.01,.3),
 plate=(.8,.8,.8,.5),mirror=(.7,.75,.8,.02),screen=(.02,.1,.2,.2),red=(.7,.02,.02,.4),tyre=(.015,.015,.015,.8),soot=(.01,.01,.01,.9))
def shade():
    for m in bpy.data.materials:
        c=COL.get(m.name.split('.')[0],(1,0,1,.5)); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value=(*c[:3],1); b.inputs['Roughness'].default_value=c[3]
        if m.name in('chrome','mirror'): b.inputs['Metallic'].default_value=1
        if m.name=='paint': b.inputs['Coat Weight'].default_value=1
        if m.name in('glass','lens'): b.inputs['Alpha'].default_value=.45 if m.name=='glass' else .12
if __name__=='__main__':
    C=importlib.import_module('car_'+sys.argv[1]).CAR; parts=build(C); n=0
    for name,o,mode in parts:
        n+=len(o.data.polygons)*(1 if mode=='one' else 2)
        if mode!='one': mirror(o)
    print('TRIS',n,{a[0]:len(a[1].data.polygons) for a in parts})
    for i,(z,r,_) in enumerate(C['wells']):
        for s in(1,-1):
            R=r-.05; lathe('w',[(R-.02,-.12),(R,-.10),(R,.10),(R-.02,.12),(R*.72,.12),(R*.70,.06)],'x',(s*(.87+.02*i),C['axle_y'],z),'tyre',40)
            lathe('w',[(R*.70,-.05),(R*.66,.06),(.05,.03)],'x',(s*(.87+.02*i),C['axle_y'],z),'chrome',10)
    lathe('g',[(0,-.001),(14,0)],'y',(0,0,0),'ground',40); COL['ground']=(.25,.25,.26,.7); shade()
    v=[((4.2,1.5,5.6),(0,.45,.1)),((-4.2,1.7,-5.6),(0,.45,-.1)),((9.5,.8,0),(0,.5,0)),((3.2,7.5,1.5),(0,0,0)),((1.2,.9,6.5),(0,.4,1)),((.6,1.0,-6.5),(0,.4,-1))]
    p=tempfile.gettempdir()+'/shape_'+sys.argv[1]; cam_render(p,v[:int(sys.argv[2]) if len(sys.argv)>2 else 6],(800,470),12); montage(p,int(sys.argv[2]) if len(sys.argv)>2 else 6)
