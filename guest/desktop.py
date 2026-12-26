"""Editable main window. Virtual canvas 1280x800, colors are six hex digits."""
import cairo,os
from pathlib import Path

class Screen:
    def __init__(self):
        w,h=map(int,Path('/sys/class/graphics/fb0/virtual_size').read_text().split(','))
        self.fd=os.open('/dev/fb0',os.O_RDWR)
        self.stride=int(Path('/sys/class/graphics/fb0/stride').read_text())
        self.img=cairo.ImageSurface(cairo.FORMAT_RGB24,w,h)
        self.c=cairo.Context(self.img)
        self.c.scale(w/1280,h/800)

    def color(self,col):
        self.c.set_source_rgb(*(int(col[i:i+2],16)/255 for i in (0,2,4)))

    def rect(self,x,y,w,h,col):
        self.color(col)
        self.c.rectangle(x,y,w,h)
        self.c.fill()

    def text(self,x,y,s,size=18,col='192733',bold=False):
        self.c.select_font_face('Noto Sans CJK TC',0,int(bold))
        self.c.set_font_size(size)
        self.color(col)
        self.c.move_to(x,y)
        self.c.show_text(str(s))

    def button(self,x,y,w,label,action):
        self.rect(x,y,w,48,'dce9f9')
        self.text(x+18,y+31,label,17,'164879',True)
        self.hits.append((x,y,w,action))

    def click(self,x,y):
        for a,b,w,action in self.hits:
            if a<=x<a+w and b<=y<b+48:return action

    def content(self,view,s):
        self.rect(0,0,1280,800,'f6f8fb')
        self.rect(0,0,1280,94,'192733')
        self.text(58,62,'Codex OS   /   IRUYO Seed',27,'ffffff',True)
        self.text(62,188,'系統狀態' if view=='status' else '主視窗',34,'192733',True)
        self.text(62,257,'Linux   '+s['kernel'])
        if view=='status':
            self.text(62,320,'運行秒數  '+str(s['seconds']))
        self.text(62,600,'F4    系統維護    /    開發、試跑與還原',19,'087f78',True)
        self.button(60,686,168,'首頁   F1','home')
        self.button(248,686,168,'系統狀態   F2','status')
        self.button(1050,686,168,'關機   F10','off')

    def render(self,view,s,mx,my):
        self.hits=[]
        self.content(view,s)
        self.rect(mx,my,5,15,'228cca')
        self.rect(mx,my,12,5,'228cca')
        self.img.flush()
        os.lseek(self.fd,0,0)
        data=self.img.get_data()
        pitch=self.img.get_stride()
        if self.stride==pitch:os.write(self.fd,data)
        else:
            for i in range(self.img.get_height()):
                os.lseek(self.fd,i*self.stride,0)
                os.write(self.fd,data[i*pitch:(i+1)*pitch])
