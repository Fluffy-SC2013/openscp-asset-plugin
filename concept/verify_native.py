"""Read back the specific packed GLB/LOTM v9 format emitted by ny_facade."""
import json
import struct


def require(test, message):
    if not test:
        raise ValueError(message)


def read_glb(raw, up):
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s",raw)
    require((magic,version,size,kind)==(b"glTF",2,len(raw),b"JSON"),"Invalid GLB")
    doc = json.loads(raw[20:20+length])
    size,kind = struct.unpack_from("<I4s",raw,20+length)
    binary = raw[28+length:]
    require(kind==b"BIN\0" and size==len(binary),"Invalid binary chunk")

    def view(i):
        v = doc["bufferViews"][i]
        start = v.get("byteOffset",0)
        return binary[start:start+v["byteLength"]]

    def values(i, fmt, component):
        spec = doc["accessors"][i]
        require(spec["componentType"]==component,"Unexpected accessor")
        items = list(struct.iter_unpack(fmt,view(spec["bufferView"])))
        require(len(items)==spec["count"],"Invalid accessor size")
        return items

    count = ground = 0
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            coords = values(p["attributes"]["POSITION"],"<fff",5126)
            indices = values(p["indices"],"<I",5125)
            require(p.get("mode",4)==4 and len(indices)%3==0,"Not triangles")
            count += len(indices)//3
            for i in range(0,len(indices),3):
                if all(abs(coords[j][up])<1e-6 for j, in indices[i:i+3]):
                    ground += 1
    payload = None
    if up == 1:
        payload = view(doc["asset"]["extras"]["openscp"]["nativePayload"]["bufferView"])
    return count,ground,payload


def verify(dest,limit,expected_windows=32,enforce_budget=True,stem="oracle"):
    glb = (dest/f"{stem}.glb").read_bytes()
    lotm = (dest/f"{stem}.lotm").read_bytes()
    stats = json.loads((dest/f"{stem}.native.json").read_bytes())
    count,ground,payload = read_glb(glb,1)
    require(payload==lotm,"Embedded LOTM differs from sidecar")
    magic,version,groups = struct.unpack_from("<4sII",lotm)
    require(magic==b"LOTM" and version==9,"Unexpected LOTM")
    total = offset_ground = 0
    cursor = 12
    for _ in range(groups):
        size, = struct.unpack_from("<I",lotm,cursor)
        cursor += 4
        triangles,caps,_ = read_glb(lotm[cursor:cursor+size],2)
        total += triangles
        offset_ground += caps
        cursor += size
    require(count==total==stats["triangles"] and 0<count and (not enforce_budget or count<=limit),f"Mismatch or budget exceeded: {count}/{limit}")
    require(not (ground or offset_ground),"Ground caps found")
    require(stats["windows"]==expected_windows and not stats["warnings"],"Check native window layout")
    return dict(triangles=count,lotm_triangles=total,remaining=limit-count,groups=groups,
                ground_triangles=ground,embedded_match=True,windows=stats["windows"],
                lit=stats["litWindows"],dark=stats["darkWindows"])
