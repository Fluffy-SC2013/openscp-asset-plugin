"""Agent adapter for SC5 Asset Editor 1.35.9 full edition, Blender background only."""

import bpy
import math
import numpy as np
from mathutils import Vector


def raster(recipe):
    w,d = recipe["size_m"]
    n = recipe["resolution"]
    if recipe["schema"]!="openscp.site/1" or n not in (256,512,1024) or not (1<=w<=512 and 1<=d<=512):
        raise ValueError("Invalid site size or resolution")
    if len(recipe["tiles"])!=5 or any(type(i)!=int or i not in range(16) for i in recipe["tiles"]):
        raise ValueError("Expected five native tile indices")
    labels = np.zeros((n,n),dtype=np.uint8)
    axis = (np.arange(n)+.5)/n-.5
    for stroke in recipe["paint"]:
        if "polygon" in stroke:
            from lot_presets import paint
            paint(labels,(w,d),stroke)
            continue
        x0,y0,x1,y1 = stroke["rect"]
        k = stroke["region"]
        if not (-w/2<=x0<x1<=w/2 and -d/2<=y0<y1<=d/2 and type(k)==int and 0<=k<=4):
            raise ValueError(f"Invalid paint operation: {stroke}")
        cols = (axis*w>=x0)&(axis*w<x1)
        rows = (axis*d>=y0)&(axis*d<y1)
        if not rows.any() or not cols.any():
            raise ValueError("Stroke smaller than a mask pixel")
        labels[np.ix_(rows,cols)] = k
    return labels


def perimeter(bounds,spec):
    """Oracle lobby union. Follow three Hall walls and the exposed circular arc."""
    low,high = bounds(spec["hall"])
    a,b = bounds(spec["rotunda"])
    c = (a+b)/2
    radius = (b.x-a.x)/2
    gap = spec["offset_m"]
    z = low.z+spec["height_m"]
    if not (0<gap<spec["radius_m"] and low.z<z<min(high.z,b.z)
            and abs(low.y-c.y)<radius and low.x<=a.x and high.x>=b.x):
        raise ValueError("Invalid lobby geometry or perimeter offset")
    left,right = low.x-gap,high.x+gap
    back = high.y+gap
    path = [(left,low.y,z),(left,back,z),(right,back,z),(right,low.y,z)]
    for start,end in zip(path,path[1:]):
        start,end = Vector(start),Vector(end)
        count = max(1,round((end-start).length/spec["length_m"]))
        for i in range(count):
            yield start.lerp(end,i/count),start.lerp(end,(i+1)/count)
    # Leave the west and south canopies to their own downlights.
    outer = radius+gap
    angle = math.asin((low.y-c.y)/outer)
    clearance = math.asin(7.3/outer)
    for u,v in [(math.pi-angle,math.pi-clearance),
                (math.pi+clearance,1.5*math.pi-clearance),
                (1.5*math.pi+clearance,2*math.pi+angle)]:
        if u>=v:
            continue
        step = min(spec["length_m"]/outer,2*math.acos((radius+gap*.65)/outer))
        n = math.ceil((v-u)/step)
        def point(i):
            t = u+(v-u)*i/n
            return Vector((c.x+outer*math.cos(t),c.y+outer*math.sin(t),z))
        for i in range(n):
            yield point(i),point(i+1)


