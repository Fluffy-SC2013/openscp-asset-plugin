from auto_scale import resolve,DATA,reference
from game_scale import pitch_for
from math import isclose

for key in DATA:
    cfg=resolve({"scale":{"type":key}})
    assert [cfg["width"],cfg["depth"],cfg["height_m"]]==reference(key)
    assert 4<=pitch_for(cfg)<=10
for shape in ("box","court","step","custom","quarter"):
    spec={"type":"office","ratio":[100,80,320],"anchor_m":{"width":60}}
    cfg=resolve({"scale":spec,"shape":shape,"reference_floors":101})
    assert cfg["width"]==60 and cfg["depth"]==48 and cfg["height_m"]==192
    assert cfg["floors"]!=101
    assert resolve(cfg)==cfg
    assert resolve(dict(cfg,reference_floors=88))["floors"]==cfg["floors"]
for family,ratio,key in [("industrial",[90,72,47],"I2"),("residential",[8,16,8],"R1"),
                         ("commercial",[68,51,73],"C2"),("landmark",[40,41,174],"Clock")]:
    cfg=resolve(dict(scale=dict(type=family,ratio=ratio)))
    assert cfg["scale_report"]["profile"]==key
    assert isclose(cfg["depth"]/cfg["width"],ratio[1]/ratio[0],rel_tol=.002)
manual=dict(width=48,depth=32,floors=6,pitch=6)
assert resolve(manual)==manual
for invalid in (dict(type="R1",ratio=[0,2,3]),dict(type="unknown"),dict(type="office"),
                dict(type="C3",anchor_m={"height":-10})):
    try:
        resolve({"scale":invalid})
    except ValueError:
        continue
    raise AssertionError(invalid)
print("Scale profiles, anchors, shapes and input checks OK")
