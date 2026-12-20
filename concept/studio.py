"""Local ASSET Studio launcher. No remote requests or shell commands from recipes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from auto_scale import resolve

ROOT=Path(__file__).resolve().parent
OUT=ROOT.parent/"tmp"/"studio"


def find_blender():
    installed=Path(os.environ.get("ProgramFiles","C:/Program Files"))/"Blender Foundation"
    choices=[ROOT.parent/"blender"/"blender.exe",*sorted(installed.glob("Blender 5.*/blender.exe"),reverse=True)]
    return (os.getenv("BLENDER_PATH") or next((str(p) for p in choices if p.is_file()),None)
            or shutil.which("blender") or "D:/blender/blender.exe")


BLENDER=find_blender()


def draft(config):
    config=resolve(config)
    OUT.mkdir(parents=True,exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"),dir=OUT))
    refs=[]
    for i,name in enumerate(config.get("references",[])):
        source=Path(name)
        if source.suffix.lower() not in {".png",".jpg",".jpeg",".webp"}:
            raise ValueError("Unsupported reference")
        path=dest/f"ref-{i+1}{source.suffix.lower()}"
        shutil.copyfile(source,path)
        refs.append(path.name)
    (dest/"recipe.json").write_text(json.dumps(dict(config,references=refs),indent=2,ensure_ascii=False),encoding="utf8")
    if config.get("scale_report"):
        (dest/"scale.json").write_text(json.dumps(config["scale_report"],indent=2),encoding="utf8")
    return dest


def launch(dest,blender=None):
    with (dest/"build.log").open("wb") as log:
        return subprocess.Popen([blender or BLENDER,"-b","--factory-startup","-Y","-t","10","--python-exit-code","1",
                                 "-P",str(ROOT/"studio_build.py"),"--",str(dest)],
                                stdout=log,stderr=subprocess.STDOUT)


def native(dest,plugin,blender=None):
    """Build from a saved preview. Keep Blender logs independent of the design render."""
    with tempfile.NamedTemporaryFile(prefix="native-",suffix=".log",dir=dest,delete=False) as log:
        proc=subprocess.Popen([blender or BLENDER,"-b","--factory-startup","-Y","-t","10",
                               "--python-exit-code","1",str(dest/"blockout.blend"),
                               "-P",str(ROOT/"studio_native.py"),"--",str(plugin)],
                              stdout=log,stderr=subprocess.STDOUT)
        return proc,Path(log.name)


def load(path):
    data=json.loads(path.read_text(encoding="utf-8-sig"))
    data["references"]=[str((path.parent/f).resolve()) for f in data.get("references",[])]
    return data


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--scale":
        print(json.dumps(resolve(load(Path(sys.argv[2])))["scale_report"],indent=2))
        sys.exit(0)
    if len(sys.argv)==4 and sys.argv[1]=="--native":
        proc,log=native(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
        code=proc.wait()
        print(log.read_text(encoding="utf8",errors="replace")[-1200:])
        sys.exit(code)
    if len(sys.argv)>1:
        dest=draft(load(Path(sys.argv[1])))
        print(dest,flush=True)
        sys.exit(launch(dest).wait())
    from studio_ui import Studio
    Studio().mainloop()
