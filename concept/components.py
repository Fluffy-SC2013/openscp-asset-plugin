"""Reusable Blender blockout components. Inputs in metres."""
import bpy
import numpy as np
from math import pi


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb,1)
    m.use_nodes = True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (*rgb,1)
    return m


def finish(o,name,m):
    o.name = name
    o.data.materials.append(m)
    return o


def box(name,center,size,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    o = bpy.context.object
    o.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return finish(o,name,m)


def tube(name,p,r,h,m,axis="z",segments=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segments,radius=r,depth=h,location=p,
        rotation=(pi/2 if axis=="y" else 0,pi/2 if axis=="x" else 0,0))
    return finish(bpy.context.object,name,m)


def roof(kind,x,y,z,white,steel):
    if kind=="fan":
        box("Fan.base",(x,y,z+.65),(5,4,1.3),white)
        for dx in (-1.2,1.2):
            tube("Fan.ring",(x+dx,y,z+1.4),1,.24,steel)
            for angle in (0,pi/3,2*pi/3):
                bar=box("Fan.blade",(x+dx,y,z+1.56),(1.8,.2,.08),white)
                bar.rotation_euler.z=angle
    elif kind=="pipes":
        for dy in (-.6,.6):
            tube("Pipe.run",(x,y+dy,z+1),.23,6,steel,"x",8)
            for dx in (-3,3):
                tube("Pipe.return",(x+dx,y+dy,z+.55),.24,1.2,steel,segments=8)
    elif kind=="tank":
        for dx in (-1.25,1.25):
            for dy in (-1.25,1.25):
                box("Tank.support",(x+dx,y+dy,z+1.2),(.28,.28,2.4),steel)
        tube("Tank.body",(x,y,z+4.65),2.4,4.6,white,segments=16)
        for dz in (2.6,4.6,6.6):
            tube("Tank.band",(x,y,z+dz),2.46,.14,steel,segments=16)
        bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=2.58,depth=1.45,location=(x,y,z+7.65))
        finish(bpy.context.object,"Tank.cap",steel)
    else:
        raise ValueError(kind)


def texture(m,rgba):
    h,w = rgba.shape[:2]
    image = bpy.data.images.new(m.name,width=w,height=h,alpha=True)
    image.pixels.foreach_set(np.ascontiguousarray(rgba,dtype=np.float32).ravel())
    image.pack()
    nodes = m.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    bsdf = nodes.get("Principled BSDF")
    for source,target in (("Color","Base Color"),("Alpha","Alpha")):
        m.node_tree.links.new(tex.outputs[source],bsdf.inputs[target])


def escape(x,y,stories,pitch):
    """One south-facing UV quad with packed alpha stencil and alternating stairs."""
    h = stories*pitch
    m = material("Fire escape",(.1,.1,.1))
    v,u = np.mgrid[0:stories*128,0:192]
    t = v%128
    s = np.where(v//128%2==0,u,191-u)
    diag = t-(s-18)*.79
    alpha = (t<6)|((t>25)&(t<29))|((t<27)&(u%14<2))|(u<4)|(u>187)
    alpha |= (abs(diag)<3)|(abs(diag-19)<2)|((diag>0)&(diag<20)&(u%10<2))
    rgba = np.full((*alpha.shape,4),.23)
    rgba[:,:,3] = alpha
    texture(m,rgba)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y-.12,h/2+.02),rotation=(pi/2,0,0))
    o = finish(bpy.context.object,"Escape.alpha",m)
    o.scale=(6,h,1)
    return o
