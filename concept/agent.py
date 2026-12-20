"""Agent CLI. One JSON response on stdout. Blender stays in background."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
workspace = root.parent/"tmp"/"oracle-redwood"
from metrics import digest


def run(args):
    if args.action=="hq":
        from oracle_hq import rebuild
        from studio import BLENDER
        return rebuild(args.blender or BLENDER,args.plugin_root,args.revision or "ABCDEF")
    if args.action in ("scale","model"):
        from auto_scale import resolve
        from studio import draft,load,launch
        if not args.revision:
            raise ValueError("Expected a Studio recipe path")
        cfg=load(Path(args.revision))
        if not cfg.get("scale"):
            raise ValueError("Set scale.type and measure scale.views or scale.ratio first")
        if args.action=="scale":
            return dict(scale=resolve(cfg)["scale_report"])
        dest=draft(cfg)
        if launch(dest,args.blender).wait():
            raise RuntimeError(str(dest)+"\n"+(dest/"build.log").read_text(encoding="utf8",errors="replace")[-800:])
        result=dict(output=str(dest),**json.loads((dest/"report.json").read_text()))
        if args.native:
            from studio import native
            proc,log=native(dest,Path(args.plugin_root).resolve(),args.blender)
            code=proc.wait()
            text=log.read_text(encoding="utf8",errors="replace")
            marker=re.search(r"^NATIVE_FOLDER (native-[\w-]+)$",text,re.M)
            if code or not marker:
                raise RuntimeError(str(log)+"\n"+text[-900:])
            folder=dest/marker[1]
            result["native"]=dict(output=str(folder),**json.loads((folder/"audit.json").read_text()))
        return result
    blender = args.blender or shutil.which("blender") or "D:/blender/blender.exe"
    cmd = [blender,"-b","--factory-startup","-Y","-t","12","--python-exit-code","1"]
    if args.action in ("build","build-full"):
        if args.revision:
            raise ValueError("build uses the configured recipe parent")
        cmd += ["-P",str(root/"build.py")]
        if args.action == "build-full":
            cmd += ["--","--report-only"]
    else:
        if not re.fullmatch(r"v[0-9]{3,}",args.revision or ""):
            raise ValueError("Expected a revision such as v005")
        folder = workspace/args.revision
        files = json.loads((folder/"report.json").read_text(encoding="utf8"))["files"]
        for name, expected in files.items():
            if Path(name).name != name or digest(folder/name) != expected:
                raise ValueError("Modified snapshot: "+name)
        cmd += [str(folder/"oracle.blend"),"-P",str(root/"worker.py"),"--",
                args.action,str(Path(args.plugin_root).resolve()),str(Path(args.site).resolve())]
        if args.action=="site" and args.point_strips:
            cmd.append("point-strips")
    proc = subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          encoding="utf8",errors="replace")
    if proc.returncode:
        raise RuntimeError(proc.stdout[-1600:])
    if args.action in ("build","build-full"):
        args.revision = re.search(r"ASSET_REVISION (v\d+)",proc.stdout)[1]
        args.action = "full" if args.action == "build-full" else "validate"
        return run(args)
    result = json.loads(re.search(r"ASSET_JSON (.+)",proc.stdout)[1])
    if args.action in ("export","full","site"):
        dest = Path(result["native"]["output"])
        script = "site_preview.py" if args.action=="site" else "preview.py"
        extra = [str(Path(args.plugin_root).resolve())] if args.action=="site" else []
        preview = subprocess.run([blender,"-b","--factory-startup","-Y","-t","12",
                                  "--python-exit-code","1","-P",str(root/script),
                                  "--",str(dest),*extra],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 encoding="utf8",errors="replace")
        if preview.returncode:
            raise RuntimeError(preview.stdout[-1600:])
        result["native"] = json.loads((dest/"audit.json").read_text(encoding="utf8"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["hq","scale","model","build","build-full","inspect","validate","sample","export","full","site"])
    parser.add_argument("revision",nargs="?")
    parser.add_argument("--native",action="store_true",help="Convert the new Studio model and verify its saved scene")
    parser.add_argument("--site",default=root/"site.json")
    parser.add_argument("--point-strips",action="store_true",
                        help="Approximate LINE with POINT for older OpenSCP readers (site only)")
    parser.add_argument("--blender",default=os.getenv("BLENDER_PATH"))
    parser.add_argument("--plugin-root",default=os.getenv("SC5_PLUGIN_ROOT",root.parent/("SC5" if (root.parent/"SC5/ny_facade").is_dir() else "tmp")))
    try:
        print(json.dumps({"ok":True,**run(parser.parse_args())}))
    except Exception as error:
        print(json.dumps({"ok":False,"error":str(error)}))
        sys.exit(1)
