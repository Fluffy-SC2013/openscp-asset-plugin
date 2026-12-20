"""ASSET concept study. Run in a fresh background Blender process only."""
import bpy
import json, shutil, sys, re
from math import cos, sin, pi
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parent
out = root.parent / "tmp" / "oracle-redwood"
sys.path.insert(0, str(root))
from metrics import report, digest
hq_mode = sys.argv[-3:-2] == ["--hq-worker"]
if hq_mode:
    out = Path(sys.argv[-1]).resolve()
    cfg = json.loads((out/"recipe.json").read_bytes())
    letter = cfg["letter"]
    site = json.loads((root/"site.json").read_bytes())
else:
    out.mkdir(parents=True, exist_ok=True)
parent = None
recipe = "oracle.json"
if hq_mode:
    recipe = "oracle.json"
elif not (out/"v001").exists():
    recipe = "blockout.json"
elif not (out/"v002").exists():
    recipe = "refinement.json"
elif not (out/"v003").exists():
    recipe = "lod1.json"
elif not (out/"v004").exists():
    recipe = "details.json"
elif not (out/"v005").exists():
    recipe = "open_ground.json"
p = json.loads((root/recipe).read_text(encoding="utf8"))
lod1 = p.get("stage") == "lod1"
if lod1:
    caps = json.loads((root/"budgets.json").read_text())["triangle_caps"]
    p["budget"] = {"metric": "triangles", "max": caps[p["category"]][0]}
if hq_mode:
    p.pop("parent",None)
    rows = {"A":7,"B":10,"C":14,"D":12}.get(letter,7)
    p.update(tower_rows=rows,wing_rows=rows-1)
elif "parent" in p:
    base = p["parent"]
    if not re.fullmatch(r"v[0-9]{3,}",base):
        raise ValueError("Invalid parent")
    parent = json.loads((out/base/"report.json").read_text(encoding="utf8"))
    for filename, expected in parent["files"].items():
        if digest(out/base/filename) != expected:
            raise ValueError("Modified baseline: "+filename)
if not hq_mode:
    revision = max((int(d.name[1:]) for d in out.iterdir() if d.is_dir()
                   and re.fullmatch(r"v[0-9]{3,}",d.name)), default=0)+1
    out = out/f"v{revision:03d}"
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Use a fresh Blender background process")
scale = p.get("model_scale",1)
if not 1 <= scale <= 2:
    raise ValueError("Invalid model scale")
r = p["diameter_m"] / 2
n = p["segments"]
h, g, b = p["floor_m"], p["lobby_m"], p["band_m"]
nt, nw = p["tower_rows"], p["wing_rows"]
if not (8 <= r <= 30 and 24 <= n <= 128 and n % 8 == 0 and
        0.1 < b < h / 2 and 2 <= h <= 7 and 3 <= g <= 9 and 1 <= nw < nt <= 20):
    raise ValueError("Invalid concept dimensions")
lo, hi = p.get("recess_rows",[1,1])
if not 1 <= lo <= hi <= nw:
    raise ValueError("Invalid recess rows")
bay = p.get("end_recess")
if bay:
    first, last = bay["rows"]
    half = bay["width_m"]/2
    depth, rise = bay["depth_m"], bay["rise_m"]
    if not (1 <= first <= last <= nw and 0 < rise < depth < r and rise < half < r-.5):
        raise ValueError("Invalid end recess")
if not hq_mode:
    out.mkdir()
(out/"oracle.json").write_text(json.dumps(p, ensure_ascii=False, indent=2),encoding="utf8")
for filename in ["build.py", "metrics.py", "budgets.json"]:
    shutil.copyfile(root/filename,out/filename)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = "METRIC"
s.render.engine = "CYCLES"
s.cycles.samples = 5
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 960, 760
s.render.resolution_percentage = 100
s.world = bpy.data.worlds.new("Sky")
s.world.color = (.56,.65,.76)
s.view_settings.view_transform = "AgX"

def finish(name, rgb, metal=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb,1)
    m.metallic = metal
    m.roughness = .29
    m.use_nodes = True
    inputs = m.node_tree.nodes.get("Principled BSDF").inputs
    inputs["Base Color"].default_value = (*rgb,1)
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = .32
    return m

