"""各层高度堆叠图，配套管综。按每层完成面归零，横向分系统和分区，另列真实重叠坐标。
运行 python height_stack.py --out <目录>。纸面 mm，剖面的纵轴以刻度为准，不能测图开料。
"""
import argparse
import math
from pathlib import Path

import make_mep_coord as mc
import ceiling_layout as cl
import injection_air as ia
from height_table import (CLEAN_KEYS, CLEAN_MM, CLEAN_TOP, TRACK_HALF, TRACK_FLOOR,
                          WC_MM, OFFICE_MM, GRID_DEPTH, track_z, STATIC_TOTE, DESIGN_TOTE_H)
from section_graphics import Page, pdf, cad, INK, DIM, RULE, BG, BLUE, JADE, AMBER, RED, WHITE

TEAL, TRAY, WATER, WASTE, RAIL, SHADE = "007C73","B85309","BA2868","7255A4","293C53","E6F4F2"
TAN = "FFF1DC"
KEYS = mc.ORDER
NAMES = ["注塑及供料","车缝及裁切","组装及包装","智能仓储","组装及包装","试产及办公"]
CLEAN = CLEAN_KEYS
COLORS = {"风管":TEAL,"桥架":TRAY,"冷媒":WATER,"水管":WATER}
KIND = ["风管","桥架","给水及冷媒","上层排水"]
PALETTE = [TEAL,TRAY,WATER,WASTE]
LAY = ["通风","电力","给水冷媒","排水"]


def cnum(it):
    if it["kind"].startswith("排水"):
        return 3
    return {"风管":0,"桥架":1}.get(it["grp"],2)


def group(items):
    return [[a for a in items if cnum(a)==i] for i in range(len(KIND))]


def spans(items):
    out=[]
    for a,b in sorted((i["under"],i["top"]) for i in items):
        if out and a<=out[-1][1]:
            out[-1]=(out[-1][0],max(b,out[-1][1]))
        else:
            out.append((a,b))
    return out


def beams(s):
    return (s["b_low"],s["b_high"]) if s['deep']=="主梁" else (s["b_high"],s["b_low"])


def zone_ceiling(s):
    return min((v[0] for v in s["ceil"].values()),default=None)


def zone_name(k,z):
    if z=="卫浴吊顶":
        return "卫浴吊顶"
    if z=="吊顶区":
        return "洁净吊顶" if k in CLEAN else "局部吊顶"
    return {"不吊顶区":"明装区","行车上方":"行车上方","货架上方":"高架上方"}[z]


def rail_stats(items,k):
    from shapely.geometry import LineString
    g=cl.track(k)
    if g.is_empty:
        return None
    band=g.buffer(TRACK_HALF)
    pts=[i for i in items if LineString(i["pts"]).buffer(i["w"]/2,cap_style=2,join_style=2).intersects(band)]
    return min(pts,key=lambda i:i["under"]) if pts else None


def critical(d,k):
    crosses=d["res"][k]["cross"]
    return min(crosses,key=lambda q:(q["headroom"],q["clear_gap"]-mc._gap(q["a"],q["b"])))


def sort_rows(d,k):
    qs=d["res"][k]["cross"]
    q=critical(d,k)
    picks=[q]
    for test in (lambda e:e["b"]["grp"]=="桥架",lambda e:e["zt"]=="吊顶区",
                 lambda e:e["a"]["grp"]=="风管",lambda e:e["b"]["grp"]=="风管",lambda e:True):
        arr=[z for z in qs if test(z) and z not in picks and all(v.get("g")!=z.get("g") for v in picks)]
        if arr:
            picks.append(min(arr,key=lambda e:(e["clear_gap"]-mc._gap(e["a"],e["b"]),e["headroom"])))
        if len(picks)==4:
            break
    return picks


def summary(d):
    p=Page("GD-00","六层高度堆叠总览",mc.DATE,"各层独立归零    /    标高与净距  mm    /    竖向同刻度","高度协调")
    p.label(13,36.8,"01","先对照各层梁底，再看管线占用高度")
    p.t(406,37,"整层标高汇总，横向不表示位置。逐点检查见 GD-15 和三维模型。",3,DIM,'r')
    x0,w=34.5,62
    Y=lambda h:188-h*.021
    for h in range(0,5501,500):
        y=Y(h)
        p.line(29,y,406,y,INK if h==0 else RULE,.32 if h%1000==0 else .14)
        p.t(26.2,y,"±0" if h==0 else h,2.86 if h%1000==0 else 2.45,DIM,'r',h%1000==0)
    p.t(26,61,"H / mm",2.7,DIM,"r",True)
    for i,k in enumerate(KEYS):
        x=x0+i*w
        s=d["space"][k]
        q=critical(d,k)
        main,sec=beams(s)
        p.layer="结构"
        p.box(x,44,w-3,18,INK if i<3 else "1E5361")
        p.t(x+3,49.9,k,4.75,WHITE,b=True)
        p.t(x+w-6,50,"GD-0%d"%(i+1),2.8,"CADFE9","r")
        p.t(x+3,57,NAMES[i],3.25,WHITE)
        p.box(x,Y(s["H"]),w-3,Y(s["slab"])-Y(s["H"]),"A1B0BF")
        p.line(x,Y(s["H"]),x+w-3,Y(s["H"]),INK,.5)
        p.box(x+14,Y(s["H"])-5.8,31,4.6,WHITE)
        p.t(x+(w-3)/2,Y(s["H"])-3.6,"层高  %d"%s["H"],3.14,INK,'c',True)
        for left,z in ((True,main),(False,sec)):
            a=x if left else x+w-10
            p.box(a,Y(s["slab"]),7,Y(z)-Y(s["slab"]),"C3CED6")
            p.line(a,Y(z),a+7,Y(z),INK,.42)
            p.box(a-.8,Y(z)+1.2,8.6,8.4,WHITE)
            p.t(a+3.5,Y(z)+3.3,("主" if left else "副"),2.65,INK,'c',True)
            p.t(a+3.5,Y(z)+7.6,z,2.87,INK,'c',True)
        if zone_ceiling(s):
            p.layer="吊顶"
            for z in sorted({v[0] for v in s["ceil"].values()}):
                p.line(x+(22 if k in CLEAN else 8),Y(z),x+w-11,Y(z),BLUE,.48,2.1)
        for j,arr in enumerate(group(d["items"][k])):
            p.layer=LAY[j]
            a=x+12+10*j
            if k in CLEAN and j==0:
                for it in arr:
                    if it["under"]<CLEAN_MM:
                        p.box(x+6,Y(it["top"]),4.4,Y(it["under"])-Y(it["top"]),TEAL)
                        p.t(x+7,Y(2540),it["sys"],2.72,TEAL,"c",True)
                arr=[it for it in arr if it["under"]>=CLEAN_MM]
            for u,t in spans(arr):
                p.box(a,Y(t),4.4,Y(u)-Y(t),PALETTE[j])
        p.layer="行车轨道"
        if s["rails"]:
            mid,top=track_z(k)
            p.box(x+15.9,Y(top),5.6,Y(TRACK_FLOOR)-Y(top),"ECE6F8",RAIL)
            p.line(x+15.9,Y(mid),x+21.5,Y(mid),RAIL,.58)
        elif k=="26栋1F":
            p.box(x+15,Y(4180),5.4,Y(3700)-Y(4180),RAIL)
            p.box(x+9,Y(2400),4.2,Y(0)-Y(2400),"E6EBF0")
        elif k=="28栋1F":
            p.box(x+8,Y(3600),5,Y(0)-Y(3600),"E6EBF0",DIM,.18)
            for z in (760,1800,2700):
                p.line(x+8,Y(z),x+13,Y(z),DIM,.25)
        p.layer="标注"
        if k=="26栋1F":
            p.t(x+32,Y(1700),"行车主梁顶 4180",3.05,RAIL,'c',True)
            p.t(x+32,Y(1200),"跨内上空底 ≥4350",3.05,DIM,"c")
        elif s["rails"]:
            p.t(x+29.5,Y(1700),"车轨顶 ≤%d"%track_z(k)[1],3.05,RAIL,"c",True)
            p.t(x+29.5,Y(1200),"跨轨最低 %d"%rail_stats(d["items"][k],k)["under"],3.05,DIM,'c')
        else:
            p.t(x+29.5,Y(1700),"高架顶约 3600" if i==3 else "办公及实验室",3.05,RAIL,'c',True)
            p.t(x+29.5,Y(1200),"架上净高 ≥3900" if i==3 else "灯具齐顶 2800",3.05,DIM,'c')
        p.t(x+29.5,179,"无吊顶" if not s["ceil"] else ("净区及卫浴 2800" if k in CLEAN else "吊顶区 2800" if k=="28栋3F" else "卫生间 2800"),3.25,BLUE,'c',True)
        p.box(x,193,w-3,43,BG)
        p.box(x,193,w-3,7.8,TAN if q["headroom"]<30 else SHADE)
        rows=[("板下余量",q["headroom"]),("暂估板底",s["slab"]),("桥架横担底"," / ".join(map(str,sorted({a["under"] for a in d["items"][k] if a["grp"]=="桥架"})))),("须走梁间",str(d["res"][k]["cnt"]["B"])+" 处"),("须避深梁",str(d["res"][k]["cnt"]["C"])+" 处")]
        for j,(a,b) in enumerate(rows):
            y=197+j*8.65
            p.t(x+3,y,a,3.1,DIM)
            p.t(x+w-6,y,b,3.62,RED if j==0 and int(b)<30 else INK,"r",True,maxw=30)
    for i,(nm,c) in enumerate(zip([*KIND,"局部吊顶面"],[*PALETTE,BLUE])):
        x=14+i*52
        if i==len(KIND):
            p.line(x,245,x+8,245,c,.48,1.9)
        else:
            p.box(x,243.2,7,3.6,c)
        p.t(x+10,245,nm,3.25,INK,b=True)
    p.box(281,243.2,7,3.6,RAIL)
    p.t(291,245,"轨道 / 行车",3.25,INK,b=True)
    p.t(406,245,"各列左侧为主梁，右侧为副梁。",3.2,DIM,"r")
    p.line(13,252,407,252)
    p.t(13,260,"读图要点",3.6,INK,b=True)
    p.t(43,260,"E11、E19 低至 2700，仅在老化房明顶区。蓝线只表示局部吊顶。板下余量按层高减 %d，再扣上段管顶和安装预留。"%mc.SLAB_T,3.18,DIM)
    p.t(43,269,"原喷淋保留，本次不做二次喷淋。既有管底、喷头和梁位缺实测，未计入净距。封板前复测并核验覆盖，严禁穿梁。",3.18,DIM)
    return p


