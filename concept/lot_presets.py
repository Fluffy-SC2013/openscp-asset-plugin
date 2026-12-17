"""Lot-local polygon painting and regular double-loaded parking rows."""
import numpy as np


def inside(x,y,ring):
    pts = np.asarray(ring,dtype=float)
    if pts.ndim!=2 or pts.shape[1]!=2 or len(pts)<3 or not np.isfinite(pts).all():
        raise ValueError("Invalid polygon")
    result = np.zeros(np.broadcast_shapes(x.shape,y.shape),bool)
    for (a,b),(c,d) in zip(pts,np.roll(pts,-1,axis=0)):
        if b!=d:
            result ^= ((y>b)!=(y>d)) & (x<a+(c-a)*(y-b)/(d-b))
    return result


def paint(labels,size,stroke):
    w,d = size
    n = len(labels)
    axis = (np.arange(n)+.5)/n-.5
    x,y = axis[None,:]*w,axis[:,None]*d
    ring = np.asarray(stroke["polygon"],float)
    mask = inside(x,y,ring)
    for hole in stroke.get("exclude",[]):
        mask &= ~inside(x,y,hole)
    region = stroke["region"]
    if type(region)!=int or region not in range(5) or not mask.any():
        raise ValueError("Invalid or empty polygon paint")
    labels[mask] = region
    if stroke.get("preset")!="parking":
        return 0
    mark = stroke.get("mark",4)
    if type(mark)!=int or mark not in range(5) or mark==region:
        raise ValueError("Invalid parking marking")
    edges = np.roll(ring,-1,axis=0)-ring
    edge = edges[np.argmax(np.linalg.norm(edges,axis=1))]
    u = edge/np.linalg.norm(edge)
    frame = np.array([u,[-u[1],u[0]]])
    coords = ring@frame.T
    span,depth = np.ptp(coords,axis=0)
    width,length,aisle = stroke.get("module_m",[3,5.8,6])
    if not (2<=width<=6 and 4<=length<=10 and 4<=aisle<=12):
        raise ValueError("Invalid parking module")
    rows = int(depth//(length*2+aisle))
    cols = int(span//width)
    if not rows or not cols:
        raise ValueError("Parking needs one double row and aisle")
    px = max(w,d)/n
    a,b = coords.min(axis=0)
    s = x*u[0]+y*u[1]-a-(span-cols*width)/2
    pitch = 2*length+aisle
    t = y*u[0]-x*u[1]-b-(depth-rows*pitch)/2
    # A pixel outside the selection vetoes its entire stall and adjacent aisle.
    col = np.floor(s/width).astype(int)
    row = np.floor(t/pitch).astype(int)
    valid = (col>=0)&(col<cols)&(row>=0)&(row<rows)
    local = t%pitch
    sx = s%width
    count = 0
    ids = row*cols+col
    for far in (False,True):
        test = valid & ((local>=length) if far else (local<pitch-length))
        blocked = np.bincount(ids[test&~mask],minlength=rows*cols)
        keep = valid & mask & (blocked[ids.clip(0,rows*cols-1)]==0)
        offset = pitch-local if far else local
        count += len(np.unique(ids[keep&(offset<length)]))
        stripe = (np.minimum(sx,width-sx)<max(.09,px*.56)) | (offset<max(.18,px*1.1))
        labels[keep&(offset<length)&stripe] = mark
    return count
