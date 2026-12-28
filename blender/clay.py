# Plain grey preview of a scene's final camera: blender -b --factory-startup -P clay.py -- booth d
import sys,os,math,runpy; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import bpy,lib
n,cam=sys.argv[-2:]; lib.args=lambda:{'cam':cam}
def clay(tag,groups,*a,**k):
    s=bpy.context.scene; c=s.camera.data; c.type='PERSP'; c.sensor_fit='HORIZONTAL'; c.angle=math.radians(140 if n=='booth' else 84); c.clip_start=.05
    for o in bpy.data.objects:
        m=[x.material.name for x in o.material_slots if x.material]
        if o.name.startswith('haze') or (m and all(x.startswith(('glass','gcl','haze')) for x in m)): o.hide_render=True
    r=s.render; r.engine='BLENDER_WORKBENCH'; r.resolution_x,r.resolution_y=(6000,3376) if n=='booth' else (1920,1080); r.image_settings.file_format='PNG'
    s.compositing_node_group=None; r.use_compositing=False
    s.display.render_aa='8' if n=='booth' else '16'; h=s.display.shading; h.light='STUDIO'; h.color_type='SINGLE'; h.single_color=(.9,.9,.9)
    h.show_cavity=True; h.cavity_type='BOTH'; h.show_shadows=True; h.shadow_intensity=.45; h.show_specular_highlight=False
    s.world=s.world or bpy.data.worlds.new('w'); s.world.color=(.05,.055,.065); r.filepath=os.path.join(H,'clay_'+n+'_'+cam+'.png')
    bpy.ops.render.render(write_still=True); print('CLAY',n)
lib.render=clay
runpy.run_path(os.path.join(H,n+'.py'))
