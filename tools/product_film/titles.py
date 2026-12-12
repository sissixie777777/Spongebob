"""Optical titles, drawn from live font outlines at delivery resolution."""
from functools import lru_cache
from math import pi,sin,cos,exp
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from camera import ease,ease_out


CREAM=(255,248,227)
GOLD=(255,194,55)
MINT=(97,238,218)
INK=(12,46,55)
JADE=(0,107,108)
FONTS=Path("C:/Windows/Fonts")


@lru_cache(maxsize=64)
def face(name,size,weight):
    family={"cn":"NotoSansSC-VF.ttf","display":"seguibl.ttf","digit":"segoeuib.ttf",
            "roman":"seguisb.ttf","light":"segoeui.ttf"}[name]
    f=ImageFont.truetype(str(FONTS/family),size)
    if name=="cn":
        f.set_variation_by_axes([weight])
    return f


def ink(color,opacity):
    return (*color,max(0,min(255,round(255*opacity))))


class Card:
    def __init__(self,t,width,height):
        self.t=t
        self.s=height/1080
        self.im=Image.new("RGBA",(width,height))
        self.d=ImageDraw.Draw(self.im)

    def line(self,pts,color,opacity,width=2):
        s=self.s
        self.d.line([(round(s*x),round(s*y)) for x,y in pts],fill=ink(color,opacity),
                    width=max(1,round(s*width)),joint="curve")

    def disc(self,x,y,r,color,opacity):
        s=self.s
        self.d.ellipse(((x-r)*s,(y-r)*s,(x+r)*s,(y+r)*s),fill=ink(color,opacity))

    def words(self,x,base,txt,size,start,stop,color=CREAM,name="cn",weight=800,
              space=0,align="left",stagger=.042,rise=56):
        t=self.t
        if t<start or t>stop:
            return
        s=self.s
        f=face(name,round(size*s),weight)
        widths=[f.getlength(c)+space*s for c in txt]
        pos=x*s
        if align=="center":
            pos-=(sum(widths)-space*s)/2
        elif align=="right":
            pos-=sum(widths)-space*s
        leave=ease(t,stop-.30,stop)
        for i,(c,w) in enumerate(zip(txt,widths)):
            dt=t-start-i*stagger
            up=ease_out(dt,0,.592)
            if up>0:
                y=base+rise*(1-up)-23*leave
                alpha=ease(dt,.017,.301)*(1-leave)
                self.d.text((round(pos),round(y*s)),c,font=f,anchor="ls",fill=ink(color,alpha))
            pos+=w

    def wordmark(self,start,stop,last=False):
        x=143
        self.words(x-8,468,"Drowsy",198,start,stop,CREAM,"display",space=-6.4,rise=98)
        self.words(x-8,656,"Sponge",198,start+.145,stop,GOLD,"display",space=-6.8,rise=102)
        caption="空气变了，看它的眼睛。" if last else "会犯困的空气提醒器"
        self.words(x+7,786,caption,48 if last else 51,start+.629,stop,CREAM,weight=570,space=3)
        if last:
            self.words(x+7,981,"产品概念动画   /   交互时间已压缩",25,start+.9,stop,
                       (175,206,206),weight=430,space=2,stagger=.012,rise=12)

    def measure(self):
        t=self.t
        self.words(1152,442,"MQ135",73,8.2,11.9,MINT,"digit",space=2)
        self.words(1148,590,"感知空气变化",96,8.42,11.91,weight=790,space=-4)
        self.words(1154,684,"每秒采样 10 次",48,8.87,11.89,weight=480,space=1)
        # The 10 illuminated sampling points repeat once per second.
        alpha=ease(t,8.61,9.2)*ease(t,11.88,11.51)
        for i in range(10):
            x=1163+i*56
            f=(t-i*.10)%1
            h=6+41*exp(-((f-.14)*8)**2)
            self.line([(x,762-h/2),(x,762+h/2)],MINT,alpha*(1-.84*f),5)

    def assembly(self):
        self.words(132,197,"三档机械眼睑",73,12.47,15.57,weight=730,space=-2)
        self.words(134,274,"睁眼   /   半闭   /   闭眼",39,12.83,15.55,MINT,weight=550,space=1,stagger=.02)
        self.words(1761,967,"内部结构示意",27,12.77,15.5,(188,221,219),
                   weight=420,align="right",space=3,stagger=.02)

    def drowsy(self):
        self.words(126,492,"空气变闷",96,16.25,19.89,weight=740,space=-4)
        self.words(126,633,"眼皮渐沉",96,17.24,19.9,GOLD,weight=790,space=-4)

    def clock(self):
        t=self.t
        reveal=ease(t,20.12,20.56)*ease(t,23.95,23.63)
        f=ease(t,20.23,22.98)
        x,y=1392,513
        # Minute scale builds around the count, then holds at the threshold.
        for i in range(60):
            a=(i/60)*2*pi
            r=311 if i%5==0 else 296
            active=i<60*f
            self.line([(x+281*sin(a),y-281*cos(a)),(x+r*sin(a),y-r*cos(a))],
                      GOLD if active else CREAM,reveal*(1 if active else .31),5 if i%5==0 else 3)
        self.words(x,403,"持续异常",46,20.08,23.97,CREAM,weight=560,align="center",space=9,stagger=.02,rise=20)
        self.words(x-3,602,f"{round(30*f):02}",228,20.12,23.96,GOLD,"digit",
                   align="center",space=-7,stagger=0,rise=23)
        self.words(x,692,"分钟",44,20.25,23.96,CREAM,weight=580,align="center",space=6,rise=23)
        self.words(x,907,"时间压缩演示",28,20.49,23.9,(235,209,188),weight=450,
                   align="center",space=3,stagger=.025,rise=18)

    def alert(self):
        t=self.t
        self.words(353,501,"眨眼一次",67,24.09,27.68,CREAM,weight=730,space=-2,align="center")
        self.words(1567,501,"振动三下",67,24.18,27.68,CREAM,weight=730,space=-2,align="center")
        a=ease(t,24.18,24.52)*ease(t,27.68,27.38)
        for i in range(3):
            dt=t-24.25-i
            u=ease(dt,0,.087)*ease(dt,.53,.32)
            x=1485+i*82
            for k in range(-2,3):
                size=3+(1-abs(k)/3)*(9+u*(26+19*sin(43*dt-1.6*k)))
                self.line([(x+k*10,583-size),(x+k*10,583+size)],GOLD,
                          a*(1 if dt>0 else .28),5)
        self.words(353,596,"提醒你开窗",37,24.68,27.69,GOLD,weight=600,align="center",space=5)
        self.words(960,989,"若持续异常，每 10 分钟再次提醒",32,25.15,27.72,
                   CREAM,weight=510,space=1,align="center",stagger=.017,rise=25)

    def day(self):
        self.words(1412,486,"开窗",104,28.52,31.92,INK,weight=780,space=-5)
        self.words(1410,627,"透透气",107,29.03,31.92,JADE,weight=810,space=-5)
        self.words(157,478,"空气好转",100,32.16,35.94,INK,weight=755,space=-5)
        self.words(155,624,"它又醒了",100,32.84,35.94,JADE,weight=805,space=-5)


def overlay(t,width,height):
    c=Card(t,width,height)
    if 4<=t<8:
        c.wordmark(4.79,7.83)
    elif 8<=t<12:
        c.measure()
    elif 12<=t<16:
        c.assembly()
    elif 16<=t<20:
        c.drowsy()
    elif 20<=t<24:
        c.clock()
    elif 24<=t<28:
        c.alert()
    elif 28<=t<36:
        c.day()
    elif t>=36:
        c.wordmark(36.035,40.23,True)
    return c.im.tobytes()
