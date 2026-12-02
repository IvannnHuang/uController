"""Small software-rendered 3D concept scene using Tk's Canvas."""
import math
import tkinter as tk
from .model import rotate_vector


class PaddleScene(tk.Canvas):
    # Approximate 40 x 20 x 1.7 cm concept geometry; IMU assumed at model origin.
    OUTLINE=((-0.075,-.07),(-.10,-.035),(-.10,.145),(-.065,.185),
             (.065,.185),(.10,.145),(.10,-.035),(.075,-.07),
             (.018,-.095),(.018,-.215),(-.018,-.215),(-.018,-.095))

    def __init__(self,parent,**kwargs):
        super().__init__(parent,**kwargs)
        self.home()
        self._drag=None
        self.bind("<ButtonPress-1>",self.start_drag)
        self.bind("<B1-Motion>",self.drag)
        self.bind("<ButtonRelease-1>",lambda e:setattr(self,"_drag",None))
        self.bind("<MouseWheel>",self.zoom)
        self.bind("<Button-4>",lambda e:self.zoom(e,1))
        self.bind("<Button-5>",lambda e:self.zoom(e,-1))

    def home(self):
        self.yaw=math.radians(-22)
        self.elevation=math.radians(38)
        self.distance=1.25

    def start_drag(self,event):
        self._drag=(event.x,event.y)

    def drag(self,event):
        if self._drag:
            x,y=self._drag
            self.yaw+=(event.x-x)*.008
            self.elevation=max(math.radians(-75),min(math.radians(85),self.elevation+(event.y-y)*.008))
            self._drag=(event.x,event.y)

    def zoom(self,event,direction=None):
        direction=direction if direction is not None else (1 if event.delta>0 else -1)
        self.distance=max(.45,min(8,self.distance*(.9 if direction>0 else 1.1)))

    def camera(self):
        c,s=math.cos(self.yaw),math.sin(self.yaw)
        ce,se=math.cos(self.elevation),math.sin(self.elevation)
        return ((c,s,0),(-s*se,c*se,ce),(s*ce,-c*ce,se))

    def project(self,point):
        width,height=self.winfo_width(),self.winfo_height()
        right,up,out=self.camera()
        dot=lambda axis:sum(a*b for a,b in zip(point,axis))
        depth=dot(out)
        distance=self.distance-depth
        if distance < .06:
            return None
        focal=min(width,height)*1.7
        return (width*.5+focal*dot(right)/distance,
                height*.50-focal*dot(up)/distance,depth)

    def line(self,a,b,**kwargs):
        a,b=self.project(a),self.project(b)
        if a is not None and b is not None:
            self.create_line(a[0],a[1],b[0],b[1],**kwargs)

    def draw(self,q,position,trail,message,experimental=False,position_label=None):
        self.delete("all")
        width,height=self.winfo_width(),self.winfo_height()
        if width<10 or height<10:
            return
        floor=-.25
        for step in range(-6,7):
            v=step*.1
            color="#2a3b50" if step==0 else "#1d2b3d"
            self.line((-.6,v,floor),(.6,v,floor),fill=color)
            self.line((v,-.6,floor),(v,.6,floor),fill=color)
        origin=(0,0,floor)
        for endpoint,color,label in (((.32,0,floor),"#49dfbf","X"),
                                     ((0,.32,floor),"#68aaff","Y"),
                                     ((0,0,floor+.32),"#ffb76c","Z")):
            self.line(origin,endpoint,fill=color,width=2,arrow="last")
            point=self.project(endpoint)
            if point:
                self.create_text(point[0]+10,point[1]-5,text=label,fill=color,font=("Segoe UI",10,"bold"))
        # Ground projection and trail show translation, independent of orientation.
        px,py,pz=position
        shadow=[]
        for i in range(24):
            angle=2*math.pi*i/24
            point=self.project((px+.10*math.cos(angle),py+.065*math.sin(angle),floor))
            if point:shadow.extend(point[:2])
        if len(shadow)>=6:
            self.create_polygon(*shadow,fill="#0b1523",outline="#233449")
        self.line(position,(px,py,floor),fill="#52647c",dash=(3,4))
        previous=None
        for sample in trail:
            point=self.project(sample)
            if point is not None and previous is not None:
                self.create_line(*previous[:2],*point[:2],fill="#f6ba6f" if experimental else "#49dfbf",width=2)
            previous=point
        if trail:
            start=self.project(trail[0])
            if start:self.create_oval(start[0]-4,start[1]-4,start[0]+4,start[1]+4,fill="#dce9f6",outline="")
        def world(x,y,z):
            rotated=rotate_vector(q,(x,y,z))
            return tuple(a+b for a,b in zip(rotated,position))
        front=[world(x,y,.0085) for x,y in self.OUTLINE]
        back=[world(x,y,-.0085) for x,y in self.OUTLINE]
        faces=[(front,"#238773","#6ff0c8"),(back,"#bc8447","#eec28b")]
        for i in range(len(front)):
            j=(i+1)%len(front)
            wood=max(self.OUTLINE[i][1],self.OUTLINE[j][1])<-.075
            faces.append(([front[i],back[i],back[j],front[j]],"#795a43" if wood else "#314c58","#527280"))
        projected=[]
        for vertices,color,edge in faces:
            points=[self.project(p) for p in vertices]
            if all(p is not None for p in points):
                projected.append((sum(p[2] for p in points)/len(points),points,color,edge))
        for _,points,color,edge in sorted(projected,key=lambda item:item[0]):
            self.create_polygon(*[v for point in points for v in point[:2]],fill=color,outline=edge,width=2)
        normal=rotate_vector(q,(0,0,1))
        outward=self.camera()[2]
        if sum(a*b for a,b in zip(normal,outward))>0:
            for y in (-.035,.0,.035,.07,.105,.14):
                self.line(world(-.075,y,.009),world(.075,y,.009),fill="#53b39b")
        self.create_text(12,14,anchor="w",text=message,fill="#ffbf77" if experimental else "#74dfc3",font=("Segoe UI",10,"bold"))
        self.create_text(12,35,anchor="w",text=position_label or "Estimate: X {:+.1f}   Y {:+.1f}   Z {:+.1f} cm".format(*(v*100 for v in position)),fill="#dde9f7",font=("Segoe UI",10))
        self.create_text(12,height-13,anchor="w",text="Drag: orbit  /  Wheel: zoom  /  Grid: 10 cm  /  Approximate paddle",fill="#91a5bf",font=("Segoe UI",9))
