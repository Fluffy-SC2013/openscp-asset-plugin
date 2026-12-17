"""Headless Blender worker for versioned Oracle snapshots."""
import bpy
import json
from pathlib import Path
import sys
import tempfile

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from metrics import measure

action, plugin, site_path, *options = sys.argv[sys.argv.index("--")+1:]
folder = Path(bpy.data.filepath).parent
scene = bpy.context.scene
config = json.loads((folder/"oracle.json").read_text(encoding="utf8"))
saved = json.loads((folder/"report.json").read_text(encoding="utf8"))
result = measure(scene.objects)
if result.pop("objects") != saved["objects"]:
    raise ValueError("Geometry changed since snapshot")
result.update(revision=folder.name, parent=saved["parent"], budget=saved["budget"],
              meshes=len(saved["objects"]), delta=saved.get("delta"))
if config.get("open_ground") and result["ground_faces"]:
    raise ValueError("Ground caps remain")
if config.get("stage") == "lod1":
    limit = json.loads((root/"budgets.json").read_text())["triangle_caps"][config["category"]][0]
    result["remaining"] = limit-result["triangles"]
    if result["remaining"] < 0 and action not in ("full","site"):
        raise ValueError("Triangle limit exceeded")
if action == "validate":
    for obj in scene.objects:
        if obj.type == "MESH" and obj.data.validate():
            raise ValueError("Invalid mesh "+obj.name)
if action in ("sample","export","full","site"):
    sys.path.insert(0,plugin)
    import ny_facade as addon
    from ny_facade import native_asset
    addon.register()
    if action == "site":
        if not all(hasattr(addon,k) for k in ("lot_native","lot_paint","lights")):
            raise ValueError("site requires the full SC5 Asset Editor plugin root")
        config["site"] = json.loads(Path(site_path).read_text(encoding="utf8"))
        if "point-strips" in options:
            config["site"]["lighting"]["point_strips"] = True
    if action in ("full","site"):
        from full_native import export
        result["native"] = export(scene,config,folder,addon,native_asset,limit)
    if action == "export":
        if config.get("stage") != "lod1" or not config.get("open_ground"):
            raise ValueError("Export requires open-ground LOD1 (v005 or later)")
        from oracle_export import export
        result["native"] = export(scene,config,folder,addon,native_asset,limit)
if action == "sample":
    source = scene.objects["Wing.2.glass"]
    bay = config["end_recess"]
    radius = config["diameter_m"]/2
    # Only the eight forward-facing panels inside the short facade recess.
    panels = [f for f in source.data.polygons if f.normal.y > .8
              and abs(f.center.x+.045*radius) < bay["width_m"]/2
              and f.center.y > 3.25*radius-bay["depth_m"]-.3]
    if len(panels) != 8:
        raise ValueError("Unexpected end bay topology")
    ids = sorted({v for face in panels for v in face.vertices})
    mesh = bpy.data.meshes.new("EndBay")
    mesh.from_pydata([source.data.vertices[i].co[:] for i in ids], [],
                     [[ids.index(i) for i in face.vertices] for face in panels])
    mesh.update()
    obj = bpy.data.objects.new("EndBay",mesh)
    scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    settings = scene.ny_facade
    settings.live_preview = False
    settings.columns = settings.rows = 1
    settings.margin = .05
    settings.width, settings.height, settings.row_pitch = 1.53, 3.1, 3.36
    addon.apply_surface(obj,list(range(len(panels))),settings)
    dest = Path(tempfile.mkdtemp(prefix=folder.name+"-bay-",dir=folder.parent))
    stats = native_asset.native_export(bpy.context,str(dest/"bay.glb"))
    if stats["windows"] != len(panels) or stats["sourceFaces"] != len(panels):
        raise ValueError("Expected one native window per panel")
    for ext in ("glb", "lotm"):
        size = (dest/("bay."+ext)).stat().st_size
        if not size or size != stats[ext+"Bytes"]:
            raise ValueError("Incomplete sample "+ext)
    result.update(sample_triangles=stats["triangles"],lit=stats["litWindows"],
                  dark=stats["darkWindows"],warnings=stats["warnings"])
    result.update(sample=str(dest), faces=len(panels),uv=list(mesh.uv_layers.keys()),
                  windows=stats["windows"], plugin=addon.bl_info["version"])
print("ASSET_JSON",json.dumps(result))
