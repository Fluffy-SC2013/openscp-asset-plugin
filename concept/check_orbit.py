"""Desktop regression for crossing surfaces, independent of draw order."""
import numpy as np
from orbit import Orbit,project


def test_depth():
    # Looking along +Y from the south, each quad occludes half the other.
    mesh=[dict(points=[[-1,-k,-1],[1,k,-1],[1,k,1],[-1,-k,1]],
               faces=[[0,1,2],[0,2,3]],rgb=rgb)
          for k,rgb in [(1,[1,0,0]),(-1,[0,1,0])]]
    for order in (mesh,mesh[::-1]):
        view=Orbit(order)
        for mode in (False,True):
            size=(220,220)
            clip=project(view.v[:,:3],size,0,0,1,mode)
            for pic in (view.render(size,0,0,1,mode),view.software(clip,size)):
                a=np.asarray(pic)
                assert a[110,70,0]>80 and a[110,70,1]==0
                assert a[110,150,1]>80 and a[110,150,0]==0
        view.release()


if __name__=="__main__":
    test_depth()
    print("Orbit depth OK")
