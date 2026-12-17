"""Geometry-only lighting from colonnade openings and recessed facade cross sections."""
from math import ceil, atan2, pi
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def runs(samples):
    group = []
    for sample in samples:
        if sample is None:
            if group:
                yield group
                group = []
        else:
            group.append(sample)
    if group:
        yield group


def pockets(tree, low, high, axis, sign, z, cfg):
    """Scan the first visible skin. Require projecting shoulders on BOTH sides."""
    across = 1-axis
    p = low.copy()
    p.z = z
    p[axis] = (high if sign>0 else low)[axis]+sign
    inward = Vector()
    inward[axis] = -sign
    step = .5
    span = round(cfg["probe_span_m"]/step)
    samples = []
    for i in range(ceil((high[across]-low[across])/step)):
        p[across] = low[across]+(i+.5)*step
        samples.append(tree.ray_cast(p,inward)[0])
    for row in runs(samples):
        depths = [pt.dot(inward) for pt in row]
        candidates = []
        for i,d in enumerate(depths):
            left = min(depths[max(0,i-span):i+1])
            right = min(depths[i:i+span+1])
            depth = d-max(left,right)
            candidates.append((row[i],depth) if depth>=cfg["min_depth_m"] else None)
        for band in runs(candidates):
            if len(band)*step<2:
                continue
            hit,depth = band[len(band)//2]
            yield hit-inward*cfg["fill_offset_m"],depth


def checked_layout(obj,parts,bounds,line):
    # Optional semantic selection keeps trusses, ducts and vents out of the scan.
    selected = set(line.get("scan_parts",[]))
    indices = {}
    faces = []
    for poly in obj.data.polygons:
        if not selected or parts[poly.index] in selected:
            faces.append(tuple(indices.setdefault(i,len(indices)) for i in poly.vertices))
    if not indices:
        raise ValueError("Empty lighting scan selection")
    verts = [obj.matrix_world@obj.data.vertices[i].co for i in indices]
    yield from analyze(verts,faces,line)


def analyze(vertices,faces,line):
    """World-space input. Use longest horizontal wall edge as local frame."""
    cfg = line["structure"]
    gap = cfg["pier_clearance_m"]
    if not (0<gap<line["radius_m"] and 0<cfg["min_depth_m"]<cfg["probe_span_m"]
            and 0<cfg["fill_offset_m"]<cfg["fill_radius_m"] and 0<cfg["fill_gain"]<=1):
        raise ValueError("Invalid structure lighting settings")
    edges = (vertices[i]-vertices[j] for f in faces for i,j in zip(f,f[1:]+f[:1]))
    edge = max((e for e in edges if abs(e.z)<.01),key=lambda e:e.length)
    angle = (atan2(edge.y,edge.x)+pi/4)%(pi/2)-pi/4
    world = Matrix.Rotation(angle,3,'Z')
    verts = [world.transposed()@v for v in vertices]
    tree = BVHTree.FromPolygons(verts,faces)
    low,high = (Vector([fn(v[i] for v in verts) for i in range(3)]) for fn in (min,max))
    accepted = []
    if cfg.get("piers"):
        piers = [list(world.transposed()@Vector(p)) for p in cfg["piers"]]
        line = dict(line,structure=dict(cfg,piers=piers))
    for label,start,end,settings,meta in candidates(tree,low,high,line):
        delta = end-start if end is not None else Vector()
        if end is not None and (delta.length<.1 or
                tree.ray_cast(start,delta.normalized(),delta.length)[0] is not None):
            continue
        n = max(1,ceil(delta.length))
        distances = [tree.find_nearest(start+delta*(i/n))[3] for i in range(n+1)]
        if min(distances)<.25 or max(distances)>settings["radius_m"]:
            continue
        center = start+delta*.5
        if any((q-center).length<settings["radius_m"]*.65 for q in accepted):
            continue
        accepted.append(center)
        meta["clearance_m"] = min(distances)
        yield label,world@start,world@end if end is not None else None,settings,meta


def bays(tree,low,high,axis,sign,line):
    """Split covered runs at wall steps, posts and open sky."""
    cfg = line["structure"]
    across = 1-axis
    p = low.copy()
    p.z += line["height_m"]
    p[axis] = (high if sign>0 else low)[axis]+sign
    inward = Vector()
    inward[axis] = -sign
    step = .5
    samples = []
    previous = None
    for i in range(ceil((high[across]-low[across])/step)):
        p[across] = low[across]+(i+.5)*step
        hit = tree.ray_cast(p,inward)[0]
        sample = None
        if hit is not None:
            for scale in (1,.65,.4):
                probe = hit-inward*(line["offset_m"]*scale)
                roof = tree.ray_cast(probe,Vector((0,0,1)),line["radius_m"])[0]
                if roof is not None:
                    sample = probe
                    break
        if previous is not None and sample is not None and abs(previous[axis]-sample[axis])>.45:
            samples.append(None)
        samples.append(sample)
        previous = sample
    margin = ceil(cfg["pier_clearance_m"]/step)
    for group in runs(samples):
        if len(group)<2*margin+7:
            continue
        if max(q[axis] for q in group)-min(q[axis] for q in group)>1:
            continue
        group = group[margin:len(group)-margin]
        count = ceil((len(group)-1)*step/line["length_m"])
        for i in range(count):
            a,b = group[i*(len(group)-1)//count],group[(i+1)*(len(group)-1)//count]
            yield a,b


def candidates(tree,low,high,line):
    cfg = line["structure"]
    pitch = cfg.get("sample_pitch_m",4)
    if not 1<=pitch<=12 or not 0<line["offset_m"]<line["radius_m"] or not 1<=line["length_m"]<=500:
        raise ValueError("Invalid facade scan dimensions")
    fill = dict(line,radius_m=cfg["fill_radius_m"],intensity=line["intensity"]*cfg["fill_gain"])
    # Ordered pier centres also handle colonnades oblique to all four scan axes.
    piers = [Vector(p) for p in cfg.get("piers",[])]
    for a,b in zip(piers,piers[1:]):
        a.z=b.z=low.z+line["height_m"]
        tangent=(b-a).normalized()
        inset=cfg["pier_clearance_m"]+cfg.get("pier_radius_m",0)
        if (b-a).length<2*inset+1:
            continue
        start,end=a+tangent*inset,b-tangent*inset
        if tree.ray_cast((start+end)/2,Vector((0,0,1)),line["radius_m"])[0] is not None:
            yield "Column.Bay",start,end,line,dict(bay_m=(end-start).length)
    for label,axis,sign in (("Xmin",0,-1),("Xmax",0,1),("Ymin",1,-1),("Ymax",1,1)):
        if low.z+line["height_m"]<high.z:
            for start,end in bays(tree,low,high,axis,sign,line):
                yield label+".Bay",start,end,line,dict(bay_m=(end-start).length)
        stacks = []
        for i in range(ceil((high.z-low.z)/pitch)):
            z = low.z+(i+.5)*pitch
            if z>=high.z:
                break
            for pt,depth in pockets(tree,low,high,axis,sign,z,cfg):
                stack = next((s for s in stacks if s[-1][0]==i-1 and
                              (s[-1][1].xy-pt.xy).length<1),None)
                if stack is None:
                    stack = []
                    stacks.append(stack)
                stack.append((i,pt,depth))
        for stack in stacks:
            first,start,depth = stack[0]
            last,end,_ = stack[-1]
            if end.z<=low.z+line["radius_m"] and tree.ray_cast(start,Vector((0,0,1)),line["radius_m"])[0] is not None:
                continue
            meta = dict(z_m=[start.z,end.z],depth_m=depth)
            yield label+".Pocket",start,None if first==last else end,fill,meta
