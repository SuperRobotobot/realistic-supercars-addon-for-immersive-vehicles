import sys
import bpy, math
from mathutils import Vector, Matrix
def cam_render(path, views, res=(900,520), samples=24):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=samples; sc.cycles.use_denoising=True
    try: sc.cycles.denoiser='OPENIMAGEDENOISE'
    except Exception: sc.cycles.use_denoising=False
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
    nt=w.node_tree; bg=nt.nodes['Background'] if 'Background' in nt.nodes else nt.nodes.new('ShaderNodeBackground')
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB')
    mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value=-1
    nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs['Y'],mp.inputs[0]); nt.links.new(mp.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],bg.inputs[0])
    e=cr.color_ramp.elements; e[0].color=(.12,.12,.12,1); e[1].color=(.3,.45,.8,1); a=cr.color_ramp.elements.new(.5); a.color=(.6,.62,.65,1); a=cr.color_ramp.elements.new(.48); a.color=(.2,.2,.2,1)
    s=bpy.data.lights.new('s','SUN'); s.energy=1.6; s.angle=.1; so=bpy.data.objects.new('s',s); sc.collection.objects.link(so)
    so.rotation_mode='QUATERNION'; so.rotation_quaternion=Vector((.5,1,.6)).to_track_quat('Z','Y')
    c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); sc.collection.objects.link(co); sc.camera=co; c.lens=50
    sc.render.resolution_x,sc.render.resolution_y=res; sc.view_settings.view_transform='AgX' if False else 'Standard'
    for i,(p,t) in enumerate(views):
        p=Vector(p);t=Vector(t); z=(p-t).normalized(); x=Vector((0,1,0)).cross(z)
        if x.length<.01: x=Vector((1,0,0))
        x.normalize(); y=z.cross(x)
        co.matrix_world=Matrix.Translation(p)@Matrix((x,y,z)).transposed().to_4x4()
        sc.render.filepath=f'{path}_{i}.png'; bpy.ops.render.render(write_still=True)
def montage(path,n,cols=2):
    from PIL import Image
    im=[Image.open(f'{path}_{i}.png').convert('RGB') for i in range(n)]; w,h=im[0].size; r=-(-n//cols)
    M=Image.new('RGB',(w*cols,h*r))
    for i,m in enumerate(im): M.paste(m,((i%cols)*w,(i//cols)*h))
    M.save(path+'.png')
CARV=[((4.6,1.9,5.2),(0,.5,0)),((-4.8,1.8,-5.0),(0,.5,0)),((7.6,.9,0),(0,.5,0)),((.01,8.2,0),(0,0,0))]
