"""Rebuild the full six-building Oracle HQ reference in fresh Blender processes."""
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def prepare_tower(scene, letter):
    import bmesh
    from mathutils import Vector
    for obj in scene.objects:
        if letter in "CD":
            # Only these two tall recipes remove contact caps under equipment.
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.normal_update()
            top = obj.name.startswith(("Pier","Side pier","Hall","Rotunda")) or any(
                tag in obj.name for tag in (".leaf",".mullion",".support",".jamb",".return",".wing"))
            bottom = obj.name.startswith(("Drum.roof","Wing.roof","Inset","Roof.field","Vent."))
            for face in list(bm.faces):
                if (top and face.normal.z>.99) or (bottom and face.normal.z<-.99):
                    bm.faces.remove(face)
            bm.to_mesh(obj.data)
            bm.free()
        for vertex in obj.data.vertices:
            vertex.co -= Vector((-1.44,36,0))
        obj.data.update()


def finish_hq(scene, recipe, site, dest, plugin, letter):
    import bpy
    from mathutils import Vector
    from metrics import measure
    from full_native import export
    from site_adapter import check_reopened
    from verify_native import require

    bpy.context.view_layer.update()
    data = measure(scene.objects)
    limit = json.loads((ROOT/"budgets.json").read_bytes())["triangle_caps"]["office"][0]
    require(0<data["triangles"]<=limit and not data["ground_faces"],"Invalid LOD1 or ground cap")
    height = max(v.co.z for obj in scene.objects for v in obj.data.vertices)
    bpy.ops.object.light_add(type="SUN",rotation=(.48,-.61,-.4))
    bpy.context.object.data.energy = 2.4
    bpy.context.object.data.angle = .16
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.clip_end = 1200
    direction = Vector((-.95,-1,.69) if letter in "ABCD" else (.34,-1,.54))
    cam.location = direction*360 + Vector((0,0,height*.44))
    cam.rotation_euler = (-direction).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale = {"E":230,"F":283}.get(letter,216)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective="CAMERA"
                area.spaces.active.shading.color_type="MATERIAL"
                area.spaces.active.overlay.show_overlays=False

    sys.path.insert(0,str(plugin))
    import ny_facade as addon
    from ny_facade import native_asset
    require(addon.bl_info["version"]==(1,35,9),"SC5 Asset Editor 1.35.9 required")
    addon.register()
    recipe["site"] = site
    bpy.context.view_layer.update()
    audit = export(scene,recipe,dest,addon,native_asset,limit)
    native = Path(audit["output"])
    output = dest.parent/f"Oracle-{letter}.blend"
    shutil.copyfile(native/"oracle.blend",output)
    bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    owner = scene.objects["Oracle.Redwood.Full"]
    lot, = [o for o in scene.objects if addon.lot_paint.is_lot(o)]
    lamps = check_reopened(owner,lot,site,audit["site"])
    owner.data.calc_loop_triangles()
    require(len(owner.data.loop_triangles)==data["triangles"],"Reopened geometry changed")
    require(all(abs((owner.matrix_world@v.co-lot.location)[i])<=site["size_m"][i]/2+.01
                for v in owner.data.vertices for i in range(2)),"Building outside lot")
    require(audit["coverage"]["door_panels"]==8,"Expected two complete entrances")
    report = dict(letter=letter,triangles=data["triangles"],limit=limit,
                  dimensions=[round(x,2) for x in owner.dimensions],lights=len(lamps),
                  lot=site["size_m"],reopened=True,file=output.name,
                  by_type=dict(Counter(item["type"] for item in audit["site"]["parameters"].values())),
                  region_pixels=audit["site"]["region_pixels"],window_faces=audit["coverage"]["window_faces"])
    expected = json.loads((ROOT/"hq_checks.json").read_bytes())[letter]
    for key,value in report.items():
        require(expected[key]==value,f"{letter} {key}: expected {expected[key]}, got {value}")
    report["native"] = native.name
    (dest/"report.json").write_text(json.dumps(report,indent=2))
    scene.render.resolution_x,scene.render.resolution_y = 960,800
    scene.render.filepath = str(dest.parent/(letter+".png"))
    bpy.ops.render.render(write_still=True)


def rebuild(blender, plugin, letters="ABCDEF", progress=None):
    from auto_scale import resolve
    plugin = Path(plugin).resolve()
    if not (plugin/"ny_facade/lot_paint.py").is_file():
        raise ValueError("Set SC5_PLUGIN_ROOT to the full SC5 1.35.9 editor folder")
    if not letters or len(set(letters))!=len(letters) or set(letters)-set("ABCDEF"):
        raise ValueError("Select unique letters A through F")
    parent = ROOT.parent/"tmp"/"oracle-hq-builds"
    parent.mkdir(parents=True,exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="HQ-",dir=parent))
    reports = {}
    for letter in letters:
        if progress:
            progress(f"Oracle {letter}   {batch}",flush=True)
        dest = batch/letter
        dest.mkdir()
        cfg = {"letter":letter}
        if letter in "EF":
            cfg = resolve(json.loads((ROOT/f"hq_{letter}.json").read_bytes()))
            (dest/"scale.json").write_text(json.dumps(cfg["scale_report"],indent=2))
        (dest/"recipe.json").write_text(json.dumps(cfg,indent=2))
        log = dest/"build.log"
        with log.open("wb") as handle:
            result = subprocess.run([blender,"-b","--factory-startup","-Y","-t","8",
                                     "--python-exit-code","1","-P",str(ROOT/"build.py"),
                                     "--","--hq-worker",str(plugin),str(dest)],
                                    stdout=handle,stderr=subprocess.STDOUT)
        if result.returncode or not (batch/(letter+".png")).is_file():
            raise RuntimeError(f"See {log}\n"+log.read_text(encoding="utf8",errors="replace")[-900:])
        reports[letter] = json.loads((dest/"report.json").read_bytes())
    (batch/"checks.json").write_text(json.dumps(reports,indent=2))
    return dict(output=str(batch),buildings=reports)


if __name__=="__main__":
    import bpy
    args = sys.argv[sys.argv.index("--")+1:]
    print("HQ_OK",rebuild(bpy.app.binary_path,*args,progress=print)["output"])
