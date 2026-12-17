"""Run via blender -b --factory-startup -Y --python-exit-code 1 -P concept/check_studio.py"""
from pathlib import Path
import sys,json,math
import numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio_build import section,root
from structure_lights import analyze
from lot_presets import paint
from site_adapter import raster

line=json.loads((root/"site.json").read_text())["lighting"]["perimeter"]
cfg=json.loads((root/"studio.json").read_text())
cfg.update(shape="custom",plates={"1":[[-.5,-.5],[-.2,-.5],[-.2,-.1],[.2,-.1],[.2,-.5],[.5,-.5],[.5,.5],[-.5,.5]]})
for shape in ("custom","box","court"):
    xy=section(dict(cfg,shape=shape),0)
    n=len(xy)
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    for angle in (0,37,90,137):
        r=Matrix.Rotation(math.radians(angle),3,"Z")
        vertices=[r@Vector((x,y,z))+Vector((28,-15,7)) for z in (0,36) for x,y in xy]
        lamps=list(analyze(vertices,faces,line))
        assert len(lamps)==(0 if shape=="box" else 1),(angle,shape,lamps)
        if lamps:
            assert lamps[0][2].z-lamps[0][1].z>24
labels=np.zeros((512,512),dtype=np.uint8)
stroke=dict(preset="parking",polygon=[[-26,-10],[26,-10],[26,10],[-26,10]],region=1,mark=4)
assert paint(labels,(60,60),stroke)==34
stroke["exclude"]=[[[-2,-10],[2,-10],[2,10],[-2,10]]]
labels.fill(0)
assert 0<paint(labels,(60,60),stroke)<34
assert not labels[:,245:267].any()
recipe=dict(schema="openscp.site/1",size_m=[60,60],resolution=512,tiles=[1,8,9,11,2],paint=[stroke])
assert np.array_equal(labels,raster(recipe))
stroke["polygon"]=[[-26,-8],[18,-20],[25,9],[-12,22],[-16,9]]
assert set(np.unique(raster(recipe)))=={0,1,4}
print("ASSET-9 geometry & masks OK")

# ASSET-10. Check facade topology independently of native material availability.
import bpy
import quarter_tower
from components import material
bpy.ops.wm.read_factory_settings(use_empty=True)
cfg=json.loads((root/"state17.json").read_text())
body=quarter_tower.build(cfg,material("Plaster",(.8,.8,.8)),material("Steel",(.2,.2,.2)))
office,lobby,*columns=body
assert len(columns)==cfg["tower"]["column_bays"]+1
assert office["facade_rows"]+1==cfg["floors"]==27
assert cfg["reference_floors"]==42
from game_scale import pitch_for,tower_height
assert pitch_for(cfg)>7
assert abs(tower_height(dict(cfg,floors=30))-cfg["height_m"])<.001
assert abs(max((o.matrix_world@v.co).z for o in bpy.context.scene.objects for v in o.data.vertices)-224)<.01
assert sum(p.material_index==0 for p in office.data.polygons)==cfg["tower"]["segments"]
assert sum(p.material_index==1 for p in office.data.polygons)==4
objects=list(bpy.context.scene.objects)
assert len([o for o in objects if o.name.startswith("Entry.leaf")])==4
total=0
for o in objects:
    o.data.calc_loop_triangles()
    total+=len(o.data.loop_triangles)
    assert not any(all(abs((o.matrix_world@o.data.vertices[i].co).z)<.001 for i in f.vertices)
                   for f in o.data.polygons),o.name
cap=json.loads((root/"budgets.json").read_text())["triangle_caps"][cfg["category"]][0]
assert total<=cap
print("ASSET-10 quarter tower OK",total,cap)
