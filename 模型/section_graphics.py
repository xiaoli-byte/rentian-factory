"""A3 共用绘图对象。横坐标是图面排版，标高画法及数据来自各专业。
输出可检索 PDF、带分层和布局的 DXF、同源 SVG。图框坐标以纸面 mm 计。
"""
from pathlib import Path
import math
import os
import html
import unicodedata

W, H = 420, 297
INK, DIM, RULE, BG = "152F45", "415D70", "C6D4DD", "F1F5F7"
BLUE, JADE, AMBER, RED = "1C62AE", "007666", "AD5205", "B93823"
WHITE = "FFFFFF"


def width(text, h, bold=False):
    """给字体替换留宽。中西文字号相同，英数题签按半角估算。"""
    return h * sum(1.02 if unicodedata.east_asian_width(ch) in "FW" else
                   (.34 if ch in " .,:，:il|" else .65) for ch in str(text))


class Page:
    def __init__(self, no, title, date, sub="", group="机电综合"):
        self.no, self.title, self.date = no, title, date
        self.ops = []
        self.layer = "图框"
        self.box(0,0,W,H,WHITE)
        self.box(13,11,3.2,14.5,JADE)
        self.t(20,14,group+"   /   稔田厂区   26 · 28 栋",3.05,JADE,b=True)
        self.t(19.7,22.4,title,6.25,INK,b=True,maxw=228)
        self.t(406,14,no,5.1,BLUE,'r',True)
        self.t(406,22,sub,3.15,DIM,'r',maxw=149)
        self.line(13,29,407,29,INK,.42)
        self.line(13,281,407,281,INK,.36)
        self.t(13,287,"深圳市开颜医疗器械有限公司    /    稔田厂区装修工程",2.9,DIM)
        self.t(208,287,"会审稿    ·    未经专业复核、签审不得施工或订货",3.05,RED,'c',True)
        self.t(407,287,str(date)+"    /    "+no,3,DIM,'r')
        self.layer="标注"

    def line(self,x,y,u,v,c=RULE,w=.24,dash=None):
        if dash:
            length=math.hypot(u-x,v-y)
            if length<1.e-6:
                return
            for n in range(math.ceil(length/(dash+1.4))):
                a=n*(dash+1.4)/length
                b=min(1.,a+dash/length)
                self.line(x+(u-x)*a,y+(v-y)*a,x+(u-x)*b,y+(v-y)*b,c,w)
        else:
            self.ops.append((self.layer,"l",(x,y,u,v,c,w)))

    def box(self,x,y,w,h,c,edge=None,sw=.22):
        if w > 0 and h > 0:
            if c:
                self.ops.append((self.layer,"f",(x,y,w,h,c)))
            if edge:
                a=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]
                for p,q in zip(a,a[1:]):
                    self.line(*p,*q,edge,sw)

    def t(self,x,y,s,h=3.05,c=INK,a="l",b=False,maxw=None):
        s=str(s)
        if maxw and width(s,h,b)>maxw:
            h=h*maxw/max(width(s,h,b),1e-6)
        self.ops.append((self.layer,"t",(x,y,s,h,c,a,b)))

    def label(self,x,y,code,text,w=200):
        self.t(x,y,code,3.2,JADE,b=True)
        self.t(x+11,y,text,3.95,INK,b=True,maxw=w-12)

    def dot(self,x,y,c,r=1.0):
        self.box(x-r,y-r,2*r,2*r,c)

    def svg(self):
        buf=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" role="img" aria-label="%s">' % html.escape(self.title)]
        for name,kind,val in self.ops:
            if kind=="f":
                buf.append('<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" fill="#%s"/>'%val)
            elif kind=="l":
                buf.append('<path d="M%.3f %.3fL%.3f %.3f" stroke="#%s" stroke-width="%.3f"/>'%val)
            else:
                x,y,s,h,c,a,b=val
                buf.append('<text x="%.3f" y="%.3f" font-size="%.3f" fill="#%s" text-anchor="%s" font-weight="%s">%s</text>' %
                           (x,y+.345*h,h,c,dict(l="start",c="middle",r="end")[a],600 if b else 400,html.escape(s)))
        return "".join(buf+["</svg>"])