def kname(a):
    if a['grp']=="风管":
        return a['sys']+" "+a["kind"].replace("净化","")
    return a['kind'].replace("（上一层的）","").replace("冷媒冷凝水管","冷媒及凝水")


def floor_facts(k,d,h):
    s=d["space"][k]
    notes=[]
    if k==ia.FLOOR:
        notes=[("注塑机与料斗","1700 ～ 2400，机械手约 2580"),("供料管廊","2250 ～ 2750，机背管另列"),
               ("牛腿与行车","牛腿顶 3200，轨顶 3680"),("行车主梁","3700 ～ 4180，上方底 ≥4350"),
               ("工业补风","SF 侧送 2250 ～ 3100"),("机台集气","JF 干管底 4560，排热底 %d"%ia.DUCT_BOTTOM),
               ("明装防尘灯","跨内底 ≥4350，厅 4000，房 3000"),("辅助机面","N01 / 03 / 05 为 4400，其余 3000")]
    elif k=="28栋1F":
        notes=[("货架","层板架 2000 ～ 2400，高架约 3600"),("仓储机器人","机高 3570，快速门洞 4000"),
               ("货架上空","管线底 ≥3900，灯底 4000"),("入库输送线","台面 760，连廊输送箱顶约 3050"),
               ("天花机面","N01 / 02 为 4000，其余 3000"),("灯具","低架区 3000，避开作业及吊点"),
               ("卫生间","吊顶底 2800，隔板高 2100"),("通行控制","装卸门按专用门洞，门框另扣")]
    else:
        r=rail_stats(d["items"][k],k)
        if r:
            mid,top=track_z(k)
            notes+=[("空中输送","载箱底 ≥2200，轨中约 %d"%mid),("车轨及吊杆","顶 ≤%d，吊杆侧净距 ≥150"%top),
                    ("跨轨最低",("H%d，高于板顶 %d" if k in CLEAN else "H%d，高于轨顶 %d")%(r["under"],r["under"]-(CLEAN_TOP if k in CLEAN else top)))]
        if k in CLEAN:
            b=h["cducts"]["JK-%s-%s"%(k[:2],k[3])]
            notes+=[("十万级车间","不上人，底 2800，板顶暂按 2850"),
                    ("净化末端","%d 个高效口齐顶，%d 根回风柱"%(len(b["hepa"]),len(b["ret"]))),
                    ("回风柱","通顶接管，百叶 150 ～ 1050"),
                    ("灯具","灯及卫浴面 2800，明装灯底 3000"),
                    ("机面","明装 2800，避轨道及洁净区")]
        elif r:
            notes += [("车间","不吊顶，明装灯底 3000"),("明装天花机","机面 2800，避开轨道和转接台"),
                      ("侧向避让","轨中心两侧各 450 不布灯"),("卫生间","吊顶底 2800，隔板高 2100"),("设备接驳","升降口按输送机接口复核")]
        else:
            notes += [("办公及实验室","吊顶底 2800，构造留 100"),
                      ("灯具","嵌入 2800，明装灯底 3000"),("空调机面","吊顶齐平 2800，明装 2800"),
                      ("试产车间","无吊顶处明装，避梁及支吊架"),("送回风口","嵌入安装，周边检修口留净"),
                      ("卫生间","吊顶底 2800，隔板高 2100"),("配电点位","开关 1300，插座 350 / 1100"),
                      ("安装控制","冷凝水按机型核坡度和存水弯")]
    return notes


