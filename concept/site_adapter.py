"""Agent adapter for SC5 Asset Editor 1.35.9 full edition, Blender background only."""
import base64
import hashlib
import json

import zlib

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
    return labels,expected


def check(dest,recipe,source):
    labels,expected = source
    read = lambda name: json.loads((dest/name).read_bytes())
    native = read("oracle.native.json")
    doc = read("oracle.lotpaint.json")
    lot, = native["nativeLots"]
    if (not np.allclose(lot["size"],recipe["size_m"]) or not np.allclose(lot["offset"],[0,0],atol=.001)
            or [lot["baseTile"]]+[int(c[3]) for c in lot["colors"]]!=recipe["tiles"]
            or zlib.decompress(base64.b64decode(doc["mask"]))!=labels.tobytes()):
        raise ValueError("Lot dimensions, tiles or mask changed during export")
    with (dest/"oracle.lot.package").open("rb") as stream:
        if stream.read(4)!=b"DBPF":
            raise ValueError("Invalid ground package")
    lights = read("oracle.lights.json")["instances"]
    if {lamp["name"] for lamp in lights} != set(expected):
        raise ValueError("Light identities changed")
    if len(lights)!=len(expected) or hashlib.sha256((dest/"oracle.lights.json").read_bytes()).hexdigest()!=native["lightManifest"]["sha256"]:
        raise ValueError("Light count or manifest hash mismatch")
    for light in lights:
        matrix = light["matrix"]
        if (light["type"]!="SPOT" or light["control"]!="NATIVE_NIGHT"
                or not np.allclose(matrix[3:6],[0,0,-1],atol=.001)
                or not np.allclose(matrix[9:],expected[light["name"]],atol=.001)):
            raise ValueError("Light position or direction changed")
    write_ground(dest,lot,labels)
    (dest/"site.json").write_text(json.dumps(recipe,indent=2),encoding="utf8")
    return dict(size=lot["size"],lights=len(lights),region_pixels=np.bincount(labels.ravel(),minlength=5).tolist())


def write_ground(dest,lot,labels):
    """Workbench storage starts at -Y. The package encoder flips Y separately."""
    raw = base64.b64decode(lot["maskRgba"],validate=True)
    n = len(labels)
    rgba = np.frombuffer(raw,np.uint8).reshape(n,n,4)
    decoded = np.max((rgba>127)*np.arange(1,5),axis=2)
    if not np.array_equal(decoded,labels):
        raise ValueError("Native selector orientation/region mismatch")
    def srgb(row):
        return [round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055))
                for x in row[:3]]
    pitch = max(lot["size"])/n
    width,height = [max(1,round(m/pitch)) for m in lot["size"]]
    ix = ((np.arange(width)+.5)*n/width).astype(int)
    iy = ((np.arange(height)+.5)*n/height).astype(int)
    raw = rgba[np.ix_(iy,ix)].tobytes()
    spec = dict(format="openscp.lot-ground",version=1,name="Oracle R3",
                size=lot["size"],width=width,height=height,metersPerPixel=pitch,baseTile=lot["baseTile"],
                tilePeriod=lot["period"],colors=[srgb(r)+[r[3]] for r in lot["colors"]],
                slots=[bool(np.any(labels==k)) for k in range(1,5)],
                borderColors=[srgb(r) for r in lot["borderColors"]],
                borderPatternIndices=[r[3] for r in lot["borderColors"]],
                borderWidths=lot["borderWidths"],colorHeights=lot["colorHeights"],borderHeights=lot["borderHeights"])
    base = dest/"assets"/"lot"/"authored"
    base.mkdir(parents=True)
    (base/"mask.rgba").write_bytes(raw)
    (base/"ground.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
    # This is a reviewable fragment, never a replacement for an existing scene.
    keys = ("size","tilePeriod","baseTile","borderColors","borderWidths","colorHeights")
    fields = {k:spec[k] for k in keys}
    fields["colors"] = [dict(rgba=c,authored=True) for c in spec["colors"]]
    fields["borderPatterns"] = spec["borderPatternIndices"]
    fields["mask"] = {"kind":"source"}
    style = {k:spec[k] for k in ("tilePeriod","baseTile","colors","borderColors",
                                "borderWidths","borderPatternIndices","colorHeights")}
    style.update(authored=True,colorsAuthored=spec["slots"])
    patch = dict(lot=fields,editor=dict(workbench=dict(lotSize=lot["size"],lotStyle=style)))
    (dest/"ground.fragment.json").write_text(json.dumps(patch,indent=2),encoding="utf8")
