# -*- coding: utf-8 -*-
"""各层高度控制表（建施-22）的内容：把分散在各图、布局数据和设备资料里的高度按楼层汇成一张表，make_permit_cd.py 画成图。

2026-12-15 施工协调会（飞书纪要）待办「标注图纸高度：补充所有缺失的高度参数，包含吊顶标高、彩钢板隔墙高度、桁架线槽铺设高度等」，
12-18 区分甲方指定做法、各专业图已有数据和会审建议。仅凭参考尺寸不能放线。
数从哪来：
  · 层高、梁底：make_cad_dxf.HEIGHTS（装修公司 11-13 实测，同各图左下角表）；
  · 洁净区（12-16 起不吊顶）、行车、连廊输送线：布局数据 CEIL26 / CRANE26.z / LINK_CONV.hi（_wms_layout_data.py，源头 layout.ts）；
  · 门洞：door_codes.py（同门窗表）；原材料仓防火门高 FIRE26.doorH；
  · 26栋1F 管廊、风口、设备高度：《注塑1F高度层级草图_20261204》（make_height_section.cjs）；
  · 26栋3F 无尘车间按 28栋2F 同类车间，吊顶及嵌入灯同高。开关插座取电施-12～23，灯具建议取电施-49。
  · 桥架建议为管综-02 表三的协调起点，不适用于吊顶内或设备运行范围，改线后须重核。
"""
GRID_MM = 3000      # 28栋一层原局部吊顶，卫生间另计
WC_MM = 2800
OFFICE_MM = 2800
GRID_DEPTH = 100    # 板及龙骨向上预留，独立于设备占位
OFFICE_ROOMS = ("办公区", "接待会议室", "生产/计划会议室", "小会议室", "接待区/吧台",
                "培训室/活动室", "文控/法规室", "留样室", "实验室", "机房", "验货房")
CLEAN_MM = 2800     # 完成面至密封吊顶下表面，板厚往上加，不能从净高里扣
CLEAN_PANEL = 50
CLEAN_TOP = CLEAN_MM + CLEAN_PANEL
# 仅洁净车间和更衣区。检修面朝室内，板厚上加，设备及空轨独立支承。
CLEAN_BOARD = "600×600 不上人密封无尘板吊顶"
CLEAN_SERVICE = "末端从室内侧拆换，阀件及接线处设齐平密封检修口，禁止踩踏吊顶"
CLEAN_KEYS = ("26栋3F","28栋2F")
TRACK_HALF = .45  # 米。600×400 箱、620×420 车体偏转时，外角旋转半径约 375 mm
TRACK_FLOOR = 2200
CLEAN_TRACK = 2680
CLEAN_VEHICLE = 2750
STATIC_TOTE = 2220
DESIGN_TOTE_H = 300  # 兼容 280 箱，按最大 300 占位，超高另核


def track_z(key):
    """依次为轨道中心、运动部件最高点控制值。不是设备厂家的实测值。"""
    if key in CLEAN_KEYS:
        return CLEAN_TRACK, CLEAN_VEHICLE
    if key == "26栋2F":
        return 2850,3000
    raise KeyError(key)


def track_note(key):
    return "轨中暂按 %d，车轨顶≤%d，满载运行箱底≥%d" % (*track_z(key),TRACK_FLOOR)



def panel_height(key):
    if key in CLEAN_KEYS:
        return CLEAN_MM
    return {"28栋1F": GRID_MM, "28栋3F": OFFICE_MM}.get(key)


REVIEW = "建议"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
TITLE = "各层高度控制表"
NOTES = [
    "注：标高自各层地面完成面起算，单位 mm。隔板及隔间门板高不含离地缝。灯具取灯底，桥架取含支架的底部，开关插座建议量至面板中心。",
    "    蓝色格中标“建议”的项目为会审值，供排布与复核。标“估”或“待厂家”的项目按设备深化图复核。净空不足时先调整路由，经专业设计确认后放线。",
]


def wc_row(key):
    """12-17 卫生间顶棚 / 厕位隔断这一格：没有卫生间的写「—」。"""
    import make_cad_dxf as M
    wc = M.toilets().get(key)
    if not wc:
        return "—（本层没有卫生间）"
    c = wc["ceil"]
    n = {}
    for r in wc["rooms"]:
        for k_, v in (r.get("count") or {}).items():
            n[k_] = n.get(k_, 0) + v
    fx = "、".join("%s %d" % (k_.replace("蹲便器", "蹲位"), v) for k_, v in n.items())
    ceil = "%s，底 %d" % (c["text"], round(c["h"] * 1000)) if c.get("h") else c["text"]
    return "隔板及隔间门板高%d；%s；%s" % (M.FU.WC_PANEL_MM, fx, ceil)