def floor(d,h,k):
    """上部按同类段实际包络并集，下部只示相同平面位置的一次交叉。"""
    n=KEYS.index(k)
    s=d['space'][k]
    items=d['items'][k]
    q=critical(d,k)
    a,b=q["a"],q["b"]
    p=Page("GD-0%d"%(n+1),k+"   /   "+NAMES[n]+"高度堆叠",mc.DATE,
           "本层完成面 H0    /    竖向标高 mm    /    楼内 X、Y 坐标 m","高度协调")
    main,sec=beams(s)
    row=[("资料层高",s['H']),("暂估板底",s["slab"]),("主梁底",main),("副梁底",sec),
         ("吊顶面"," / ".join(str(v) for v in sorted({v[0] for v in s["ceil"].values()})) if s["ceil"] else "不吊顶"),
         ("交叉点",len(d["res"][k]["cross"])),("最小板下余量",q["headroom"])]
    for i,(label,value) in enumerate(row):
        x=13+i*56.45
        p.box(x,33,55.28,12.5,(TAN if value<30 else SHADE) if i==6 else BG)
        p.t(x+2.6,39.2,label,2.95,DIM)
        p.t(x+52,39.2,value,4.25 if i!=4 else 3.75,RED if i==6 and value<30 else INK,'r',True)
    p.label(13,53,"01","设备与管线标高分布")
    p.t(271,53,"各列独立读数，色条的分段表示中间有空档",2.91,DIM,"r")
    p.label(281,53,"02","设备及末端高度")
    for j,(label,val) in enumerate(floor_facts(k,d,h)):
        y=59+j*10.65
        if j%2==0:
            p.box(281,y,126,10.65,BG)
        p.t(284,y+5.25,label,3.08,INK,b=True,maxw=31)
        p.t(318,y+5.25,val,3.13,DIM,maxw=86)
    lo=2000
    Y=lambda z:144-(z-lo)*81/(s["H"]-lo)
    p.layer="结构"
    for v in range(lo,s["H"],500 if n in (0,3) else 250):
        if s["slab"]-v<110:
            continue
        p.line(28,Y(v),271,Y(v),RULE,.23)
        p.t(25.5,Y(v),v,2.8,DIM,'r')
    p.box(28,63,243,Y(s['slab'])-63,"D6E0E6")
    p.line(28,63,271,63,INK,.44)
    p.line(28,Y(s["slab"]),271,Y(s["slab"]),INK,.32)
    p.t(25.5,63,s["H"],2.92,INK,"r",True)
    for x,z,label in [(29,main,"主"),(258,sec,"副")]:
        p.box(x,63,12,Y(z)-63,"A7B8C4")
        p.line(x,Y(z),x+12,Y(z),INK,.48)
        p.box(x,Y(z)+.7,12,9.8,WHITE)
        p.t(x+6,Y(z)+3.2,label+"梁",2.8,INK,'c')
        p.t(x+6,Y(z)+7.5,z,2.84,INK,'c',True)
    if s["ceil"]:
        p.layer='吊顶'
        for z in sorted({v[0] for v in s["ceil"].values()}):
            # 主图取本区构造高度。与净区同标高的卫生间单列于 GD-13。
            t=CLEAN_TOP if k in CLEAN else z+GRID_DEPTH
            p.box(42,Y(t),215,Y(z)-Y(t),"D2EAF5")
            p.line(42,Y(z),257,Y(z),BLUE,.45,2.6)
    p.layer='设备'
    for j,arr in enumerate(group(items)):
        cx=59+j*35.6
        p.layer=LAY[j]
        for u,v in spans(arr):
            p.box(cx-5.25,Y(v),10.5,Y(u)-Y(v),PALETTE[j])
            p.line(cx-6.25,Y(v),cx+6.25,Y(v),INK,.18)
            p.line(cx-6.25,Y(u),cx+6.25,Y(u),INK,.18)
        p.t(cx,150.6,KIND[j],3.23,PALETTE[j],"c",True)
        if not arr:
            p.t(cx,157.9,"—",3,DIM,"c")
            continue
        bounds=spans(arr)
        p.t(cx,157.9,"%d–%d"%(bounds[0][0],bounds[-1][1]),3.02,INK,'c',True)
    p.layer="设备"
    for j,(nm,intervals,ttl,clr) in enumerate(equipment(k)):
        cx=59+(j+len(KIND))*35.6
        for u,t in intervals:
            if t-u>25:
                p.box(cx-5,Y(t),10,Y(max(u,lo))-Y(t),"EBF0F3",clr,.43)
                if u<lo:
                    p.line(cx-5.1,Y(lo),cx+5.1,Y(lo),WHITE,1)
            else:
                p.line(cx-6,Y(t),cx+6,Y(t),clr,.9)
        p.t(cx,150.6,nm,3.22,clr,"c",True)
        p.t(cx,157.9,ttl,3.02,INK,"c",True,maxw=29)
    p.layer="标注"
    p.t(281,150,"不做二次喷淋。既有消防设施须实测，未计入净距。",3.0,RED)
    p.t(281,157.8,"蓝虚线为吊顶下表面。卫生间构造及排风见 GD-13。" if s["ceil"] else "本层不设吊顶。灯面、机面按分区控制。",3.0,DIM)
    p.line(13,164,407,164)
    p.label(13,171,"03","分区安装包络   /   底至顶")
    p.t(235,171,"含横担及保温",2.82,DIM,'r')
    widths=[34,28,40,40,40,40]
    rows=[["分区","下限","风管","桥架","给水冷媒","上层排水"]]
    for z in d["scheme"][k]:
        areas=[["风管"],["桥架"],["冷媒、给水"],["排水横支管"]]
        r=[zone_name(k,z["zt"]),z['lo']]
        for g in areas:
            rr=[z["svc"][i]["ranges"] for i in g if i in z["svc"]]
            r.append("%d–%d"%(min(u for u,v in rr),max(v for u,v in rr)) if rr else "—")
        rows.append(r)
    table(p,13,177,widths,rows,8.85,2.97)
    p.label(13,221,"04","交叉点索引")
    p.t(235,221,"X 向东，Y 向北。组号同管综平面。",2.89,DIM,"r")
    rows=[["组号","X / Y","上段","下段","上段底","下段顶","净距"]]
    for qi in sort_rows(d,k):
        label=lambda a:kname(a)+" · "+a['id'].split('-')[-1]
        rows.append([qi.get("g","—"),"%.3f / %.3f"%(qi["x"],qi["y"]),label(qi["a"]),label(qi["b"]),
                     qi["upper_base"], qi["b"]["top"],qi["clear_gap"]])
    table(p,13,227,[14,37,48,48,26,26,23],rows,8.25,2.9)
    p.t(13,274,"全层 %d 段。表中首行对应右图。其他交叉点见逐点清单，梁间路径须按结构图复核。"%len(items),2.83,DIM,maxw=222)
    p.label(244,171,"05","板下余量最小处")
    p.t(406,171,"管综组号  %s"%q.get("g","—"),3.0,BLUE,"r",True)
    p.layer="关键交叉"
    p.box(244,177,163,91.5,BG)
    p.t(248,183,"X %.3f     Y %.3f"%(q["x"],q["y"]),3.3,INK,b=True)
    p.t(403,183,"梁间布置" if q["cls"]=="B" else "避开深梁" if q["cls"]=="C" else "净空校核",3.05,RED,"r",True)
    bottom,top=b["under"],s["slab"]
    scaled=lambda hh:246.5-50.0*(hh-bottom)/(top-bottom)
    x1,x2=250,291
    p.box(248,scaled(top)-2,x2-x1+4,2,INK)
    p.t(249,191.5,"板底  %d"%top,3.05,INK,b=True)
    p.box(x1,scaled(a["top"]),x2-x1,scaled(q["upper_base"])-scaled(a["top"]),PALETTE[cnum(a)])
    p.box(x1,scaled(b["top"]),x2-x1,scaled(bottom)-scaled(b["top"]),PALETTE[cnum(b)])
    for arr,v,w in [(a,a["top"],q["upper_base"]),(b,b["top"],bottom)]:
        if scaled(w)-scaled(v)>5:
            p.t((x1+x2)/2,(scaled(v)+scaled(w))/2,arr["id"],2.8,WHITE,'c',True,maxw=x2-x1-3)
    p.line(x2+2,scaled(q["upper_base"]),x2+2,scaled(b["top"]),DIM,.32)
    for y in (scaled(q["upper_base"]),scaled(b["top"])):
        p.line(x2+.5,y,x2+3.5,y,DIM,.32)
    p.t(x1,251.4,"下段底  %d"%bottom,2.93,DIM)
    notes=[("板下净距","%d = 预留 %d + 余量 %d"%(top-a['top'],a['ct'],q['headroom']),RED if q['headroom']<30 else JADE),
           ("上段",kname(a)+"   "+a["id"].split("-")[-1],PALETTE[cnum(a)]),
           ("底 / 顶","%d  /  %d"%(q['upper_base'],a['top']),DIM),
           ("管间净距","%d     控制值 %d"%(q['clear_gap'],mc._gap(a,b)),INK),
           ("下段",kname(b)+"   "+b["id"].split("-")[-1],PALETTE[cnum(b)]),
           ("底 / 顶","%d  /  %d"%(b['under'],b['top']),DIM)]
    for i,(lab,desc,c) in enumerate(notes):
        y=194.6+i*10.3
        p.t(300,y,lab,3.01,DIM)
        p.t(327,y,desc,3.24,c,b=True,maxw=76)
    p.line(248,255,403,255)
    p.t(248,261.5,"上段按交叉处最低底和全段最高顶保守画包络。" if a["kind"].startswith("排水") else "管间净距 = 上段底 − 下段顶。结构梁不得进入该空间。",2.91,DIM,maxw=153)
    p.t(245,274,"板厚暂按 %d。图中余量已扣标注的顶上预留。"%mc.SLAB_T,2.83,DIM)
    return p


def table(p,x,y,widths,rows,rh,fs):
    for i,row in enumerate(rows):
        assert len(row)==len(widths)
        p.box(x,y+i*rh,sum(widths),rh,INK if not i else (BG if i%2 else WHITE))
        a=x
        for j,(w,v) in enumerate(zip(widths,row)):
            p.t(a+w/2,y+(i+.5)*rh,v,fs,WHITE if not i else INK,"c",not i or j==0,maxw=w-2.5)
            a+=w
    p.line(x,y+len(rows)*rh,x+sum(widths),y+len(rows)*rh)


def equipment(k):
    if k=="26栋1F":
        return [("补风口",[(2250,3100)],"2250–3100",BLUE),
                ("行车梁",[(3700,4180)],"3700–4180",RAIL)]
    if k=="28栋1F":
        return [("高架",[(0,3600)],"顶约 3600",RAIL),("灯底",[(2800,2800),(3000,3000),(4000,4000)],"2800/3000/4000",AMBER)]
    if k=="28栋3F":
        return [("灯面",[(2800,2800),(3000,3000)],"2800 / 3000",AMBER),("空调面",[(2800,2800)],"2800",BLUE)]
    top=track_z(k)[1]
    lit=[(WC_MM,WC_MM),(3000,3000)]
    return [("空轨载箱",[(TRACK_FLOOR,top)],"2200–%d"%top,RAIL),
            ("灯面",lit,"2800 / 3000",AMBER)]



def clean_system(h,k):
    return h["cducts"]["JK-%s-%s"%(k[:2],k[3])]


def return_rows(d,h,k):
    """回风柱与其接管逐根配对。水平净距从实体外边算到轨道中心线或接料台边，再扣预留。"""
    from shapely.geometry import box,LineString
    from shapely.ops import nearest_points
    track = cl.track(k)
    band = track.buffer(TRACK_HALF)
    out = []
    for j,(x,y) in enumerate(clean_system(h,k)["ret"],1):
        body = box(x-.20,y-.60,x+.20,y+.60)
        front = box(x+.2,y-.6,x+.8,y+.6) if x<9 else box(x-.8,y-.6,x-.2,y+.6)
        a,b = nearest_points(body,track)
        branches = [t for t in d["items"][k] if t["kind"]=="净化回风管" and
                    LineString(t["pts"]).distance(body.centroid)<.002]
        if len(branches)!=1:
            raise ValueError((k,j,"回风柱接管数量",len(branches)))
        t=branches[0]
        out.append(dict(no="R%02d"%j,x=x,y=y,body=body,front=front,segment=t["id"],
                        under=t["under"],top=t["top"],dist=round(1000*body.distance(track)),
                        remaining=round(1000*(body.distance(track)-TRACK_HALF)),
                        front_ok=front.disjoint(band),nearest=(a,b)))
    return out


