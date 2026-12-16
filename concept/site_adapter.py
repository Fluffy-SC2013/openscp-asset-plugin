"""Agent adapter for SC5 Asset Editor 1.35.9 full edition, Blender background only."""

import bpy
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
    for region,index in zip(lot.ny_lot_regions,recipe["tiles"]):
        if region.native_index!=str(index):
            region.native_index = str(index)
    lot_paint.store(lot,labels)
    lot_paint.refresh(lot)
    if not np.array_equal(lot_paint.mask(lot),labels):
        raise ValueError("Lot paint round trip failed")
    p = ctx.scene.ny_light_settings
    spec = recipe["lighting"]
    if (not 0<=spec["intensity"]<=50 or not .75<=spec["radius_m"]<=500
            or not .05<=spec["length_m"]<=500 or len(spec["color"])!=3
            or not all(0<=c<=1 for c in spec["color"])):
        raise ValueError("Invalid light parameters")
    p.preset = "GROUND_DOWN"
    p.color = spec["color"]
    p.intensity = spec["intensity"]
    p.radius,p.inner_radius,p.length = spec["radius_m"],.75,spec["length_m"]
    expected = {}
    for name in spec["anchors"]:
        verts = [obj.matrix_world@obj.data.vertices[i].co for f in obj.data.polygons
                 if parts[f.index]==name for i in f.vertices]
        if not verts:
            raise ValueError("Missing entrance anchor: "+name)
        low,high = (Vector([fn(v[i] for v in verts) for i in range(3)]) for fn in (min,max))
        axis = int(high.y-low.y>high.x-low.x)
        for j,offset in enumerate(spec["offsets_m"]):
            pos = (low+high)*.5
            pos.z = low.z-.15
            pos[axis] += offset
            if not low[axis]<pos[axis]<high[axis]:
                raise ValueError("Light outside canopy")
            lamp = lights.create(ctx,pos,building=obj)
            lamp.name = f"{name}.down.{j}"
            expected[lamp.name] = list(pos-Vector((lot.location.x,lot.location.y,0)))
    ctx.view_layer.update()
    for other in list(ctx.selected_objects):
        other.select_set(False)
    obj.select_set(True)
    ctx.view_layer.objects.active = obj
    return dict(size=recipe["size_m"],lights=len(expected),positions=expected,
                region_pixels=np.bincount(labels.ravel(),minlength=5).tolist())


def check_reopened(owner,lot,recipe,expected):
    from ny_facade import lot_paint,lights
    if not (owner.visible_get() and lot.visible_get()):
        raise ValueError("Building and lot must be visible to OpenSCP")
    if not np.array_equal(lot_paint.mask(lot),raster(recipe)):
        raise ValueError("Reopened mask differs")
    if [int(r.native_index) for r in lot.ny_lot_regions]!=recipe["tiles"]:
        raise ValueError("Reopened tiles differ")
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
        if (item["type"]!="SPOT" or not np.allclose(matrix[3:6],[0,0,-1],atol=.001)
                or not np.allclose(matrix[9:],expected["positions"][item["name"]],atol=.001)):
            raise ValueError("Lamp position or direction changed")
    return lamps