glass = finish("Petrol glass", (.025,.094,.125), .52)
trim = finish("Pearl fascia", (.86,.87,.81))
roof = finish("Roof membrane", (.55,.55,.52))
rim = finish("Steel", (.16,.24,.27), .35)
ground = finish("Studio", (.32,.37,.41))
parts = {}
def solid(group, name, xy, z, top, mat):
    if group not in parts:
        parts[group] = bpy.data.collections.new(group)
        s.collection.children.link(parts[group])
    mesh = bpy.data.meshes.new(name)
    k = len(xy)
    faces = [tuple(range(k,2*k))]
    if not (p.get("open_ground") and group != "Studio" and abs(z) < 1e-6):
        faces.insert(0, tuple(reversed(range(k))))
    if hq_mode:
        # HQ glass uses an open skin. Equipment on the wings sits flush on the roof.
        if ".glass" in name:
            faces.clear()
        elif letter in "EF" and name.startswith(("Vent","HalfDeck","Inset","Drum.roof","Roof.field")):
            faces=faces[1:]
    for i in range(k):
        j = (i+1)%k
        faces.append((i,j,j+k,i+k))
    mesh.from_pydata([(x,y,t) for t in (z,top) for x,y in xy], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    parts[group].objects.link(obj)
    mesh.materials.append(mat)
    return obj

def ring(radius, x=0, y=0, count=n):
    return [(x+radius*cos(2*pi*i/count),y+radius*sin(2*pi*i/count)) for i in range(count)]

def wing(inset):
    # The lower edge follows the back half of the drum.
    arc = ring(r-inset)[n//8:5*n//8+1][::-1]
    return [(-1.09*r+inset,-.97*r+inset),*arc,
            (r-inset,1.02*r),(r-inset,3.25*r-inset),(-1.09*r+inset,3.25*r-inset)]

def end_profile(xy):
    # The end wall runs right to left. Keep square returns at both jambs.
    idx = xy.index(max(xy, key=lambda v:(v[1],v[0])))
    right, left = xy[idx:idx+2]
    cx, y = (right[0]+left[0])/2, right[1]
    radius = (half**2+rise**2)/(2*rise)
    samples = [half*(1-i/4) for i in range(9)]
    arc = [(cx+x, y-depth+rise-x*x/(radius+(radius**2-x*x)**.5)) for x in samples]
    xy[idx+1:idx+1] = [(cx+half,y), *arc, (cx-half,y)]
    return xy

def rect(x,y,w,d):
    return [(x+a*w/2,y+c*d/2) for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]]

def redwood():
    for group, rows, profile in [('Drum',nt,lambda d:ring(r-d)),('Wing',nw,wing)]:
        for i in range(rows):
            z = g+i*h
            for layer, offset, bottom, end, mat in [
                ("belt",0,z,z+b,trim),("glass",.26,z+b,z+h,glass)]:
                name = f"{group}.{i+1}.{layer}"
                xy = profile(offset)
                recessed = "recess_rows" in p and lo + (layer == "belt") <= i+1 <= hi
                if lod1 and i < nw and not recessed:
                    # A single external outline replaces two solids sharing an internal arc.
                    if group == "Drum":
                        continue
                    circle = ring(r-offset)
                    xy = [xy[0], *circle[5*n//8:], *circle[:n//8+1], *xy[-3:]]
                if group == "Wing" and recessed:
                    # Split the wing around the existing drum; keep continuous sill and lintel.
                    lower = 1+n//16
                    upper = 1+3*n//16
                    x = xy[0][0]
                    tip = xy[:lower+1]+[(x,xy[lower][1])]
                    xy = xy[upper:]+[(x,xy[upper][1])]
                    solid(group,name+".tip",tip,bottom,end,mat)
                if bay and group == "Wing" and first + (layer=="belt") <= i+1 <= last:
                    xy = end_profile(xy)
                solid(group,name,xy,bottom,end,mat)
        top = g+rows*h
        solid(group,group+".cap",profile(0),top,top+.32,trim)
        solid(group,group+".roof",profile(.32),top+.32,top+.44,rim if group=="Drum" else roof)
    solid("Drum","Inset",ring(.71*r),g+nt*h+.44,g+nt*h+.54,roof)
    solid("Lobby","Rotunda",ring(.79*r),0,g,glass)
    solid("Lobby","Hall",rect(0,1.8*r,1.65*r,2.6*r),0,g,glass)
    pier_segments = p.get("pier_segments", 12)
    for i,(x,y) in enumerate(ring(.92*r,count=16)):
        if y < .1 and not (p.get("entrances") and i in (8,12)):
            solid("Lobby",f"Pier.{i}",ring(.43,x,y,pier_segments),0,g,trim)
    for x in [-.96*r,.9*r]:
        for i in range(2 if x > 0 else 1,6):
            solid("Lobby","Side pier",ring(.38,x,i*.59*r,pier_segments),0,g,trim)
    if p.get("details"):
        if p.get("entrances"):
            # Dimensions below are in final metres. Rotate the second vestibule about Z.
            door = finish("Door glass",(.065,.18,.22),.45)
            for side in ("West","South"):
                def entry(label,depth,lateral,length,width,low,high,mat):
                    xy = rect(-.79*r-depth/scale,lateral/scale,length/scale,width/scale)
                    if side=="South":
                        xy = [(-y,x) for x,y in xy]
                    solid("Lobby",f"Entry.{side}.{label}",xy,low/scale,high/scale,mat)
                entry("canopy",3.0,0,9.0,14.6,5.65,6.05,roof)
                entry("header",1.4,0,.72,12.6,4.58,5.65,trim)
                entry("transom",.1,0,2.8,12.2,4.0,4.58,door)
                for sign in (-1,1):
                    entry("jamb",.35,sign*6.1,3.2,.48,0,5.65,trim)
                    entry("return",.1,sign*5.85,2.8,.16,0,4.58,door)
                    entry("wing",1.38,sign*5.12,.15,1.65,0,4,door)
                    entry("support",6.65,sign*6.15,.36,.36,0,5.65,trim)
                for j in range(5):
                    entry("mullion",1.55,(j-2)*2.1,.35,.17,0,4.58,rim)
                for j in range(4):
                    y=(j-1.5)*2.1
                    entry("leaf",1.41,y,.17,1.98,0,4,door)
                    entry("kickplate",1.54,y,.10,1.96,0,.32,trim)
                    entry("handle",1.67,y+(.74 if j%2==0 else -.74),.16,.12,1.05,2.74,trim)
                entry("lintel",1.55,0,.3,12.2,3.92,4.1,rim)
        else:
            # Side entrance under the original long-wall recess.
            for j in range(5):
                solid("Lobby",f"Entry.frame.{j}",rect(-.82*r,(j-2)*1.48,1.35,.12),0,g,trim)
            solid("Lobby","Entry.canopy",rect(-.88*r,0,3.5,6.6),g*.72,g*.72+.19,rim)
        z = g+nw*h+.44
        solid("Wing","Roof.field",rect(-.045*r,2.09*r,1.72*r,1.97*r),z,z+.06,trim)
        for j,(x,y,w,d) in enumerate([(-.11,2.45,.17,.13),(.09,2.45,.18,.13),(.06,1.77,.27,.12)]):
            solid("Wing",f"Vent.{j}",rect(x*r,y*r,w*r,d*r),z+.06,z+.62,roof)
            solid("Wing",f"Vent.grille.{j}",rect(x*r,y*r,w*r-.32,d*r-.32),z+.62,z+.67,rim)
    for obj in s.objects:
        if obj.type=="MESH":
            for vertex in obj.data.vertices:
                vertex.co *= scale
            obj.data.update()

if hq_mode:
    from oracle_hq import finish_hq, prepare_tower
    if letter in "EF":
        from hq_wings import wings
        wings(cfg,site,finish,solid,ring,glass,trim,roof,rim)
    else:
        redwood()
        prepare_tower(s,letter)
    finish_hq(s,p,site,out,Path(sys.argv[-2]).resolve(),letter)
else:
    redwood()
    solid("Studio","Backdrop",rect(0,0,1000,1000),-.3,-.03,ground)
    bpy.ops.object.light_add(type="SUN",rotation=(.48,-.61,-.4))
    bpy.context.object.data.energy = 2.4
    bpy.context.object.data.angle = .16
    bpy.ops.object.camera_add()
    cam = s.camera = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.clip_end = 1000
    def frame(direction):
        target = Vector((0,1.05*r,(g+h*nt)/2))
        target *= scale
        cam.location = target+Vector(direction)*130*scale
        cam.rotation_euler = (target-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale = max(6.25*r,2*(g+h*nt))*scale
    frame((.77,-1,.75))
    parts["Studio"].hide_viewport = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active
                view.region_3d.view_perspective="CAMERA"
                view.shading.color_type="MATERIAL"
                view.overlay.show_overlays=False
    s.camera.select_set(False)
    s.render.filepath = str(out/"front.png")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"oracle.blend"))
    for name, direction in [("front",(.77,-1,.75)),("reverse",(-1,.84,.54)),("plan",(0,0,1))]:
        frame(direction)
        s.render.filepath = str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)
    if bay:
        target = Vector((0,1.55*r,g+nw*h*.51))
        target *= scale
        cam.location = target + Vector((-.77,1,.66))*125*scale
        cam.rotation_euler = (target-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.ortho_scale = 5.3*r*scale
        s.render.filepath = str(out/"end.png")
        bpy.ops.render.render(write_still=True)
    if p.get("open_ground"):
        parts["Studio"].hide_render = True
        frame((.12,-.15,-1))
        cam.rotation_euler.rotate_axis("Z",1.57)
        s.render.filepath = str(out/"underside.png")
        bpy.ops.render.render(write_still=True)
    data = report(out,s.objects,parent)
    print("ASSET_REVISION",out.name)
    print("ASSET",out,data.get("delta"),data["status"])
    if data["status"] == "over" and sys.argv[-2:] != ["--","--report-only"]:
        raise RuntimeError("Candidate exceeds configured mesh budget")
