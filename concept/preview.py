"""Reimport the delivered GLB in a clean process before rendering."""
import bpy,sys,json
from mathutils import Vector
from pathlib import Path
dest=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(dest/'oracle.glb'))
s=bpy.context.scene
objs=[o for o in s.objects if o.type=='MESH']
audit=json.loads((dest/'audit.json').read_text(encoding='utf8'))
count=sum(len(o.data.loop_triangles) for o in objs)
if count != audit['triangles']:
    raise ValueError('GLB reimport triangle mismatch')
s.world=bpy.data.worlds.new('Sky')
s.world.color=(.6,.66,.72)
s.render.engine='CYCLES'
s.cycles.samples=4
s.render.resolution_x=960
s.render.resolution_y=760
s.render.resolution_percentage=100
bpy.ops.object.light_add(type='SUN',rotation=(-.5,-.65,0))
bpy.context.object.data.energy=2
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
scale=audit.get("scale",1)
cam.data.ortho_scale=94*scale
cam.data.clip_end=600
views = [('preview',(-.77,1,.66)),('front',(.94,-1,.55))]
if audit.get('mode')=='full':
    views.append(('roof',(.001,-.001,1)))
if audit.get("coverage",{}).get("door_panels"):
    views.append(("entrance",(-1,-.34,.095)))
for name,v in views:
    bpy.data.objects['Sun'].rotation_euler = (-.5,-.65,0) if name=='preview' else (.5,.65,0)
    if name=='roof':
        cam.data.ortho_scale=74*scale
        s.render.resolution_x,s.render.resolution_y=1600,960
    target=Vector((0,0,16))*scale
    if name=="entrance":
        s.render.resolution_x,s.render.resolution_y=1200,720
        target=Vector((-25.6,-36,3.7))
        cam.data.ortho_scale=22
        bpy.data.objects["Sun"].rotation_euler=(.3,-1.28,0)
    cam.location=target+Vector(v)*120*scale
    cam.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler()
    if name=='roof':
        cam.rotation_euler=(0,0,1.57079633)
    s.render.filepath=str(dest/(name+'.png'))
    bpy.ops.render.render(write_still=True)

audit["reimport_triangles"]=count
(dest/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf8")
