"""Reusable architectural geometry in meters; no Blender dependency.
Facade local coordinates: horizontal u, outward depth, vertical z.
Geometry batches are grouped by material. Open surfaces require an opaque core.
"""
class Architecture:
    def __init__(self,width,depth,groups):
        if min(width,depth)<=0:
            raise ValueError("invalid building envelope")
        self.w,self.d,self.groups=width,depth,groups

    def poly(self,group, verts, faces):
        v, f = self.groups.setdefault(group, ([], []))
        start = len(v)
        v.extend(verts)
        f.extend(tuple(start+i for i in face) for face in faces)

    FACES = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

    def taper(self,group, x, y, z, w, d, top_w, top_d, h):
        a = [(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)]
        b = [(x-top_w/2,y-top_d/2,z+h),(x+top_w/2,y-top_d/2,z+h),(x+top_w/2,y+top_d/2,z+h),(x-top_w/2,y+top_d/2,z+h)]
        self.poly(group,a+b,self.FACES)

    def box(self,group,x,y,z,w,d,h):
        self.taper(group,x,y,z-h/2,w,d,w,d,h)

    def facade_box(self,group, side, u, z, width, height, depth, offset):
        # Four outward-facing planes; local horizontal coordinate u.
        if side < 2:
            sign = -1 if side == 0 else 1
            self.box(group,u*sign,sign*(self.d/2+offset),z,width,depth,height)
        else:
            sign = -1 if side == 2 else 1
            self.box(group,sign*(self.w/2+offset),-u*sign,z,depth,width,height)

    def face_point(self,side,u,depth,z):
        if side==0: return (-u,-self.d/2-depth,z)
        if side==1: return (u,self.d/2+depth,z)
        if side==2: return (-self.w/2-depth,u,z)
        return (self.w/2+depth,-u,z)

    def profile_prism(self,group,side,points,back,front):
        # CCW in (u,z); the local (u,depth,z) basis is right handed.
        n=len(points)
        verts=[self.face_point(side,u,dep,z) for dep in (back,front) for u,z in points]
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.poly(group,verts,faces)

    def arch_head(self,u,z,r,rise,steps=6):
        return [(u+r*(1-2*i/steps),z+rise*(1-abs(1-2*i/steps))**0.72) for i in range(steps+1)]

    def arch_ring(self,side,inner,outer):
        n=len(inner)
        verts=[self.face_point(side,u,depth,z) for depth in (-0.58,0.13) for u,z in inner+outer]
        faces=[]
        for i in range(n-1):
            a,b,c,d=i,i+1,n+i,n+i+1
            faces.extend([(a,b,d,c),(2*n+b,2*n+a,2*n+c,2*n+d),
                          (b,a,2*n+a,2*n+b),(c,d,2*n+d,2*n+c)])
        faces.extend([(0,n,3*n,2*n),(n-1,3*n-1,4*n-1,2*n-1)])
        self.poly("Stone",verts,faces)

    def lancet(self,side,u,bottom,width,spring,rise,glass):
        if min(width,spring,rise)<=0:
            raise ValueError("invalid window dimensions")
        r=width/2
        z=bottom+spring
        head=self.arch_head(u,z,r,rise)
        outline=[(u-r,bottom),(u+r,bottom)]+head
        self.poly(glass,[self.face_point(side,x,-0.59,y) for x,y in outline],[tuple(reversed(range(len(outline))))])
        for sign in (-1,1):
            self.facade_box("Stone",side,u+sign*(r+0.105),bottom+spring/2,0.21,spring,0.77,-0.255)
        outer=self.arch_head(u,z,r+0.21,rise+0.24)
        self.arch_ring(side,head,outer)
        self.facade_box("Stone",side,u,bottom-0.13,width+0.55,0.24,0.8,-0.15)
        self.facade_box("Metal",side,u,bottom+spring/2,0.055,spring,0.10,-0.53)
        self.facade_box("Metal",side,u,bottom+spring*0.52,width-0.10,0.065,0.09,-0.53)
        # Opaque masonry above the pointed opening, within its rectangular bay.
        top=z+rise+0.26
        self.profile_prism("Masonry",side,list(reversed(outer))+[(outer[0][0],top),(outer[-1][0],top)],-0.9,0.0)

    def shell_row(self,side,low,high,openings):
        half=(self.w if side<2 else self.d)/2
        edge=-half+0.44
        for u,bottom,width,spring,rise,glass in openings:
            if bottom<low or bottom+spring+rise+0.26>high+1e-8 or abs(u)+width/2+0.21>half-0.44:
                raise ValueError("opening outside facade bay")
        for left,right in zip(openings,openings[1:]):
            if left[0]+left[2]/2+0.21>right[0]-right[2]/2-0.21:
                raise ValueError("overlapping or unordered openings")
        for u,bottom,width,spring,rise,glass in openings:
            r=width/2+0.21
            left,right=u-r,u+r
            if left>edge:
                self.facade_box("Masonry",side,(edge+left)/2,(low+high)/2,left-edge,high-low,0.9,-0.45)
            if bottom>low:
                self.facade_box("Masonry",side,u,(low+bottom)/2,2*r,bottom-low,0.9,-0.45)
            top=bottom+spring+rise+0.26
            if high>top:
                self.facade_box("Masonry",side,u,(top+high)/2,2*r,high-top,0.9,-0.45)
            self.lancet(side,u,bottom,width,spring,rise,glass)
            edge=right
        right=half-0.44
        if right>edge:
            self.facade_box("Masonry",side,(edge+right)/2,(low+high)/2,right-edge,high-low,0.9,-0.45)