def returns(d,h,k):
    from shapely.ops import unary_union
    from shapely.geometry import box, LineString
    from floors_upper import FLOORS
    rows = return_rows(d,h,k)
    g=cl.track(k)
    cd=clean_system(h,k)
    closest=min(rows,key=lambda r:r["remaining"])
    cross=rail_stats(d["items"][k],k)
    cp="GD-0%d"%(7+CLEAN.index(k))
    p=Page(cp,k+"   /   通顶回风柱与空中输送轨道",mc.DATE,
           "十万级组装区   /   X 向东、Y 向北，原点为楼栋西南外角","高度协调")
    p.label(13,36,"01","回风柱、送风口和轨道的平面关系")
    p.t(261,36,"北 ←   东 ↑     /     局部放大，坐标见下表",3.04,DIM,"r")
    area=unary_union([box(*r) for r in d["space"][k]["ceil"]["塑料包胶类组装车间"][1]])
    frame=box(0,0,18.8,46.8)
    p.box(13,42,250,115,BG)
    def xy(x,y):
        return 259-5.15*y,145.5-5.15*x
    def rect(r,c,edge=None,sw=.22):
        x,y,u,v=r.bounds
        p.box(*xy(u,v),5.15*(v-y),5.15*(u-x),c,edge,sw)
    def stroke(v,col,w):
        if v.is_empty:
            return
        if v.geom_type in ("LineString","LinearRing"):
            for a,b in zip(list(v.coords),list(v.coords)[1:]):
                p.line(*xy(*a),*xy(*b),col,w)
        elif v.geom_type=="Polygon":
            stroke(v.boundary,col,w)
        elif hasattr(v,"geoms"):
            for c in v.geoms:
                stroke(c,col,w)
    p.layer="吊顶"
    for r in d["space"][k]["ceil"]["塑料包胶类组装车间"][1]:
        rect(box(*r),WHITE)
    stroke(area,DIM,.4)
    for r in FLOORS[k]["col_rects"]:
        if box(*r).intersects(frame):
            rect(box(*r),"8295A0")
    p.layer="轨道"
    stroke(g,"E1D9F2",2*TRACK_HALF*5.15)
    stroke(g,WASTE,.48)
    for st in cl.route(k)["stations"]:
        rect(box(*st["stub"]),"DED6F5",WASTE,.39)
    p.layer="回风管"
    for it in d["items"][k]:
        if it["kind"]=="净化回风管":
            stroke(LineString(it["pts"]).intersection(frame),TEAL,.41)
    p.layer="送风口"
    for x,y in cd["hepa"]:
        rect(box(x-.3,y-.3,x+.3,y+.3),"D0E8F9",BLUE,.2)
        p.line(*xy(x-.3,y-.3),*xy(x+.3,y+.3),BLUE,.2)
    p.layer="回风柱"
    for r in rows:
        x,y=r["x"],r["y"]
        color=RED if r==closest else TEAL
        rect(r["front"],"F6EBCF")
        rect(r["body"],color,color,.2)
        u,v=xy(x,y)
        p.t(u,46.0 if x>9 else 151.5,r["no"],3.03,color,"c",True)
    a,b=closest["nearest"]
    p.line(*xy(a.x,a.y),*xy(b.x,b.y),RED,.6)
    for v in [a,b]:
        p.dot(*xy(v.x,v.y),RED,.68)
    p.layer="标注"
    for j,(txt,col) in enumerate([("通顶回风柱",TEAL),("柱前留空","F0D39E"),("高效送风口",BLUE),
                                 ("空轨及站台",WASTE),("最近柱位",RED)]):
        p.box(14+49*j,160,6,3,col)
        p.t(23+49*j,161.5,txt,3.06,INK,b=True)
    p.label(271,36,"02","回风柱竖向接管")
    p.box(271,42,136,115,BG)
    z=lambda h:147-h*.0245
    lo,hi=closest["under"],closest["top"]
    p.layer="竖向安装"
    p.box(280,z(CLEAN_MM),16,z(0)-z(CLEAN_MM),"CDEBE8",TEAL,.46)
    p.box(283,z(lo),10,z(CLEAN_MM)-z(lo),"CDEBE8",TEAL,.38)
    p.box(283,z(hi),33,z(lo)-z(hi),"CDEBE8",TEAL,.38)
    p.box(296,z(CLEAN_TOP),21,z(CLEAN_MM)-z(CLEAN_TOP),"B4D9F2",BLUE,.17)
    p.box(296,z(1050),23,z(150)-z(1050),TAN)
    for n in range(10):
        p.line(293,z(195+90*n),296,z(195+90*n),TEAL,.42)
    p.line(276,z(0),401,z(0),INK,.45)
    p.t(321,49,closest["no"]+"   /   最近柱位",3.35,RED,b=True)
    p.t(321,57,"接管外包 H%d～%d"%(lo,hi),3.16,TEAL,b=True)
    p.t(321,69,"不上人密封吊顶底 H2800",3.2,BLUE,b=True)
    p.t(321,78,"柱顶密封接入吊顶上回风管",3.0,INK)
    p.t(321,88,"柱体 1200 × 400，自地面通顶",3.0,INK)
    p.t(321,99,"吊顶内接管独立吊挂",3.0,INK)
    p.t(321,110,"百叶 1100 × 900，面向车间",3.0,INK)
    p.t(321,120,"百叶底 H150，顶 H1050",3.0,TEAL,b=True)
    p.t(321,130,"前方留净 600，禁止堆物",3.0,AMBER,b=True)
    p.t(321,141,"完成面 H0",3.0,DIM)
    p.layer="标注"
    p.label(13,171,"03","回风柱中心及接管安装包络")
    p.t(262,171,"平面坐标 m     /     高度与净距 mm",2.91,DIM,"r")
    tb=[["柱号","X","Y","管综段号","接管底","接管顶","至轨线或台边","扣 450 后"]]+[
        [r["no"],"%.3f"%r["x"],"%.3f"%r["y"],r["segment"].split("-")[-1],
         r["under"],r["top"],r["dist"],r["remaining"]] for r in rows]
    table(p,13,177,[23,28,28,32,29,29,42,38],tb,95/len(tb),3.08)
    p.label(271,171,"04","避让复核")
    p.box(271,177,136,27,SHADE)
    p.t(276,184,"最近回风柱   "+closest["no"],3.17,JADE,b=True)
    p.t(276,195,"水平余量   %d − 450 = %d mm"%(closest["dist"],closest["remaining"]),4.4,JADE,b=True)
    p.t(271,212,"本层 %d 根柱，%d 个高效送风口。"%(len(rows),len(cd["hepa"])),3.22,INK)
    p.t(271,220,"柱前 600 均未进入轨道预留带。" if all(r["front_ok"] for r in rows) else "柱前留空侵入轨道预留带，需调整。",3.22,INK)
    p.t(271,229,"车轨顶限 H2750，跨轨最低管段 "+cross["id"],3.12,INK)
    p.t(271,237,"管底 H%d，高于板顶 %d。"%(cross["under"],cross["under"]-CLEAN_TOP),3.23,BLUE,b=True)
    p.t(271,247,"轨道范围含转弯和接料台。"+("环线按示意预留。" if k==CLEAN[0] else ""),3.0,DIM)
    p.t(271,255,"吊杆须与吊顶、灯具和管线分开，侧向留净 150。",3.0,DIM)
    p.t(271,263,"按厂家实际轨顶、运动包络和吊点复核后放线。",3.0,DIM)
    p.t(271,271,"原喷淋未实测，须复核遮挡。本次无二次喷淋。",3.0,RED)
    return p


