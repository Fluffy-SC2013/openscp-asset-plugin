"""Read selected Graphics/DLC0 LOD1 vertex bounds. No game files are written."""
import sys,json,struct,statistics
from pathlib import Path

# First parent PROP IDs, one consistent series per land use. Labels are inferred tiers.
SERIES={"R":["2bd3221d","2bd0e3b2","ebce40eb"],
        "C":["66549e03","664c4ffc","a64ef295"],
        "C_tall":["bf45559f"],"I":["08461200","483fbb1f"]}
LANDMARKS={0x859aef9a:"Eiffel",0x5fbfa1f3:"Clock",0x5a9d7e13:"Gate"}

def bounds(entry):
    from rw4_bridge import RW4
    model=RW4(entry.read())
    pts=[]
    for sec in model.of_type(0x20005):
        _,_,_,n,_,stride,ref=struct.unpack("<7I",sec.payload)
        buf=model.sections[ref].payload
        if stride not in (36,40,52) or n*stride!=len(buf):
            raise ValueError((entry.key,stride))
        pts.extend(struct.unpack_from("<3f",buf,i*stride) for i in range(n))
    if not pts:
        raise ValueError(entry.key)
    xs,ys,zs=zip(*pts)
    return [round(q,2) for q in (max(xs)-min(xs),max(ys)-min(ys),max(zs),min(zs))]


def sample(root):
    from package_io import index
    groups={p:[] for ps in SERIES.values() for p in ps}
    result={}
    for package in ("Graphics","DLC0"):
        entries=list(index(root/("SimCity_"+package+".package"),True))
        models={e.key:e for e in entries if e.key[0]==0x2f4e681b}
        for e in entries:
            t,g,i=e.key
            if t!=0xb1b104 or g&65535!=0xc000:
                continue
            b=e.read()
            a=b.find(bytes.fromhex("00b2cccb00208000"))
            f=b.find(bytes.fromhex("00f9efbb00208000"))
            if min(a,f)<0:
                continue
            p=b[a+8:a+12].hex()
            m,typ,grp=struct.unpack_from(">III",b,f+8)
            if package=="Graphics":
                if p not in groups or g>>24 not in (65,66,67):
                    continue
            elif p!="4e01e311" or m not in LANDMARKS:
                continue
            if (typ,grp,m) not in models:
                continue
            xyz=bounds(models[typ,grp,m])
            item=dict(prop=f"{g:08X}:{i:08X}",parent=p,lod1=f"{m:08X}",xyz_minZ=xyz)
            if package=="Graphics":
                groups[p].append(item)
            else:
                result[LANDMARKS[m]]=item
    for zone,parents in SERIES.items():
        for j,p in enumerate(parents,1):
            rows=list({r["lod1"]:r for r in groups[p]}.values())
            med=[round(statistics.median(v),2) for v in zip(*(r["xyz_minZ"][:3] for r in rows))]
            def distance(r):
                return sum(abs(x-y)/y for x,y in zip(r["xyz_minZ"],med)),r["lod1"]
            result[zone+str(j)]=dict(n=len(rows),median=med,**min(rows,key=distance))
    return result


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    print(json.dumps(sample(Path(sys.argv[1])),indent=2))
