"""首层空调采用匠芯原配置。旧工业方案只作历史比选，不进入出图或算量。"""

CONFIG = "匠芯原空调：10匹一拖二4套、5匹一拖一1套"
SCOPE = "机台区4台内机，整层9内5外，温度另核"


def notes():
    return [CONFIG + "。机台区由西墙W04、W05带4台内机。保留隔墙、风淋、货淋及更衣区，机台区不吊顶。",
            "机面及管线须避开行车动界，复测梁底、检修面及排水坡度。全层45匹不作恒温保证。工艺排风、补风与废气治理另行核定。"]


# 以下为旧版工业方案的独立比选函数。
import math

FLOOR = "26栋1F"
ZONE = "注塑机台区"
# 每组从南侧起，西窗跨、两处高位排热支管、机台集气立管、对应机号。
BAYS = (
    (14.51, (6.80, 8.38), 9.47, ("A07", "B07", "A08", "B08")),
    (21.51, (13.65, 16.25), 18.65, ("A05", "B05", "A06", "B06")),
    (28.51, (20.65, 23.18), 25.78, ("A03", "B03", "A04", "B04")),
    (35.53, (29.50, 34.30), 32.57, ("A01", "B01", "A02", "B02")),
)
SLOT = 0.40                  # 半封闭罩有效开口 m²
FACE = 0.45                  # 初排平均面速，需按现场逸散源复测
ALLOW = 1.20
HOOD = math.ceil(SLOT*FACE*3600*ALLOW/100)*100
SUPPLY = 16000              # 单组最大送风量
SENSIBLE = 1.20*1.005/3600
ROOM = 30                    # 仅供比较的夏季车间排热计算温度，不作职业热暴露结论
JET = 20
MIN_JET = 16
DUCT_BOTTOM = 4790
TAP_X = 8.98
BRANCH_X = 9.93  # 支管中心。牛腿东端 x9.71，吊钩工作界 x10.19
BRANCH = {"A": (2810, 2950), "B": (3020, 3160)}  # 220×140 扁管，中心线与直管包络
BRANCH_HALF = .11
RISER_HALF = (.125, .20)                       # 250×400 立管
BAY_SIDE = 30.0                               # 平面南端相对车间模型坐标偏移



def saturated_h(t):
    p = 0.61094 * math.exp(17.625*t/(t+243.04))
    return 1.006*t + 0.622*p/(101.325-p)*(2501+1.86*t)


def thermal(heat, outdoor_wb, cop):
    """按一次通过的室外空气焓差选冷源，室内显热只用来核送风温差，不加第二遍。"""
    qv = SUPPLY * len(BAYS)
    ho = saturated_h(outdoor_wb)
    # 按送风机置于表冷段后估，计入风机温升。近饱和离盘管工况、忽略管路漏热。
    fan = qv/3600 * 850/.60/1000
    rise = fan/(SENSIBLE*qv)

    def coil(leave):
        return 1.2*qv/3600*(ho-saturated_h(leave-rise))

    cases = []
    for case in heat["cases"]:
        delta = case["sensible"]/(SENSIBLE*qv)
        supply = max(MIN_JET, min(JET, ROOM-delta))
        capacity = SENSIBLE*qv*(ROOM-supply)
        cases.append(dict(case, supply=supply, delta=delta, coil=coil(supply),
                          capacity=capacity, short=max(0,case["sensible"]-capacity)))
    reserve = math.ceil(max(coil(MIN_JET), max(c["coil"] for c in cases))/len(BAYS)/10)*10
    return dict(heat, fan=fan, rise=rise, ho=ho, room=ROOM, jet=JET, low=MIN_JET, wb=outdoor_wb,
                capacity=SENSIBLE*qv*(ROOM-JET), peak=SENSIBLE*qv*(ROOM-MIN_JET),
                reserve=reserve*len(BAYS), per=reserve, per_kw=round(reserve/cop,1),
                cases=cases, fresh=qv, cop=cop)


