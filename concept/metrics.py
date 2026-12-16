"""Geometry comparison for the concept's static meshes, before export."""
from hashlib import sha256
import json


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def measure(objects):
    result = {"polygons": 0, "triangles": 0, "objects": {}}
    result.update(ground_faces=0, ground_triangles=0, elevated_bottoms=0)
    for obj in objects:
        if obj.type != 'MESH' or obj.name == 'Backdrop':
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        geometry = [[tuple(obj.matrix_world @ v.co) for v in mesh.vertices],
                    [tuple(face.vertices) for face in mesh.polygons]]
        for face in mesh.polygons:
            heights = [geometry[0][i][2] for i in face.vertices]
            if max(map(abs, heights)) < 1e-6:
                result["ground_faces"] += 1
                result["ground_triangles"] += len(heights)-2
            elif min(heights)>0 and face.normal.z < -.999:
                result["elevated_bottoms"] += 1
        result["objects"][obj.name] = sha256(json.dumps(geometry).encode()).hexdigest()
        result["polygons"] += len(mesh.polygons)
        result["triangles"] += len(mesh.loop_triangles)
    return result


def report(folder, objects, parent=None):
    config = json.loads((folder/'oracle.json').read_text(encoding="utf8"))
    data = measure(objects)
    data.update(revision=folder.name, parent=parent and parent['revision'],
                stage=config.get('stage','blockout'), note=config.get('note','原始体量'),
                files={f.name:digest(f) for f in folder.iterdir() if f.is_file()
                       and f.suffix in ('.blend','.py','.png','.json') and f.name!='report.json'})
    if parent:
        data["delta"] = {k:data[k]-parent[k] for k in ('polygons','triangles')}
        before, after = parent['objects'], data['objects']
        data["changed"] = sorted(k for k in before.keys() | after.keys()
                                 if before.get(k) != after.get(k))
    data["budget"] = config.get("budget")
    data["status"] = "unconfigured"
    if data["budget"] is not None:
        metric, limit = data["budget"]["metric"], data["budget"]["max"]
        if metric not in ("polygons","triangles") or type(limit) is not int or limit <= 0:
            raise ValueError("Invalid budget")
        data["status"] = "over" if data[metric] > limit else "within"
    with (folder/'report.json').open('x',encoding='utf8') as file:
        json.dump(data,file,ensure_ascii=False,indent=2)
    return data
