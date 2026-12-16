"""Compile the generated Oracle profiles into a separate, single-mesh native LOD1."""

import json
from pathlib import Path
import tempfile

import bpy


def compile_shell(scene, cfg):
    if not cfg.get("open_ground") or cfg.get("recess_rows") != cfg["end_recess"]["rows"]:
        raise ValueError("Requires open ground and aligned recess floors")
    objects = scene.objects
    glass = objects["Rotunda"].active_material
    white = objects["Wing.cap"].active_material
    roof = objects["Roof.field"].active_material
    points, faces, colors, windows = [], [], [], []
    lookup = {}

    def face(coords, material, window=False):
        ids = []
        for xyz in coords:
            key = tuple(round(t, 5) for t in xyz)
            if key not in lookup:
                lookup[key] = len(points)
                points.append(key)
            ids.append(lookup[key])
        if window:
            windows.append(len(faces))
        faces.append(ids)
        colors.append(material)

    def contour(obj):
        mesh = obj.data
        top = next(f for f in mesh.polygons if f.normal.z > .99)
        return [tuple(mesh.vertices[i].co[:2]) for i in top.vertices]

    def cap(poly, z, mat, bottom=False):
        face([(x,y,z) for x,y in (reversed(poly) if bottom else poly)],mat)

    def wall(a,b,z,end,mat,window=False):
        face([(*a,z),(*b,z),(*b,end),(*a,end)],mat,window)

    g,h,b = cfg["lobby_m"],cfg["floor_m"],cfg["band_m"]
    nw,nt = cfg["wing_rows"],cfg["tower_rows"]
    lo,hi = cfg["recess_rows"]
    r = cfg["diameter_m"]/2
    bay = cfg["end_recess"]
    # Cancel coincident drum/wing edges before extruding each floor.
    for row in range(1,nt+1):
        z = g+(row-1)*h
        profiles = [contour(o) for o in objects if o.name in
                    {f"Drum.{row}.glass",f"Wing.{row}.glass",f"Wing.{row}.glass.tip"}]
        edges = {}
        for poly in profiles:
            for a,c in zip(poly,poly[1:]+poly[:1]):
                if (c,a) in edges:
                    del edges[c,a]
                else:
                    edges[a,c] = True
            if row == 1 or row == hi+1:
                cap(poly,z,white,True)
            if row == lo-1:
                cap(poly,z+h,white)
        for a,c in edges:
            wall(a,c,z,z+b,white)
            end_bay = (lo <= row <= hi and min(a[1],c[1]) > 3.25*r-bay["depth_m"]-.3
                       and abs(a[0]-c[0]) > .1 and
                       abs((a[0]+c[0])/2+.045*r) < bay["width_m"]/2)
            wall(a,c,z+b,z+h,glass,end_bay)
    # The wing roof meets the exposed upper drum along its back arc.
    drum = contour(objects[f"Drum.{nt}.glass"])
    for poly,level,thickness,mat in [
        (contour(objects[f"Wing.{nw}.glass"]),nw,.44,white),
        (drum,nt,.44,objects["Drum.roof"].active_material)]:
        z = g+h*level
        if level == nw:
            n = cfg["segments"]
            poly = [poly[0],*drum[n//8:5*n//8+1][::-1],*poly[-3:]]
        cap(poly,z+thickness,mat)
        for a,c in zip(poly,poly[1:]+poly[:1]):
            if level == nw and a in drum and c in drum:
                continue
            wall(a,c,z,z+thickness,white)
    for obj in objects:
        if obj.type != "MESH":
            continue
        if obj.name.startswith(("Pier.","Side pier")):
            poly = contour(obj)[::2]
            for a,c in zip(poly,poly[1:]+poly[:1]):
                wall(a,c,0,g,white)
        elif obj.name in ("Hall","Rotunda","Inset","Roof.field") or obj.name.startswith(("Entry.","Vent.")):
            for f in obj.data.polygons:
                if f.normal.z > .99 and obj.name in ("Hall","Rotunda"):
                    continue
                if f.normal.z < -.99 and obj.name not in ("Entry.canopy",):
                    continue
                face([obj.data.vertices[i].co[:] for i in f.vertices],obj.active_material)

    mesh = bpy.data.meshes.new("Oracle.LOD1")
    mesh.from_pydata(points,[],faces)
    mesh.update()
    if mesh.validate() or len(windows)!=32:
        raise ValueError("Invalid proxy or unexpected bay count")
    for mat in dict.fromkeys(colors):
        mesh.materials.append(mat)
    for f,mat in zip(mesh.polygons,colors):
        f.material_index = mesh.materials.find(mat.name)
    obj = bpy.data.objects.new("Oracle.LOD1",mesh)
    scene.collection.objects.link(obj)
    return obj,windows


def export(scene,cfg,folder,addon,native_asset,limit):
    obj,ids = compile_shell(scene,cfg)
    for other in list(scene.objects):
        if other.type=="MESH" and other!=obj and other.name!="Backdrop":
            bpy.data.objects.remove(other,do_unlink=True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    settings = scene.ny_facade
    settings.live_preview = False
    settings.columns = settings.rows = 1
    settings.margin = .05
    settings.width, settings.height, settings.row_pitch = 1.53, 3.1, 3.36
    addon.apply_surface(obj,ids,settings)
    dest = Path(tempfile.mkdtemp(prefix=folder.name+"-lod1-",dir=folder.parent))
    print("OUTPUT",dest)
    stats = native_asset.native_export(bpy.context,str(dest/"oracle.glb"))
    print("NATIVE",stats["triangles"],stats["windows"],len(obj.data.loop_triangles))
    from verify_native import verify
    report = verify(dest,limit)
    report.update(source=folder.name,proxy_triangles=len(obj.data.loop_triangles),output=str(dest))
    scene.render.filepath = str(dest/"preview.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/"proxy.blend"))
    (dest/"audit.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    return report
