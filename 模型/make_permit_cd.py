# -*- coding: utf-8 -*-
"""稔田厂区装修工程 建筑（装修）施工图（报建用）整套：目录、施工图设计说明、门窗表 + 拆除墙体图、新建墙体图、平面布置图。

2026-12-03 晚 用户看了 报建墙体图 里的平面布置图：「我要的是施工图，可以提交报建的。还有你这些文字说明不要挡住了图纸」。
做法：make_cad_dxf.py 的施工图模式（RT_CD=1）——图上不放说明、图签按施工图（建设单位 / 工程名称 / 图名 / 建施图号 / 比例 / 日期 /
阶段 施工图 / 专业 + 设计、校对、审核、审定空格 + 设计单位出图章空框，人名和章留给设计单位）；各图的专项说明经旁注文件
（RT_CD_LOG）收集，汇总进 建施-01、02《施工图设计说明》。三类图用子进程跑（同一时刻的模型）：
  拆除墙体图  make_permit_walls.py RT_PW_KIND=demo  建施-04～09
  新建墙体图  make_permit_walls.py RT_PW_KIND=new   建施-10～15
  平面布置图  make_cad_dxf.py                        建施-16～21
本脚本再出 建施-00 目录、01 / 02 设计说明、03 门窗表、22 各层高度控制表（DXF），全部按图框用 PyMuPDF 渲成 A3，合成一个 PDF。
2026-12-15 施工协调会（飞书纪要）：门的编号和洞口宽×高标到墙体图上（door_codes.py，和门窗表同一份数据）；加 建施-22 各层高度控制表（height_table.py）。
出：布局规划/报建施工图/ 下四个 DXF + 《稔田厂区装修工程建筑施工图（报建）_<日期>.pdf》。PDF 由 Python 写出会被 DLP 加密，另行明文写回。
RT_CD_OUT 改输出目录（试跑）。
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from collections import OrderedDict, defaultdict
from concurrent.futures import ProcessPoolExecutor

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import LineString, box as sbox

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

DATE = os.environ.get("RT_CAD_DATE") or __import__("datetime").date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_CD_OUT") or os.path.join(ROOT, "模型", "_出图", "报建施工图")
OWNER = "深圳市开颜医疗器械有限公司"
PROJECT = "稔田厂区（26栋、28栋）装修工程"
ORDER = ["26栋1F", "26栋2F", "26栋3F", "28栋1F", "28栋2F", "28栋3F"]
CNF = {"1F": "一层", "2F": "二层", "3F": "三层"}
SETS = [  # 册名, 起始图号, 命令（脚本, 额外环境变量）, 输出 DXF 名
    ("拆除墙体图", 4, ("make_permit_walls.py", {"RT_PW_KIND": "demo"}), "稔田厂区拆除墙体图_%s.dxf"),
    ("新建墙体图", 10, ("make_permit_walls.py", {"RT_PW_KIND": "new"}), "稔田厂区新建墙体图_%s.dxf"),
    ("平面布置图", 16, ("make_cad_dxf.py", {}), "稔田厂区平面布置图_%s.dxf"),
]
FRONT = "稔田厂区施工图目录说明门窗表_%s.dxf"


def say(*a):
    print(*a, flush=True)


def text_w(s, h):
    return sum(h * (0.8 if ord(c) > 0x2E80 else 0.48) for c in s) * 1.4


def wrap(s, h, maxw):
    out, cur = [], ""
    for ch in s:
        if text_w(cur + ch, h) * 1.12 > maxw and cur:             # 黑体实际比估算宽，留余量，免得出栏
            out.append(cur)
            cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


def wrap_tok(s, h, maxw):
    """同 wrap，但不在一串数字 / 字母 / 符号中间断行（4250、2540 / 2940、600×600 这种不拆成两行）。"""
    toks, cur = [], ""
    for ch in s:
        glue = ord(ch) < 0x2E80 and ch != " " or ch in "×–—～"
        if cur and ch in "，。；、：）》」！？":                  # 标点不放在行首：跟着前一个字
            cur += ch
        elif glue and cur and (ord(cur[-1]) < 0x2E80 and cur[-1] != " " or cur[-1] in "×–—～"):
            cur += ch
        else:
            if cur:
                toks.append(cur)
            cur = ch
    if cur:
        toks.append(cur)
    out, line = [], ""
    for t in toks:
        if line and text_w(line + t, h) * 1.12 > maxw:
            out.append(line.rstrip())
            line = t.lstrip() if t != " " else ""
        else:
            line += t
    if line.strip():
        out.append(line.rstrip())
    return out or [""]


# ============================================================================ 1. 三类图（子进程，施工图模式）
def run_sets(tmp):
    os.makedirs(OUTDIR, exist_ok=True)
    procs = []
    for name, start, (script, extra), fname in SETS:
        env = dict(os.environ, RT_CD="1", RT_CD_SET=name, RT_CD_NO_START=str(start), RT_CD_LOG=os.path.join(tmp, "%s.jsonl" % name), PYTHONIOENCODING="utf-8")
        env.update(extra)
        out = os.path.join(OUTDIR, fname % TAG)
        if script == "make_cad_dxf.py":
            env["RT_CAD_OUT"] = out
            env.pop("RT_CAD_ONLY", None)
        else:
            env["RT_PW_OUT"] = OUTDIR
        lg = open(os.path.join(tmp, "%s.log" % name), "w", encoding="utf-8")
        procs.append((name, out, subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, script)], cwd=HERE, env=env, stdout=lg, stderr=subprocess.STDOUT), lg))
    res = []
    for name, out, p, lg in procs:
        rc = p.wait()
        lg.close()
        log = open(os.path.join(tmp, "%s.log" % name), encoding="utf-8").read()
        if rc != 0:
            raise SystemExit("%s 出错：\n%s" % (name, log[-3000:]))
        recs = [json.loads(l) for l in open(os.path.join(tmp, "%s.jsonl" % name), encoding="utf-8")]
        for r in recs:
            r["title"] = r["title"].replace("平面布置图", name)
        res.append((name, out, recs))
        say("  %s：%d 张，%s" % (name, len(recs), out))
    return res


# ============================================================================ 2. 门窗表
def door_schedule():
    """12-15 挪到 door_codes.py（墙体图门旁的编号、尺寸和本表用同一份数据）；修了同号并行、货梯门算成平开门、连廊门洞不在表里三处。"""
    import door_codes
    return door_codes.schedule_rows()


# ============================================================================ 3. 设计说明文字
def design_notes(sets):
    import make_fire_dxf as F
    import make_cad_dxf as M
    S = {}
    try:
        for k in ORDER:
            S[k] = F.floor_fire(k, M.floor_data(k))
    except Exception as e:                                 # 消防汇总只用来写面积，出不来也不影响
        say("  消防汇总没出来：%s" % e)
    area = sum(v["area"] for v in S.values()) if S else 0
    G = []
    G.append(("一、工程概况", [
        "建设单位：%s。工程名称：%s。建设地点：深圳市宝安区福海街道稔田社区工业区 28 号园区 26栋、28栋。" % (OWNER, PROJECT),
        "工程性质：既有厂房内部装修及使用功能调整（二次装修），不改动承重结构；外墙仅按本图新开 / 封堵门洞。两栋两侧之间的连廊为雨棚 + 毛玻璃通道（另见消防报建底图 XF-14）。",
        "规模：两栋各 3 层，按实测外形计每层约 1,310～1,354 ㎡，合计约 %s ㎡。使用功能：26栋 1F 注塑车间（工业降温及补排风、原料暂存间）、2F / 3F 组装与包装车间；28栋 1F 智能仓储仓库，2F 组装与包装车间，3F 试产车间、实验室、办公。" % format(round(area), ",") if area else "规模：两栋各 3 层。",
        "建筑分类：多层厂房（28栋1F 为仓库），耐火等级按二级（以原建筑消防验收资料为准）；火灾危险性按丙类（28栋1F 按丙类 2 项仓库）。"]))
    G.append(("二、设计依据", [
        "甲方 2026-12-03 报建差异确认定版（墙、门、洞口逐条确认）及 2026-12-04 调整（26栋2F 茶水间不做南墙和门）、2026-12-16 调整（26栋2F 车间（中）↔ 裁切 / 绣花车间新开门，26栋3F 茶水间不做门和南墙）；装修公司实测原始平面图（2026-11-13，本套结构底图）；装修公司施工图（2026-11-28 / 11-30）。",
        "GB 55037-2022《建筑防火通用规范》；GB 50016-2014（2018 年版）《建筑设计防火规范》；GB 50222-2017《建筑内部装修设计防火规范》；GB 50073-2013《洁净厂房设计规范》；"
        "GB 50210-2018《建筑装饰装修工程质量验收标准》；GB 50325-2020《民用建筑工程室内环境污染控制标准》；GB 50354-2005《建筑内部装修防火施工及验收规范》；GB 12955-2008《防火门》；GB 16809-2008《防火窗》；"
        "医疗器械生产质量管理规范（2025 年修订）及洁净室（区）检查要点。"]))
    G.append(("三、设计范围和图纸组成", [
        "本套为建筑（装修）专业：拆除墙体图（建施-04～09）、新建墙体图（建施-10～15）、平面布置图（建施-16～21）、门窗表（建施-03）、各层高度控制表（建施-22）。",
        "地面铺装、天花、灯具、开关插座、空调、弱电见装修公司施工图；给排水、电气、暖通（注塑机台区独立补排风，楼上两处十万级车间设净化空调）、消防（原喷淋复核、消火栓、防排烟、报警、应急照明）由相应专业设计出图。消防专篇底图见《稔田厂区消防报建底图》XF-00～14（另册）。",
        "尺寸单位为 mm，标高单位为 m；门窗标高从本层楼地面完成面起算，记作 H+x.xxx（H = 本层楼地面完成面标高）；图中坐标、尺寸以实测图为准，施工前现场复核，有出入时及时通知设计单位。图左为北。"]))
    G.append(("四、拆除工程", [
        "26栋首层西南梯下小间内隔墙含门窗拟拆，不增墙门。风淋贴墙对原洞，结构和消防核定前不得施工。只拆非承重隔墙；柱、梁、楼板、外墙、楼梯间和货梯井的墙不得拆改（除图中外墙开洞、垂直输送机楼板开洞外）。拆除前核实墙内管线、开关插座、消防设施，拆除后修补地面、墙面、顶棚。",
        "外墙开洞（连廊门洞、新开外门）须经结构复核，按要求加过梁或加固后再开；封堵门洞用与原墙同厚的砌块，与原墙拉结。",
        "垂直输送机楼板开洞（26栋 2F、3F 楼板，28栋 2F 楼板，各约 1300 × 1100，见拆除墙体图叉线框）：新开洞，须原结构设计单位或有资质单位复核，洞边按要求加设钢梁 / 加固后再开，开洞前探明楼板内管线；各层洞口上下对齐，最终尺寸以设备厂家井道图为准。"]))
    G.append(("五、墙体工程", [
        "非洁净区图示新砌隔墙：轻质砖 / 加气混凝土砌块，厚度按图，砌至梁底或楼板底，顶部斜砌顶紧或柔性封堵；与原有墙、柱用拉结筋连接，门洞上设过梁。",
        "防火墙：200 厚砌块，耐火极限 ≥ 3.00 h，基础落在楼地面结构上、砌至梁底 / 楼板底，管线不穿越；防火隔墙：耐火极限 ≥ 2.00 h（厂房内办公室等 ≥ 2.50 h），砌至楼板底。",
        "垂直输送机井道：各层用 100 厚防火隔墙（耐火极限 ≥ 1.00 h，A 级）围合到楼板底，进出箱口设防火卷帘（与火灾报警联动），井道内不得敷设其他管线。",
        "装配式隔墙：岩棉夹芯板（A 级），可拆装；洁净隔墙：彩钢板岩棉芯（A 级）做到顶（有吊顶的到吊顶底；26栋一层注塑区不吊顶，封到梁底 / 楼板底，顶部封严），不得用聚苯、聚氨酯等可燃芯材，板缝密封；观察窗窗台 1.0 m、窗顶 2.2 m（26栋一层注塑车间的观察窗窗台 0.8 m、窗高 1.8 m、窗顶 2.6 m）。"
        "26栋一层中央供料区、原材料仓西墙（防火墙）的观察窗为不可开启的甲级防火窗，窗台 0.8 m、窗顶 2.6 m，窗间墙 0.3 m 设构造柱（结构复核）。",
        "26栋三层、28栋二层十万级组装车间及更衣区新隔墙均为 JQ 岩棉芯洁净彩钢板，数字为墙体总厚 mm。J01～J11 为每层固定观察窗，做法见建施-03。更衣区不透视。洁净地坪、密封吊顶、净化空调，更衣区单独核定压差。与一般生产区分隔的墙及相应顶棚按耐火≥1.00 h 设计，防火分隔封至梁板底，门窗与墙体整套核验，穿墙、穿顶处密封及防火封堵，另有更严要求从严。",
        "26栋三层、28栋二、三层男女卫各留洞800×2100，不装门扇，保留隔间门。仅28栋三层男卫靠洗手台、女卫南端各改短款水箱坐便器，出墙≤590，复测坑距及门扇净距。其余按匠芯。"
        f"卫生间隔板和隔间门板高均为 {M.FU.WC_PANEL_MM} mm（不含离地间隙）。离地间隙及材质由匠芯在施工前确认。"
        "顶棚：28栋 600×600 无尘板吊顶 H+3.000，26栋 不吊顶、原顶白色乳胶漆（同匠芯 11-28 天花布置图）；地面防滑砖向地漏找坡≥1%，墙面满贴瓷砖，墙地防水、管根密封，门口防外溢，施工后做蓄水和排水检验。",
        "墙体材料、做法与装修公司施工图不一致时，以本图墙体位置和本说明做法为准，面层做法按装修公司施工图。"]))
    G.append(("六、门窗工程", [
        "门窗编号、尺寸、数量见门窗表（建施-03）；每樘门的编号和洞口宽×高标在新建墙体图（建施-10～15）门旁，原有墙上开的门洞、外墙开的洞标在拆除墙体图（建施-04～09）。门窗洞口尺寸以现场为准，制作前复核。",
        "门洞高度（2026-12-15 施工协调会）：普通门洞预留高 2100，完成面净高 2050；连廊输送线门洞高度见门窗表（DK 行及备注）；仓库（28栋1F）卷帘门洞、快速卷帘门高 4000（仓储机器人高 3570，甲方 12-16 定），吊装口卷帘门 3250×3400。"
        "疏散门（楼梯间的门、外墙疏散门、房间通向疏散走道的门）完成后净高不应小于 2100（GB 55037-2022），这些门的洞口预留高度由消防设计核定后再砌过梁。",
        "防火门符合 GB 12955-2024，防火窗符合 GB 16809-2008；疏散楼梯间门为乙级防火门，原料暂存间（丙类中间仓库）门、28栋一层电池仓门为甲级防火门。防火门常闭，带闭门器，双扇的加顺序器；需常开的应与火灾报警联动关闭并反馈信号。",
        "门窗尺寸和标高（2026-12-16）：各平面图每樘门、每段窗旁注两行——编号、宽×高（mm），标高（m）；门底均为本层楼地面完成面 H±0.000，门顶标高 = 门洞预留高，同门窗表「标高」栏；窗注窗台、窗顶标高。"
        "不改的原有门窗（外墙窗、原有门洞）图上不标，保持原状；门窗表里的门装在原有洞口、原洞口高度不同的，旁注「原门洞高」，按门窗表砌过梁或封堵上口；28栋1F 仓库卷帘门洞按 4 m 高（机器人高 3.6 m），原洞口不够高的要改，放样时实量复核。",
        "疏散门一律平开、向疏散方向开启，不得用推拉门、卷帘门、转门；人员密集处的疏散门装推杠锁、在火灾时不用钥匙从内侧开启。",
        "建施平面中浅青为人员风淋、浅橙为货淋，均按设备外形投影。架高货淋下方墙体保留。人员风淋占地1400×2000，两端门净高≥2100。原洞、门框、互锁和检修空间按厂家图复核。玻璃隔断、观察窗用安全玻璃（钢化或夹胶）；洁净区门窗密封，门与地面缝隙按洁净要求处理。"]))
    G.append(("七、消防", [
        "防火分区、安全出口、疏散距离、疏散宽度、防火分隔见《消防报建底图》XF-02～07 和《消防设计说明（底图草稿）》，以消防设计单位出图为准。",
        "疏散楼梯为封闭楼梯间；本次不做二次喷淋，28栋1F 按仓库核验原自动喷水保护；垂直输送机井道防火分隔；两栋间距、厂房内办公室独立安全出口等待核事项由消防设计核定。"]))
    G.append(("八、室内装修和其他", [
        "装修公司负责两栋各层两端楼梯间和全部现有卫生间翻新，含基层、面层、洁具五金、隔断、配套水电、照明排风和收口。楼梯踏步与平台铺防滑砖，前缘做防滑槽，墙顶及梯板底刷 A 级无机涂料。保留楼梯结构，复核完成面踏步、净宽和防火门净空。",
        "装修材料燃烧性能等级按 GB 50222-2017 厂房、仓库一章，洁净车间及劳动密集型丙类车间取较严一档；疏散楼梯间、疏散走道的顶棚、墙面、地面用 A 级。",
        "室内环境污染物控制按 GB 50325-2020；施工质量验收按 GB 50210-2018、GB 50354-2005。未尽事宜按国家现行规范和装修公司施工图执行。",
        "本套图须经有资质的设计单位复核、签字并加盖出图专用章、注册章后方可用于报建和施工。"]))
    secs = []
    for name, recs in [(n, r) for n, _o, r in sets]:
        items = []
        cnt = defaultdict(int)
        for r in recs:
            for t in set(r["notes"]):
                cnt[t] += 1
        common = [t for t in recs[0]["notes"] if cnt[t] == len(recs)] if recs else []     # 每张都一样的说明只写一次
        for t in common:
            items.append("本册各图：%s" % t)
        for r in recs:
            own = [t for t in r["notes"] if t not in common]
            for i, t in enumerate(own):
                items.append("%s %s：%s" % (r["no"], r["title"], t) if i == 0 else "    %s" % t)
        if items:
            secs.append(("九、各图专项说明（%s）" % name if not secs else "　　各图专项说明（%s）" % name, items))
    return G + secs


# ============================================================================ 4. 前置图（目录、说明、门窗表）DXF，1:1（图纸 mm）
def front_dxf(sets, sched, notes, path):
    doc = ezdxf.new("R2010", setup=True, units=ezdxf.units.MM)
    doc.styles.add("RT_HEI", font="simhei.ttf")
    for nm, col in (("稔田-图框", 7), ("稔田-图框细线", 7), ("稔田-说明", 7)):
        doc.layers.add(nm, color=col, lineweight=50 if nm == "稔田-图框" else 18)
    msp = doc.modelspace()
    frames = []

    def T(s, x, y, h, align=TA.BOTTOM_LEFT):
        t = msp.add_text(s, height=h, dxfattribs=dict(layer="稔田-说明", style="RT_HEI", width=0.8))
        t.set_placement((x, y), align=align)

    def R(x0, y0, x1, y1, lay="稔田-图框细线"):
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs=dict(layer=lay))

    def sheet(i, no, title):
        """第 i 张：图框 + 施工图图签；返回可用区域 (x0, y0, x1, y1)。"""
        fx0, fy0 = i * 460.0, 0.0
        fx1, fy1 = fx0 + 420, 297.0
        R(fx0, fy0, fx1, fy1)
        ix0, iy0, ix1, iy1 = fx0 + 25, 5.0, fx1 - 5, fy1 - 5
        R(ix0, iy0, ix1, iy1, "稔田-图框")
        th = 30.0
        ty = iy0 + th
        stamp_w, sign_w = 50.0, 46.0
        mx1 = ix1 - stamp_w - sign_w
        mw = mx1 - ix0
        hr = th / 2

        def cell(x, y, w, h, k, v, hv=3.4):
            R(x, y, x + w, y + h)
            T(k, x + 1.5, y + h - 1.2, 2.0, TA.TOP_LEFT)
            hh = hv
            while text_w(v, hh) > w - 3 and hh > 1.6:
                hh -= 0.1
            if v:
                T(v, x + w / 2, y + h * 0.42, hh, TA.MIDDLE_CENTER)
        x = ix0
        for k, v, f in (("建设单位", OWNER, 0.30), ("工程名称", PROJECT, 0.32), ("图名", title, 0.38)):
            cell(x, iy0 + hr, mw * f, hr, k, v)
            x += mw * f
        x = ix0
        for k, v, f in (("图号", no, 0.18), ("比例", "—", 0.18), ("日期", DATE, 0.20), ("阶段", "施工图", 0.18), ("专业", "建筑（装修）", 0.26)):
            cell(x, iy0, mw * f, hr, k, v)
            x += mw * f
        for j, k in enumerate(("设计", "校对", "审核", "审定")):
            y = iy0 + th - (j + 1) * th / 4
            R(mx1, y, mx1 + sign_w, y + th / 4)
            msp.add_line((mx1 + 12, y), (mx1 + 12, y + th / 4), dxfattribs=dict(layer="稔田-图框细线"))
            T(k, mx1 + 6, y + th / 8, 2.2, TA.MIDDLE_CENTER)
        R(ix1 - stamp_w, iy0, ix1, ty)
        T("设计单位出图章 / 注册章", ix1 - stamp_w / 2, ty - 2.2, 2.2, TA.TOP_CENTER)
        frames.append((no, title, (fx0, fy0, fx1, fy1)))
        return ix0 + 6, ty + 6, ix1 - 6, iy1 - 6

    # 建施-00 目录
    x0, y0, x1, y1 = sheet(0, "建施-00", "图纸目录")
    T("%s  %s" % (OWNER, PROJECT), (x0 + x1) / 2, y1 - 6, 6.0, TA.MIDDLE_CENTER)
    T("建筑（装修）施工图 · 图纸目录", (x0 + x1) / 2, y1 - 16, 5.0, TA.MIDDLE_CENTER)
    rows = [("建施-00", "图纸目录", "A3", "—"), ("建施-01", "施工图设计说明（一）", "A3", "—"), ("建施-02", "施工图设计说明（二）", "A3", "—"),
            ("建施-03", "门窗表", "A3", "—")]
    for name, _o, recs in sets:
        for r in recs:
            rows.append((r["no"], r["title"], "A3", "1:160"))
    import height_table as HT
    rows.append(("建施-22", HT.TITLE, "A3", "—"))          # 12-15 各层高度控制表，排在最后，前面的图号不动
    cw = [26, 120, 18, 22]
    y = y1 - 28
    xs = [x0 + 30]
    for c in cw:
        xs.append(xs[-1] + c)
    for i, row in enumerate([("图号", "图名", "图幅", "比例")] + rows):
        R(xs[0], y - 6.2, xs[-1], y)
        for j, v in enumerate(row):
            if j:
                msp.add_line((xs[j], y - 6.2), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
            T(v, xs[j] + 2, y - 3.1, 2.6 if i else 2.8, TA.MIDDLE_LEFT)
        y -= 6.2
    T("配套另册：《稔田厂区消防报建底图》XF-00～XF-14、《消防设计说明（底图草稿）》；装修公司施工图（地面、天花、灯具、开关插座、空调、弱电）。", xs[0], y - 6, 2.6)
    # 建施-01、02 设计说明（两栏排，放不下缩字）
    paras = []
    for head, items in notes:
        paras.append(("h", head))
        for t in items:
            paras.append(("p", t))
    a0 = sheet(1, "建施-01", "施工图设计说明（一）")
    a1 = sheet(2, "建施-02", "施工图设计说明（二）")
    cols = []
    for a in (a0, a1):
        cwid = (a[2] - a[0] - 10) / 2
        cols += [(a[0], a[1], a[0] + cwid, a[3]), (a[0] + cwid + 10, a[1], a[2], a[3])]
    T("施工图设计说明", (a0[0] + a0[2]) / 2, a0[3] - 3, 5.0, TA.MIDDLE_CENTER)
    cols[0] = (cols[0][0], cols[0][1], cols[0][2], cols[0][3] - 10)
    cols[1] = (cols[1][0], cols[1][1], cols[1][2], cols[1][3] - 10)
    fh = 2.4
    while True:
        lines = []
        for kind, t in paras:
            h = fh * (1.15 if kind == "h" else 1.0)
            for ln in wrap(t, h, cols[0][2] - cols[0][0]):
                lines.append((kind, ln, h))
        placed, ci, y = [], 0, cols[0][3]
        ok = True
        for kind, ln, h in lines:
            dy = h * (1.7 if kind == "h" else 1.45)
            if kind == "h" and ln.startswith("九、") and ci < 2:        # 各图专项说明从第二张（建施-02）起排
                ci, y = 2, cols[2][3]
            if y - dy < cols[ci][1]:
                ci += 1
                if ci >= len(cols):
                    ok = False
                    break
                y = cols[ci][3]
            y -= dy
            placed.append((cols[ci][0], y, kind, ln, h))
        if ok or fh <= 1.6:
            break
        fh -= 0.1
    if not ok:
        say("  ！设计说明两张放不下（字号已到 %.1f mm）" % fh)
    for x, y, kind, ln, h in placed:
        T(ln, x, y, h)
    # 建施-03 门窗表
    x0, y0, x1, y1 = sheet(3, "建施-03", "门窗表")
    T("门窗表", (x0 + x1) / 2, y1 - 3, 5.0, TA.MIDDLE_CENTER)
    head = ("编号", "类型", "洞口宽×高（mm）", "标高（m，H = 本层楼地面完成面）", "防火等级", "数量", "所在楼层 × 樘数", "备注")   # 12-16 加标高一栏、窗进表
    cw = [22, 30, 28, 52, 15, 10, 92, 128]
    tot = sum(cw)
    sc_ = (x1 - x0) / tot
    cw = [c * sc_ for c in cw]
    xs = [x0]
    for c in cw:
        xs.append(xs[-1] + c)
    rh = min(6.0, (y1 - 12 - y0) / (len(sched) + 5))
    fs = min(2.4, rh * 0.42)
    y = y1 - 10
    for i, row in enumerate([head] + sched):
        R(xs[0], y - rh, xs[-1], y)
        for j, v in enumerate(row):
            if j:
                msp.add_line((xs[j], y - rh), (xs[j], y), dxfattribs=dict(layer="稔田-图框细线"))
            hh = fs
            while text_w(v, hh) > cw[j] - 2 and hh > 1.2:
                hh -= 0.1
            T(v, xs[j] + 1.2, y - rh / 2, hh, TA.MIDDLE_LEFT)
        y -= rh
    T("注：1. M 普通门，FM甲 / FM乙 甲级 / 乙级防火门，WM 外墙新开平开门，TLM 推拉门，JLM 卷帘门，KSM 快速卷帘门，DK 无扇门洞，FLS / HLS 风淋 / 货淋洞口，FLS-SW 为原洞。"
      "FC甲 / FC乙 甲级 / 乙级防火窗，C 观察窗，BL 玻璃隔断。四位数字表示名义宽、高（dm），字母后缀区分规格，实际尺寸见表。", x0, y - 5, 2.2)
    T("    2. 每樘门、窗的编号、宽×高和标高标在新建墙体图（建施-10～15）门窗旁，各平面图门窗旁也注宽×高和标高。数量按本套平面布置图统计，不含现有货梯门和外墙原有门窗（其宽×高、标高见各平面图）；"
      "制作前按现场洞口复核。门的开启方向见平面图。", x0, y - 9, 2.2)
    T("       标高从本层楼地面完成面 H 起算（m），门底均为 H±0.000；不改的原有门窗在图上不标；28栋1F 仓库卷帘门洞按 4 m 高另注（原洞口不够高的要改）。", x0, y - 13, 2.2)
    T("    3. 门洞高度（2026-12-15 施工协调会）：普通门洞预留高 2100，完成面净高 2050。疏散门（楼梯间的门、外墙疏散门、房间通向疏散走道的门）完成后净高不应小于 2100（GB 55037-2022），", x0, y - 17, 2.2)
    T("       从门槛或完成面高点量至门框、闭门器等最低处，复核后再定过梁。人员风淋门净高≥2100。仓库卷帘门洞、快速卷帘门高 4000。", x0, y - 21, 2.2)
    # 建施-22 各层高度控制表（12-15 施工协调会待办「标注图纸高度」；内容见 height_table.py）
    doc.layers.add("稔田-会审建议", color=5, lineweight=18)
    head, hrows = HT.table()
    x0, y0, x1, y1 = sheet(4, "建施-22", HT.TITLE)
    T(HT.TITLE, (x0 + x1) / 2, y1 - 3, 5.0, TA.MIDDLE_CENTER)
    cw = [27] + [47] * 6 + [66]
    sc_ = (x1 - x0) / sum(cw)
    xs = [x0]
    for c in cw:
        xs.append(xs[-1] + c * sc_)
    top, bot, pad = y1 - 10, y0 + 11, 1.0

    def hlayout(fh):
        out = []
        for nm, cells, src in [(head[0], head[1:7], head[7])] + hrows:
            cs, i = [(0, 0, nm)], 0
            while i < 6:                                   # 相邻几层内容一样的并成一格
                j = i
                while j + 1 < 6 and cells[j + 1] == cells[i]:
                    j += 1
                cs.append((1 + i, 1 + j, cells[i]))
                i = j + 1
            cs.append((7, 7, src))
            wr = [(a, b, wrap_tok(t, fh, xs[b + 1] - xs[a] - 2 * pad)) for a, b, t in cs]
            out.append((wr, max(len(w) for _a, _b, w in wr) * fh * 1.5 + 2 * pad))
        return out
    fh = 2.3
    while True:
        lay = hlayout(fh)
        if sum(rh for _w, rh in lay) <= top - bot or fh <= 1.5:
            break
        fh -= 0.05
    if sum(rh for _w, rh in lay) > top - bot:
        say("  ！高度控制表一张放不下（字号已到 %.2f mm）" % fh)
    y = top
    for ri, (wr, rh) in enumerate(lay):
        for a, b, lines in wr:
            R(xs[a], y - rh, xs[b + 1], y)
            proposal = ri > 0 and 0 < a < 7 and HT.REVIEW in "".join(lines)
            for k, ln in enumerate(lines):
                t = msp.add_text(ln, height=fh * (1.08 if ri == 0 or a == 0 else 1.0), dxfattribs=dict(layer="稔田-会审建议" if proposal else "稔田-说明", style="RT_HEI", width=0.8))
                t.set_placement((xs[a] + pad, y - pad - fh * 1.25 - k * fh * 1.5), align=TA.BOTTOM_LEFT)
        y -= rh
    for k, ln in enumerate(HT.NOTES):
        T(ln, x0, y - 4.5 - k * 3.6, 2.1)
    say("  高度控制表：%d 行，字高 %.2f mm，%s %d 格" % (len(hrows), fh, HT.REVIEW, sum(HT.REVIEW in c for _n, cells, _s in hrows for c in cells)))
    import dxf_view
    dxf_view.fit_view(doc)                                 # 12-08 打开即显示全图
    doc.saveas(path + ".tmp")
    ezdxf.readfile(path + ".tmp")
    os.replace(path + ".tmp", path)
    return frames


# ============================================================================ 5. 渲染、合成 PDF
def render_all(jobs, out_pdf):
    import pymupdf
    import make_fire_dxf as F
    pages = {}
    with ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as ex:
        futs = [ex.submit(F._render_one, p, no, box) for p, no, box in jobs]
        for f in futs:
            no, pdf = f.result()
            pages[no] = pdf
            say("  render", no)
    out = pymupdf.open()
    for no in sorted(pages, key=lambda s: int(s.split("-")[1])):
        out.insert_pdf(pymupdf.open("pdf", pages[no]))
    out.set_metadata(dict(title="%s %s 建筑（装修）施工图 %s" % (OWNER, PROJECT, DATE), author="", subject="施工图（报建）"))
    out.save(out_pdf + ".tmp", garbage=3, deflate=True)
    os.replace(out_pdf + ".tmp", out_pdf)
    say("saved", out_pdf, len(pages), "pages")


def main():
    tmp = tempfile.mkdtemp(prefix="rt_cd_")
    say("出三类图（施工图模式）…")
    sets = run_sets(tmp)
    say("门窗表…")
    sched = door_schedule()
    say("  %d 种门" % len(sched))
    notes = design_notes(sets)
    front = os.path.join(OUTDIR, FRONT % TAG)
    fr = front_dxf(sets, sched, notes, front)
    say("saved", front)
    jobs = [(front, no, box) for no, _t, box in fr]
    for name, out, recs in sets:
        jobs += [(out, r["no"], r["box"]) for r in recs]
    render_all(jobs, os.path.join(OUTDIR, "稔田厂区装修工程建筑施工图（报建）_%s.pdf" % TAG))


if __name__ == "__main__":
    main()
