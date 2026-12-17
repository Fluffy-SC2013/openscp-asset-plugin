"""Standalone native conversion for unrotated quarter-tower Studio revisions."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile
import bpy

root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),sys.argv[-1]]
from full_native import audit_materials
import site_adapter
import ny_facade as addon


def convert():
    src=Path(bpy.data.filepath).parent
    cfg=json.loads((src/"recipe.json").read_text(encoding="utf8"))
    if cfg["shape"]!="quarter" or cfg["rotation"] or cfg["parking"]:
        raise ValueError("Native tower currently requires zero rotation and centred Lot")
    out=Path(tempfile.mkdtemp(prefix="native-",dir=src))
    addon.register()
    ctx=bpy.context
    scene=ctx.scene
    bpy.data.objects.remove(scene.objects["Preview.Lot"],do_unlink=True)
    obj=scene.objects["Office"]
    bpy.ops.object.select_all(action="DESELECT")
    names=[]
    columns=sorted((o for o in scene.objects if o.name.startswith("Column")),key=lambda o:o.location.x)
    scan_parts=["Office","Lobby"]+[o.name for o in columns]
    piers=[list(o.matrix_world.translation) for o in columns]
    for other in list(scene.objects):
        if other.type!="MESH":
            continue
        names.append(other.name)
        other.select_set(True)
        attr=other.data.attributes.new("asset_part","INT","FACE")
        attr.data.foreach_set("value",[len(names)-1]*len(attr.data))
        for layer in list(other.data.uv_layers):
            other.data.uv_layers.remove(layer)
    ctx.view_layer.objects.active=obj
    bpy.ops.object.join()
    obj.name="Studio.Tower"
    mesh=obj.data
    mesh.update()
    parts=[names[a.value] for a in mesh.attributes["asset_part"].data]
    windows=defaultdict(list)
    surfaces=defaultdict(list)
    count=0
    for f,name in zip(mesh.polygons,parts):
        mat=mesh.materials[f.material_index].name
        role=mat
        if name.startswith("Entry.leaf") and f.normal.x>.65 and f.normal.y<-.65:
            role="Door"
        if role in ("Curtain","Ribbons","LobbyGlass","Door"):
            coords=[mesh.vertices[j].co for j in f.vertices]
            width=max((a.xy-b.xy).length for a in coords for b in coords)
            rows=cfg["floors"]-1 if name=="Office" else 1
            height=(max(v.z for v in coords)-min(v.z for v in coords))/rows
            cols=max(1,round(width/obj["module_m"])) if role!="Door" else 1
            windows[role,rows,cols,round(width/cols,4),round(height,4)].append(f.index)
            count+=rows*cols
        else:
            surfaces[role,f.normal.z>.99].append(f.index)
    p=scene.ny_facade
    p.live_preview=False
    p.glow=0
    p.wall_texture=p.roof_texture="Commercial_surfaces_003"
    colors={"Membrane":(.58,.56,.52,1),"Cladding":(.66,.68,.71,1),
            "Steel":(.12,.16,.18,1),"Plaster":(.8,.81,.79,1)}
    for (role,up),ids in surfaces.items():
        p.wall_color=p.roof_color=colors[role]
        p.base_role="ROOF" if up else "WALL"
        addon.assign_region(obj,ids,p,p.base_role,role+" "+p.base_role)
    p.base_role="WALL"
    p.layout="GRID"
    p.columns=1
    p.margin=.015
    p.group_gap=.04
    p.offset=.012
    p.frame_border=.045
    p.vertical_mode="FIXED"
    for (role,rows,cols,width,height),ids in windows.items():
        p.rows,p.groups=rows,cols
        p.style="Office_windows_016" if role=="Door" else "Office_windows_017"
        p.glow=.42
        p.width=width-.09
        p.height=height*.57 if role=="Ribbons" else height-.18
        p.row_pitch=height
        p.frame_color=(.12,.20,.24,1)
        p.wall_color=(.72,.72,.74,1) if role=="Ribbons" else (.025,.08,.115,1)
        p.wall_texture="Commercial_surfaces_003" if role=="Ribbons" else "Office_surfaces_015"
        addon.apply_surface(obj,ids,p)
    if not all(mesh.materials[f.material_index].get("ny_layer") for f in mesh.polygons):
        raise ValueError("Missing native face")
    audit_materials(obj,parts,addon,out)
    lot=json.loads((src/"lot.json").read_text())
    lot["lighting"]=json.loads((root/"site.json").read_text())["lighting"]
    lot["lighting"].update(anchors=["Canopy"],anchor_angle=45,offsets_m=[-2,2])
    line=lot["lighting"]["perimeter"]
    line["scan_parts"]=scan_parts
    line["structure"].update(piers=piers,pier_radius_m=.009*min(cfg["width"],cfg["depth"]))
    w,d=lot["size_m"]
    lot["paint"]=[dict(region=1,rect=[-w/2,-d/2,w/2,d/2]),
                  dict(region=0,rect=[-w/2+3,-d/2+3,w/2-3,d/2-3])]
    site=site_adapter.attach(obj,parts,lot)
    if any(x[2]>cfg.get("tower",{}).get("lobby_m",10) for x in site["positions"].values()):
        raise ValueError("Unexpected upper-level lamps on convex tower")
    mesh.calc_loop_triangles()
    tri=len(mesh.loop_triangles)
    cap=json.loads((root/"budgets.json").read_text())["triangle_caps"][cfg["category"]][0]
    if tri>cap or any(all(abs(mesh.vertices[j].co.z)<.001 for j in f.vertices) for f in mesh.polygons):
        raise ValueError("LOD1 or ground cap violation")
    coverage={k:sum(len(ids) for key,ids in windows.items() if key[0]==k)
              for k in ("Door","Ribbons","Curtain","LobbyGlass")}
    if coverage["Door"]!=4 or min(coverage.values())==0:
        raise ValueError(coverage)
    bpy.ops.file.pack_all()
    path=out/"tower.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    owner=bpy.context.scene.objects["Studio.Tower"]
    ground,=[o for o in bpy.context.scene.objects if addon.lot_paint.is_lot(o)]
    site_adapter.check_reopened(owner,ground,lot,site)
    audit_materials(owner,parts,addon,out)
    audit=dict(triangles=tri,limit=cap,faces=len(parts),coverage=coverage,
               planned_windows=count,site=site,reopened=True)
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
    (out/"site.json").write_text(json.dumps(lot,indent=2))
    print("STUDIO_NATIVE_OK",path,tri,coverage,site["lights"])
    print("NATIVE_FOLDER",out.name)


convert()