def table():
    """→ (表头, [(项目, [六层各一格], 依据 / 状态)])。相邻几层内容一样的，画图时并成一格。"""
    import make_cad_dxf as M
    import door_codes as DC
    W = M._wms()
    H = M.HEIGHTS
    c26 = W.get("CEIL26") or {}
    cz = M.clean26(W)                                      # 12-16 甲方「注塑车间不做吊顶了」：洁净区保留、不吊顶（cz["none"]），隔墙封到梁底 / 楼板底
    ch = cz["top"] if cz["none"] else cz["h"]              # 洁净隔墙墙顶：吊顶底，或（不吊顶）楼板底
    low = cz["low"] or 4350                                # 不吊顶时洁净区顶上的灯、风口最低点（行车主梁顶以上）
    gir1 = int(round((((W.get("CRANE26") or {}).get("z") or {}).get("gir1", 4.18)) * 1000))
    z = {k: int(round(v * 1000)) for k, v in ((W.get("CRANE26") or {}).get("z") or {}).items()}
    hi = {k: int(round(v * 1000)) for k, v in ((W.get("LINK_CONV") or {}).get("hi") or {}).items() if k in ("up", "dn", "clear")}
    f26 = W.get("FIRE26") or {}
    fdoor = "%d×%d" % (round(f26.get("doorW", 2.0) * 1000), round(f26.get("doorH", 2.1) * 1000))
    link = {k: next((i for i in DC.floor_items(k) if i["link"]), None) for k in ("26栋1F", "28栋1F")}
    lk = lambda k: link[k]["size"] if link[k] else "—"
    feed = next((i for i in DC.floor_items("26栋1F") if i["ext"] and not i["link"] and "进料" in i["name"]), None)
    box_top = hi.get("up", 2940) + 310                    # 箱顶 = 上层台面 + 箱高约 0.31（layout.ts LINK_CONV 注释）
    lift_top = hi.get("up", 2940) + 550                   # 提升机顶 = 上层台面 + 约 0.55（同上：up 2.94 → 3.49）
    pn = [q for q in (W.get("PART26") or []) if q.get("name") == "洁净隔墙（北）"]   # 输送线穿墙口：北隔墙在这里分上下两截（layout.ts PART26）
    hole = None                                            # 同一段墙（rect 相同）下面一截到 h、上面一截从 z0 起，中间就是穿墙口；输送线那一段的口底在输送线底下净高附近
    for lo in pn:
        for up_ in pn:
            if lo is not up_ and lo.get("rect") == up_.get("rect") and not lo.get("z0") and up_.get("z0", 0) > lo.get("h", 9) \
                    and abs(lo["h"] * 1000 - hi.get("clear", 2400)) <= 100:
                hole = (int(round(lo["h"] * 1000)), int(round(up_["z0"] * 1000)))
    if hole is None:
        hole = (hi.get("clear", 2400) - 50, hi.get("clear", 2400) + 1150)
    from service_levels import TRAY_UNDER
    grid = "600×600 无尘板吊顶，底 %d" % GRID_MM
    recessed = "有吊顶处灯具嵌入，灯面齐平 %d" % OFFICE_MM
    clean_grid = "不上人密封无尘板吊顶，底 %d，板厚 %d 向上，顶 %d（600×600）" % (CLEAN_MM,CLEAN_PANEL,CLEAN_TOP)
    clean_lights = "车间及更衣灯具嵌入，灯面齐平 %d" % CLEAN_MM
    ac_upper = "十万级车间用净化空调，风口齐平 %d。回风柱通顶接管，百叶150～1050。明装机面2800避轨" % CLEAN_MM
    fls = "风淋占地1400×2000，两端门净高≥%d。嵌墙洞高暂留%d，厂家复核" % (DC.SHOWER_CLEAR, DC.SHOWER_H)
    rows = [
        ("层高", [str(H[k][0]) for k in ORDER], "装修公司 2026-11-13 实测，同各图左下角表；放线前现场复核"),
        ("主梁底 / 副梁底", ["%d / %d" % (H[k][1], H[k][2]) for k in ORDER], "同上。28栋1F 主梁底低于副梁底，和其它层相反，现场核"),
        ("吊顶做法、吊顶底标高", [
            ("注塑车间不吊顶，原顶及梁刷白色乳胶漆。注塑围护区约 %d ㎡，面层不起尘、耐擦洗，缝隙密封" % round(c26.get("area", 0))
             if cz["none"] else "洁净区彩钢板吊顶，底 %d。其余原顶刷白色乳胶漆" % ch),
            "卫生间吊顶底 2800。其余不吊顶，原顶刷白色乳胶漆",
            clean_grid + "。十万级车间、更衣区适用。卫生间 2800，余原顶刷白",
            "卫生间吊顶底 2800。其余局部" + grid + "。明顶喷漆",
            clean_grid + "。十万级车间、更衣区适用。卫生间 2800，余原顶喷漆",
            "600×600 无尘板吊顶，底 %d。接待会议室石膏板及卫生间同高。明顶喷漆" % OFFICE_MM],
         "装施-20～25。洁净区按地面完成面量至吊顶下表面，室内侧检修。"
         + ("26栋1F 最低梁底 %d，距行车主梁顶 %d" % (cz["beam"], cz["beam"] - gir1) if cz["none"] else "行车主梁顶 %d，复核吊顶净空" % gir1)),
        # 12-17 用户「我们的图纸卫生间都没标注好，蹲位、隔板、吊顶 高度这些」：卫生间顶棚、厕位隔断（数取 模型/卫生间_匠芯1128.json，export_toilets.py 从匠芯 11-28 图取）
        ("卫生间隔板及顶棚", [wc_row(k) for k in ORDER],
         "装修公司翻新各层卫生间。28栋三层男女卫各改一坐便器。顶面防潮，隔板材质和底缝先做样板"),
        ("新砌隔墙、防火墙 墙顶", ["砌到梁底 / 楼板底；防火墙、防火隔墙到楼板底或梁底，顶部不留缝"] * 6, "施工图设计说明 五（建施-01）"),
        ("彩钢板隔墙、洁净隔墙 墙顶",
         [("封至梁底或板底，按实测收口。输送线穿墙处上下两截（0–%d、%d 以上）" % hole if cz["none"]
           else "到洁净吊顶底 %d；连廊输送线穿墙处分上下两截（0–%d、%d–%d）" % (ch, hole[0], hole[1], ch))] + ["做到顶，不做半高墙：有吊顶的到吊顶底，没有吊顶的到梁底 / 楼板底"] * 5,
         "12-15 会议：彩钢板隔墙全部做到顶，留观察窗"),
        ("观察窗 窗台 / 窗顶", [
            # 12-17「这里全部都要开观察窗，离地面80的距离开始装」：东隔墙 A 门南边 3 樘、供料区 / 原材料仓西墙 6 樘窗台 800
            # 12-17 品质室并进原材料仓、南头还原成两间：「品质室观察窗」去掉，「办公室（南）」分成品质办公室 / 注塑办公室
            # 同日「观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」：26栋1F 洁净隔墙、防火墙上的观察窗都是 800 / 2600
            "注塑区彩钢板隔墙观察窗 800 / 2600；中央供料区、原材料仓西墙甲级防火观察窗 800 / 2600；"
            "品质办公室、注塑办公室防火窗 880 / 2780（原窗洞原样换窗）",   # 12-17「两个门都按照原来未拆的大小来！」：品质办公室门回原门洞，原窗洞恢复成窗。此前「品质办公室防火窗 880 / 2100（原门洞改…）」
            "洁净隔墙观察窗 1000 / 2200", "洁净隔墙观察窗 1000 / 2200", "检验区观察窗 900 / 2400", "洁净隔墙观察窗 1000 / 2200", "洁净隔墙观察窗 1000 / 2200"],
         "施工图设计说明 五；窗的位置、宽度见新建墙体图（建施-10～15）"),
        ("门洞高度（通用）", ["普通门洞预留高 %d，完成面净高 %d。疏散门（楼梯间的门、外墙疏散门、房间通向疏散走道的门）完成后净高不小于 %d，洞口预留高由消防设计核定。"
                       "每樘门的洞口宽×高见门窗表（建施-03）和新建墙体图门旁标注" % (DC.DOOR_H, DC.DOOR_H_FIN, DC.EVAC_CLEAR)] * 6,
         "12-15 会议：门洞统一留 2100、完成面 2050；疏散、消防门按标准。GB 55037-2022"),
        ("特殊门洞", [
            # 12-17「这个门也不要了」：原材料仓外墙进料门取消，没有就不写。此前固定写「、外墙进料门 %s」
            "原材料仓防火门 %s%s；货淋室门 2400×2500（外皮高 3000）；风淋门净高≥2100。西南原洞及外门150高门槛处复测。连廊门洞 %s；输送线穿墙口 %d–%d；"
            "现有西北卷帘门洞高 3000、西侧装卸口 4700" % (fdoor, ("、外墙进料门 " + feed["size"]) if feed else "", lk("26栋1F"), hole[0], hole[1]),
            "吊装口卷帘门 3250×3400（实测图标注）",
            fls,
            "连廊门洞 %s（现有窗洞拆到地面）；仓库卷帘门洞 / 快速卷帘门高 %d（仓储机器人高 3570，甲方 12-16 定）" % (lk("28栋1F"), DC.WH_ROLL_H),
            fls, "—"],
         "连廊门洞高 %d：甲方 12-15 定（会上说留 3000）。" % DC.LINK_H
         + ("输送线按底下净高 %d 算箱顶约 %d，比洞口高 %d，输送线高度要调低" % (hi.get("clear", 2400), box_top, box_top - DC.LINK_H) if box_top > DC.LINK_H
            else "架高输送线箱顶约 %d，离洞口顶 %d" % (box_top, DC.LINK_H - box_top))),
        ("灯具安装高度", [
            ("防尘灯明装。注塑区及行车跨内最低点≥%d，优先装在梁间。其余大厅建议 4000，小房间建议 3000" % low
             if cz["none"] else "洁净灯嵌入吊顶 %d，模仓灯底≥4350，其余大厅建议 4000" % ch),
            "卫生间灯面 2800。车间建议灯底 3000，避开轨道，灯底不低于轨顶",
            clean_lights + "。明装灯底 3000",
            "高架巷道建议灯底 4000。低架区避开机器人后可用 3000。局部吊顶齐平，卫生间 2800",
            clean_lights + "。明装灯底 3000",
            recessed + "。无吊顶处建议灯底 3000"],
         "装施-26～31、电施-49。空轨中心线两侧各预留 450 不布灯。按实际货高、灯具配光及作业面复算照度"),
        ("桥架、线槽、管廊",
         [REVIEW + ("供料管廊2250～2750。桥架底%d，西行及行车跨内底4350" if k=="26栋1F"
           else "桥架底≥%d，高架区上方避低梁" if k=="28栋1F"
           else "桥架底%d，走梁间，避轨道吊点" if k in ("26栋2F","26栋3F","28栋2F")
           else "桥架底%d，走梁间") % TRAY_UNDER[k] for k in ORDER],
         "管综-02 表三。桥架含横担，顶上留300。与结构梁、轨道吊点联合复核"),
        ("开关、插座", ["照明开关 1300。A 型插座 350，B 型插座 1100，空调插座 2700。家具插座随家具，设备专用点按接口图"] * 6,
         "电施-12～23。洁净区密闭带盖，潮湿区另核"),
        ("空调、风口", [
            "工业补风2250～3100。高位集气干管底4560，排热底4790。辅助机面N01/03/05为4400，其余3000",
            "卫生间排风口 2800。车间建议机组明装，面板 2800，避开轨道",
            ac_upper,
            "局部吊顶齐平3000，N01、N02机面4000，其余3000。避高架及物流通道",
            ac_upper,
            "吊顶处嵌入齐平 2800。无吊顶处建议面板 2800"],
         "天花机标高仅用于保留机组。暖通核对机型、冷凝水坡度、检修和送风。净化区设备另核"),
        ("行车、天车", [
            "行车 3 台（估，待厂家）：牛腿 2800–%d，轨顶 %d，主梁 %d–%d，吊钩最高 %d" % (z.get("beam0", 3200), z.get("rail", 3680), z.get("gir0", 3700), z.get("gir1", 4180), z.get("hook", 3050)),
            track_note("26栋2F")+"。核吊点",
            track_note("26栋3F")+"。仅限专用输送带，吊点独立密封",
            "—",
            track_note("28栋2F")+"。仅限专用输送带，核低净空小车",
            "—"],
         "《行车对装修的调整清单》《天车对装修的调整清单》"),
        ("输送线", [
            "连廊输送线架高段：底下净高 %d，下层 / 上层台面 %d / %d，箱顶约 %d，提升机顶约 %d" % (hi.get("clear", 2400), hi.get("dn", 2540), hi.get("up", 2940), box_top, lift_top),
            "垂直输送机井道隔墙到楼板底，进出箱口高度按厂家井道图",
            "垂直输送机井道隔墙到楼板底，进出箱口高度按厂家井道图",
            "连廊输送线架高段同 26栋1F；入库输送线台面 760",
            "垂直输送机井道隔墙到楼板底，进出箱口高度按厂家井道图",
            "—"],
         "布局数据（待设备厂家出图）"),
        ("设备、货架高度（定灯和桥架时用）", [
            "注塑机含料斗 1700–2400，机械手最高约 2580；模具架 2000",
            "—", "—",
            "料箱货架、横梁式托盘货架顶约 3600；层板货架 2000–2400",
            "—", "—"],
         "《注塑1F高度层级草图》、仓储方案"),
    ]
    return ["项目"] + ORDER + ["依据 / 状态"], rows


if __name__ == "__main__":
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault("RT_CD", "1")
    head, rows = table()
    for nm, cells, src in rows:
        print("■", nm)
        for k, c in zip(ORDER, cells):
            print("   ", k, c)
        print("    依据：", src)
    print("建议格数：", sum(REVIEW in c for _n, cells, _s in rows for c in cells))