def rail_section(d):
    """净空从地面量到完成面。车辆各部件为允许占位，须由设备厂核实可实现性。"""
    mid,top=track_z(CLEAN[0])
    assert track_z(CLEAN[1])==(mid,top)
    tote=STATIC_TOTE+DESIGN_TOTE_H
    allowance=STATIC_TOTE-TRACK_FLOOR
    reserve=round(TRACK_HALF*1000)
    p=Page("GD-09","十万级车间   /   吊顶与满载输送净空",mc.DATE,
           "26栋3F  ·  28栋2F     /     本层完成地面 H0     /     mm","高度协调")
    p.label(13,39,"01","专用输送带横剖面   ·   局部放大")
    p.label(240,39,"02","各部件允许占位   ·   低净空选型条件")
    p.box(13,45,219,143,BG)
    # 局部竖向用线性刻度，水平范围沿轨道中心对称。
    def y(z):
        return 181-(z-2100)*.14
    def x(u):
        return 90+u*.105
    def level(z,label,c=INK):
        p.line(143,y(z),151,y(z),c,.24)
        p.t(154,y(z),"H%d"%z,3.1,c,b=True)
        p.t(173,y(z),label,3.13,c,maxw=54)
    def part(u,v,z,h,c,edge=INK):
        p.box(x(u),y(h),x(v)-x(u),y(z)-y(h),c,edge,.29)
    p.layer="净空"
    part(-reserve,reserve,TRACK_FLOOR,top,"F0EBF8",WASTE)
    p.line(x(0),49,x(0),183,RAIL,.2,1.4)
    for a in (-reserve,reserve):
        p.line(x(a),y(CLEAN_MM),x(a),177,WASTE,.29,1.5)
    p.t(90,51,"独立吊点接结构，穿板密封",3.17,INK,"c",True)
    p.layer="吊顶"
    part(-645,645,CLEAN_MM,CLEAN_TOP,'B9DEF4',BLUE)
    p.t(54,(y(CLEAN_MM)+y(CLEAN_TOP))/2,"不上人板 50",3.12,INK,"c",True)
    p.line(20,y(CLEAN_MM),145,y(CLEAN_MM),BLUE,.56)
    level(CLEAN_TOP,"板顶暂定，构造向上加",BLUE)
    level(CLEAN_MM,"吊顶下表面，带外净高",BLUE)
    p.layer="空轨及载箱"
    for a in [-35,35]:
        p.line(x(a),55,x(a),y(mid+50),INK,.7)
    part(-66,66,mid-50,mid+50,"667B8D")
    for a,b in ((-123,-68),(68,123)):
        part(a,b,mid-60,top,"C8D3DE",RAIL)
    part(-310,310,2560,mid-60,"78899C",RAIL)
    part(-100,100,tote,2560,"F0C07A",TRAY)
    part(-300,300,STATIC_TOTE,tote,"C4E8E5",TEAL)
    p.t(90,129,"最大外包料箱",3.2,TEAL,'c',True)
    p.t(90,136,"600 × 400 × %d"%DESIGN_TOTE_H,3.7,INK,'c',True)
    part(-300,300,TRACK_FLOOR,STATIC_TOTE,"FFCA8F",AMBER)
    p.line(19,y(TRACK_FLOOR),145,y(TRACK_FLOOR),RED,.47,2)
    p.t(27,122,"带外",3.1,BLUE,'c',True)
    p.t(27,128,"净高",3.1,BLUE,'c')
    p.t(27,134,"2800",3.4,BLUE,'c',True)
    for z,label,c in [(top,"车轨最高点，距顶 50",WASTE),(mid,"轨道中心暂按此值",RAIL),
                     (mid-60,"车体上边界",RAIL),(2560,"车体下边界",RAIL),
                     (tote,"箱顶含盖，夹具留 40",TEAL)]:
        level(z,label,c)
    # 两个箱底标高仅差20，单独排开标注。
    p.line(143,y(STATIC_TOTE),151,y(STATIC_TOTE)-4,TEAL,.26)
    p.line(143,y(TRACK_FLOOR),151,167.6,RED,.27)
    p.t(154,160,"H%d"%STATIC_TOTE,3.1,TEAL,b=True)
    p.t(173,160,"静态箱底，留动态量 %d"%allowance,3.13,TEAL)
    p.t(154,167.6,"H%d"%TRACK_FLOOR,3.1,RED,b=True)
    p.t(173,167.6,"满载运行最低点",3.13,RED,b=True)
    p.line(x(-reserve),176,x(reserve),176,WASTE,.35)
    for u in (-reserve,0,reserve):
        p.line(x(u)-1,177,x(u)+1,175,WASTE,.45)
    p.t(90,182,"中心线两侧各 %d，弯道及站台按外包并集"%reserve,3.07,WASTE,'c',True)
    p.layer="选型控制"
    table(p,240,45,[55,53,59],[
        ["分项","控制区间","占用高度"],
        ["板下间隙",f"{top} – {CLEAN_MM}",CLEAN_MM-top],
        ["轨道及行走机构",f"{mid-60} – {top}",top-mid+60],
        ["低型车体",f"2560 – {mid-60}",mid-60-2560],
        ["夹持接口",f"{tote} – 2560",2560-tote],
        ["料箱含盖",f"{STATIC_TOTE} – {tote}",DESIGN_TOTE_H],
        ["挠度及运行余量",f"{TRACK_FLOOR} – {STATIC_TOTE}",allowance],
        ["带内竖向预算",f"{TRACK_FLOOR} – {CLEAN_MM}",CLEAN_MM-TRACK_FLOOR],
        ],10.1,3.18)
    p.box(240,132,167,28,SHADE)
    p.t(245,139,"车轨顶到静态箱底最多 %d mm"%(top-STATIC_TOTE),3.77,JADE,b=True)
    p.t(245,147,"含箱、夹具、行走机构及一切凸出件。",3.18,INK)
    p.t(245,154,"另留 %d mm 给安装误差、加载挠度及运动下沉。"%allowance,3.18,INK)
    p.t(240,169,"原车按轨中至箱底 610 mm 估算，直接降轨会碰限。",3.22,RED,b=True)
    p.t(240,177,"轨中 %d − 610 = %d，低于限值 %d mm。"%(mid,mid-610,TRACK_FLOOR-mid+610),3.12,INK)
    p.t(240,185,"须核实短车身、侧置驱动及薄型夹具能否满足上述预算。",3.12,INK)
    p.label(13,199,"03","分层复核   ·   板顶以上净距与最低跨轨管段")
    rows=[["楼层","最低梁底","板顶至梁","跨轨管段","管底","高于板顶"]]
    for k in CLEAN:
        cross=rail_stats(d["items"][k],k)
        s=d["space"][k]
        beam=min(beams(s))
        rows.append([k,beam,beam-CLEAN_TOP,cross["id"],cross["under"],cross["under"]-CLEAN_TOP])
    table(p,13,205,[30,36,36,47,32,38],rows,12.2,3.17)
    p.t(13,251,"梁下高度按本层最低梁底减暂定板顶，仅供比较。管段位置见管综图。",3.1,DIM)
    p.t(13,259,"不上人吊顶。灯、风口、检修盖齐平且从下方检修。改板厚须上调板顶并复核。",3.1,DIM)
    p.t(13,267,"回风柱通顶，顶端密封接管。详见 GD-07、GD-08。",3.1,DIM)
    p.label(240,199,"04","交付前的实物检查")
    for j,(title,t) in enumerate([
        ("仅专用输送带例外","普通通行区留净 2800。满载过弯、过站同查箱底。"),
        ("升降动作与人员隔开","仅封闭交接位允许下降，防护门联锁，禁止人员进入。"),
        ("动态最小值按实测验收","逐跨核实最不利装载、挠度和摆动，超限须改机或改线。"),
        ("原消防设施实测复核","本次无二次喷淋。核实原有覆盖和遮挡，未通过不得封板。")]):
        p.t(240,210+j*17,title,3.23,TEAL,b=True)
        p.t(240,217+j*17,t,3.12,INK,maxw=167)
    return p


def clean_plan(d,h,k):
    """净区平面截取，标各并联风管组的总占宽及选定交叉位置。"""
    from shapely.geometry import box,LineString
    from shapely.ops import unary_union
    from floors_upper import FLOORS
    import hvac_layout as hl
    n=CLEAN.index(k)
    s=d["space"][k]
    cd=clean_system(h,k)
    p=Page("GD-%d"%(10+n),k+"   /   洁净吊顶内空调与管线",mc.DATE,
           "组装车间及更衣区    /    北 ←   东 ↑    /    坐标 m，标高 mm","高度协调")
    p.label(13,37,"01","不上人密封吊顶   ·   送回风与管线叠合")
    p.t(296,37,"地面完成面 H0   /   下表面 H2800   /   板顶暂按 H2850",3.25,BLUE,'r',True)
    p.box(13,43,284,128,BG)
    rects=[r for nm,(z,rs) in s["ceil"].items() if nm in mc.CEIL_ROOMS[k] for r in rs]
    area=unary_union([box(*r) for r in rects])
    frame=box(0,0,18.8,46.8)
    scale=5.85
    def xy(x,y):
        return 292-scale*y,161-scale*x
    def rect(q,fill,c=None,th=.22):
        x,y,u,v=q
        p.box(*xy(u,v),scale*(v-y),scale*(u-x),fill,c,th)
    def stroke(g,color,w):
        if g.is_empty:
            return
        if hasattr(g,"geoms"):
            for a in g.geoms:
                stroke(a,color,w)
        elif g.geom_type in ("LineString","LinearRing"):
            for a,b in zip(g.coords,list(g.coords)[1:]):
                p.line(*xy(*a),*xy(*b),color,w)
    p.layer="洁净区"
    for r in rects:
        rect(r,WHITE)
    stroke(area.boundary,DIM,.35)
    sup=[a for a in d["items"][k] if "送风支管" in a["label"]]
    assert len(sup)==len(cd["units"][0]["lat"])
    for kind,light,c in (("净化回风管","BDE6DD",TEAL),("净化送风管","BEDCF8",BLUE)):
        p.layer=kind
        for t in d["items"][k]:
            if t["kind"]==kind:
                line=LineString(t["pts"]).intersection(frame)
                for g in getattr(line,"geoms",[line]):
                    for s0,s1 in zip(g.coords,list(g.coords)[1:]):
                        rect(LineString([s0,s1]).buffer(t["w"]/2,cap_style=2).bounds,light)
                stroke(line,c,.25)
    for t in d["items"][k]:
        if t["grp"] not in ("桥架","水管","冷媒"):
            continue
        p.layer=t["grp"]
        stroke(LineString(t["pts"]).intersection(area),PALETTE[cnum(t)],max(.56,t["w"]*scale))
    p.layer="结构柱"
    for q in FLOORS[k]["col_rects"]:
        if frame.covers(box(*q)):
            rect(q,"818F9A")
    p.layer="末端"
    for x,y in cd["hepa"]:
        rect((x-.3,y-.3,x+.3,y+.3),WHITE,BLUE,.31)
        p.line(*xy(x-.3,y-.3),*xy(x+.3,y+.3),BLUE,.3)
    for x,y in cd["ret"]:
        rect((x-.2,y-.6,x+.2,y+.6),TEAL)
    p.layer="管段号"
    rows=[["段号","中心线","并联组尺寸","总宽","底 ～ 顶"]]
    for a,t in zip(sup,cd["units"][0]["lat"]):
        num=a["id"][-3:]
        u,v=xy(18.95,t["a"]) if n else xy(t["a"],45.9)
        p.box(u-5,v-2.85,10,5.7,BLUE)
        p.t(u,v,num,2.92,WHITE,'c',True)
        m,w,z=t["size"]
        rows.append([num,("Y" if n else "X")+"%.3f"%t["a"],
                     ("%d × "%m if m>1 else "")+"%d×%d"%(w,z),
                     hl.bank_width(t["size"]),"%d ～ %d"%(a["under"],a["top"])])
    crosses=[q for q in d["res"][k]["cross"] if q["zt"]=="吊顶区"]
    focus=min(crosses,key=lambda q:(q["clear_gap"]-mc._gap(q["a"],q["b"]),q["a"]["kind"]!="净化送风管",q["x"]))
    u,v=xy(focus["x"],focus["y"])
    p.line(u,v,u+8,v-8,RED,.5)
    p.dot(u,v,RED,1.12)
    p.box(u+6,v-13,10,6,RED)
    p.t(u+11,v-10,"A",3.34,WHITE,'c',True)
    for x,(name,c) in zip((13,59,106,151,197,248),[("送风组及接管",BLUE),("回风管及柱",TEAL),
            ("桥架",TRAY),("给水及冷媒",WATER),("上层排水",WASTE),("剖面 A",RED)]):
        p.box(x,175,6,2.8,c)
        p.t(x+8,176.4,name,3.05,INK)
    p.label(304,37,"02","竖向控制")
    p.box(304,43,103,32,SHADE)
    p.t(308,50,"净化机组设屋面",3.95,JADE,b=True)
    p.t(308,59,"西侧外墙竖管分跨接入" if n else "总管在屋面，各排分支向下接入",3.14,INK)
    p.t(308,67,"%d 个高效口   /   %d 根通顶回风柱"%(cd["n_out"],cd["n_ret"]),3.14,INK)
    for j,(a,b) in enumerate([("板顶至楼板底暂估",s["slab"]-CLEAN_TOP),
                                ("板顶至最低梁底",s["b_low"]-CLEAN_TOP),
                                ("送风管体高",sup[0]["h"]),
                                ("保温、法兰和横担",sup[0]["hb"]-sup[0]["h"]),
                                ("上部预留",sup[0]["ct"])]):
        p.t(305,83+8*j,a,3.12,DIM)
        p.t(405,83+8*j,b,3.35,INK,"r",True)
    p.line(304,120,407,120)
    p.t(305,127,"送风组所需高度  %d"%sup[0]["R"],3.58,BLUE,b=True)
    p.t(305,135,"按现定位避低梁。严禁下压净空。",3.18,RED,b=True)
    p.t(305,144,"梁下局部容纳净空不能代表整条线路。",3.05,DIM)
    p.t(305,152,"总宽含并联间距，墙洞另留保温及收口。",3.05,DIM)
    p.t(305,160,"按实测梁网和外墙开口复核后放线。",3.05,DIM)
    p.t(305,168,"不新增二次喷淋，原有保护须复核。",3.05,RED)
    p.label(13,188,"03","净化送风分支   ·   位置与安装外包")
    table(p,13,194,[21,36,44,25,47],rows,8.9,3.1)
    p.t(13,264,"段号同管综。外包标高含保温和支架，另在管顶留安装间隙。",3.04,DIM)
    p.t(13,272,"末端从下方更换，接管独立吊挂。检修做法见 GD-12。",3.04,DIM)
    p.label(194,188,"04","剖面 A    /    交叉净距")
    p.t(406,188,"X %.3f     Y %.3f"%(focus["x"],focus["y"]),3.17,RED,'r',True)
    a,b=focus["a"],focus["b"]
    def y(z):
        return 267-(z-CLEAN_MM)*59/(s["slab"]-CLEAN_MM)
    p.box(194,194,213,82,BG)
    p.layer="剖面"
    def service_color(t):
        return BLUE if t["kind"]=="净化送风管" else PALETTE[cnum(t)]
    p.box(199,204,78,4,INK)
    p.t(199,199,"楼板底暂估 H%d"%s["slab"],3.08,INK,b=True)
    p.box(199,y(CLEAN_TOP),78,267-y(CLEAN_TOP),"ABD3F4",BLUE,.18)
    for i,t,bt in [(0,a,focus["upper_base"]),(1,b,b["under"])]:
        p.box(205,y(t["top"]),60,y(bt)-y(t["top"]),service_color(t))
        p.t(235,(y(t["top"])+y(bt))/2,t["id"][-3:],2.78,WHITE,"c",True)
        p.t(283,201+17*i,t["id"]+"   "+t["kind"],3.12,service_color(t),b=True,maxw=120)
        p.t(283,208+17*i,"局部底 %d   /   全段最高 %d"%(bt,t["top"]),3.15,INK)
    p.t(283,235,"管间净距  %d   /   控制值  %d"%(focus["clear_gap"],mc._gap(a,b)),3.53,JADE,b=True)
    p.t(283,244,"下段底高于吊顶板顶 %d"%(b["under"]-CLEAN_TOP),3.14,INK)
    p.t(283,252,"上段顶另留 %d 后，板下余量 %d"%(a["ct"],focus["headroom"]),3.14,INK)
    p.t(283,261,"上方结构按楼板厚 120 暂估。",3.05,DIM)
    p.t(283,269,"仅适用梁间，不能穿梁或据此直接开洞。",3.05,RED)
    p.t(199,272,"吊顶下表面 H2800",3.11,BLUE,b=True)
    return p


