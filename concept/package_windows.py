"""Stage the complete SC5 editor and the six verified HQ originals outside Git."""
import argparse
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from metrics import digest
from verify_native import require

ROOT = Path(__file__).resolve().parent.parent


def read(path):
    return json.loads(path.read_bytes())


def check_batch(hq, batch):
    expected = read(ROOT/"concept/hq_checks.json")
    original = read(hq/"checks.json")
    actual = read(batch/"checks.json")
    require(set(actual)==set(expected)==set("ABCDEF"), "Incomplete HQ batch")
    for key,record in expected.items():
        require(digest(hq/record["file"])==record["sha256"],f"Changed original {key}")
        for field,value in record.items():
            if field!="sha256":
                require(actual[key][field]==value,f"{key}: {field} differs")
        old = hq/"work"/original[key]["native"]
        new = batch/actual[key]["native"]
        require(digest(batch/record["file"])==digest(new/"oracle.blend"),"Different scene copy")
        for file in ("surfaces.json","site.json"):
            require(read(old/file)==read(new/file),f"{key}: {file} differs")
        for field in ("site","coverage","source_faces"):
            require(read(old/"audit.json")[field]==read(new/"audit.json")[field],
                    f"{key}: {field} differs")


def stage(editor, hq, batch):
    addon = editor/"ny_facade"
    require((addon/"lot_paint.py").is_file() and (addon/"assets/packs/catalog.json").is_file(),
            "Missing full SC5 editor")
    check_batch(hq,batch)
    folder = Path(tempfile.mkdtemp(prefix="HQ-release-",dir=ROOT/"tmp"))
    archive = folder/"OpenSCP-Asset-Plugin-v0.1.0-Windows.zip"
    with ZipFile(archive,"x",ZIP_DEFLATED,compresslevel=4) as z:
        for pattern in ("*.md","docs/RELEASE.md","ASSET-*.cmd","requirements.txt","concept/*.py","concept/*.json",
                        "concept/*.cmd",".agents/skills/openscp-building/SKILL.md"):
            for source in sorted(ROOT.glob(pattern)):
                if source.name!="AGENTS.md":
                    z.write(source,source.relative_to(ROOT))
        # The project board is specific to the developer checkout.
        z.writestr("AGENTS.md",(ROOT/"concept/distribution.md").read_bytes())
        for path in sorted(addon.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix!=".pyc":
                z.write(path,Path("SC5")/path.relative_to(editor))
        z.write(ROOT/"concept/hq_checks.json","Oracle-HQ/checks.json")
        z.write(hq/"Oracle-HQ.png","Oracle-HQ/Oracle-HQ.png")
        original = read(hq/"checks.json")
        for key in "ABCDEF":
            native = hq/"work"/original[key]["native"]
            for source in ("site.json","surfaces.json"):
                z.write(native/source,f"Oracle-HQ/details/{key}/{source}")
            audit = read(native/"audit.json")
            detail = {field:audit[field] for field in ("site","coverage","source_faces")}
            z.writestr(f"Oracle-HQ/details/{key}/audit.json",json.dumps(detail,indent=2))
            for name in (f"Oracle-{key}.blend",f"{key}.png"):
                z.write(hq/name,"Oracle-HQ/"+name)
        for key in "EF":
            for ref in read(ROOT/f"concept/hq_{key}.json")["references"]:
                name=Path(ref).name
                z.write(hq/name,"Oracle-HQ/references/"+name)
    with ZipFile(archive) as z:
        require(z.testzip() is None,"ZIP integrity failure")
    archive.with_suffix(".zip.sha256").write_text(digest(archive)+"  "+archive.name+"\n")
    print(archive)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("editor","hq","batch"):
        parser.add_argument(name,type=Path)
    stage(**vars(parser.parse_args()))
