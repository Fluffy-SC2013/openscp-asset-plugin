"""Blender background entry. The input is an inert, revision-local JSON recipe."""
import json, sys, math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector, Matrix

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from components import material,finish,roof,escape,texture
from structure_lights import analyze
from lot_presets import paint


def prism(name,outline,z,h,m):
    n=len(outline)
    vertices=[(x,y,k) for k in (z,z+h) for x,y in outline]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    faces.append(tuple(range(n,2*n)))
    if z>0:
        faces.append(tuple(reversed(range(n))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj,name,m)


def footprint(w,d,shape,i,n):
    a,b=w/2,d/2
    if shape=="step" and i>=n//2:
        a,b=a*.72,b*.75
    xy=[(-a,-b)]
    if shape=="court":
        xy.extend([(-a*.36,-b),(-a*.36,-b*.25),(a*.36,-b*.25),(a*.36,-b)])
    return xy+[(a,-b),(a,b),(-a,b)]


def section(cfg,i):
    """Agent-authored normalized floor plates, keyed by first storey (1-based)."""
    w,d=cfg["width"],cfg["depth"]
    if cfg["shape"]!="custom":
        return footprint(w,d,cfg["shape"],i,cfg["floors"])
    from mathutils.geometry import intersect_line_line_2d
    plates=cfg["plates"]
    start=max(int(k) for k in plates if 1<=int(k)<=i+1)
    ring=np.array(plates[str(start)],dtype=float)
    if (ring.ndim!=2 or ring.shape[1]!=2 or not 3<=len(ring)<=128
            or not np.isfinite(ring).all() or abs(ring).max()>.5):
        raise ValueError("Plate coordinates must be within [-0.5,0.5]")
    pts=[Vector(p) for p in ring*[w,d]]
    edges=list(zip(pts,pts[1:]+pts[:1]))
    area=sum(a.x*b.y-b.x*a.y for a,b in edges)
    if abs(area)<2 or any((a-b).length<.2 for a,b in edges):
        raise ValueError("Degenerate plate")
    for j,(a,b) in enumerate(edges):
        for k,(c,d) in enumerate(edges[:j]):
            if j-k not in (1,len(edges)-1) and intersect_line_line_2d(a,b,c,d) is not None:
                raise ValueError("Self-intersecting plate")
    return pts if area>0 else pts[::-1]


def entrance(ring,h,white,steel):
    """Prefer the street-facing bay nearest the centre, including courtyard returns."""
    from components import box
    edges=[]
    for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        a,b=Vector(a),Vector(b)
        if b.x>a.x and (b-a).length>=2:
            edges.append(((max(a.x,-b.x,0), (a.y+b.y)/2),i,a,b))
    if not edges:
        raise ValueError("Need a south-facing entrance bay at least 2 m wide")
    _,i,a,b=min(edges)
    t=(b-a).normalized()
    outward=Vector((t.y,-t.x))
    span=min(6,(b-a).length*.85)
    center=(a+b)/2
    z=min(h*.75,4.2)
    canopy=box("Canopy",(*(center+outward),z),(span,2.2,.22),white)
    canopy.rotation_euler.z=math.atan2(t.y,t.x)
    for sign in (-1,1):
        mid=center+outward*.06+t*(sign*span*.15)
        l,r=mid-t*span*.145,mid+t*span*.145
        mesh=bpy.data.meshes.new("Entry")
        mesh.from_pydata([(*l,0),(*r,0),(*r,z-.1),(*l,z-.1)],[],[(0,1,2,3)])
        leaf=bpy.data.objects.new("Entry.panel",mesh)
        bpy.context.collection.objects.link(leaf)
        finish(leaf,"Entry.panel",steel)
    return i


def build(dest):
    if any((dest/name).exists() for name in ("blockout.blend","report.json","mesh.json","front.png")):
        raise FileExistsError("Use studio.py to create a new revision")
    cfg=json.loads((dest/"recipe.json").read_text(encoding="utf8"))
    caps=json.loads((root/"budgets.json").read_text())["triangle_caps"]
    cap=caps[cfg["category"]][0]
    from game_scale import pitch_for
    w,d,n,h=cfg["width"],cfg["depth"],cfg["floors"],pitch_for(cfg)
    shape=cfg["shape"]
    if not (shape in ("box","court","step","custom","quarter") and 4<=w<=240 and 4<=d<=240
            and type(n)==int and (2 if shape in ("step","quarter") else 1)<=n<=80 and 4<=h<=10):
        raise ValueError("Invalid dimensions, floors or shape")
    components=cfg["components"]
    if (w<24 or d<16) and components:
        raise ValueError("小型地块请先关闭标准尺寸的屋顶或外墙组件")
    if not set(components)<=set(("fan","tank","pipes","escape","plant","braces")):
        raise ValueError("Unknown component")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    white=material("Plaster",(.84,.83,.79))
    wall=material("Clay",(.56,.59,.61))
    steel=material("Steel",(.18,.22,.25))
    if shape=="quarter":
        from quarter_tower import build as tower
        body=tower(cfg,white,steel)
    else:
        body=[]
        for i in range(n):
            xy=section(cfg,i)
            body.append(prism("Level",xy,i*h,h-.35,wall))
            if i==0:
                body[0]["entry_face"]=entrance(xy,h,white,steel)
            body.append(prism("Cornice",[(x*1.013,y*1.013) for x,y in xy],(i+1)*h-.35,.35,white))
        for k,x in zip(("fan","pipes","tank"),(-.23*w,0,.23*w)):
            if k in components:
                anchor=cfg.get("roof_xy",{}).get(k,[x,.17*d])
                roof(k,*anchor,n*h,white,steel)
        if "escape" in components:
            escape(-.34*w,-d/2,n if shape!="step" else n//2,h)
    rotation=Matrix.Rotation(math.radians(cfg.get("rotation",0)),4,'Z')
    bpy.context.view_layer.update()
    meshes=list(scene.objects)
    for obj in meshes:
        obj.matrix_world=rotation@obj.matrix_world
    bpy.context.view_layer.update()
    tris=sum(len(f.vertices)-2 for obj in meshes for f in obj.data.polygons)
    if tris>cap:
        raise ValueError(f"LOD1 budget exceeded: {tris}/{cap}")
    vertices,faces=[],[]
    for o in body:
        base=len(vertices)
        vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend(tuple(base+i for i in f.vertices) for f in o.data.polygons)
    line=json.loads((root/"site.json").read_text())["lighting"]["perimeter"]
    line["structure"]["sample_pitch_m"]=h
    if shape=="quarter":
        line["structure"].update(piers=[list(o.matrix_world.translation) for o in body[2:]],
                                 pier_radius_m=.009*min(w,d))
    lamps=[]
    for name,a,b,s,info in analyze(vertices,faces,line):
        lamps.append(dict(label=name,start=list(a),end=list(b) if b is not None else None,
                          kind="LINE" if b is not None else "POINT",info=info))
    size=(w+12,d+12+(22 if cfg["parking"] else 0))
    center_y=-11 if cfg["parking"] else 0
    labels=np.zeros((512,512),dtype=np.uint8)
    strokes=[]
    stalls=0
    if cfg["parking"]:
        a=w/2+2
        stroke=dict(preset="parking",polygon=[[-a,-d/2-14],[a,-d/2-14],[a,-d/2+6],[-a,-d/2+6]],
                    exclude=[],region=1,mark=4)
        stalls=paint(labels,size,stroke)
        strokes.append(stroke)
    lot=material("Paving",(.55,.55,.55))
    texture(lot,np.array([[.76,.77,.74,1],[.42,.46,.5,1],[0]*4,[0]*4,[.97,.96,.90,1]])[labels])
    bpy.ops.mesh.primitive_plane_add(size=1,location=(0,center_y,-.02))
    ground=finish(bpy.context.object,"Preview.Lot",lot)
    ground.scale=(*size,1)
    bpy.context.view_layer.update()
    ground.matrix_world=rotation@ground.matrix_world
    bpy.context.view_layer.update()
    preview=[]
    for o in meshes+[ground]:
        if o.name.startswith("Escape"):
            continue
        coords=[list(o.matrix_world@v.co) for v in o.data.vertices]
        mesh=o.data
        mesh.calc_loop_triangles()
        layers=mesh.uv_layers.active
        # Keep Blender triangulation of concave outlines and face-specific material IDs.
        preview.append(dict(points=coords,faces=[list(t.vertices) for t in mesh.loop_triangles],
                            materials=[dict(name=m.name,rgb=list(m.diffuse_color[:3])) for m in mesh.materials],
                            indices=[t.material_index for t in mesh.loop_triangles],
                            uv=[[list(layers.data[i].uv) for i in t.loops] for t in mesh.loop_triangles]
                               if "facade_rows" in o else None))
    (dest/"mesh.json").write_text(json.dumps(preview))
    report=dict(triangles=tris,limit=cap,parking_spaces=stalls,lighting_plan=lamps)
    if "scale_report" in cfg:
        report["scale"]=cfg["scale_report"]
    coords=np.array([p for o in preview[:-1] for p in o["points"]])
    report.update(display_floors=n,reference_floors=cfg.get("reference_floors"),
                  pitch_m=round(h,3),dimensions_m=np.ptp(coords,axis=0).round(3).tolist())
    site=dict(schema="openscp.site/1",size_m=size,tiles=[1,8,9,11,2],resolution=512,paint=strokes)
    (dest/"lot.json").write_text(json.dumps(site,indent=2))
    scene.world=bpy.data.worlds.new("Studio")
    scene.world.color=(.65,.71,.78)
    bpy.ops.object.light_add(type="SUN",rotation=(.48,-.55,-.42))
    bpy.context.object.data.energy=2.7
    bpy.context.object.data.angle=.16
    bpy.ops.object.camera_add()
    cam=scene.camera=bpy.context.object
    cam.data.type="ORTHO"
    cam.data.clip_end=2000
    scene.render.engine="CYCLES"
    scene.cycles.samples=5
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=960,768
    scene.render.resolution_percentage=100
    pts=[o.matrix_world@Vector(p) for o in meshes+[ground] for p in o.bound_box]
    views=[("front",(.62,-1,.54)),("rear",(-.78,1,.52)),("top",(.01,-.1,1))]
    if shape=="quarter":
        views=[("front",(.94,-1,.49)),("rear",(-.78,1,.6)),("top",(.001,-.01,1))]
        scene.render.resolution_x,scene.render.resolution_y=900,1360
        scene.world.use_nodes=True
        bg=scene.world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value=(.66,.78,1,1)
        bg.inputs["Strength"].default_value=.74
        scene.cycles.samples=5
    for key,v in views:
        if key=="top" and shape=="quarter":
            scene.render.resolution_y=900
        direction=(rotation@Vector(v)).normalized()
        q=(-direction).to_track_quat("-Z","Y")
        view=[q.inverted()@pt for pt in pts]
        lo,hi=(Vector([fn(p[i] for p in view) for i in range(3)]) for fn in (min,max))
        cam.location=q@((lo+hi)/2)+direction*650
        cam.rotation_euler=q.to_euler()
        aspect=scene.render.resolution_x/scene.render.resolution_y
        cam.data.ortho_scale=1.1*max((hi.x-lo.x)/min(1,aspect),(hi.y-lo.y)*max(1,aspect))
        scene.render.filepath=str(dest/(key+".png"))
        if key=="front":
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type=="VIEW_3D":
                        space=area.spaces.active
                        space.region_3d.view_perspective='CAMERA'
                        space.overlay.show_overlays=False
                        space.shading.color_type='MATERIAL'
            bpy.ops.wm.save_as_mainfile(filepath=str(dest/"blockout.blend"))
        bpy.ops.render.render(write_still=True)
    (dest/"report.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    build(Path(sys.argv[-1]).resolve())
