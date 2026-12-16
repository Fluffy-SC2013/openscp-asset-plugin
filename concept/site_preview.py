"""Reopen the full-edition scene and preview authored Lot and lamp positions."""
import bpy
import sys
from pathlib import Path
import json
from mathutils import Vector

dest,plugin = map(Path,sys.argv[sys.argv.index("--")+1:])
sys.path.insert(0,str(plugin))
import ny_facade as addon
addon.register()
bpy.ops.wm.open_mainfile(filepath=str(dest/"oracle.blend"),load_ui=False,use_scripts=False)
scene = bpy.context.scene
lot, = [o for o in scene.objects if addon.lot_paint.is_lot(o)]
owner = scene.objects["Oracle.Redwood.Full"]
paint = json.loads((dest/"oracle.lotpaint.json").read_bytes())
if addon.lot_paint.source_document(lot)["mask"] != paint["mask"]:
    raise ValueError("Reopened mask differs")
if lot not in addon.lot_paint.export_targets(bpy.context,[owner]):
    raise ValueError("Lot binding lost")
lights = [o for o in scene.objects if addon.lights.is_light(o)]
if any(o.parent!=owner for o in lights) or len(lights)!=len(json.loads((dest/"oracle.lights.json").read_bytes())["instances"]):
    raise ValueError("Lamp binding lost")
scene.objects["Backdrop"].hide_render=True
scene.render.engine="CYCLES"
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
cam=scene.camera
sun=next(o for o in scene.objects if o.type=="LIGHT" and o.data.type=='SUN')
sun.rotation_euler=(.45,-.65,0)
for name in ("site","lights"):
    if name=="site":
        target=lot.location+Vector((0,0,18))
        direction=Vector((-.62,-.71,1.28))
        cam.data.ortho_scale=230
        scene.render.resolution_x,scene.render.resolution_y=1050,900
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
base = dest/"assets"/"lot"/"authored"
meta = json.loads((base/"ground.json").read_bytes())
length = (base/"mask.rgba").stat().st_size
if length != meta["width"]*meta["height"]*4:
    raise ValueError("Workbench mask length mismatch")
audit = json.loads((dest/"audit.json").read_bytes())
audit["site"].update(reopened=True,workbench_mask_bytes=length)
(dest/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf8")
print("SITE_REOPEN_OK")
