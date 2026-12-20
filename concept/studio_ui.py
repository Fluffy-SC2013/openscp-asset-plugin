"""Windows desktop UI for local recipes and Agent handoff."""
import json
from orbit import Orbit
import studio_i18n as i18n
from game_scale import tower_height
from auto_scale import resolve, DATA, FAMILIES
import os
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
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
        self.language=i18n.language()
        self.captions=[]
        self.update_title()
        self.geometry("1170x810")
        self.minsize(1000,740)
        self.configure(bg=PAPER)
        self.option_add("*Font",("Microsoft YaHei UI",10))
        self.images=[]
        self.refs=[]
        self.dest=None
        self.mode="front"
        self.orbit=None
        self.perspective=tk.BooleanVar(value=True)
        self.yaw,self.pitch,self.zoom=.76,.36,1
        self.mesh=[]
        self.extra={}
        bar=tk.Frame(self,bg=NAVY)
        bar.pack(fill="x")
        tk.Label(bar,textvariable=self.caption("白模工作室","ASSET    /    "),bg=NAVY,fg="white",
                 font=("Microsoft YaHei UI",14,"bold")).pack(side="left",padx=22,pady=12)
        tk.Label(bar,text="OpenSCP     •     LOD 1",bg=NAVY,fg="#87d8c2").pack(side="right",padx=22)
        self.languages=ttk.Combobox(bar,values=list(i18n.LANGUAGES.values()),state="readonly",width=11)
        self.languages.set(i18n.LANGUAGES[self.language])
        self.languages.pack(side="right")
        self.languages.bind("<<ComboboxSelected>>",self.switch_language)
        sidebar=tk.Frame(self,bg="white",padx=20,pady=10)
        sidebar.pack(side="left",fill="y")
        def label(s):
            tk.Label(sidebar,textvariable=self.caption(s),bg="white",fg=NAVY,font=("Microsoft YaHei UI",10,"bold")).pack(anchor="w",pady=(7,3))
        def row():
            f=tk.Frame(sidebar,bg="white")
            f.pack(fill="x",pady=3)
            return f
        label("01   参考图与要求")
        f=row()
        ttk.Button(f,textvariable=self.caption("添加参考图"),command=self.add).pack(side="left")
        ttk.Button(f,textvariable=self.caption("清空"),command=lambda:self.references([])).pack(side="right")
        self.strip=tk.Frame(sidebar,bg="white")
        self.strip.pack(fill="x")
        self.brief=tk.Text(sidebar,height=2,width=31,relief="solid",bd=1,wrap="word")
        self.brief.pack(fill="x",pady=5)
        label("02   建筑体量")
        f=row()
        self.shape=ttk.Combobox(f,width=15,state="readonly")
        self.kind=ttk.Combobox(f,width=12,state="readonly")
        self.shape.bind("<<ComboboxSelected>>",self.template)
        self.shape.pack(side="left")
        self.kind.pack(side="right")
        self.fields={}
        self.labels={}
        for k,title in [("width","开间总宽  m"),("depth","进深  m"),("floors","楼层数"),("pitch","层高  m"),("rotation","旋转角度  °")]:
            f=row()
            if k in ("pitch","floors"):
                self.labels[k]=tk.Label(f,bg="white")
            else:
                self.labels[k]=tk.Label(f,textvariable=self.caption(title),bg="white")
            self.labels[k].pack(side="left")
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
            widget=tk.Checkbutton(f,textvariable=self.caption(title),bg="white",variable=flag,anchor="w",width=15)
            widget.pack(side="left")
            self.component_widgets[k]=widget
        f=row()
        ttk.Button(f,textvariable=self.caption("保存 Agent 任务"),command=self.handoff).pack(side="left")
        ttk.Button(f,textvariable=self.caption("载入配方"),command=self.read).pack(side="right")
        self.go=tk.Button(sidebar,textvariable=self.caption("生成白模与三视图"),bg=TEAL,fg="white",relief="flat",
                          pady=9,cursor="hand2",command=self.build)
        self.go.pack(fill="x",pady=8)
        tk.Label(sidebar,textvariable=self.caption("图片与文字供 Agent 读取，直接生成使用参数。"),fg="#536771",bg="white",
                 wraplength=275,justify="left",font=("Microsoft YaHei UI",9)).pack(anchor="w")
        main=tk.Frame(self,bg=PAPER,padx=18,pady=14)
        main.pack(side="right",fill="both",expand=True)
        controls=tk.Frame(main,bg=PAPER)
        controls.pack(fill="x",pady=(0,10))
        for key,title in [("orbit","3D 旋转"),("front","正面"),("rear","背面"),("top","鸟瞰")]:
            ttk.Button(controls,textvariable=self.caption(title),command=lambda k=key:self.select(k)).pack(side="left",padx=2)
        ttk.Button(controls,textvariable=self.caption("打开目录"),command=self.folder).pack(side="right")
        self.export=ttk.Button(controls,textvariable=self.caption("导出原生版"),command=self.export_native,state="disabled")
        self.export.pack(side="right")
        ttk.Button(controls,text="Blender",command=self.blender).pack(side="right",padx=6)
        tools=tk.Frame(main,bg=PAPER)
        tools.pack(fill="x",pady=(0,6))
        ttk.Checkbutton(tools,textvariable=self.caption("透视投影"),variable=self.perspective,command=lambda:self.select("orbit")).pack(side="left")
        ttk.Button(tools,textvariable=self.caption("重置视角"),command=self.reset_view).pack(side="left",padx=6)
        ttk.Button(tools,textvariable=self.caption("原版尺度参考"),command=self.scales).pack(side="right")
        ttk.Button(tools,textvariable=self.caption("自动定尺"),command=self.auto_size).pack(side="right",padx=5)
        self.status=tk.StringVar()
        self.notify("选择预设开始，或载入已有配方")
        tk.Label(main,textvariable=self.status,bg=PAPER,fg=NAVY,anchor="w",wraplength=630,justify="left").pack(side="bottom",fill="x",pady=(10,0))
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

    def tr(self,key):
        return i18n.EN.get(key,key) if self.language=="en" else key

    def caption(self,key,prefix=""):
        var=tk.StringVar(value=prefix+self.tr(key))
        self.captions.append((var,key,prefix))
        return var

    def notify(self,key,*args):
        self.message=(key,*args)
        self.status.set(self.tr(key).format(*args))

    def update_title(self):
        self.title("OpenSCP    /    ASSET    ·    "+self.tr("白模工作室"))

    def choices(self,custom):
        shapes=[*SHAPES]
        if custom:
            shapes.append("自定义轮廓")
        self.shape.configure(values=[self.tr(k) for k in shapes])
        self.kind.configure(values=[self.tr(k) for k in TYPES])

    def switch_language(self,event=None):
        shape,kind=self.shape.current(),self.kind.current()
        self.language=list(i18n.LANGUAGES)[self.languages.current()]
        self.update_title()
        for var,key,prefix in self.captions:
            var.set(prefix+self.tr(key))
        self.choices(len(self.shape["values"])>len(SHAPES))
        self.shape.current(shape)
        self.kind.current(kind)
        self.sync_components()
        self.references(self.refs)
        self.notify(*self.message)
        self.draw()
        try:
            i18n.save_language(self.language)
        except OSError as exc:
            messagebox.showwarning(self.tr("保存失败"),str(exc))

    @property
    def shape_id(self):
        return [*SHAPES.values(),"custom"][self.shape.current()]

    @property
    def category(self):
        return list(TYPES.values())[self.kind.current()]

    def reset_view(self):
        self.yaw,self.pitch,self.zoom=.76,.36,1
        self.select("orbit")

    def auto_size(self):
        win=tk.Toplevel(self)
        win.transient(self)
        win.grab_set()
        win.title(self.tr("从参考比例推导游戏尺寸"))
        frame=ttk.Frame(win,padding=18)
        frame.pack()
        types={"住宅":"residential","商业":"commercial","办公楼":"office","工业":"industrial","地标":"landmark"}
        types={self.tr(k):v for k,v in types.items()}
        select=ttk.Combobox(frame,state="readonly",values=[*types,*DATA],width=24)
        select.set(self.tr({"office":"办公楼","landmark":"地标","low_rise":"住宅"}.get(self.category,"商业")))
        select.pack(anchor="w")
        ttk.Label(frame,text=self.tr("参考比例   宽 / 深 / 总高（任意相同单位）")).pack(pady=(14,4))
        ratio=ttk.Entry(frame,width=34)
        ratio.pack(fill="x")
        ttk.Label(frame,text=self.tr("例如 100 80 320。只套用样本时选择具体档位并留空。")).pack(pady=6)
        def apply():
            try:
                kind=types.get(select.get(),select.get())
                spec={"type":kind}
                if ratio.get().strip():
                    spec["ratio"]=[float(x) for x in ratio.get().replace("/"," ").split()]
                else:
                    spec["sample_only"]=True
                base=self.values()
                base.pop("category")
                cfg=resolve(dict(base,scale=spec))
                self.configure_recipe(cfg)
                self.notify("已套用 {}   ·   {} × {} × {} m   ·   {} 层，生成后更新预览",cfg["scale_report"]["profile"],cfg["width"],cfg["depth"],cfg["height_m"],cfg["floors"])
                win.destroy()
            except Exception as exc:
                messagebox.showerror(self.tr("定尺失败"),str(exc),parent=win)
        ttk.Button(frame,text=self.tr("套用到配方"),command=apply).pack(pady=6)

    def scales(self):
        win=tk.Toplevel(self)
        win.transient(self)
        win.grab_set()
        win.title(self.tr("原版尺度参考  /  LOD1"))
        table=ttk.Treeview(win,columns=("type","n","dims","sample","id"),show="headings",height=12)
        for key,label,width in zip(table["columns"],["推定档位","数量","中位宽 × 深 × 高 (m)","代表模型 (m)","LOD1 ID"],[175,65,190,190,110]):
            table.heading(key,text=self.tr(label))
            table.column(key,width=width,anchor="center")
        names={"R1":"住宅 · 低","R2":"住宅 · 中","R3":"住宅 · 高","C1":"商业 · 低",
               "C2":"商业 · 中","C3":"商业 · 高","C_tall1":"商业 · 高层塔楼",
               "I1":"工业 · 小型","I2":"工业 · 大型","Eiffel":"地标 · 铁塔",
               "Clock":"地标 · 钟楼","Gate":"地标 · 城门"}
        data=json.loads((ROOT/"scales.json").read_text())
        for key,label in names.items():
            r=data[key]
            def dims(values):
                return " × ".join(f"{v:.1f}" for v in values[:3])
            table.insert("","end",values=(self.tr(label),r.get("n",1),dims(r.get("median",[])) or "—",
                                         dims(r["xyz_minZ"]),r["lod1"]))
        table.pack(padx=14,pady=12)
        tk.Label(win,text=self.tr("Graphics 与 DLC0 抽样。宽深取网格外包，高从地面计，不含 Lot。密度按模板尺度推断。")).pack(pady=(0,12))

    def template(self,event):
        if self.shape_id=="quarter":
            cfg=load(ROOT/"state17.json")
            cfg.update(references=self.refs,brief=self.brief.get("1.0","end").strip())
            self.configure_recipe(cfg)
        else:
            if self.was_tower:
                self.fields["pitch"].set(7.5)
                self.fields["floors"].set(6)
            for k in ("plant","braces"):
                self.flags[k].set(False)
        self.sync_components()

    def sync_components(self):
        tower=self.shape_id=="quarter"
        self.was_tower=tower
        self.labels["pitch"].configure(text=self.tr("建筑总高  m") if tower else self.tr("层高  m"))
        self.labels["floors"].configure(text=self.tr("表现层数（含首层）") if tower else self.tr("楼层数"))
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
                tk.Label(self.strip,text=self.tr("缺图"),bg="white").pack(side="left")
        tk.Label(self.strip,text=self.tr("{} 张").format(len(paths)),bg="white").pack(side="right")

    def add(self):
        files=filedialog.askopenfilenames(filetypes=[(self.tr("图片"),"*.png *.jpg *.jpeg *.webp")])
        self.references(list(dict.fromkeys(self.refs+list(files))))

    def configure_recipe(self,cfg):
        if cfg.get("scale") and not cfg.get("scale_report"):
            cfg=resolve(cfg)
        self.sizing=cfg.get("scale")
        self.extra={k:cfg[k] for k in ("plates","roof_xy","tower","name","reference_floors") if k in cfg}
        self.choices(cfg["shape"]=="custom")
        self.shape.current([*SHAPES.values(),"custom"].index(cfg["shape"]))
        self.kind.current(list(TYPES.values()).index(cfg["category"]))
        for k,v in self.fields.items():
            v.set(round(tower_height(cfg),3) if k=="pitch" and cfg["shape"]=="quarter" else cfg.get(k,0))
        for k,v in self.flags.items():
            v.set(cfg["parking"] if k=="parking" else k in cfg["components"])
        self.brief.delete("1.0","end")
        self.brief.insert("1.0",cfg.get("brief",""))
        self.references(cfg.get("references",[]))
        self.sync_components()
        self.initial=self.values()

    def read(self):
        path=filedialog.askopenfilename(initialdir=OUT,filetypes=[(self.tr("配方"),"*.json")])
        if path:
            try:
                p=Path(path)
                self.configure_recipe(load(p))
                if (p.parent/"report.json").exists():
                    self.display(p.parent)
            except Exception as exc:
                messagebox.showerror(self.tr("读取失败"),str(exc))

    def values(self):
        values={k:(int if k=="floors" else float)(v.get()) for k,v in self.fields.items()}
        if self.shape_id=="quarter":
            values["height_m"]=values.pop("pitch")
        if "roof_xy" in self.extra:
            values["roof_xy"]=self.extra["roof_xy"]
        if self.shape_id in ("custom","quarter"):
            values.update(self.extra)
        return dict(values,shape=self.shape_id,category=self.category,
                     components=[k for k,v in self.flags.items() if k!="parking" and v.get()],
                     parking=self.flags["parking"].get(),brief=self.brief.get("1.0","end").strip(),references=self.refs)

    def snapshot(self):
        values=self.values()
        if self.sizing and all(values.get(k)==self.initial.get(k) for k in
                               ("width","depth","height_m","pitch","floors","shape","components","category","references")):
            values["scale"]=self.sizing
        return draft(values)

    def handoff(self):
        try:
            task=self.snapshot()
            self.clipboard_clear()
            self.clipboard_append(self.tr("请读取 {} 及同目录参考图，按 SCALES.md 的 Agent 自动定尺流程识别类型和主体比例，另存带 scale 的新配方。先用 python concept/studio.py --scale 核对，再生成白模。保留我明确指定的尺寸。").format(task / 'recipe.json'))
            self.notify("任务已保存，已复制给 Agent 的提示词     {}",task.name)
            os.startfile(task)
        except Exception as exc:
            messagebox.showerror(self.tr("保存失败"),str(exc))

    def build(self):
        try:
            dest=self.snapshot()
            proc=launch(dest)
        except Exception as exc:
            messagebox.showerror(self.tr("生成失败"),str(exc))
            return
        self.go.configure(state="disabled")
        def poll():
            if proc.poll() is None:
                count=len([f for f in ("front","rear","top") if (dest/(f+".png")).exists()])
                self.notify("Blender 正在生成    {} / 3    ·    {}",count,dest.name)
                self.after(450,poll)
                return
            self.go.configure(state="normal")
            if proc.returncode:
                self.notify("生成失败，请检查尺寸与面数预算")
                messagebox.showerror(self.tr("生成失败"),(dest/"build.log").read_text(encoding="utf8",errors="replace")[-750:])
            else:
                self.display(dest)
        poll()

    def display(self,dest):
        self.dest=dest
        self.export.configure(state="normal")
        if self.orbit:
            self.orbit.release()
            self.orbit=None
        self.yaw,self.pitch,self.zoom=.76,.36,1
        self.mesh=json.loads((dest/"mesh.json").read_text())
        r=json.loads((dest/"report.json").read_text())
        dims=" × ".join(f"{v:g}" for v in r.get("dimensions_m",[]))
        self.notify("{}{} / {} 三角面    ·    {} 个车位    ·    {} 处补光建议    ·    拖动旋转，滚轮缩放",dims+" m    ·    " if dims else "",r["triangles"],r["limit"],r["parking_spaces"],len(r["lighting_plan"]))
        self.select("front")

    def export_native(self):
        dest=self.dest
        plugin=Path(os.getenv("SC5_PLUGIN_ROOT",ROOT.parent/"SC5"))
        if not (plugin/"ny_facade"/"lot_paint.py").is_file():
            selection=filedialog.askdirectory(title=self.tr("选择可信的完整版 SC5 插件目录（包含 ny_facade）"))
            if not selection:
                return
            plugin=Path(selection)
        try:
            proc,log=native(dest,plugin)
        except OSError as exc:
            messagebox.showerror(self.tr("导出失败"),str(exc))
            return
        self.go.configure(state="disabled")
        self.export.configure(state="disabled")
        self.notify("正在转换当前预览的原生材质、地块和照明…")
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
                self.notify("原生导出失败")
                messagebox.showerror(self.tr("导出失败"),text[-750:])
                return
            result=dest/lines[-1].split()[-1]
            filename=json.loads((result/"audit.json").read_text())["file"]
            self.notify("已重开核验    {} / {}",result.name,filename)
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
            c.create_text(w/2,h/2,text=self.tr("生成后可在这里旋转白模"),fill="white")
            return
        if self.mode!="orbit":
            with Image.open(self.dest/(self.mode+".png")) as im:
                self.image=ImageTk.PhotoImage(ImageOps.contain(im,(w,h)))
            c.create_image(w/2,h/2,image=self.image)
            return
        if self.orbit is None:
            self.orbit=Orbit(self.mesh)
        factor=2 if self.orbit.ctx and w*h<1400000 else 1
        frame=self.orbit.render((w*factor,h*factor),self.yaw,self.pitch,self.zoom,self.perspective.get())
        if factor>1:
            frame=frame.resize((w,h),Image.Resampling.BILINEAR)
        self.image=ImageTk.PhotoImage(frame)
        c.create_image(w/2,h/2,image=self.image)
        c.create_text(14,15,anchor="nw",text=self.tr("透视") if self.perspective.get() else self.tr("正交"),fill="white")
