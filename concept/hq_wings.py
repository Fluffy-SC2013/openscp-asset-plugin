"""HQ bridge and crescent buildings, including entrance and lot layouts."""
from math import acos, asin, atan2, cos, degrees, hypot, radians, sin, sqrt


def wings(cfg,site,finish,solid,ring,glass,trim,roof,rim):
    K=cfg['letter']

    def rect(x,y,w,d):
        return [(x+a*w/2,y+b*d/2) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    H=cfg['height_m']
    N=cfg['floors']
    pitch=cfg['pitch']
    door=finish("Door glass",(.065,.18,.22),.45)

    def box(tag,x,y,w,d,z,t,mat):
        return solid('Office',tag,rect(x,y,w,d),z,t,mat)

    def pier(x,y,z):
        solid('Office','Pier',ring(.87,x,y,8),0,z,trim)

    def entry(x,y):
        name='Entry.South.'
        box(name+'canopy',x,y-2.2,15,8,5.7,6.12,roof)
        box(name+'header',x,y-.25,13,1.3,4.1,5.7,trim)
        for j in range(5):
            box(name+'mullion',x+(j-2)*2.15,y-.86,.21,.35,0,4.1,rim)
        for j in range(4):
            box(name+'leaf',x+(j-1.5)*2.15,y-.65,2,.22,0,4.1,door)
        for sign in [-1,1]:
            box(name+'jamb',x+sign*6.3,y, .56,3,0,5.7,trim)
            box(name+'wing',x+sign*5.32,y-.66,1.8,.22,0,4.1,door)
            box(name+'support',x+sign*6.45,y-5.3,.4,.4,0,5.7,trim)

    def fan(x,y,z):
        box('Vent.base',x,y,6.4,6.4,z,z+.86,trim)
        solid('Plant','Vent.grille',ring(2.62,x,y,8),z+.86,z+.98,rim)
        solid('Plant','Vent.hub',ring(.75,x,y,6),z+.98,z+1.02,roof)

    def equipment(x,y,w,d,z):
        box('Vent.unit',x,y,w,d,z,z+1.1,roof)
        box('Vent.grille',x,y,w-.7,d-.7,z+1.1,z+1.23,rim)

    def arc(x,y,r,start,stop,num):
        return [(x+r*cos(radians(start+(stop-start)*j/num)),y+r*sin(radians(start+(stop-start)*j/num))) for j in range(num+1)]
    site['lighting']['anchors']=['Entry.South.canopy','Entry.South.canopy.001']
    site['paint']=[]

    def paint(i,*coords): site['paint'].append(dict(region=i,rect=coords))

    def lawn(points):site['paint'].append(dict(region=1,polygon=points))
    if K=='E':
        a=cfg['width']/2-32
        site['size_m']=[184,92]
        paint(1,-90,-44,90,44)
        for x in [-a,a]:
            site['paint'].append(dict(region=2,polygon=ring(35,x,0,40)))
            paint(3,x-10,-45,x+10,-30)
            paint(4,x-8,-46,x+8,-25)
            solid('Lobby','Lobby.glass',ring(29.8,x,0,24),0,pitch-.74,glass)
            solid('Lobby','Lobby.belt',ring(30.3,x,0,24),pitch-.74,pitch,trim)
            solid('Lobby','Lobby.glass',ring(29.8,x,0,24),pitch,2*pitch,glass)
            entry(x,-29.7)
        paint(2,-20,-45,20,45)
        paint(4,-6,-46,6,46)
        for x in [-15,-5,5,15]:
            for y in [-28,28]:pier(x,y,2*pitch)

        def twin(d):
            R=32-d
            X=a-R*.5
            return [(-X,-31+d),(X,-31+d),*arc(a,0,R,-120,120,16),(X,31-d),(-X,31-d),*arc(-a,0,R,60,300,16)]
        z0=H-pitch-.85
        H-=1.65
        for i in range(2,N-1):
            z=i*pitch
            solid('Bands','Bridge.belt',twin(0),z,z+1.1,trim)
            solid('Bands','Bridge.glass',twin(.48),z+1.1,min(z+pitch,z0),glass)
        solid('Roof','Bridge.cap',twin(0),z0,z0+.85,trim)
        box('Roof.field',0,0,60,60,z0+.85,z0+.97,roof)
        for sign in [-1,1]:
            x=sign*a
            solid('Tower','Tower.glass',ring(31.5,x,0,24),z0+.85,H-2.5,glass)
            solid('Tower','Drum.cap',ring(32,x,0,24),H-2.5,H-1.8,trim)
            solid('Roof','Drum.roof',ring(31.88,x,0,24),H-1.8,H,rim)
            solid('Roof','Inset',ring(30.6,x,0,24),H,H+.04,roof)
            solid('Roof','HalfDeck',arc(x,0,30,90 if sign>0 else -90,270 if sign>0 else 90,12),H+.04,H+.42,trim)
            fan(x+sign*10,6,H+.04)
            fan(x+sign*10,-1,H+.04)
            equipment(x-sign*8,-4,4,8,H+.42)
    else:
        site['size_m']=[244,122]
        R=252.6
        theta=degrees(asin(cfg['width']/2/R))
        ri=191.25
        cy=-cfg['depth']/2-ri*cos(radians(theta))
        cx=-28.35
        dy=cfg['depth']/2-32

        def line(r,x1,x2,n):
            xs=[x1+(x2-x1)*i/n for i in range(n+1)]
            return [(x,cy+sqrt(r*r-x*x)) for x in xs]

        def path(d,slot=False,tip=False):
            angle=theta-d*.26
            u,v=ri+d,R-d
            w=u*sin(radians(angle))
            t=v*sin(radians(angle))
            # Intersection of drum and outer arc
            rr=32-d
            distance=hypot(cx,dy-cy)
            axis=degrees(atan2(dy-cy,cx))
            delta=degrees(acos((v*v-distance**2-rr*rr)/(2*distance*rr)))
            bow=arc(cx,dy,rr,axis-delta,axis+delta,9)
            back=line(v,t,bow[0][0],10)[:-1]+bow+line(v,bow[-1][0],-t,5)[1:]
            front=line(u,-w,w,18)
            if slot:
                front=line(u,-w,-45,4)+arc(cx,dy,rr,-121,-59,6)+line(u,-11,w,10)
            if tip:
                front=front[:-2]+[(w-11,cy+sqrt(u*u-(w-11)**2)),(w-6,cy+sqrt(u*u-(w-6)**2)+1.8),(w-1,cy+sqrt(u*u-w*w)+6),(w+4,cy+sqrt(u*u-w*w)+13)]
            return front+back
        paint(1,-120,-59,120,59)
        site['paint'].append(dict(region=2,polygon=path(-4)))
        lawn(line(ri-6,-76,76,20)[::-1]+[(-76,-58),(76,-58)])
        for x in [cx,26]:
            paint(3,x-11,-60,x+11,-26)
            paint(4,x-8,-61,x+8,-17)
            entry(x,cy+sqrt((ri+6)**2-x*x)-1.38)
        for x in [-59,-48,-38,-18,-7,4,16,36,46,56]:
            pier(x,cy+sqrt((ri+1.5)**2-x*x),pitch*2)
        for x in [-52,-42,-28,-14,-4,7,18,29,40]:
            pier(x,cy+sqrt((R-1.6)**2-x*x) if abs(x-cx)>21 else dy+sqrt(31**2-(x-cx)**2),pitch*2)
        for i in range(N-1):
            z=i*pitch
            d=5.7 if i<2 else 0
            if i:solid('Facade','Arc.belt',path(d,i==7,4<=i<=7),z,z+1.23,trim)
            solid('Facade','Arc.glass',path(d+.5,i in (6,7),3<=i<=7),z+(1.23 if i else 0),z+pitch,glass)
        top=H-pitch
        solid('Roof','Arc.cap',path(0),top,top+1,trim)
        solid('Roof','Wing.roof',path(.64),top+1,top+1.22,roof)
        solid('Tower','Crown.glass',ring(31.5,cx,dy,32),top+1.22,H-2.6,glass)
        solid('Tower','Crown.cap',ring(32,cx,dy,32),H-2.6,H-1.98,trim)
        solid('Roof','Drum.roof',ring(31.92,cx,dy,32),H-1.98,H-1.22,rim)
        solid('Roof','Inset',ring(30.35,cx,dy,32),H-1.22,H-1.02,roof)
        for x in [cx-3.6,cx+3.6]:fan(x,dy+18,H-1.02)
        equipment(cx+10,dy-4,10,2,H-1.22-.01)
        for x,y,w,d in [(-79,-5,4,4),(-71,-5,4,4),(18,-3,4,5),(46,-1,5,5),(68,-10,15,15)]:
            equipment(x,y,w,d,top+1.22)