def attach(obj,parts,recipe):
    from ny_facade import lot_paint,lights
    ctx = bpy.context
    labels = raster(recipe)
    w,d = recipe["size_m"]
    if obj.dimensions.x>w or obj.dimensions.y>d:
        raise ValueError("Building exceeds Lot bounds")
    settings = ctx.scene.ny_lot_settings
    settings.width,settings.depth = w,d
    settings.resolution = str(len(labels))
    if bpy.ops.ny_facade.lot_create(fit=False)!={'FINISHED'}:
        raise ValueError("Lot creation failed")
    lot = settings.ground
    if "center_xy" in recipe:
        lot.location.xy = recipe["center_xy"]
        ctx.view_layer.update()
        if any(abs((obj.matrix_world@v.co)[i]-lot.location[i])>size/2+.001
               for v in obj.data.vertices for i,size in enumerate((w,d))):
            raise ValueError("Building outside offset Lot")
    for region,index in zip(lot.ny_lot_regions,recipe["tiles"]):
        if region.native_index!=str(index):
            region.native_index = str(index)
    for index,color in recipe.get("tints",{}).items():
        lot.ny_lot_regions[int(index)].color=color
    lot_paint.store(lot,labels)
    lot_paint.refresh(lot)
    if not np.array_equal(lot_paint.mask(lot),labels):
        raise ValueError("Lot paint round trip failed")
    p = ctx.scene.ny_light_settings
    expected = {}
    records = {}
    origin = Vector((lot.location.x,lot.location.y,0))

    def bounds(name):
        verts = [obj.matrix_world@obj.data.vertices[i].co for f in obj.data.polygons
                 if parts[f.index]==name for i in f.vertices]
        if not verts:
            raise ValueError("Missing lighting anchor: "+name)
        return tuple(Vector([fn(v[i] for v in verts) for i in range(3)]) for fn in (min,max))

    def place(name,pos,delta,s,kind):
        cull = s.get("cull","Far")
        inner = s.get("inner_radius_m",.75)
        gloss = s.get("specular",.5)
        if not (0<=s["intensity"]<=50 and 0<=inner<=s["radius_m"]<=500
                and .05<=delta.length<=500 and len(s["color"])==3
                and all(0<=x<=1 for x in s["color"]) and 0<=gloss<=20
                and cull in ("Near","Mid","Far","Max")):
            raise ValueError("Invalid light parameters")
        for pt in (pos-origin,pos+delta-origin):
            if abs(pt.x)>w/2 or abs(pt.y)>d/2:
                raise ValueError("Light outside Lot: "+name)
        p.preset = "GROUND_DOWN" if kind=="SPOT" else kind
        p.color,p.intensity,p.specular = s["color"],s["intensity"],gloss
        p.radius,p.inner_radius,p.length = s["radius_m"],inner,delta.length
        lamp = lights.create(ctx,pos,building=obj)
        lamp.rotation_euler = delta.to_track_quat('-Z','Y').to_euler()
        lamp.name = name
        lamp["ny_cull_distance"] = cull
        expected[name] = list(pos-origin)
        records[name] = dict(type=kind,direction=list(delta.normalized()),length=delta.length,
                             radius=s["radius_m"],innerRadius=inner,intensity=s["intensity"],
                             color=s["color"],specular=gloss,cull=cull)

    spec = recipe["lighting"]
    compat = spec.get("point_strips",False)
    if compat:
        spec = dict(spec,cull="Far")
    placement = {}
    for name in spec.get("anchors",[]):
        low,high = bounds(name)
        axis = int(high.y-low.y>high.x-low.x)
        tangent = Vector((1-axis,axis,0))
        if "anchor_angle" in spec:
            angle = math.radians(spec["anchor_angle"])
            tangent = Vector((math.cos(angle),math.sin(angle),0))
        for j,offset in enumerate(spec["offsets_m"]):
            pos = (low+high)*.5
            pos.z = low.z-.15
            pos += tangent*offset
            if not low[axis]<pos[axis]<high[axis]:
                raise ValueError("Light outside canopy")
            place(f"{name}.down.{j}",pos,Vector((0,0,-spec["length_m"])),spec,"SPOT")
    line = spec.get("perimeter")
    if line:
        if not .05<=line["length_m"]<=500:
            raise ValueError("Invalid line target length")
        if "structure" in line:
            from structure_lights import checked_layout
            plan = checked_layout(obj,parts,bounds,line)
        else:
            plan = (("Base",a,b,line,{}) for a,b in perimeter(bounds,line))
        for i,(label,start,end,params,meta) in enumerate(plan):
            # Exclude the illuminated canopy footprint from automatic fill.
            if label.endswith(".Bay") and any(
                (Vector(pos)+origin-(start+end)*.5).length < spec["radius_m"]
                for name,pos in expected.items() if records[name]["type"]=="SPOT"):
                continue
            key = f"{label}.{i:02}"
            placement[key] = meta
            if end is None or compat:
                count = 1 if end is None else math.ceil((end-start).length/params["radius_m"])
                point = dict(params,intensity=params["intensity"]/count)
                if compat:
                    point["cull"] = "Far"
                for j in range(count):
                    pos = start if end is None else start.lerp(end,(j+.5)/count)
                    place(f"{key}.POINT.{j}",pos,Vector((0,0,-params["radius_m"])),point,"POINT")
            else:
                place(key+".LINE",start,end-start,params,"LINE")
    ctx.view_layer.update()
    for other in list(ctx.selected_objects):
        other.select_set(False)
    obj.select_set(True)
    ctx.view_layer.objects.active = obj
    return dict(size=recipe["size_m"],lights=len(expected),positions=expected,parameters=records,placement=placement,
                region_pixels=np.bincount(labels.ravel(),minlength=5).tolist())


def check_reopened(owner,lot,recipe,expected):
    from ny_facade import lot_paint,lights
    if not (owner.visible_get() and lot.visible_get()):
        raise ValueError("Building and lot must be visible to OpenSCP")
    if not np.array_equal(lot_paint.mask(lot),raster(recipe)):
        raise ValueError("Reopened mask differs")
    if [int(r.native_index) for r in lot.ny_lot_regions]!=recipe["tiles"]:
        raise ValueError("Reopened tiles differ")
    for i,color in recipe.get("tints",{}).items():
        if not np.allclose(lot.ny_lot_regions[int(i)].color,color):
            raise ValueError("Reopened Lot tint differs")
    if "center_xy" in recipe and not np.allclose(lot.location.xy,recipe["center_xy"]):
        raise ValueError("Reopened Lot centre differs")
    if not np.allclose(lot.dimensions.xy,recipe["size_m"]):
        raise ValueError("Reopened lot size differs")
    if lot not in lot_paint.export_targets(bpy.context,[owner]):
        raise ValueError("Lot binding lost")
    lamps = [o for o in bpy.context.scene.objects if lights.is_light(o)]
    if any(o.parent!=owner or not o.visible_get() for o in lamps):
        raise ValueError("Lamp binding or visibility lost")
    origin = Vector((lot.location.x,lot.location.y,0))
    items = lights.collect(bpy.context,[owner],origin,1)["instances"]
    if len(items)!=expected["lights"] or {x["name"] for x in items}!=set(expected["positions"]):
        raise ValueError("Lamp identity mismatch")
    for item in items:
        matrix = item["matrix"]
        ref = expected["parameters"][item["name"]]
        if (item["type"]!=ref["type"] or not np.allclose(matrix[3:6],ref["direction"],atol=.001)
                or bpy.data.objects[item["name"]].get("ny_cull_distance")!=ref["cull"]
                or any(not np.allclose(item[k],ref[k],atol=.001) for k in
                       ("radius","innerRadius","intensity","specular","length","color"))
                or not np.allclose(matrix[9:],expected["positions"][item["name"]],atol=.001)):
            raise ValueError("Lamp position or direction changed")
    return lamps