def fonts():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for k,weight in (("RTText","Light"),("RTBold","Medium")):
        if k in pdfmetrics.getRegisteredFontNames():
            continue
        tests=[(os.getenv("RT_SECTION_BOLD" if k=="RTBold" else "RT_SECTION_FONT"),0),
               ("/System/Library/Fonts/STHeiti %s.ttc"%weight,1),
               ("C:/Windows/Fonts/msyhbd.ttc" if k=="RTBold" else "C:/Windows/Fonts/msyh.ttc",0),
               ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",0),("/System/Library/Fonts/Supplemental/Arial Unicode.ttf",0)]
        for path,n in tests:
            if path and Path(path).is_file():
                pdfmetrics.registerFont(TTFont(k,path,subfontIndex=n))
                break
        else:
            from reportlab.pdfbase.cidfonts import UnicodeCIDFont
            pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
            return ["STSong-Light"]*2
    return ["RTText","RTBold"]


def pdf(pages,target,title):
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.units import mm
    from reportlab.lib.colors import HexColor
    ff=fonts()
    c=Canvas(str(target),pagesize=(W*mm,H*mm),pageCompression=1)
    c.setTitle(title)
    c.setAuthor("稔田厂区装修工程 · 会审")
    for page in pages:
        c.bookmarkPage(page.no)
        c.addOutlineEntry(page.no+"  "+page.title,page.no)
        c.scale(mm,mm)
        for layer,kind,v in page.ops:
            if kind=="l":
                x,y,u,t,rgb,w=v
                c.setStrokeColor(HexColor("#"+rgb))
                c.setLineWidth(w)
                c.line(x,H-y,u,H-t)
            elif kind=="f":
                x,y,w,h,rgb=v
                c.setFillColor(HexColor("#"+rgb))
                c.rect(x,H-y-h,w,h,fill=1,stroke=0)
            else:
                x,y,s,h,rgb,a,b=v
                c.setFillColor(HexColor("#"+rgb))
                c.setFont(ff[int(b)],h)
                draw={"l":c.drawString,"r":c.drawRightString,"c":c.drawCentredString}[a]
                draw(x,H-y-.345*h,s)
        c.showPage()
    c.save()


def cad(pages,target):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment as A
    from ezdxf import zoom
    doc=ezdxf.new("R2010", setup=False)
    doc.units=4
    doc.styles.new("RT_CN",dxfattribs={"font":"simhei.ttf"})
    msp=doc.modelspace()
    align={"l":A.MIDDLE_LEFT,"r":A.MIDDLE_RIGHT,"c":A.MIDDLE_CENTER}
    for n,page in enumerate(pages):
        bx,by=(n%2)*440,-(n//2)*315
        for name,kind,v in page.ops:
            layer="复核-"+name
            if layer not in doc.layers:
                doc.layers.add(layer)
            def att(rgb):
                return {"layer":layer,"true_color":int(rgb,16)}
            if kind=="l":
                x,y,u,t,rgb,w=v
                msp.add_line((bx+x,by+H-y),(bx+u,by+H-t),dxfattribs=dict(att(rgb),lineweight=min([13,18,20,25,30,35,40,50,60,70,80,90,100],key=lambda l:abs(l-w*100))))
            elif kind=="f":
                x,y,w,h,rgb=v
                x,y=bx+x,by+H-y-h
                msp.add_solid([(x,y),(x+w,y),(x,y+h),(x+w,y+h)],dxfattribs=att(rgb))
            else:
                x,y,s,h,rgb,a,b=v
                msp.add_text(s,dxfattribs=dict(att(rgb),height=h*.89,style="RT_CN",width=.94)).set_placement((bx+x,by+H-y),align=align[a])
        layout=doc.layouts.new(page.no)
        layout.page_setup(size=(W,H),margins=(0,0,0,0),units="mm")
        layout.add_viewport(center=(W/2,H/2),size=(W,H),view_center_point=(bx+W/2,by+H/2),view_height=H,status=2)
    doc.layouts.delete("Layout1")
    zoom.extents(msp)
    auditor=doc.audit()
    if auditor.errors:
        raise ValueError(auditor.errors[:3])
    doc.saveas(target)
