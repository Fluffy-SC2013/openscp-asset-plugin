"""Material proof using the unmodified v005 geometry and the 1.35.9 atlas."""
from collections import defaultdict
import json
import tempfile
from pathlib import Path

import bpy
from verify_native import verify


def export(scene,cfg,folder,addon,native_asset,limit):
    if not cfg.get("open_ground"):
        raise ValueError("Expected open-ground model")
    suffix = "-site-" if "site" in cfg else "-full-"
    dest = Path(tempfile.mkdtemp(prefix=folder.name+suffix,dir=folder.parent))
    print("OUTPUT",dest,flush=True)
    # Preserve each source polygon and its material while assembling one export mesh.
    sources = sorted((o for o in scene.objects if o.type=="MESH" and o.name!="Backdrop"),
                     key=lambda o:o.name)
    # Keep component identities after the join, even when surfaces share a color.
    for index,source in enumerate(sources):
        tag = source.data.attributes.new("asset_part","INT","FACE")
        tag.data.foreach_set("value",[index]*len(tag.data))
    names = [source.name for source in sources]
    for o in scene.objects:
        o.select_set(o in sources)
    bpy.context.view_layer.objects.active = sources[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = "Oracle.Redwood.Full"
    mesh = obj.data
    mesh.update()
    groups = defaultdict(list)
    batches = defaultdict(list)
    doors = []
    scale = cfg.get("model_scale",1)
    shared = defaultdict(list)
    for f in mesh.polygons:
        if abs(f.normal.z)<.01:
            key = tuple(sorted(tuple(round(c,4) for c in mesh.vertices[i].co) for i in f.vertices))
            shared[key].append(f.index)
    hidden = {i for ids in shared.values() if len(ids)>1 for i in ids}
    parts = [names[x.value] for x in mesh.attributes["asset_part"].data]
    for f in mesh.polygons:
        part = parts[f.index]
        mat = mesh.materials[f.material_index].name
        if (part.startswith("Entry.West.leaf") and f.normal.x < -.99 or
                part.startswith("Entry.South.leaf") and f.normal.y < -.99):
            doors.append(f.index)
            continue
        if mat == "Petrol glass" and abs(f.normal.z)<.01 and f.index not in hidden:
            verts = [mesh.vertices[i].co for i in f.vertices]
            w = max((a.xy-b.xy).length for a in verts for b in verts)
            h = max(v.z for v in verts)-min(v.z for v in verts)
            n = max(1,round(w/(3.12*scale)))
            if w>.55:
                batches[n,round((w-.09)/n,3),round(h,3)].append(f.index)
                continue
        if part in ("Roof.field","Wing.roof","Drum.roof","Inset","Entry.canopy"):
            mat = part
        elif part.startswith("Vent."):
            mat = "Vent.grille" if part.startswith("Vent.grille") else "Vent"
        groups[mat,f.normal.z>.99].append(f.index)
    p = scene.ny_facade
    p.live_preview = False
    palettes = {
        "Roof.field": ("Commercial_surfaces_003",(.82,.82,.78,1)),
        "Wing.roof": ("Factory_surfaces_013",(.47,.48,.49,1)),
        "Drum.roof": ("Office_surfaces_020",(.21,.31,.34,1)),
        "Inset": ("Commercial_surfaces_003",(.76,.75,.70,1)),
        "Vent": ("Office_surfaces_016",(.44,.48,.47,1)),
        "Vent.grille": ("Factory_surfaces_011",(.13,.19,.21,1)),
        "Entry.canopy": ("Office_surfaces_020",(.17,.24,.27,1)),
        "Petrol glass": ("Office_surfaces_015",(.026,.093,.12,1)),
        "Pearl fascia": ("Commercial_surfaces_002",(.87,.89,.88,1)),
        "Roof membrane": ("Commercial_surfaces_003",(.49,.52,.51,1)),
        "Steel": ("Office_surfaces_020",(.17,.24,.26,1)),
    }
    if cfg.get("entrances"):
        # R2 in-game: Office_surfaces_020 bloomed on the roof ring and canopy.
        for name in ("Drum.roof","Entry.canopy","Steel"):
            palettes[name] = ("Commercial_surfaces_003",(.25,.33,.35,1))
        palettes["Door glass"] = ("Office_surfaces_015",(.05,.14,.17,1))
        # Reuse the center panel seen without bloom in the R2 night capture.
        for name in ("Roof.field","Wing.roof","Inset","Vent","Vent.grille"):
            palettes[name] = ("Commercial_surfaces_003",palettes[name][1])
        if len(doors)!=8:
            raise ValueError("Each entrance needs four door leaves")
    coverage = {}
    for (name,up),ids in groups.items():
        tex,color = palettes[name]
        p.texture_scale = .45 if name=="Vent.grille" else 1
        p.texture_contrast = {"Roof.field":1.45,"Inset":1.12,"Wing.roof":.72,"Drum.roof":.85}.get(name,1)
        p.glow = 0
        p.wall_color = p.roof_color = color
        p.wall_texture = p.roof_texture = tex
        p.base_role = "ROOF" if up else "WALL"
        addon.assign_region(obj,ids,p,p.base_role,name+" "+p.base_role)
        coverage[name+" "+p.base_role] = len(ids)
    p.texture_scale = p.texture_contrast = 1
    p.glow = .5
    p.style = "Office_windows_017"
    p.frame_color = (.07,.15,.18,1)
    p.wall_color = (.018,.068,.085,1)
    p.wall_texture = "Office_surfaces_015"
    p.base_role = "WALL"
    p.layout = "GRID"
    p.rows = p.columns = 1
    p.margin = .015
    p.group_gap = .04
    p.offset = .012
    p.frame_border = .045
    expected = 0
    for (n,width,height),ids in batches.items():
        p.groups = n
        p.width = width-.04
        p.height = height-.16
        p.row_pitch = height-.08
        addon.apply_surface(obj,ids,p)
        expected += n*len(ids)
    if doors:
        p.groups = 1
        p.width,p.height,p.row_pitch = 1.86,3.54,3.9
        p.frame_color = (.35,.48,.51,1)
        p.style = "Office_windows_016"
        addon.apply_surface(obj,doors,p)
        expected += len(doors)
        coverage["door_panels"] = len(doors)
    coverage["window_faces"] = sum(map(len,batches.values()))
    if not all(mesh.materials[f.material_index].get("ny_layer") for f in mesh.polygons):
        raise ValueError("Unpainted faces")
    audit_materials(obj,parts,addon,dest)
    if cfg.get("entrances") and "Office_surfaces_020" in (dest/"surfaces.json").read_text(encoding="utf8"):
        raise ValueError("R2 emissive atlas found")
    print("COVERAGE",coverage,expected,flush=True)
    if "site" in cfg:
        import site_adapter
        site = site_adapter.attach(obj,parts,cfg["site"])
        (dest/"site.json").write_text(json.dumps(cfg["site"],indent=2),encoding="utf8")
        audit = dict(source=folder.name,mode="site",output=str(dest),site=site,
                     blend=str(dest/"oracle.blend"),coverage=coverage,source_faces=len(mesh.polygons))
    else:
        stats = native_asset.native_export(bpy.context,str(dest/"oracle.glb"))
        audit = verify(dest,limit,expected_windows=expected,enforce_budget=False)
        audit.update(scale=scale,dimensions=stats["dimensionsMeters"],source=folder.name,
                     output=str(dest),coverage=coverage,mode="full",budget_enforced=False,
                     source_faces=len(mesh.polygons),warnings=stats["warnings"])
    scene.render.filepath = str(dest/"preview.png")
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/"oracle.blend"))
    (dest/"audit.json").write_text(json.dumps(audit,indent=2),encoding="utf8")
    return audit


