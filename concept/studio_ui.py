"""Windows desktop UI for local recipes and Agent handoff."""
import json
import math
import os
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import numpy as np
from PIL import Image,ImageTk,ImageOps
from studio import ROOT, OUT, BLENDER, draft, launch, load, native

NAVY="#15232e"
PAPER="#f0f3f5"
TEAL="#087969"
SHAPES={"凹形公寓":"court","矩形楼":"box","退台楼":"step","弧面办公楼":"quarter"}
TYPES={"普通建筑":"standard","低层建筑":"low_rise","办公楼":"office","地标":"landmark","特殊大型":"special"}


class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("OpenSCP    /    ASSET    ·    白模工作室")
        self.geometry("1170x810")
        self.minsize(1000,740)
        self.configure(bg=PAPER)
        self.option_add("*Font",("Microsoft YaHei UI",10))
        self.images=[]
        self.refs=[]
        self.dest=None
        self.mode="front"
        self.yaw,self.pitch,self.zoom=.6,.48,1
        self.mesh=[]
        self.extra={}
        bar=tk.Frame(self,bg=NAVY)
        bar.pack(fill="x")
        tk.Label(bar,text="ASSET    /    白模工作室",bg=NAVY,fg="white",
                 font=("Microsoft YaHei UI",14,"bold")).pack(side="left",padx=22,pady=12)
        tk.Label(bar,text="OpenSCP     •     LOD 1",bg=NAVY,fg="#87d8c2").pack(side="right",padx=22)
        sidebar=tk.Frame(self,bg="white",padx=20,pady=10)
        sidebar.pack(side="left",fill="y")
        def label(s):
            tk.Label(sidebar,text=s,bg="white",fg=NAVY,font=("Microsoft YaHei UI",10,"bold")).pack(anchor="w",pady=(7,3))
        def row():
            f=tk.Frame(sidebar,bg="white")
            f.pack(fill="x",pady=3)
            return f
        label("01   参考图与要求")
        f=row()
        ttk.Button(f,text="添加参考图",command=self.add).pack(side="left")
        ttk.Button(f,text="清空",command=lambda:self.references([])).pack(side="right")
        self.strip=tk.Frame(sidebar,bg="white")
        self.strip.pack(fill="x")
        self.brief=tk.Text(sidebar,height=2,width=31,relief="solid",bd=1,wrap="word")
        self.brief.pack(fill="x",pady=5)
        label("02   建筑体量")
        f=row()
        self.shape=ttk.Combobox(f,values=list(SHAPES),width=11,state="readonly")
        self.kind=ttk.Combobox(f,values=list(TYPES),width=12,state="readonly")
        self.shape.bind("<<ComboboxSelected>>",self.template)
        self.shape.pack(side="left")
        self.kind.pack(side="right")
        self.fields={}
        for k,title in [("width","开间总宽  m"),("depth","进深  m"),("floors","楼层数"),("pitch","层高  m"),("rotation","旋转角度  °")]:
            f=row()
            tk.Label(f,text=title,bg="white").pack(side="left")
            v=tk.StringVar()
            self.fields[k]=v
            ttk.Entry(f,textvariable=v,width=13).pack(side="right")
        label("03   组件与场地")
        self.flags={}
        self.component_widgets={}
        for i,(k,title) in enumerate([("fan","屋顶风机"),("pipes","管道"),("tank","水塔"),("escape","透贴消防梯"),("plant","屋顶机房"),("braces","斜撑钢架"),("parking","双排停车场")]):
            if not i%2:
                f=row()
            flag=self.flags[k]=tk.BooleanVar()
            widget=tk.Checkbutton(f,text=title,bg="white",variable=flag,anchor="w",width=12)
            widget.pack(side="left")
            self.component_widgets[k]=widget
        f=row()
        ttk.Button(f,text="保存 Agent 任务",command=self.handoff).pack(side="left")
        ttk.Button(f,text="载入配方",command=self.read).pack(side="right")
        self.go=tk.Button(sidebar,text="生成白模与三视图",bg=TEAL,fg="white",relief="flat",
                          pady=9,cursor="hand2",command=self.build)
        self.go.pack(fill="x",pady=8)
        tk.Label(sidebar,text="图片与文字供 Agent 读取，直接生成使用参数。",fg="#536771",bg="white",
                 wraplength=275,justify="left",font=("Microsoft YaHei UI",9)).pack(anchor="w")
        main=tk.Frame(self,bg=PAPER,padx=18,pady=14)
        main.pack(side="right",fill="both",expand=True)
        controls=tk.Frame(main,bg=PAPER)
        controls.pack(fill="x",pady=(0,10))
        for key,title in [("orbit","3D 旋转"),("front","正面"),("rear","背面"),("top","鸟瞰")]:
            ttk.Button(controls,text=title,command=lambda k=key:self.select(k)).pack(side="left",padx=2)
        ttk.Button(controls,text="打开目录",command=self.folder).pack(side="right")
        self.export=ttk.Button(controls,text="导出原生版",command=self.export_tower,state="disabled")
        self.export.pack(side="right")
        ttk.Button(controls,text="Blender",command=self.blender).pack(side="right",padx=6)
        self.status=tk.StringVar(value="选择预设开始，或载入已有配方")
        tk.Label(main,textvariable=self.status,bg=PAPER,fg=NAVY,anchor="w").pack(side="bottom",fill="x",pady=(10,0))
        self.canvas=tk.Canvas(main,bg="#202b35",highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.canvas.bind("<ButtonPress-1>",lambda e:setattr(self,"last",(e.x,e.y)))
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<MouseWheel>",self.wheel)
        self.configure_recipe(load(ROOT/"studio.json"))
        recent=sorted(OUT.glob("*/report.json")) if OUT.exists() else []
        if recent:
            path=recent[-1].parent
            self.configure_recipe(load(path/"recipe.json"))
            self.display(path)

    def template(self,event):
        if SHAPES.get(self.shape.get())=="quarter":
            cfg=load(ROOT/"state17.json")
            cfg.update(references=self.refs,brief=self.brief.get("1.0","end").strip())
            self.configure_recipe(cfg)
        else:
            for k in ("plant","braces"):
                self.flags[k].set(False)
        self.sync_components()

    def sync_components(self):
        tower=SHAPES.get(self.shape.get())=="quarter"
        for k,widget in self.component_widgets.items():
            enabled=k=="parking" or tower==(k in ("plant","braces"))
            widget.configure(state="normal" if enabled else "disabled")

    def references(self,paths):
        for widget in self.strip.winfo_children():
            widget.destroy()
        self.refs=list(paths)
        self.images=[]
        for p in self.refs[:4]:
            try:
                with Image.open(p) as im:
                    photo=ImageTk.PhotoImage(ImageOps.fit(im,(51,42)))
                self.images.append(photo)
                tk.Label(self.strip,image=photo,bg="white").pack(side="left")
            except OSError:
                tk.Label(self.strip,text="缺图",bg="white").pack(side="left")
        tk.Label(self.strip,text=f"{len(paths)} 张",bg="white").pack(side="right")

    def add(self):
        files=filedialog.askopenfilenames(filetypes=[("图片","*.png *.jpg *.jpeg *.webp")])
        self.references(list(dict.fromkeys(self.refs+list(files))))

    def configure_recipe(self,cfg):
        self.extra={k:cfg[k] for k in ("plates","roof_xy","tower","name") if k in cfg}
        if cfg["shape"]=="custom":
            self.shape.configure(values=[*SHAPES,"自定义轮廓"])
            self.shape.set("自定义轮廓")
        else:
            self.shape.configure(values=list(SHAPES))
            self.shape.set(next(k for k,v in SHAPES.items() if v==cfg["shape"]))
        self.kind.set(next(k for k,v in TYPES.items() if v==cfg["category"]))
        for k,v in self.fields.items():
            v.set(cfg.get(k,0))
        for k,v in self.flags.items():
            v.set(cfg["parking"] if k=="parking" else k in cfg["components"])
        self.brief.delete("1.0","end")
        self.brief.insert("1.0",cfg.get("brief",""))
        self.references(cfg.get("references",[]))
        self.sync_components()

    def read(self):
        path=filedialog.askopenfilename(initialdir=OUT,filetypes=[("配方","*.json")])
        if path:
            try:
                p=Path(path)
                self.configure_recipe(load(p))
                if (p.parent/"report.json").exists():
                    self.display(p.parent)
            except Exception as exc:
                messagebox.showerror("读取失败",str(exc))

    def snapshot(self):
        values={k:(int if k=="floors" else float)(v.get()) for k,v in self.fields.items()}
        if "roof_xy" in self.extra:
            values["roof_xy"]=self.extra["roof_xy"]
        if self.shape.get() in ("自定义轮廓","弧面办公楼"):
            values.update(self.extra)
        return draft(dict(values,shape=SHAPES.get(self.shape.get(),"custom"),category=TYPES[self.kind.get()],
                     components=[k for k,v in self.flags.items() if k!="parking" and v.get()],
                     parking=self.flags["parking"].get(),brief=self.brief.get("1.0","end").strip(),references=self.refs))

    def handoff(self):
        try:
            task=self.snapshot()
            self.clipboard_clear()
            self.clipboard_append(f"请读取 {task / 'recipe.json'} 及同目录参考图，根据要求调整新配方并用 concept/studio.py 生成白模。")
            self.status.set("任务已保存，已复制给 Agent 的提示词     "+task.name)
            os.startfile(task)
        except Exception as exc:
            messagebox.showerror("保存失败",str(exc))

    def build(self):
        try:
            dest=self.snapshot()
            proc=launch(dest)
        except Exception as exc:
            messagebox.showerror("生成失败",str(exc))
            return
        self.go.configure(state="disabled")
        def poll():
            if proc.poll() is None:
                count=len([f for f in ("front","rear","top") if (dest/(f+".png")).exists()])
                self.status.set(f"Blender 正在生成    {count} / 3    ·    {dest.name}")
                self.after(450,poll)
                return
            self.go.configure(state="normal")
            if proc.returncode:
                self.status.set("生成失败，请检查尺寸与面数预算")
                messagebox.showerror("生成失败",(dest/"build.log").read_text(encoding="utf8",errors="replace")[-750:])
            else:
                self.display(dest)
        poll()

    def display(self,dest):
        self.dest=dest
        cfg=load(dest/"recipe.json")
        ready=cfg["shape"]=="quarter" and not cfg["parking"] and not cfg["rotation"]
        self.export.configure(state="normal" if ready else "disabled")
        self.mesh=json.loads((dest/"mesh.json").read_text())
        r=json.loads((dest/"report.json").read_text())
        self.status.set(f'{r["triangles"]} / {r["limit"]} 三角面    ·    {r["parking_spaces"]} 个车位    ·    {len(r["lighting_plan"])} 处补光建议    ·    拖动旋转，滚轮缩放')
        self.select("front")

    def export_tower(self):
        dest=self.dest
        plugin=Path(os.getenv("SC5_PLUGIN_ROOT",r"D:/ea-games/simcity_offline/entity/new-version/SC5 Asset Editor 1.35.9"))
        if not (plugin/"ny_facade"/"lot_paint.py").is_file():
            selection=filedialog.askdirectory(title="选择可信的完整版 SC5 插件目录（包含 ny_facade）")
            if not selection:
                return
            plugin=Path(selection)
        try:
            proc,log=native(dest,plugin)
        except OSError as exc:
            messagebox.showerror("导出失败",str(exc))
            return
        self.go.configure(state="disabled")
        self.export.configure(state="disabled")
        self.status.set("正在转换当前预览的原生材质、地块和照明…")
        def poll():
            if proc.poll() is None:
                self.after(400,poll)
                return
            self.go.configure(state="normal")
            if self.dest==dest:
                self.export.configure(state="normal")
            text=log.read_text(encoding="utf8",errors="replace")
            lines=[line for line in text.splitlines() if line.startswith("NATIVE_FOLDER ")]
            if proc.returncode or not lines:
                self.status.set("原生导出失败")
                messagebox.showerror("导出失败",text[-750:])
                return
            result=dest/lines[-1].split()[-1]
            self.status.set("已重开核验    "+result.name+" / tower.blend")
            os.startfile(result)
        poll()

    def folder(self):
        OUT.mkdir(exist_ok=True,parents=True)
        os.startfile(self.dest or OUT)

    def blender(self):
        if self.dest:
            subprocess.Popen([BLENDER,"-Y",str(self.dest/"blockout.blend")])

    def select(self,key):
        self.mode=key
        self.draw()

    def wheel(self,e):
        self.zoom=min(4,max(.3,self.zoom*1.12**(e.delta/120)))
        self.select("orbit")

    def drag(self,e):
        x,y=self.last
        self.yaw+=(e.x-x)*.01
        self.pitch=max(.04,min(1.55,self.pitch+(e.y-y)*.01))
        self.last=e.x,e.y
        self.select("orbit")

    def draw(self):
        c=self.canvas
        c.delete("all")
        w,h=c.winfo_width(),c.winfo_height()
        if min(w,h)<10:
            return
        if not self.mesh:
            c.create_text(w/2,h/2,text="生成后可在这里旋转白模",fill="white")
            return
        if self.mode!="orbit":
            with Image.open(self.dest/(self.mode+".png")) as im:
                self.image=ImageTk.PhotoImage(ImageOps.contain(im,(w,h)))
            c.create_image(w/2,h/2,image=self.image)
            return
        ca,sa=math.cos(self.yaw),math.sin(self.yaw)
        cb,sb=math.cos(self.pitch),math.sin(self.pitch)
        matrix=np.array([[ca,sa,0],[sa*sb,-ca*sb,-cb],[sa*cb,-ca*cb,sb]])
        points=[np.array(o["points"])@matrix.T for o in self.mesh]
        allpts=np.vstack(points)
        mid=(allpts.max(0)+allpts.min(0))/2
        scale=min(np.array([w,h])/np.ptp(allpts,axis=0)[:2])*.86*self.zoom
        faces=[]
        for obj,pts in zip(self.mesh,points):
            screen=(pts[:,:2]-mid[:2])*scale+[w/2,h/2]
            for face in obj["faces"]:
                q=pts[face]
                normal=np.cross(q[1]-q[0],q[2]-q[0])
                strength=.65+.35*abs(normal[2])/max(np.linalg.norm(normal),1e-6)
                color="#"+"".join(f"{int(v*strength*255):02x}" for v in obj["rgb"])
                faces.append((q[:,2].mean() if len(obj["points"])>4 else -1e6,screen[face].flatten().tolist(),color))
        for _,xy,color in sorted(faces,key=lambda f:f[0]):
            c.create_polygon(xy,fill=color,outline="#77838a",width=.5)
        c.create_text(14,15,anchor="nw",text="几何预览    /    贴图请查看渲染图",fill="white")
