"""Blender -b --factory-startup -Y --python-exit-code 1 -P concept/check_hq.py -- Oracle-HQ BATCH"""
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np


def fingerprint(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    body=scene.objects["Oracle.Redwood.Full"]
    mesh=body.data
    lot,=[o for o in scene.objects if o.type=="MESH" and o!=body]
    vertices=np.empty(3*len(mesh.vertices),dtype="f")
    mesh.vertices.foreach_get("co",vertices)
    uv=[]
    for layer in mesh.uv_layers:
        coords=np.empty(2*len(layer.data),dtype="f")
        layer.data.foreach_get("uv",coords)
        uv.append((layer.name,hashlib.sha256(coords.tobytes()).hexdigest()))
    # SC5 also uses helper lights for the Blender preview. Compare these separately
    # from the native light count checked by site_adapter.check_reopened.
    lamps=sorted((o.name,tuple(o.location),tuple(o.rotation_euler),o.data.type,o.data.energy)
                 for o in scene.objects if o.type=="LIGHT" and o.data.type!="SUN")
    images=sorted(hashlib.sha256(i.packed_file.data).hexdigest()
                  for i in bpy.data.images if i.packed_file)
    return dict(vertices=hashlib.sha256(vertices.tobytes()).hexdigest(),
                topology=[tuple(f.vertices) for f in mesh.polygons],
                materials=[f.material_index for f in mesh.polygons],uv=uv,
                lights=lamps,images=images,mask=list(lot.data["ny_lot_mask"]))


def compare(original,batch):
    for letter in "ABCDEF":
        name=f"Oracle-{letter}.blend"
        before,after=fingerprint(original/name),fingerprint(batch/name)
        changed=[key for key in before if before[key]!=after[key]]
        if changed:
            raise ValueError(f"{letter}: differences in {changed}")
        print("HQ_MATCH",letter,flush=True)


if __name__=="__main__":
    compare(*map(Path,sys.argv[sys.argv.index("--")+1:]))