def design(machines, heat, rect, windows, wet_bulb, cop, cranes):
    by_tag = {m["name"].split()[0]: m for m in machines}
    tags = [a for bay in BAYS for a in bay[3]]
    if sorted(tags) != sorted(by_tag) or len(machines) != len(tags):
        raise ValueError("注塑机位有变，请逐机重新分配排风支管")
    molds = {m["id"]: m for g in cranes["cranes"] for m in g.get("molds", ())}
    thermal_data = thermal(heat, wet_bulb, cop)
    banks, runs, mouths, taps = [], [], [], []
    for n, (sy, hot, ty, assigned) in enumerate(BAYS, 1):
        if not any(a <= sy-1.50 and b >= sy+1.50 for a,b in windows["W"]):
            raise ValueError(("工业补风接口超出西窗跨",sy))
        if not windows["ld"] <= 2250 < 3100 <= windows["ld"]+windows["ch"]:
            raise ValueError("复核西窗标高")
        air, local, relief = "SF%02d"%n, "JF%02d"%n, "PF%02d"%n
        exhaust = HOOD*len(assigned)
        balance = SUPPLY-exhaust
        bank = dict(n=n, sf=air, jf=local, pf=relief, y=sy, tap=(TAP_X,ty),
                    tags=assigned, supply=SUPPLY, local=exhaust, general=balance)
        banks.append(bank)
        # 两条独立高位排热管，西外墙只作封闭引出接口。不得从外墙直排或与补风短路。
        for j, y in enumerate(hot):
            code = relief+"ab"[j]
            p = (13.30, y)
            runs.append(dict(id=code, name="排热", size=(1100,200), bottom=DUCT_BOTTOM,
                             pts=[p,(0.,y)], q=balance//2))
            mouths.append((code,p))
        runs.append(dict(id=local, name="集气", size=(400,250), bottom=4560,
                         pts=[bank["tap"],(0.,ty)], q=exhaust))
        for tag in assigned:
            x0,y0,x1,y1 = by_tag[tag]["rect"]
            # 罩口沿合模区的非操作侧，机背支管在设备内侧敷设，不把固定罩放到吊模中心线上。
            # 先在机尾升高，再从管廊顶、轨道梁底之间接至柱间立管。两排支管上下分层。
            m = molds[tag]
            yc = (y0+y1)/2
            if abs(yc-m["y"]-BAY_SIDE) > .01 or not x0 < m["x"] < x1:
                raise ValueError(("合模位置与机身不一致", tag))
            side = y0+.15 if m["op"] > 0 else y1-.15
            a = (m["x"], side)
            b = (10.32 if tag[0]=="A" else 9.16, side)
            # A07 紧邻立柱的西侧牛腿。支管位于东侧，以直线引到主管。
            c = (BRANCH_X, side)
            z = BRANCH[tag[0]]
            taps.append(dict(tag=tag, bank=local, q=HOOD, hood=a, tail=b, riser=bank["tap"],
                             stem=z, path=[a,b,c,(BRANCH_X,ty),bank["tap"]]))
    total = sum(b["supply"] for b in banks)
    local = sum(t["q"] for t in taps)
    general = sum(b["general"] for b in banks)
    if local+general != total or HOOD <= 0 or general < 0:
        raise ValueError("机台排放与补风量不平衡")
    return dict(key=FLOOR, rect=rect, area=(rect[2]-rect[0])*(rect[3]-rect[1]),
                thermal=thermal_data, banks=banks, taps=taps, mouths=mouths, runs=runs,
                supply=total, local=local, general=general)


def power(air):
    """每组回路及单台电功率。风机压头和效率只作配电预留，风管阻力和治理设备另核。"""
    t = air["thermal"]
    for bank in air["banks"]:
        yield bank["sf"], "工业全新风降温机组", t["per_kw"]+7.5, "冷源按 %d kW 冷量 / COP %g，另计送风机7.5 kW" % (t["per"],t["cop"])
        yield bank["jf"], "机台集气风机", 3., "每组4罩，压头1500 Pa，效率按0.60预估"
        yield bank["pf"], "高位排热风机", 5.5, "每组双支路，压头700 Pa，效率按0.60预估"

# 分层出图。图左为北，X 由西向东，Y 由南向北。
SF, JF, PF, LABEL = "暖-工业补风", "暖-机台集气", "暖-高位排热", "暖-工业标注"
LAYERS = [[SF, 152, "Continuous", 40], [JF, 202, "Continuous", 35],
          [PF, 32, "Continuous", 30], [LABEL, 7, "Continuous", 18]]


def draw(sh, msp, air, ducts=True):
    def line(points, layer):
        sh.poly([sh.P(*p) for p in points], layer, closed=False)

    def ring(p, r, layer):
        msp.add_circle(sh.P(*p), r, dxfattribs=dict(layer=layer))

    def label(t, x, y, h=220, rot=0, layer=LABEL):
        sh.text(t, *sh.P(x, y), h, layer, rot=rot)

    for b in air["banks"]:
        y = b["y"]
        sh.poly(sh.rect_pts([.20,y-1.50,.55,y+1.50]), SF)
        for offset in (-1.05,-.35,.35,1.05):
            p = y+offset
            line([(.20,p-.19),(.55,p-.19),(.55,p+.19),(.20,p+.19)], SF)
            end = p - (.63 if b["n"]==1 else .20)
            line([(.55,p),(1.50,end)], SF)
            line([(1.27,end+.21),(1.50,end),(1.23,end-.04)], SF)
        label(b["sf"]+"  16000", 2.20, y, 240, layer=SF)
        label("H2250~3100", 1.85, y, 210)
        if not ducts:
            ring((-.45,y), 165, SF)
            label("冷凝水", -.90, y, 185)
        tx, ty = b["tap"]
        sh.poly(sh.rect_pts([tx-.125,ty-.20,tx+.125,ty+.20]), JF)
        ring(b["tap"], 270, JF)
        if not ducts:
            label(b["jf"],tx+.47,ty,210,layer=JF)
    for t in air["taps"]:
        x,y = t["hood"]
        sh.poly(sh.rect_pts([x-.23,y-.12,x+.23,y+.12]), JF)
        line([(x-.23,y-.12),(x+.23,y+.12)],JF)
        line([(x+.23,y-.12),(x-.23,y+.12)],JF)
        line(t["path"],JF)
        ring(t["tail"],100,JF)
        label(t["tag"],x,y+(.49 if t["tag"][0]=="A" else -.49),230,layer=JF)
    if not ducts:
        return
    for r in air["runs"]:
        (x,y), _ = r["pts"]
        w = r["size"][0]/2000.
        layer = JF if r["id"].startswith("JF") else PF
        sh.poly(sh.rect_pts([0,y-w,x,y+w]),layer)
        line([(x-.33,y-w),(x,y+w)], layer)
        for pos in (3.2,x-1.1):
            line([(pos+.24,y+.14),(pos,y),(pos+.24,y-.14)],layer)
        # 管内标注。管顶另见标高表，所有主管均从设备下游引至西墙，密闭转接室外段。
        label("%s  %d×%d  %d  H%d" % (r["id"],*r["size"],r["q"],r["bottom"]),
              5.47, y, 218, 90)


def materials(air):
    t = air["thermal"]
    n, nt = len(air["banks"]),len(air["taps"])
    yield "SF 工业降温补风机组", "16000 m3/h，变频", "组", n, "全新风，单组预留冷量 %d kW，按焓差核" % t["per"]
    yield "西侧送风箱及可调喷口", "3000×850，每箱4个 D400", "套", n, "机外取风、保温隔汽、独立排凝"
    yield "JF 局部集气风机", "3200 m3/h，变频", "台", n, "接独立治理系统，阻力按工艺核"
    yield "机台半封闭罩及调节阀", "800 m3/h，逐机调平", "套", nt, "含快拆、测孔、软接、启停证明"
    yield "PF 高位排热风机", "12800 m3/h，变频", "台", n, "每台 2 路，单路 6400，联动补风"
    yield "JF 集气立管及合流箱", "250×400，四入一出", "套", n, "独立支撑，接高位干管"
    for tag, name in (("JF","机台集气"),("PF","高位排热")):
        rr = [r for r in air["runs"] if r["id"].startswith(tag)]
        yield tag+" "+name+"风管", "%d×%d"%rr[0]["size"], "m", round(sum(math.dist(*r["pts"]) for r in rr),1), "室内平段，室外接驳单列"
    yield "机台支管", "D180 转 220×140", "组", nt, "独立接管，材质按介质核，防静电跨接"
    yield "工艺废气收集净化系统", "合计处理量按 12800 m3/h 初筛", "项", 1, "含监测与排放，按树脂相容性分流"


def legacy_notes(air):
    th = air["thermal"]
    return [
        "注塑机台区不吊顶，梁板刷白色乳胶漆。不做整间洁净度检测。保留隔墙、风淋、货淋和更衣区。辅助用房空调单列。",
        "SF 西侧低位喷口向工位补风，避开罩口。占用期按热负荷和开机数调节冷量及送风。工艺排风先开后停，实测风量不足报警并联锁相应产污工序。",
        "JF 每机一罩，分组引到治理设施。PF 独立收集上部热空气。两者均不回用。严禁将外墙接口当作排放口。核查排气成分、环境许可、职业暴露及进排风间距。",
        "图示为工艺接口协调。机台散热按需用功率分档，送风 20℃ 时可带走显热 %.1f kW。峰值冷源上限 %d kW 仅为比选，按实测机台、水侧热量和室外焓值复核。" % (th["capacity"],th["reserve"]),
        "机背接管从供料管廊上方过，支管 A 排 H2810~2950、B 排 H3020~3160。主管走梁间，严禁穿梁。机罩、支吊架、梁窝、行车动界和室外荷载按现场与厂家图复核。"]
