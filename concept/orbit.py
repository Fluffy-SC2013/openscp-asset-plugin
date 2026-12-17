"""Orbit preview. Homogeneous projection and per-pixel depth for GPU and CPU."""
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image


def triangles(mesh):
    vertices=[]
    for obj in mesh:
        pts=np.asarray(obj["points"],dtype=float)
        for j,f in enumerate(obj["faces"]):
            mat=obj["materials"][obj["indices"][j]] if "indices" in obj else obj
            face=pts[f]
            normal=np.cross(face[1]-face[0],face[2]-face[0])
            normal/=max(np.linalg.norm(normal),1e-9)
            light=.74+.26*normal.dot([.48,-.38,.78])
            color=np.array(mat["rgb"])*light
            style={"Curtain":1,"Ribbons":2,"LobbyGlass":1,"Cladding":3}.get(mat.get("name"),0)
            uv=obj["uv"][j] if obj.get("uv") else [(0,0)]*len(f)
            # Old snapshots store polygons. New ones are triangulated by Blender.
            for i in range(1,len(f)-1):
                for k in (0,i,i+1):
                    vertices.append([*face[k],*color,*uv[k],style])
    return np.asarray(vertices,dtype="f4")


def project(points,size,yaw,pitch,zoom,perspective):
    w,h=size
    ca,sa=math.cos(yaw),math.sin(yaw)
    cb,sb=math.cos(pitch),math.sin(pitch)
    basis=np.array([[ca,sa,0],[-sa*sb,ca*sb,cb],[sa*cb,-ca*cb,sb]])
    xyz=points@basis.T
    # Long lens. Keep verticals close to parallel even near the roof.
    distance=4.5 if perspective else 1
    scale=distance-xyz[:,2] if perspective else np.ones(len(xyz))
    screen=xyz[:,:2]/scale[:,None]*distance
    lo,hi=screen.min(0),screen.max(0)
    factor=.89*min(w/(hi[0]-lo[0]),h/(hi[1]-lo[1]))
    screen=(screen-(hi+lo)*.5)*factor*zoom
    return np.column_stack((screen*[2/w,2/h]*scale[:,None],-xyz[:,2]*.9,scale)).astype("f4")


class Orbit:
    def __init__(self,mesh):
        self.v=triangles(mesh)
        pts=self.v[:,:3]
        lo,hi=pts.min(0),pts.max(0)
        pts-=(lo+hi)*.5
        pts/=max(np.linalg.norm(hi-lo)*.5,1e-5)
        self.ctx=None
        self.target=None
        try:
            self.setup()
        except Exception as exc:
            print("Software depth preview:",exc)
            self.ctx=None

    def setup(self):
        local=Path(__file__).resolve().parents[1]/"tmp"/"preview_lib"
        if local.is_dir() and str(local) not in sys.path:
            sys.path.append(str(local))
        import moderngl as gl
        ctx=gl.create_standalone_context(require=330)
        ctx.enable(gl.DEPTH_TEST)
        program=ctx.program(vertex_shader="""#version 330
            in vec4 pos;
            in vec3 rgb;
            in vec3 params;
            out vec3 color;
            out vec3 detail;
            void main(){
                gl_Position=pos;
                color=rgb;
                detail=params;
            }
        """,fragment_shader="""#version 330
            in vec3 color;
            in vec3 detail;
            out vec4 result;
            void main(){
                vec2 t=detail.xy*8.0;
                vec2 cell=fract(t);
                vec2 edge=min(cell,1.0-cell);
                vec2 feather=max(fwidth(t),vec2(.0001));
                vec2 line=1.0-smoothstep(vec2(.012),vec2(.012)+feather*.65,edge);
                vec3 c=color;
                if(detail.z>.5){
                    float tint=fract(sin(dot(floor(t),vec2(12.9898,78.233)))*43758.5453);
                    c*=.92+.15*tint;
                    if(detail.z>1.5 && detail.z<2.5 && cell.y<.414)
                        c=vec3(.66,.70,.74);
                    c*=1.0-.29*max(line.x,line.y);
                }
                result=vec4(c,1.0);
            }
        """)
        self.buf=ctx.buffer(reserve=len(self.v)*16,dynamic=True)
        self.attr=ctx.buffer(self.v[:,3:].copy().tobytes())
        self.vao=ctx.vertex_array(program,[(self.buf,"4f","pos"),(self.attr,"3f 3f","rgb","params")])
        self.program=program
        self.ctx=ctx

    def render(self,size,yaw,pitch,zoom,perspective=True):
        clip=project(self.v[:,:3],size,yaw,pitch,zoom,perspective)
        if self.ctx is None:
            return self.software(clip,size)
        if self.target is None or self.target.size!=size:
            if self.target:
                self.target.release()
            self.target=self.ctx.simple_framebuffer(size)
        self.target.use()
        self.target.clear(32/255,43/255,53/255,depth=1)
        self.buf.write(clip.tobytes())
        self.vao.render()
        return Image.frombytes("RGB",size,self.target.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def software(self,clip,size):
        w,h=size
        vertices=clip[:,:3]/clip[:,3:]
        vertices[:,:2]=((vertices[:,:2]*[1,-1]+1)*[w/2,h/2])
        depth=np.full((h,w),np.inf,dtype="f4")
        rgb=np.empty((h,w,3),dtype="uint8")
        rgb[:]=(32,43,53)
        for i in range(0,len(vertices),3):
            tri=vertices[i:i+3]
            x0,y0=np.maximum(0,np.floor(tri[:,:2].min(0)).astype(int))
            x1,y1=np.minimum(size,np.ceil(tri[:,:2].max(0)).astype(int))
            if x0>=x1 or y0>=y1:
                continue
            a,b,c=tri
            u,v=b-a,c-a
            det=u[0]*v[1]-u[1]*v[0]
            if abs(det)<1e-7:
                continue
            y,x=np.ogrid[y0:y1,x0:x1]
            x=x+.5-a[0]
            y=y+.5-a[1]
            s=(x*v[1]-y*v[0])/det
            t=(y*u[0]-x*u[1])/det
            z=a[2]+s*u[2]+t*v[2]
            buf=depth[y0:y1,x0:x1]
            mask=(s>=0)&(t>=0)&(s+t<=1)&(z<buf)
            buf[mask]=z[mask]
            rgb[y0:y1,x0:x1][mask]=self.v[i,3:6]*255
        return Image.fromarray(rgb)

    def release(self):
        if self.ctx:
            for item in (self.target,self.vao,self.attr,self.buf,self.program,self.ctx):
                if item is not None:
                    item.release()
            self.ctx=None
