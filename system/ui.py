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

    def show(self,edition,title,detail,rows,code=''):
        self.rect(0,0,1280,800,'eef3f6')
        self.rect(0,0,1280,90,'12273b')
        self.rect(54,29,6,32,'45cdb5')
        self.text(80,55,'IRUYO   /   SEED    0.2     •     '+edition.upper(),22,'ffffff',True)
        self.text(1010,54,'F4   系統維護',19,'77dccd')
        self.text(58,165,title,36,'112d40',True)
        self.text(60,213,detail[:59],18,'386275')
        self.rect(56,252,1168,436,'ffffff')
        for n,line in enumerate(rows[:14]):
            self.text(82,289+n*28,line[:108],16,'087969' if line.startswith('+') else 'ab4741' if line.startswith('-') else '163a51')
        if code:
            self.text(82,459,code,40,'037b68',True)
            for y,row in enumerate(Path('/system/device.qr').read_text().splitlines()):
                for x,pixel in enumerate(row):
                    if pixel=='1':self.rect(840+x*8,300+y*8,8,8,'000000')
        self.text(58,751,'F1   返回現版           Esc   取消           F10   關機',18,'41596b')
        self.img.flush()
        os.lseek(self.fd,0,0)
        data=self.img.get_data()
        pitch=self.img.get_stride()
        if self.stride==pitch:os.write(self.fd,data)
        else:
            for i in range(self.img.get_height()):
                os.lseek(self.fd,i*self.stride,0)
                os.write(self.fd,data[i*pitch:(i+1)*pitch])
    def banner(self):
        self.rect(740,0,540,52,'045f58')
        self.text(766,35,'試跑中     /     F9  備份並套用       Esc  放棄試跑',19,'ffffff',True)
        self.img.flush()
        pitch=self.img.get_stride()
        size=self.stride*self.img.get_height()
        os.lseek(self.fd,0,0)
        buf=bytearray(os.read(self.fd,size))
        if len(buf)!=size:return
        for i in range(round(self.img.get_height()*52/800)):
            start=round(self.img.get_width()*740/1280)*4
            buf[i*self.stride+start:i*self.stride+pitch]=self.img.get_data()[i*pitch+start:(i+1)*pitch]
        os.lseek(self.fd,0,0)
        os.write(self.fd,buf)
