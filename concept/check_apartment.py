"""Regression check for the native.output of agent.py model apartment.json --native."""
import json
from pathlib import Path
import sys
from verify_native import verify


def check(folder):
    def read(name):
        return json.loads((folder/name).read_bytes())

    audit=read("audit.json")
    recipe=read("../recipe.json")
    report=read("../report.json")
    site=read("site.json")
    surfaces=read("surfaces.json")
    assert read("../scale.json")["profile"]=="R2"
    assert report["display_floors"]==recipe["floors"]==6
    assert report["parking_spaces"]==34 and site["paint"]==read("../lot.json")["paint"]
    assert site["center_xy"]==[0,-11] and site["tiles"][1]==7
    assert audit["reopened"] and (folder/audit["file"]).is_file()
    assert audit["coverage"]["Door"]==2 and audit["coverage"]["Facade"]==47
    assert len(surfaces)==audit["faces"]
    for part in ("Fan.","Pipe.","Tank.","Canopy"):
        assert any(face["part"].startswith(part) for face in surfaces)
    for style in ("CUT_LADDER02","CUT_FENCE01"):
        assert sum(f["atlas"]==style and f["role"]=="CUTOUT" for f in surfaces)==recipe["floors"]
    lamps=audit["site"]["parameters"].values()
    assert sorted(p["type"] for p in lamps)==["LINE","SPOT","SPOT"]
    assert audit["site"]["region_pixels"][4]>0
    assert audit["limit"]==2500
    result=verify(folder,audit["limit"],audit["planned_windows"],stem="building")
    assert result["triangles"]==audit["triangles"]
    print("Apartment native round trip OK",result)


if __name__=="__main__":
    check(Path(sys.argv[1]))
