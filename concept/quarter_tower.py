"""Quarter-round office tower. Geometry in local metres, origin at Lot centre."""
from math import cos,sin,pi,hypot
import numpy as np
import bpy
import bmesh
from mathutils import Vector
from components import material, texture, box, tube


def outline(w,d,fraction,segments,inset=0):
    a,b=w/2,d/2
    r=min(w,d)*fraction
    cx,cy=a-r,-b+r
    arc=[(cx+(r-inset)*sin(i*pi/2/segments),cy-(r-inset)*cos(i*pi/2/segments))
         for i in range(segments+1)]
    return [(-a+inset,-b+inset),*arc,(a-inset,b-inset),(-a+inset,b-inset)]


def facade(name,glass,band):
    """A deterministic repeating 8x8 window sheet for the design preview."""
    mat=material(name,glass)
    y,x=np.mgrid[0:1024,0:768]
    u,v=x%96,y%128
    tint=np.random.default_rng(17).uniform(.84,1.17,(8,8))[y//128,x//96]
    rgba=np.ones((1024,768,4),dtype=np.float32)
    rgba[:,:,:3]=np.array(glass)*tint[:,:,None]
    rgba[(u<3)|(v<4),:3]=(.09,.14,.18)
    rgba[(u==3)|(v==4),:3]=(.57,.66,.70)
    if band:
        rgba[v<band,:3]=(.73,.74,.76)
        rgba[(v<band)&(u<2),:3]=(.48,.50,.52)
    else:
        rgba[(v>6)&(v<26),:3]*=.82
    texture(mat,rgba)
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value=.29
    bsdf.inputs["Metallic"].default_value=.24
    return mat


def skin(name,xy,base,top,rows,module,materials,indices,caps):
    n=len(xy)
    verts=[(x,y,z) for z in (base,top) for x,y in xy]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    if "top" in caps:
        faces.append(tuple(range(n,2*n)))
    if "bottom" in caps:
        faces.append(tuple(reversed(range(n))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    for m in materials:
        mesh.materials.append(m)
    obj["facade_rows"]=rows
    obj["module_m"]=module
    uv=mesh.uv_layers.new(name="Preview")
    cursor=0
    for i,poly in enumerate(mesh.polygons):
        if i>=n:
            poly.material_index=len(materials)-1
            continue
        poly.material_index=indices[i]
        x,y=xy[i]
        p,q=xy[(i+1)%n]
        count=max(1,round(hypot(x-p,y-q)/module))
        for j,(s,t) in zip(poly.loop_indices,[(0,0),(count,0),(count,rows),(0,rows)]):
            uv.data[j].uv=((cursor+s)/8,t/8)
        cursor+=count
    return obj


def beam(a,b,width,mat):
    a,b=Vector(a),Vector(b)
    o=box("Truss",(a+b)*.5,(width,width,(b-a).length),mat)
    o.rotation_euler=(b-a).to_track_quat("Z","Y").to_euler()
    return o


def plant(w,d,z,white,metal,cladding,braces):
    s=min(w,d)
    x,y=-.07*w,.07*d
    r=.235*s
    # Chamfer the mechanical floor to follow the harbour side.
    ring=[(x-r,y-r),(x+r*.50,y-r),(x+r,y-.50*r),(x+r,y+r),(x-r,y+r)]
    roof=z+.132*s
    skin("Mechanical",ring,z,roof,2,3.2,[cladding,white],[0]*5,"top")
    skin("Plant.deck",ring,roof,roof+.42,1,3,[white],[0]*5,"top")
    beam((x-r,y-r,roof+.5),(x-r,y+r,roof+.5),.55,white)
    for start,end in zip(ring,ring[1:]+ring[:1]):
        beam((*start,roof+.6),(*end,roof+.6),.4,white)
    for i in range(4):
        box("Duct",(x+(-.17+.035*i)*s,y-.075*s,roof+.95),(.02*s,.21*s,1),metal)
    for dx,dy,ang in [(-.04,.14,0),(.155,.051,pi/2),(.061,-.128,pi/4)]:
        cx,cy=x+dx*s,y+dy*s
        unit=box("Cooling",(cx,cy,roof+.42+.032*s),(.18*s,.083*s,.064*s),white)
        unit.rotation_euler.z=ang
        for j in range(-2,3):
            a=j*.033*s
            vent=box("Louvre",(cx+a*cos(ang),cy+a*sin(ang),roof+.42+.065*s),
                     (.028*s,.067*s,.004*s),metal)
            vent.rotation_euler.z=ang
    if braces:
        # Radial V frames connect the penthouse to the parapet.
        for a,b in zip(ring,ring[1:]+ring[:1]):
            count=max(2,round(hypot(a[0]-b[0],a[1]-b[1])/(s*.115)))
            for j in range(count):
                u=(j+.5)/count
                foot=(a[0]*(1-u)+b[0]*u,a[1]*(1-u)+b[1]*u)
                for t in (j/count,(j+1)/count):
                    px,py=a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t
                    beam((x+1.46*(px-x),y+1.46*(py-y),z+.15),
                         (foot[0],foot[1],roof-.6),.31,metal)


def build(cfg,white,metal):
    from game_scale import pitch_for
    w,d,n=map(cfg.get,("width","depth","floors"))
    h=pitch_for(cfg)
    options=cfg.get("tower",{})
    seg=options.get("segments",28)
    frac=options.get("radius_fraction",.84)
    bays=options.get("column_bays",9)
    lobby=options.get("lobby_m",10)
    module=options.get("module_m",3.6)
    if not (type(seg)==int and 12<=seg<=64 and .55<=frac<=.94 and
            type(bays)==int and 5<=bays<=21 and bays%2 and 6<=lobby<=14 and 2<=module<=6):
        raise ValueError("Check arc, lobby and odd column bay count")
    if not set(cfg["components"])<={"plant","braces"}:
        raise ValueError("Use plant and braces for a quarter tower")
    s=min(w,d)
    r=s*frac
    cx,cy=w/2-r,-d/2+r
    def xy(inset):
        return outline(w,d,frac,seg,inset)
    curtain=facade("Curtain",(.32,.5,.61),0)
    ribbons=facade("Ribbons",(.14,.20,.30),53)
    clad=facade("Cladding",(.70,.72,.73),0)
    glass=facade("LobbyGlass",(.16,.25,.29),0)
    roof=material("Membrane",(.48,.46,.43))
    top=lobby+(n-1)*h
    crown=top+.86*h
    shell=skin("Office",xy(0),lobby,top,n-1,module,[curtain,ribbons,white],
               [1]+[0]*seg+[1,1,1],"bottom")
    for i in range(1,seg+1):
        shell.data.polygons[i].use_smooth=True
    podium=skin("Lobby",xy(.075*s),0,lobby,1,module,[glass,white],[0]*(seg+4),"")
    skin("Crown",xy(0),top,crown,1,module,[clad,roof],[0]*(seg+4),"top")
    # End strips and vertical corner piers.
    for i in (0,1,seg+1,seg+2,seg+3):
        x,y=xy(0)[i]
        box("Mullion",(x,y,(lobby+crown)/2),(1.05,1.05,crown-lobby),white)
    columns=[]
    for j in range(bays+1):
        t=j*pi/(2*bays)
        x,y=cx+(r-.021*s)*sin(t),cy-(r-.021*s)*cos(t)
        col=tube("Column",(x,y,lobby/2),.009*s,lobby,white,segments=10)
        columns.append(col)
    # Local X tangent to the entry, local -Y toward the street.
    def entry(name,u,depth,z,size,m):
        dist=r-.075*s+depth
        o=box(name,(cx+(dist+u)/2**.5,cy+(u-dist)/2**.5,z),size,m)
        o.rotation_euler.z=pi/4
        return o
    span=min(.125*s,2*(r-.021*s)*sin(pi/(4*bays))*.82)
    entry("Canopy",0,.025*s,5.7,(span+1,.067*s,.48),white)
    for j in range(4):
        entry("Entry.leaf",(j-1.5)*span/4,.42,2.35,(span/4-.08,.25,4.7),metal)
    for j in range(5):
        entry("Entry.frame",(j-2)*span/4,.58,2.7,(.15,.21,5.4),white)
    # A thin, continuous raised coping and service curb follow the same footprint.
    for inset,width,level in ((.42,.72,.46),(2.1,.2,.18)):
        loop=xy(inset)
        for a,b in zip(loop,loop[1:]+loop[:1]):
            beam((*a,crown+level),(*b,crown+level),width,white if inset<1 else metal).name="Parapet"
    if "plant" in cfg["components"]:
        plant(w,d,crown,white,metal,clad,"braces" in cfg["components"])
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:
        if o.type!="MESH" or min((o.matrix_world@v.co).z for v in o.data.vertices)>.001:
            continue
        bm=bmesh.new()
        bm.from_mesh(o.data)
        bottom=[f for f in bm.faces if all(abs((o.matrix_world@v.co).z)<.001 for v in f.verts)]
        if bottom:
            bmesh.ops.delete(bm,geom=bottom,context="FACES")
            bm.to_mesh(o.data)
        bm.free()
    return [shell,podium,*columns]
