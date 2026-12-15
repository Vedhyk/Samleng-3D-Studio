"""One-based shot blocking and gait for the accelerated reconstruction."""
from math import pi,cos,sin,acos,atan2,hypot
from lookdev import product_camera
from school_feet import arc,gait

def ramp(f,a,b):
    return min(1,max(0,(f-a)/(b-a)))

def smooth(f,a,b):
    p=ramp(f,a,b)
    return p*p*(3-2*p)

def sprint(cast,f,x):
    kid,legs=cast
    if f<1741:
        kid.location.z=-50
        return
    phase=(f-1741)/22
    height=.69+.054*(1-cos(4*pi*phase))
    kid.location=(x,-2.78,height-.769)
    for i,(arm,hip,knee,shoe) in enumerate(legs):
        t=(phase+i*.5)%1
        arm.rotation_euler.y=.89*cos(2*pi*t)
        if t<.4:
            dx=.224-1.12*t
            dz=height-.07
        else:
            u=(t-.4)/.6
            dx=-.224+.448*smooth(u,0,1)
            dz=height-.07-.24*sin(pi*u)
        bend=acos(min(1,hypot(dx,dz)/.68))
        hip.rotation_euler.y=-atan2(dx,dz)-bend
        knee.rotation_euler.y=2*bend
        shoe.rotation_euler.y=-hip.rotation_euler.y-2*bend

def pose(s,r,f,e):
    if f<=120:
        q=1+(f-e['stride'])/24
    elif f<961:
        q=0
    elif f<=e['plant']:
        q=ramp(f,1016,e['plant'])
    elif f<=e['swap']:
        q=1+ramp(f,1151,e['swap'])
    elif f<=1410:
        q=2+max(0,f-e['swap'])/25
    elif f<=1590:
        q=9.12+46.88*ramp(f,1411,1590)
    elif f<=1740:
        q=56+8*smooth(f,1591,e['arrival'])
    else:
        q=(f-1741)/14
    r['curb'].location.z=.85 if 121<=f<=780 else -60
    for i,vehicle in enumerate(r['traffic']):
        sign=1 if i%2 else -1
        vehicle.location=(27+sign*((.31*f+i*29)%174-87),-19-sign*3.5,0)
        vehicle.rotation_euler.z=0 if sign>0 else pi
    gait(r['school'],r['feet'],q)
    x,y,a=arc(q)
    def local(v):
        i,j,z=v
        return x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a),z
    def shot(eye,aim,width):
        product_camera(s,local(eye),local(aim),width)
    r['truck'].location=(-16+15*smooth(f,451,e['truck']),-4.95,0 if 451<=f<=600 else -60)
    guide,mark=r['guide']
    guide.location.z=0 if 601<=f<=780 or 1411<=f<=1740 else -60
    mx,my,ma=arc(64*smooth(f,e['trace'],766))
    mark.location=(mx+2*sin(ma),my-2*cos(ma),.12 if 601<=f<=780 else -60)
    mark.rotation_euler.z=ma
    # Accelerated closing gag with a fixed stride in world space.
    pupil_x=-1.86+(f-1741)*1.12/22
    sprint(r['cast'],f,pupil_x)
    if f<=120:
        t=smooth(f,24,120)
        shot((4+t*16,-18-21*t,2.6+t*14),(0,0,4.98+4*t),10.3+20*t)
    elif f<=300:
        t=smooth(f,121,300)
        shot((-37+35*t,-48+8*t,35+53*t),(0,10+4*t,7),47+15*t)
    elif f<=450:
        t=smooth(f,301,450)
        shot((-8+14*t,-25,5+17*t),(0,0,7+9*t),15+5*t)
    elif f<=600:
        t=smooth(f,451,600)
        shot((6+13*t,-26-14*t,6+15*t),(-6+6*t,-2,5+2*t),28+17*t)
    elif f<=780 or 1411<=f<=1590:
        t=smooth(f,601,673) if f<800 else 1
        product_camera(s,(23*t,-14+33*t,95+50*t),(23*t,19,0),55+56*t)
        s.camera.rotation_euler.z=-pi*.5*t
    elif f<=960:
        t=smooth(f,781,960)
        shot((-17+16*t,-6.9+1.9*t,1.13),(-6+6*t,.44,1.31),14-8*t)
    elif f<=1110:
        t=smooth(f,961,1016)
        product_camera(s,(1.6-.8*t,-6,1.39-.57*t),(.04,.45,1.08-.26*t),5.82-1.62*t)
    elif f<=1260:
        t=smooth(f,1111,1151)
        product_camera(s,(.53+.68*t,-6,.82),(1.26+.32*t,.45,.82),4.84-.76*t)
    elif f<=1410:
        t=smooth(f,1261,1410)
        shot((1,-16,2.36),(0,0,3.77),8+4*t)
    elif f<=1740:
        t=smooth(f,1591,1740)
        shot((54-25*t,-48,77-t*44),(0,12,8),59-12*t)
    else:
        t=smooth(f,1741,1920)
        product_camera(s,(pupil_x+2,-12,1.89),(pupil_x+1.6,-1.3,2.18+t*.54),6.45+3*t)
