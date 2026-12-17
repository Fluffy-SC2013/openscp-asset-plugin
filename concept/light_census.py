"""Read SimCity DBPF building light arrays. Usage: python light_census.py DATA ENGINE."""
import collections
import json
import statistics
import struct
import sys
from pathlib import Path

TYPES = {0x0820ABAF:'LINE',0x2F0FF9FD:'SPOT',0x75D4C8CD:'POINT'}
CULL = {0x4394551B:'Near',0x467E1EA9:'Mid',0x468F679C:'Far',0x3E7E124D:'Max'}
FIELDS = dict(radius=0xcaa8f14,inner_radius=0xcaa8f15,intensity=0xcaa8f16,
              specular=0xd4c96b4,length=0xd4cad23,falloff=0xe4df244,volume=0xec4567e)


def column(b, key, n=None):
    p = b.find(key.to_bytes(4,'big'))
    if p < 0:
        return None
    count = struct.unpack_from('>I',b,p+8)[0]
    if n is not None and count != n:
        raise ValueError((hex(key),count,n))
    return p+16,count


def lamps(b):
    p,n = column(b,0xcaa8f11)
    mat = column(b,0xcaa8f12,n)[0]
    colors = column(b,0xcaa8f13,n)[0]
    columns = {k:column(b,h,n) for k,h in FIELDS.items()}
    tier = column(b,0xe01200f,n)
    vol = column(b,0xe98d445,n)
    for i in range(n):
        kind = struct.unpack_from('>I',b,p+12*i)[0]
        flag = struct.unpack_from('>H',b,mat)[0]
        if flag not in (14,15):
            raise ValueError(('transform',flag))
        mat += 6 if flag==15 else 2
        m = struct.unpack_from('>12f',b,mat)
        mat += 48
        row = {k:struct.unpack_from('>f',b,c[0]+4*i)[0] for k,c in columns.items() if c}
        if tier:
            value = struct.unpack_from('>I',b,tier[0]+12*i)[0]
            row['cull'] = CULL.get(value,hex(value))
        if vol:
            row['volumetric'] = b[vol[0]+i]
        row.update(zip('rgb',struct.unpack_from('>3f',b,colors+12*i)))
        row.update(kind=TYPES.get(kind,hex(kind)),height=m[11],vertical=abs(m[5]))
        row['matrix'] = m
        yield row


def stats(rows):
    out = dict(count=len(rows),assets=len({r['id'] for r in rows}),
               cull=collections.Counter(r.get('cull','missing') for r in rows))
    for k in [*FIELDS,'volumetric','r','g','b','height','vertical','edge']:
        values = sorted(r[k] for r in rows if k in r)
        if values:
            out[k] = dict(n=len(values),mean=round(statistics.mean(values),4),
                          median=round(statistics.median(values),4),
                          p10=round(values[len(values)//10],4),p90=round(values[len(values)*9//10],4))
    return out


def geometry(raw):
    """Read only LOD1 positions and triangle indices, ignoring material declarations."""
    from rw4_bridge import RW4, Unsupported
    model = RW4(raw)
    for section in model.of_type(0x20009):
        m = struct.unpack_from('<10I',section.payload)
        v = struct.unpack_from('<7I',model.sections[m[9]].payload)
        t = struct.unpack_from('<7I',model.sections[m[2]].payload)
        if (m[1]!=4 or m[6]!=m[3]*3 or m[6]!=t[2] or m[5] or
                v[5] not in (36,40,52) or t[4] not in (101,102)):
            raise Unsupported('draw layout')
        vb = model.sections[v[6]].payload
        ib = model.sections[t[6]].payload
        points = [struct.unpack_from('<3f',vb,i*v[5]) for i in range(v[3])]
        for tri in struct.iter_unpack('<3H' if t[4]==101 else '<3I',ib):
            face = [points[j] for j in tri]
            if min(p[2] for p in face)<=6:
                yield face


def measure(rows, assets, models):
    """Distance from LINE midpoint to closest LOD1 triangle cut at that height."""
    from rw4_bridge import Unsupported
    import math
    meshes = {}
    for r in rows:
        b = assets[r['id']]
        i,t,g = struct.unpack_from('>III',b,b.index(bytes.fromhex('00f9efbb'))+8)
        key = t,g,i
        if key not in models:
            continue
        if key not in meshes:
            try:
                meshes[key] = list(geometry(models[key].read()))
            except Unsupported:
                meshes[key] = []
        m = r['matrix']
        x,y,z = [m[j+9]+m[j+3]*r['length']/2 for j in range(3)]
        best = math.inf
        for face in meshes[key]:
            hits = []
            for a,b in zip(face,face[1:]+face[:1]):
                if min(a[2],b[2])<=z<max(a[2],b[2]):
                    u = (z-a[2])/(b[2]-a[2])
                    hits.append((a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1])))
            if len(hits)!=2:
                continue
            (ax,ay),(bx,by) = hits
            dx,dy = bx-ax,by-ay
            q = max(0,min(1,((x-ax)*dx+(y-ay)*dy)/max(1e-12,dx*dx+dy*dy)))
            best = min(best,math.hypot(x-ax-q*dx,y-ay-q*dy))
        if math.isfinite(best):
            r['edge'] = best


def scan(root):
    from package_io import index,refpack
    models = {}
    assets = {}
    packages = {}
    duplicates = 0
    for f in sorted(root.rglob('*.package')):
        if f.name.casefold().startswith(('000','openscp','sc5')):
            continue
        entries = list(index(f,True))
        models.update((e.key,e) for e in entries if e.key[0]==0x2f4e681b)
        props = [e for e in entries if e.key[0]==0xb1b104]
        packages[f.relative_to(root).as_posix()] = len(props)
        if not props:
            continue
        raw = f.read_bytes()
        for e in props:
            if e.key[1]&0xffff != 0xc000:
                continue
            b = raw[e.offset:e.offset+e.stored]
            b = refpack(b,e.size) if e.compression else b
            bb = column(b,0xf9efba)
            if not bb or bytes.fromhex('00f9efbb') not in b:
                continue
            duplicates += e.key in assets
            assets[e.key] = b
    rows = []
    for key,b in assets.items():
        if column(b,0xcaa8f11):
            for row in lamps(b):
                row['id'] = key
                rows.append(row)
    report = dict(packages=packages,assets=len(assets),duplicates=duplicates,
                  lit=len({r['id'] for r in rows}),total=len(rows))
    for kind in sorted({r['kind'] for r in rows}):
        report[kind] = stats([r for r in rows if r['kind']==kind])
    base = [r for r in rows if r['kind']=='LINE' and 0<=r['height']<=6 and r['vertical']<.1]
    report['base'] = stats(base)
    commercial = [r for r in base if r['id'][1]==0x42e1c000]
    measure(commercial,assets,models)
    report['commercial'] = stats(commercial)
    report['near_mesh'] = stats([r for r in commercial if r.get('edge',999)<=r['radius']])
    report['entry'] = stats([r for r in rows if r['kind']=='SPOT' and 0<r['height']<=8 and r['matrix'][5]<-.9])
    return report


if __name__=='__main__':
    sys.path.insert(0,sys.argv[2])
    if not Path(sys.argv[1]).is_dir():
        raise SystemExit("Missing resource directory")
    report = scan(Path(sys.argv[1]))
    if len(sys.argv)>3:
        with open(sys.argv[3],'x',encoding='utf8') as out:
            json.dump(report,out,indent=2,allow_nan=False)
    print(json.dumps(report,allow_nan=False))
