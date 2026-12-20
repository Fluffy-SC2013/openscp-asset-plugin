"""Resolve Agent observations against measured game models, before Blender starts."""
from pathlib import Path
from statistics import median
from math import isfinite, log, sqrt, ceil, floor
import json

from game_scale import height_overhead, pitch_for

DATA=json.loads(Path(__file__).with_name("scales.json").read_text())
FAMILIES={"residential":["R1","R2","R3"], "commercial":["C1","C2","C3","C_tall1"],
          "office":["C3","C_tall1"],"industrial":["I1","I2"],
          "landmark":["Gate","Clock","Eiffel"]}
# Preferred visual pitch, not a count of real storeys.
PITCH={"R1":4.5,"R2":5.5,"R3":6.5,"C1":6,"C2":6.5,"C3":7.5,"C_tall1":8,
       "I1":9,"I2":9,"Gate":9,"Clock":8,"Eiffel":9}


def positive(v):
    if isinstance(v,bool) or not isinstance(v,(float,int)) or not isfinite(v) or v<=0:
        raise ValueError("Expected a finite positive measurement")
    return v


def observations(spec,refs):
    """Measurements refer to building edges, never the dimensions of a street photograph."""
    ratios={"front":[],"plan":[],"side":[]}
    evidence=[]
    if "ratio" in spec:
        x,y,z=map(positive,spec["ratio"])
        ratios["plan"].append(y/x)
        ratios["front"].append(z/x)
        evidence.append(dict(corrected_ratio=[x,y,z]))
    for view in spec.get("views",[]):
        index=view["image"]
        if type(index)!=int or not 1<=index<=len(refs):
            raise ValueError("Reference image number out of range (starts at 1)")
        from PIL import Image,ImageOps
        with Image.open(refs[index-1]) as im:
            img=ImageOps.exif_transpose(im)
            rect=view.get("box")
            if rect is None:
                if "A" not in img.getbands():
                    raise ValueError("Photo needs a building box or corrected ratio")
                alpha=img.getchannel("A")
                rect=alpha.point(lambda a:255 if a>=128 else 0).getbbox()
                if not rect or rect==(0,0,*img.size):
                    raise ValueError("No isolated building silhouette")
            x,y,X,Y=rect
            if not (0<=x<X<=img.width and 0<=y<Y<=img.height):
                raise ValueError("Invalid reference bounds")
        kind=view["view"]
        if kind not in ratios:
            raise ValueError("Expected plan, front or side")
        # Optional multiplicative correction for foreshortening / diagonal view.
        value=(Y-y)/(X-x)*positive(view.get("correction",1))
        ratios[kind].append(value)
        evidence.append(dict(image=index,view=kind,box=rect,ratio=value))
    if refs and not evidence and not spec.get("sample_only"):
        raise ValueError("Agent must measure the target, not the full photo. Supply scale.views or scale.ratio")
    return {k:median(v) for k,v in ratios.items() if v},evidence


def reference(key):
    row=DATA[key]
    return row.get("median",row["xyz_minZ"][:3])


def resolve(config):
    if not config.get("scale"):
        return config
    cfg=dict(config)
    spec=cfg["scale"]
    family=spec["type"]
    keys=FAMILIES.get(family,[family])
    if any(k not in DATA for k in keys):
        raise ValueError("Unknown building type: "+family)
    ratios,evidence=observations(spec,cfg.get("references",[]))
    plan=ratios.get("plan")
    if plan is None and "front" in ratios and "side" in ratios:
        plan=ratios["front"]/ratios["side"]
    def score(key):
        w,d,h=reference(key)
        expected=dict(plan=d/w,front=h/w,side=h/d)
        return sum(log(value/expected[k])**2 for k,value in ratios.items())
    if not ratios and len(keys)>1:
        raise ValueError("Choose a specific scale profile when no proportions are available")
    key=min(keys,key=score)
    W,D,H=reference(key)
    depth=plan or D/W
    heights=[]
    if "front" in ratios:
        heights.append(ratios["front"])
    if "side" in ratios:
        heights.append(ratios["side"]*depth)
    # Preserve typical footprint area; derive physical height from corrected views.
    width=sqrt(W*D/depth)
    relative_height=median(heights) if heights else H/width
    anchor=spec.get("anchor_m",{})
    if anchor:
        if len(anchor)!=1 or not set(anchor)<=set(("width","depth","height")):
            raise ValueError("Specify one known physical dimension")
        axis,value=next(iter(anchor.items()))
        width=positive(value)/dict(width=1,depth=depth,height=relative_height)[axis]
    w,d,total=[round(width*k,2) for k in (1,depth,relative_height)]
    cfg.update(width=w,depth=d,height_m=total)
    cfg.setdefault("shape","box")
    cfg.setdefault("components",[])
    cfg.setdefault("parking",False)
    cfg.setdefault("rotation",0)
    cfg.setdefault("category","landmark" if key in FAMILIES["landmark"] else
                   "office" if key in FAMILIES["office"] else
                   "low_rise" if key in ("R1","C1") else "standard")
    tower=cfg["shape"]=="quarter"
    if not (4<=w<=240 and 4<=d<=240) or (tower and min(w,d)<32):
        raise ValueError("Building footprint outside supported size; check proportions or specify anchor_m")
    if tower:
        net=total-height_overhead(cfg)
        adjustment=.14
    else:
        roof=max([0]+[{"tank":8.375,"pipes":1.23,"fan":1.6}.get(k,0) for k in cfg["components"]])
        net=total-roof
        adjustment=0
    target=positive(spec.get("preferred_pitch",PITCH[key]))
    minimum=max(2 if tower or cfg["shape"]=="step" else 1,ceil(net/10+adjustment))
    maximum=min(80,floor(net/4+adjustment))
    if minimum>maximum:
        raise ValueError("No valid floor count for this height, roof and lobby")
    floors=min(range(minimum,maximum+1),key=lambda n:abs(net/(n-adjustment)-target))
    cfg.update(floors=floors,pitch=net/(floors-adjustment))
    if tower:
        del cfg["pitch"]
    warnings=[]
    if not evidence:
        warnings.append("Sample only, no image proportions")
    if family in FAMILIES and len(keys)>1:
        warnings.append("Density inferred from aspect; override with explicit profile if known")
    if not heights:
        warnings.append("Height inferred from sample")
    if plan is None:
        warnings.append("Depth inferred from sample")
    if len(heights)>1 and max(heights)/min(heights)>1.2:
        warnings.append("Front and side elevations disagree by over 20%")
    cfg["scale_report"]=dict(profile=key,sample_m=[W,D,H],sample_lod1=DATA[key]["lod1"],
        observations=evidence,ratios=ratios,dimensions_m=[w,d,total],floors=floors,
        preferred_pitch=target,pitch_m=round(pitch_for(cfg),4),warnings=warnings)
    return cfg
