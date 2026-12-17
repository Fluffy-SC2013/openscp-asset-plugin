"""Standalone native conversion for saved Studio revisions."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import tempfile
import bpy
import math
from mathutils import Matrix

root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),sys.argv[-1]]
from full_native import audit_materials
import site_adapter
import ny_facade as addon


def stairs(obj,pitch):
    """Replace the one preview stencil with two transparent strips per floor."""
    n=round(obj.scale.y/pitch)
    vertices=[]
    faces=[]
    for i in range(n):
        z=i/n-.5
        x=.34*(-1 if i%2==0 else 1)
        for a,b,c,d,depth in [(x,-x,.1,1/n,0),(0,0,.5,1.25/obj.scale.y,.04)]:
            j=len(vertices)
            vertices.extend([(a-c,z,depth),(a+c,z,depth),(b+c,z+d,depth),(b-c,z+d,depth)])
            faces.append((j,j+1,j+2,j+3))
    obj.data.clear_geometry()
    obj.data.from_pydata(vertices,[],faces)
    obj.data.update()


def apply_stairs(mesh,ids,scene):
    from ny_facade import cutouts
    uv=mesh.uv_layers.new(name="NY_CutoutUV")
    for i,(style,u,v) in enumerate([("CUT_LADDER02",1,6),("CUT_FENCE01",5,1)]):
        state=cutouts.snapshot(scene.ny_cutout_settings)
        state.update(style=style,color=[.16,.17,.18,1])
        mesh.materials.append(cutouts.material(state))
        for index in ids[i::2]:
            face=mesh.polygons[index]
            face.material_index=len(mesh.materials)-1
            for loop,coord in zip(face.loop_indices,[(0,0),(u,0),(u,v),(0,v)]):
                uv.data[loop].uv=coord


def convert():
    src=Path(bpy.data.filepath).parent
    cfg=json.loads((src/"recipe.json").read_text(encoding="utf8"))
    tower=cfg["shape"]=="quarter"
    out=Path(tempfile.mkdtemp(prefix="native-",dir=src))
    addon.register()
    ctx=bpy.context
    scene=ctx.scene
    # The native paint mask is axis aligned. Restore the local lot frame.
    undo=Matrix.Rotation(-math.radians(cfg.get("rotation",0)),4,"Z")
    for item in scene.objects:
        if item.parent is None:
            item.matrix_world=undo@item.matrix_world
    ctx.view_layer.update()
    ground=scene.objects["Preview.Lot"]
    center=list(ground.location.xy)
    bpy.data.objects.remove(ground,do_unlink=True)
    obj=scene.objects["Office" if tower else "Level"]
    entry=obj.get("entry_face")
    if not tower and entry is None:
        from studio_build import entrance,section
        from components import material
        steel=bpy.data.materials.get("Steel") or material("Steel",(.18,.22,.25))
        entry=entrance(section(cfg,0),cfg["pitch"],bpy.data.materials["Plaster"],steel)
        ctx.view_layer.update()
    canopy=scene.objects["Canopy"]
    angle=45 if tower else math.degrees(canopy.rotation_euler.z)
    offsets=[-2,2] if tower or canopy.dimensions.x>4.5 else [0]
    if "Escape.alpha" in scene.objects:
        stairs(scene.objects["Escape.alpha"],cfg["pitch"])

    bpy.ops.object.select_all(action="DESELECT")
    names=[]
    columns=sorted((o for o in scene.objects if o.name.startswith("Column")),key=lambda o:o.location.x)
    scan_parts=["Office","Lobby"]+[o.name for o in columns]
    if not tower:
        scan_parts=[o.name for o in scene.objects if o.name.startswith(("Level","Cornice"))]
    piers=[list(o.matrix_world.translation) for o in columns]
    for other in list(scene.objects):
        if other.type!="MESH":
            continue
        if other.name.startswith(("Level","Tank.band","Fan.blade","Pipe.return","Tank.support","Fan.ring")):
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(other.data)
            # Cornices close the floors. Thin tank straps and pipe ends meet other geometry.
            def hidden(f):
                if other.name.startswith("Fan.blade"):
                    return f.normal.z<.99
                if other.name.startswith("Fan.ring"):
                    return f.normal.z<-.99
                return abs(f.normal.z)>.99
            bmesh.ops.delete(bm,geom=[f for f in bm.faces if hidden(f)],context="FACES")
            bm.to_mesh(other.data)
            bm.free()
        names.append(other.name)
        other.select_set(True)
        attr=other.data.attributes.new("asset_part","INT","FACE")
        attr.data.foreach_set("value",[len(names)-1]*len(attr.data))
        for layer in list(other.data.uv_layers):
            other.data.uv_layers.remove(layer)
    ctx.view_layer.objects.active=obj
    bpy.ops.object.join()
    obj.name="Studio.Tower" if tower else "Studio.Building"
    owner_name=obj.name
    mesh=obj.data
    mesh.update()
    parts=[names[a.value] for a in mesh.attributes["asset_part"].data]
    windows=defaultdict(list)
    surfaces=defaultdict(list)
    cutouts=[]
    count=0
    for f,name in zip(mesh.polygons,parts):
        mat=mesh.materials[f.material_index].name
        role=mat
        if name=="Escape.alpha":
            cutouts.append(f.index)
            continue
        if name.startswith("Entry.panel"):
            role="Door"
        if mat=="Clay" and abs(f.normal.z)<.01:
            role="Facade" if name!="Level" or f.index!=entry else "Entry"
        if name.startswith("Entry.leaf") and f.normal.x>.65 and f.normal.y<-.65:
            role="Door"
        if role in ("Curtain","Ribbons","LobbyGlass","Door","Facade"):
            coords=[mesh.vertices[j].co for j in f.vertices]
            width=max((a.xy-b.xy).length for a in coords for b in coords)
            rows=cfg["floors"]-1 if name=="Office" else 1
            height=(max(v.z for v in coords)-min(v.z for v in coords))/rows
            cols=max(1,round(width/obj.get("module_m",6.3))) if role!="Door" else 1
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
    colors.update(Clay=(.55,.52,.47,1),Entry=(.28,.24,.21,1))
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
    p.preserve_frame=tower
    p.vertical_mode="FIXED"
    family=cfg.get("scale_report",{}).get("profile","R")[:1]
    style,atlas,color,fill={
        "C":("Office_windows_017","Commercial_surfaces_000",(.56,.57,.58,1),.83),
        "I":("Factory_windows_010","Factory_surfaces_010",(.42,.34,.29,1),.72)
    }.get(family,("Copan_windows_001","Factory_surfaces_010",(.55,.23,.135,1),.59))
    for (role,rows,cols,width,height),ids in windows.items():
        p.rows,p.groups=rows,cols
        p.group_gap=.04
        p.style="Office_windows_016" if role=="Door" else "Office_windows_017"
        p.glow=.42
        p.width=width-.09
        p.height=height*.57 if role=="Ribbons" else height-.18
        p.row_pitch=height
        p.frame_color=(.12,.20,.24,1)
        p.wall_color=(.72,.72,.74,1) if role=="Ribbons" else (.025,.08,.115,1)
        p.wall_texture="Commercial_surfaces_003" if role=="Ribbons" else "Office_surfaces_015"
        if role=="Facade":
            p.style,p.wall_texture,p.wall_color=style,atlas,color
            p.group_gap=width*(.96-fill)
            p.frame_color=(.84,.8,.72,1)
            p.width=width*fill
            p.height=height*.61
        addon.apply_surface(obj,ids,p)
    if cutouts:
        apply_stairs(mesh,cutouts,scene)

    if not all(m.get("ny_layer") or m.get("ny_cutout") for m in (mesh.materials[f.material_index] for f in mesh.polygons)):
        raise ValueError("Missing native face")
    audit_materials(obj,parts,addon,out)
    lot=json.loads((src/"lot.json").read_text())
    lot["lighting"]=json.loads((root/"site.json").read_text())["lighting"]
    lot["lighting"].update(anchors=["Canopy"],anchor_angle=angle,offsets_m=offsets)
    line=lot["lighting"]["perimeter"]
    line["scan_parts"]=scan_parts
    line["structure"].update(piers=piers,pier_radius_m=.009*min(cfg["width"],cfg["depth"]))
    w,d=lot["size_m"]
    lot["center_xy"]=center
    if not tower:
        line["structure"]["sample_pitch_m"]=cfg["pitch"]
    lot["paint"]=lot["paint"] or [dict(region=1,rect=[-w/2,-d/2,w/2,d/2]),
                  dict(region=0,rect=[-w/2+3,-d/2+3,w/2-3,d/2-3])]
    if cfg["parking"]:
        lot["tiles"]=[1,7,9,11,9]
        lot["tints"]={"1":[.09,.105,.12],"4":[.9,.89,.8]}
    site=site_adapter.attach(obj,parts,lot)
    if tower and any(x[2]>cfg.get("tower",{}).get("lobby_m",10) for x in site["positions"].values()):
        raise ValueError("Unexpected upper-level lamps on convex tower")
    mesh.calc_loop_triangles()
    tri=len(mesh.loop_triangles)
    cap=json.loads((root/"budgets.json").read_text())["triangle_caps"][cfg["category"]][0]
    if tri>cap or any(all(abs(mesh.vertices[j].co.z)<.001 for j in f.vertices) for f in mesh.polygons):
        raise ValueError("LOD1 or ground cap violation")
    coverage={k:sum(len(ids) for key,ids in windows.items() if key[0]==k)
              for k in (("Door","Ribbons","Curtain","LobbyGlass") if tower else ("Door","Facade"))}
    if coverage["Door"]!=(4 if tower else 2) or min(coverage.values())==0:
        raise ValueError(coverage)
    for image in bpy.data.images:
        if image.get("ny_lot_owner"):
            image.pack()
    bpy.ops.file.pack_all()
    path=out/("tower.blend" if tower else "building.blend")
    scene.render.filepath=str(out/"preview.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    owner=bpy.context.scene.objects[owner_name]
    ground,=[o for o in bpy.context.scene.objects if addon.lot_paint.is_lot(o)]
    site_adapter.check_reopened(owner,ground,lot,site)
    audit_materials(owner,parts,addon,out)
    audit=dict(file=path.name,mesh_triangles=tri,cutouts=len(cutouts),triangles=tri,
               limit=cap,faces=len(parts),coverage=coverage,planned_windows=count,
               site=site,reopened=True,budget_basis="blend")
    if not tower:
        from ny_facade import native_asset
        from verify_native import verify
        stats=native_asset.native_export(bpy.context,str(out/"building.glb"))
        if stats.get("cutoutFaces",0)!=len(cutouts) or stats["nativeLots"]!=1:
            raise ValueError("Native cutout or Lot coverage failure")
        audit.update(verify(out,cap,count,stem="building"))
        audit.update(budget_basis="native_export",warnings=stats["warnings"])
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
    (out/"site.json").write_text(json.dumps(lot,indent=2))
    bpy.ops.render.render(write_still=True)
    print("STUDIO_NATIVE_OK",path,audit["triangles"],coverage,site["lights"])
    print("NATIVE_FOLDER",out.name)


convert()