def audit_materials(obj,parts,addon,dest):
    from math import isfinite
    from ny_facade import material_state, channels, resources, cutouts
    mesh = obj.data
    materials = {}
    rows = []
    for f in mesh.polygons:
        m = mesh.materials[f.material_index]
        if m.get("ny_cutout"):
            key=json.loads(m["ny_cutout"])["style"]
            materials[m.name]=("CUTOUT",key,"NY_CutoutUV")
        elif m.name not in materials:
            state,role,_ = channels.face_state(obj,f.index,bpy.context.scene.ny_facade)
            state = material_state.recover(m,state)[0]
            key = state["roof_texture" if state["base_role"]=="ROOF" else "wall_texture"]
            if key not in resources.INDEX:
                raise ValueError("Missing native atlas: "+m.name)
            materials[m.name] = (role,key,material_state.base_uv(m,"NY_MaterialUV"))
        role,key,uv = materials[m.name]
        layers = [uv]
        if role=="WINDOW":
            layers.append(material_state.surface_uv(m))
        for layer in layers:
            coords = [mesh.uv_layers[layer].data[i].uv.copy() for i in f.loop_indices]
            area = abs(sum(a.x*b.y-a.y*b.x for a,b in zip(coords,coords[1:]+coords[:1])))/2
            if not isfinite(area) or area<1e-7:
                raise ValueError(f"Invalid {layer} on {parts[f.index]} face {f.index}")
        rows.append(dict(face=f.index,part=parts[f.index],role=role,atlas=key,
                         label=(cutouts if role=="CUTOUT" else resources).INDEX[key]["name"],uv=layers))
    (dest/"surfaces.json").write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding="utf8")
