"""Reopen the full-edition scene and preview authored Lot and lamp positions."""
import bpy
import sys
from pathlib import Path
import json
from mathutils import Vector

dest,plugin = map(Path,sys.argv[sys.argv.index("--")+1:])
sys.path.insert(0,str(plugin))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site_adapter import check_reopened
import ny_facade as addon
addon.register()
bpy.ops.wm.open_mainfile(filepath=str(dest/"oracle.blend"),load_ui=False,use_scripts=False)
scene = bpy.context.scene
lot, = [o for o in scene.objects if addon.lot_paint.is_lot(o)]
owner = scene.objects["Oracle.Redwood.Full"]
recipe = json.loads((dest/"site.json").read_bytes())
audit = json.loads((dest/"audit.json").read_bytes())
lights = check_reopened(owner,lot,recipe,audit["site"])
scene.objects["Backdrop"].hide_render=True
scene.render.engine="CYCLES"
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
cam=scene.camera
sun=next(o for o in scene.objects if o.type=="LIGHT" and o.data.type=='SUN')
sun.rotation_euler=(.45,-.65,0)
for name in ("site","lights","night"):
    if name=="site":
        target=lot.location+Vector((0,0,18))
        direction=Vector((-.62,-.71,1.28))
        cam.data.ortho_scale=230
        scene.render.resolution_x,scene.render.resolution_y=1050,900
    elif name=="night":
        target=lot.location+Vector((0,0,20))
        direction=Vector((-1,-.65,.38))
        cam.data.ortho_scale=185
        scene.render.resolution_x,scene.render.resolution_y=1080,680
        scene.view_settings.exposure=2
        sun.data.energy=.06
        scene.world.color=(.025,.03,.045)
    else:
        west=[o.location for o in lights if o.name.startswith("Entry.West")]
        if not west:
            continue
        target=sum(west,Vector())/len(west)
        target.z=2.8
        direction=Vector((-1,-.33,.20))
        cam.data.ortho_scale=28
        scene.render.resolution_x,scene.render.resolution_y=960,600
        scene.view_settings.exposure=1.4
        sun.data.energy=.04
        scene.world.color=(.025,.03,.045)
    cam.location=target+direction*220
    cam.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(dest/(name+".png"))
    bpy.ops.render.render(write_still=True)
audit["site"]["reopened"] = True
(dest/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf8")
print("SITE_REOPEN_OK")