def service(d,h):
    """只表达选型和安装控制边界，不套用某一产品的外形、重量或承载能力。"""
    p=Page("GD-12","不上人密封吊顶   /   空调末端与室内侧检修",mc.DATE,
           "26栋3F  ·  28栋2F    /    十万级车间及更衣区    /    mm","高度协调")
    p.label(13,38,"01","送风末端下拆   ·   以 28 栋二层为例")
    p.t(252,38,"示意，标高以数字为准",3.1,DIM,'r')
    p.box(13,45,239,135,BG)
    p.layer="结构"
    p.box(20,52,136,5,INK)
    for x in (24,29,40,131,142,149):
        p.line(x,57,x,111 if x in (24,149) else 101 if x in (29,142) else 69,DIM,.58)
        p.line(x-3,57,x+3,57,DIM,1.4)
    p.line(29,101,58,101,DIM,.43)
    p.line(102,101,142,101,DIM,.43)
    p.t(162,55,"结构楼板   ·   实测后核吊点",3.14,INK,b=True)
    p.t(162,65,"风管、箱体和吊顶各自支承",3.16,DIM)
    p.layer="净化空调"
    p.box(34,69,103,22,"D6EAF7",BLUE,.4)
    p.box(37,72.5,97,14,WHITE,BLUE,.28)
    p.t(85,79,"低型并联送风支管    管体高 200",3.43,BLUE,"c",True)
    p.line(138,91,159,91,BLUE,.23)
    p.t(162,77,"风管含保温及支架",3.16,BLUE,b=True)
    p.t(162,84,"外包 H3100 ～ H3400",3.33,BLUE,b=True)
    p.t(162,91,"横担与接管口错开",3.0,DIM)
    p.box(72,91,16,5,"F0CD8E",TRAY)
    p.box(58,96,44,19,"DBF0ED",TEAL,.44)
    p.box(60,106,40,7,WHITE,TEAL,.28)
    for j in range(12):
        xx=60+3.3*j
        p.line(xx,112,xx+1.65,107,TEAL,.23)
        p.line(xx+1.65,107,xx+3.3,112,TEAL,.23)
    p.t(80,101,"高效送风箱",3.2,TEAL,"c",True)
    p.layer="吊顶及密封"
    p.box(20,111,38,4,"B8D2E8",BLUE)
    p.box(102,111,54,4,"B8D2E8",BLUE)
    p.line(20,115,156,115,INK,.51)
    p.line(108,91,108,115,TRAY,.4)
    for y in (91,115):
        p.line(106,y+1.7,110,y-1.7,TRAY,.54)
    p.t(112,102,"总高 ≤300",3.36,TRAY,b=True)
    p.t(162,101,"箱体和接头共同限高",3.1,TRAY,b=True)
    p.t(162,109,"板顶 H2850，厚度暂取 50",3.12,BLUE)
    p.t(162,117,"下表面 H2800，齐平密封",3.35,BLUE,b=True)
    for x in (65,95):
        p.line(x,118,x,135,TEAL,.51)
        p.line(x-2,132,x,135,TEAL,.51)
        p.line(x+2,132,x,135,TEAL,.51)
    p.box(60,138,40,5,WHITE,TEAL,.35)
    p.t(80,149,"滤芯向室内拆出",3.19,TEAL,"c",True)
    p.t(116,132,"室内侧调节、检漏、换滤芯",3.28,TEAL,b=True)
    p.t(116,141,"灯具与驱动也从下方拆换，固定件防脱落。",3.1,INK)
    p.t(116,150,"检修口齐平，周边密封，禁止人员爬入。",3.1,INK)
    p.t(20,161,"300 = 3100 − 2800。开孔内的风口从吊顶下表面起算，不能再叠加接头或横担。",3.18,INK,b=True)
    p.t(20,171,"控制外形按 600 × 600 模数。箱体暂按不超过 250，余 50 给接口。按实物总高、风量、阻力及检漏条件复核。",3.04,DIM,maxw=224)
    p.label(259,38,"02","地面到吊顶的净空控制")
    p.box(259,45,148,28,SHADE)
    p.t(265,54,"净高  2800 mm",5.32,JADE,b=True)
    p.t(265,65,"量至完成下表面。面板厚度只向上计。",3.37,INK)
    for j,(title,desc,sub) in enumerate([
            ("普通生产及通行范围","吊顶下不得明挂空调机、桥架或管道。","灯、风口和检修盖齐平。复测地坪最高点。"),
            ("专用输送带例外","空轨另吊，满载运行箱底 ≥2200。","轨道支架及穿板密封见 GD-09，避开下拆区。"),
            ("检修不依赖吊顶承重","阀件、接线处对应下开密封检修盖。","按可达距离及拆卸尺寸定开口，禁止踩板或龙骨。"),
            ("先装接口样段，再批量封板","核实风管外包、末端、吊点和检漏空间。","顶内安装、保温、冷凝水排放试验合格后封板。")]):
        p.t(260,82+25*j,title,3.49,TEAL,b=True)
        p.t(260,90+25*j,desc,3.2,INK)
        p.t(260,97+25*j,sub,3.12,DIM)
    p.label(13,191,"03","分层安装边界   ·   顶内净空按板顶扣除")
    rows=[["楼层","板顶至最低梁","板顶至楼板底","净化送风外包","桥架外包","高效口","单口风量约","回风柱","送风接入方式"]]
    for k in CLEAN:
        s=d["space"][k]
        cd=clean_system(h,k)
        trays=[a for a in d["items"][k] if a["grp"]=="桥架"]
        sups=[a for a in d["items"][k] if "送风支管" in a["label"]]
        rows.append([k,s["b_low"]-CLEAN_TOP,s["slab"]-CLEAN_TOP,
                     "%d ～ %d"%(min(t["under"] for t in sups),max(t["top"] for t in sups)),
                     "%d ～ %d"%(min(t["under"] for t in trays),max(t["top"] for t in trays)),
                     len(cd["hepa"]),"%d m³/h"%round(cd["q_out"]),len(cd["ret"]),
                     "屋面分支下接" if k==CLEAN[0] else "西外墙竖管分跨接入"])
    table(p,13,198,[33,46,50,52,48,26,46,30,63],rows,11.4,3.24)
    p.t(13,241,"楼板厚度暂按 120。梁下和板下为两个不同位置，均须再扣除局部障碍。表中数值不可作为净化空调箱整机安装高度。",3.16,DIM)
    p.t(13,251,"两个系统的机组均布置在屋面。支管走梁间，冷媒和冷凝水管分开保温、按排水方向留坡，阀件与接头靠近可检修侧。",3.21,INK)
    p.t(13,261,"下方用检修升降平台，按设备布置复核到达路径和拆卸范围。作业时隔离产线、空轨和电源，复装后恢复密封、洁净并验证。",3.21,INK)
    p.t(13,271,"封板条件    原消防设施覆盖、梁网、洞口、吊点承载及样段全部复核通过。无二次喷淋工程，原有设施不得擅自变更。",3.22,RED,b=True)
    return p


def bathrooms(d,h):
    p=Page("GD-13","卫生间与 28 栋三层   /   吊顶及排风净距",mc.DATE,
           "楼层完成地面 H0    /    高度 mm    /    风量 m³/h","高度协调")
    p.label(13,38,"01","五处卫生间   /   排风管安装标高")
    p.t(406,38,"E16 上界取暂估板底，其余取低梁底。上界下再留 50。",3.16,DIM,"r")
    rows=[["楼层","排风口","面高","风量","风管净截面","管底","管顶","计算上界","至上界","扣预留后","构造顶至管底"]]
    wet={e["key"]:e for e in h["exh"] if e.get("ach")=="wc"}
    for k,e in wet.items():
        s=d["space"][k]
        z=s["ceil"]["卫生间"][0]
        a,=[a for a in d["items"][k] if a.get("wc_exhaust")]
        bound=s["slab" if a.get("bay_only") else "b_low"]
        gap=bound-a["top"]
        rows.append([k,"E%d"%e["no"],z,e["q"],"%d × %d"%tuple(e["size"][-2:]),
                     a["under"],a["top"],bound,gap,gap-a["ct"],a["under"]-z-GRID_DEPTH])
    table(p,13,45,[39,25,29,26,46,31,31,36,40,40,51],rows,10.8,3.37)
    p.t(13,116,"地面至顶面 2800，防潮板与龙骨向上留 100。排风按清单面积 × 2.8 m × 10 次/h 估算，向上取整至 50。窗端另计，详 GD-14。",3.22,DIM)
    p.line(13,123,407,123)
    p.label(13,132,"02","28 栋二层卫生间   /   梁间段剖面")
    p.label(223,132,"03","28 栋三层   /   办公及各吊顶房间")
    k="28栋2F"
    a,=[it for it in d["items"][k] if it.get("wc_exhaust")]
    beam=d["space"][k]["slab"]
    gap=beam-a["top"]
    p.layer="吊顶"
    p.box(13,141,200,98,BG)
    Y=lambda z:230-(z-WC_MM)*.078
    def band(u,v,fill,edge,txt):
        p.box(23,Y(v),78,Y(u)-Y(v),fill,edge,.3)
        p.t(62,(Y(v)+Y(u))/2,txt,3.13,INK,"c",True)
    band(beam,beam+78,"C9D3DB",DIM,"楼板示意")
    band(a["under"],a["top"],"C7E8E3",TEAL,"排风管安装包络")
    band(WC_MM,WC_MM+GRID_DEPTH,"C9E3F6",BLUE,"防潮板与龙骨")
    for z,txt,dy in [(beam,"暂估板底",0),(a["top"],"排风管顶",1),
                     (a["under"],"排风管底",0),(WC_MM+GRID_DEPTH,"构造顶",0),(WC_MM,"吊顶下表面",0)]:
        p.line(101,Y(z),110,Y(z)+dy,INK,.20)
        p.t(113,Y(z)+dy,"%d    %s"%(z,txt),3.26,INK)
    p.box(158,171,50,25,TAN)
    p.t(183,178,"板下净距 %d"%gap,3.34,TRAY,"c",True)
    p.t(183,189,"另留 %d，余 %d"%(a["ct"],gap-a["ct"]),3.39,RED,"c",True)
    p.t(13,247,"主管置于梁间，排水北侧接风机。主管底距龙骨顶 250。",3.2,INK,b=True)
    p.t(13,256,"窗端短接在边梁前收低，外包 2940～3080，详 GD-14。",3.2,INK)
    p.t(13,265,"保持 2800 下表面。禁止削梁、压扁风管或把荷载落在吊顶上。",3.2,RED)
    s=d["space"]["28栋3F"]
    z=OFFICE_MM
    t=z+GRID_DEPTH
    p.layer="标注"
    for j,(title,val) in enumerate([("下表面",z),("构造顶",t),("构造顶至低梁",s["b_low"]-t),("至暂估板底",s["slab"]-t)]):
        x=223+j*46.4
        p.box(x,141,44.6,23,SHADE if j<2 else BG)
        p.t(x+22.3,147.4,title,3.1,DIM,"c")
        p.t(x+22.3,157,val,5.1,TEAL if j<2 else INK,"c",True)
    for j,(label,txt,more) in enumerate([
        ("分区","接待会议室用石膏板，卫生间用防潮板。","其余吊顶房间用 600×600 板，试产车间保留明顶。"),
        ("空调","机面、灯面与风口齐平，机身独立吊挂。","上部校核机身、接管、冷凝水坡降及检修空间。"),
        ("收口","办公玻璃隔断到吊顶下表面，上方封至板底。","卫生间厕位隔板及隔间门板实高 2100。"),
        ("检修","吊顶不上人。排风机及阀件下方留检修口。","不得借用洁净回风。核原喷淋覆盖后再封板。")]):
        y=173+j*25
        p.t(223,y,label,3.36,TEAL,b=True)
        p.t(246,y,txt,3.32,INK,maxw=159)
        p.t(246,y+9,more,3.18,DIM,maxw=159)
        p.line(223,y+16,407,y+16)
    return p


def bay_detail(d,h):
    import make_power_system as ps
    k="28栋2F"
    p=Page("GD-14","28 栋二层卫生间   /   E16 梁间排风与北窗短接",mc.DATE,
           "平面坐标 m    /    完成地面 H0    /    包络 mm","高度协调")
    e,=[e for e in h["exh"] if e.get("neck") and e["key"]==k]
    items=d["items"][k]
    a,=[a for a in items if a.get("bay_only")]
    n,=[a for a in items if a.get("window_link")]
    sp=d["space"][k]
    z,rs=sp["ceil"]["卫生间"]
    p.label(13,37,"01","顶内平面    /    北向上，灯面与排风口齐平")
    p.label(222,37,"02","沿风管中心剖切    /    北向右")
    X=lambda x:19+(x-12.43)*33.5
    Y=lambda y:52+(49.07-y)*33.5
    def fill(q,col,edge=None):
        x,y,u,v=q
        p.box(X(x),Y(v),X(u)-X(x),Y(y)-Y(v),col,edge,.32)
    for r in rs: fill(r,BG,RULE)
    l,r=e["louver"]["span"]
    fill((12.43,48.87,17.73,49.07),"C9D3DB")
    fill((l,48.87,r,49.07),"E3F6FC",BLUE)
    p.t(X(l),47,"北窗  %.2f ～ %.2f"%(l,r),3.16,BLUE)
    for it in items:
        if it["grp"]!="水管":
            continue
        for (x,y),(u,v) in zip(it["pts"],it["pts"][1:]):
            if min(x,u)<12.42 or max(x,u)>17.74 or min(y,v)<45.14 or max(y,v)>48.87:
                continue
            p.line(X(x),Y(y),X(u),Y(v),WASTE if cnum(it)==3 else WATER,it["w"]*33.5)
    for b in ps.get_design()["lights"][k]["lamps"]:
        if 12.43<b["x"]<17.73 and 45.14<b["y"]<48.87:
            x,y=b["x"],b["y"]
            fill((x-.3,y-.3,x+.3,y+.3),TAN,TRAY)
            p.t(X(x),Y(y),"灯",3.0,TRAY,"c")
    x,y=e["pos"]
    fill((x-.37,48.32,x+.37,49.07),"B4DFEE",BLUE)
    fill(e["turn_box"],"ACDAD4",TEAL)
    fill(e["fan_box"],TEAL)
    p.t(X(x),Y(y),"E16",3.3,WHITE,"c",True)
    for y,txt in [(48.77,"窗端 740 × 140"),(48.32,"变径转接箱"),(47.90,"风机及下检修口")]:
        p.line(X(x+.37),Y(y),X(14.95),Y(y),TEAL,.22)
        p.t(X(15),Y(y),txt,3.12,TEAL,b=True)
    p.t(X(14.86),Y(47.19),"上层 DN100   /   Y47.40",3.2,WASTE,b=True)
    p.t(X(13.37),Y(46.55),"给水",3.22,WATER)
    p.t(X(13.58),Y(45.8),"男卫",3.34,DIM,"c")
    p.t(X(16.95),Y(46.6),"女卫",3.34,DIM,"c")
    p.t(19,192,"X14.050 固定，Y47.90 吸入口 → 48.32 转接 → 49.07 外口",3.18,TEAL,b=True)
    p.t(19,201,"风机南边至排水外边约 190，平面错开。风机从下方拆装。",3.12,INK)
    p.t(19,210,"紫线为上层排水，玫红为给水，浅橙为灯具。只画本区管段。",3.03,DIM)
    U=lambda y:224+(y-47.20)*90
    Z=lambda z:178-(z-2800)*.111
    def part(y,v,lo,hi,color,edge):
        p.box(U(y),Z(hi),U(v)-U(y),Z(lo)-Z(hi),color,edge,.3)
    part(47.2,49.10,sp["slab"],sp["H"],"C9D3DB",DIM)
    p.t(226,59,"暂估板底  %d"%sp["slab"],3.05,INK)
    part(47.2,47.65,z,z+GRID_DEPTH,"C9E3F6",BLUE)
    part(48.15,48.87,z,z+GRID_DEPTH,"C9E3F6",BLUE)
    part(47.65,48.15,z,a["under"],"DBF3EB",TEAL)
    part(47.65,48.15,a["under"],a["top"],"B4E5DA",TEAL)
    part(48.15,48.47,n["under"],a["top"],"ACDAD4",TEAL)
    part(48.47,49.07,n["under"],n["top"],"C5E3F6",BLUE)
    p.t(U(47.90),Z(3270),"320 × 160",3.18,INK,"c",True)
    p.t(U(47.90),Z(2980),"下检修",3.11,TEAL,"c")
    p.t(U(48.31),Z(3190),"转接",3.08,TEAL,"c",True)
    p.t(U(48.77),Z(3010),"700 × 100",3.18,INK,"c",True)
    p.t(U(47.65),Z(3410)-5,"顶 3410    底 3150",3.18,TEAL,b=True)
    p.line(U(48.52),Z(3165),U(49.15),Z(3165),RED,.32,1.4)
    p.t(U(48.53),Z(3165)-5,"低梁底参照 3165",3.13,RED,b=True)
    p.t(U(48.54),Z(3080)-4,"3080",2.79,BLUE)
    p.t(U(49.08),Z(2940)+2,"2940",2.84,BLUE)
    p.t(225,Z(2850),"构造厚 100",3.0,BLUE)
    p.t(224,185,"吊顶下表面 2800    /    不上人",3.4,BLUE,b=True)
    p.t(224,195,"框顶到 3165 有 85，另扣 50 余 35。框底到龙骨顶 40。",3.13,INK)
    p.t(224,204,"转接箱占 Y48.15～48.47，高 2940～3410。边梁内缘须在箱外。",3.11,INK)
    p.line(13,218,407,218)
    p.label(13,226,"03","放线及下单条件")
    p.t(13,237,"主管走梁间，机身及检修按 500 × 500 预留。设计排风量 %d m³/h，窗端百叶按 50%% 有效面积估算。风机实物、止回件、阻力及检修空间须按样本核实。"%e["q"],3.29,INK)
    p.t(13,248,"先测梁内缘、窗楣和开启扇，确认北窗可用范围覆盖外包 X13.680～14.420、标高 2940～3080，并核对外立面排风条件。窗宽不代表窗高。",3.29,INK)
    p.t(13,259,"梁底数值仅供比对，未假定边梁位置。转接与支架独立固定，避开原喷淋和检修面。实测不足时调整出口再复核，禁止穿梁或降低吊顶。",3.29,RED,b=True)
    return p


def review(d,h):
    import make_power_system as ps
    p=Page("GD-15","六层管线   /   交叉净距与三维定位",mc.DATE,
           "设计安装包络    /    标高和净距 mm","高度协调")
    p.label(13,37,"01","管段交叉点    /    排水按交叠区域的最不利坡降计算")
    rows=[["楼层","管段","交叉点","需走梁间","避低梁","需改线","最小余量","上段 / 下段","实算 / 控制","灯具","灯压桥架"]]
    for k in KEYS:
        r=d["res"][k]
        c=r["cnt"]
        gap=lambda q:q["clear_gap"]-mc._gap(q["a"],q["b"])
        q=min(r["cross"],key=gap)
        from shapely.geometry import LineString,box
        trays=[LineString(t["pts"]).buffer(t["w"]/2,cap_style=2,join_style=2) for t in d["items"][k] if t["grp"]=="桥架"]
        ls=ps.get_design()["lights"][k]["lamps"]
        hits=sum(any(g.intersects(box(l['x']-l['w']/2,l['y']-l['h']/2,l['x']+l['w']/2,l['y']+l['h']/2)) for g in trays) for l in ls)
        rows.append([k,len(d["items"][k]),len(r["cross"]),c["B"],c["C"],c["A"]+c["P"],gap(q),
                     q["a"]["id"].split("-")[-1]+" / "+q["b"]["id"].split("-")[-1],
                     "%d / %d"%(q["clear_gap"],mc._gap(q["a"],q["b"])),len(ls),hits])
    table(p,13,45,[37,29,32,37,32,33,37,47,47,26,37],rows,10.8,3.28)
    p.t(13,128,"最小余量只指上下管段净距超过项目控制值的部分。需走梁间和避低梁均为路由条件，缺少实测梁边时不能判定通过。",3.21,DIM)
    p.label(13,143,"02","在配套三维图中定位")
    for j,(a,b,c) in enumerate([
        ("28 栋二层 · 卫生间","E16 及窗端短接","排风移至上层 DN100 排水北侧。梁间设风机，窗前转低。详 GD-14。"),
        ("28 栋二层 · 回风柱","R05 与 008","柱心 Y27.060，柱顶与送风支管平面净距 100。接回风支管，检修面留空。"),
        ("28 栋二层 · 西侧","064 与 009","上层排水斜过净化送风，净距 108，控制 100。先复测排水接驳、坡降及板底。"),
        ("26 栋首层 · 行车跨","照明与桥架","按灯体全宽校核，灯具移出桥架投影。设备接线、支架落位须再对照实物。"),
        ("两层十万级车间外","老化房 E11、E19","排热风管底 2700 均在明顶房间，与洁净吊顶没有平面交叠。")]):
        y=156+15*j
        p.line(13,y+7,407,y+7)
        p.t(13,y,a,3.38,INK,b=True)
        p.t(94,y,b,3.36,TEAL,b=True)
        p.t(169,y,c,3.25,INK,maxw=235)
    p.label(13,239,"03","复测后才能放线")
    p.t(13,251,"对照梁边、板底、既有喷淋和洞口实测图，按段核对支吊架、法兰、阀件、机身及拆装面。复核前不封板，不按示意图加工异形件。",3.29,RED,b=True)
    p.t(13,263,"灯体及接线向上暂占 150，另留 50。图中架上检修距离按项目预留。未引入现场既有管网及厂家设备实体，模型结果仅限列明的安装包络。",3.2,DIM)
    return p


def pages(d,h):
    return ([summary(d)]+[floor(d,h,k) for k in KEYS]+[returns(d,h,k) for k in CLEAN]+
            [rail_section(d)]+[clean_plan(d,h,k) for k in CLEAN]+[service(d,h),bathrooms(d,h),bay_detail(d,h),review(d,h)])


def write(out):
    import csv
    import make_hvac_system as hv
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    d,h=mc.get_design(),hv.get_design()
    stack=pages(d,h)
    for name,items in [("六层高度堆叠图_会审",stack),("两层洁净吊顶与空调管线_会审",stack[9:13])]:
        pdf(items,out/(name+".pdf"),name)
        cad(items,out/(name+".dxf"))
    with (out/"六层管线交叉标高复核.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(["楼层","区域","X m","Y m","上段","系统","上段局部底","上段最高","下段","系统","下段底","下段顶","净距","控制值","净距余量","板下余量","梁位复核"])
        for k in KEYS:
            for q in d["res"][k]["cross"]:
                a,b=q["a"],q["b"]
                g=mc._gap(a,b)
                w.writerow([k,zone_name(k,q["zt"]),q["x"],q["y"],a["id"],a["label"],q["upper_base"],a["top"],
                            b["id"],b["label"],b["under"],b["top"],q["clear_gap"],g,q["clear_gap"]-g,q["headroom"],
                            {"B":"走梁间","C":"避低梁","":"按标高可容纳"}.get(q["cls"],q["cls"])])
    with (out/"洁净送回风定位.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(["楼层","编号","X m","Y m","安装控制","轨道预留带外余量 mm","接管图号"])
        for k in CLEAN:
            for j,(x,y) in enumerate(clean_system(h,k)["hepa"],1):
                from shapely.geometry import box
                w.writerow([k,"S%02d"%j,round(x,4),round(y,4),"齐平 H2800，室内侧更换",
                            round(1000*(box(x-.3,y-.3,x+.3,y+.3).distance(cl.track(k))-TRACK_HALF)),"GD-%d"%(10+CLEAN.index(k))])
            for t in return_rows(d,h,k):
                w.writerow([k,t["no"],t["x"],t["y"],"柱通顶，百叶 150～1050",t["remaining"],t["segment"]])
    return stack


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    write(parser.parse_args().out)
