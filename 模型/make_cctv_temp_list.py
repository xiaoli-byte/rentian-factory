# -*- coding: utf-8 -*-
"""稔田厂区临时拍摄设备清单（中英对照）。

12-14 用户：「临时的你搞这么多干什么？」「我们设备安装不了这么多」→ 临时阶段从简：
  · 点位用 12-14 早上那版《施工前先装摄像机点位图》的 34 台（每层 E1–E5 共 30 台 + 两栋西外墙 W1、W2 共 4 台），
    砌墙前每层看到 93–97%；不加房间里的（R）、楼梯间和电房的（S）。
  · 每层一台带 PoE 口的小录像机，本层摄像机各一根网线接过去，供电和录像都走这根线。
  · 不买：64 路录像机、24 口交换机、UPS、机柜、16 TB 硬盘（留给以后的正式监控）。
12-18 用户：摄像机换成 25 帧的海康 DS-2CD3T87G3-LISUY（原来的 DS-2CD3T86FWDA4-LS 只有 20 帧）。规格按海康官方规格书（2026-07）。
数量写在下面，点位变了要跟着改。输出目录：RT_CCTV_OUT，默认 布局规划/施工前先装摄像机点位图_<日期>。
"""
import datetime
import math
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE = os.environ.get("RT_CCTV_DATE") or datetime.date.today().isoformat()
TAG = DATE.replace("-", "")
OUTDIR = os.environ.get("RT_CCTV_OUT") or os.path.join(ROOT, "布局规划", "施工前先装摄像机点位图_%s" % TAG)

N_IN, N_OUT = 30, 4            # 室内每层 5 台 × 6 层；室外两栋西外墙各 2 台
N_COL = 17                     # 34 台那版点位表：室内 17 台在结构柱上，13 台在外墙内侧
FLOORS = 6
MAX_PER_FLOOR = 7              # 1F：5 台室内 + 2 台室外接到同一台录像机
MBPS, HOURS, DAYS = 8.0, 12, 50
CABLE_M, BOX_M = 35, 305       # 每台摄像机的网线估算（明敷到本层的录像机）；一箱网线的米数
DISK_TB = 8


def tb(n):
    return n * MBPS * 3600 * HOURS / 8 / 1000 * DAYS / 1000


def rows():
    n = N_IN + N_OUT
    boxes = int(math.ceil(n * CABLE_M * 1.1 / BOX_M))
    ok, part, no = ("已核实", "Verified"), ("部分核实", "Partly verified"), ("未核实", "Not verified")
    spec = ("按规格买，不指定型号", "Buy to the specification; no model named")
    na = ("不涉及型号", "No model involved")
    cam = ("800 万，1/1.8 英寸，3840×2160 @25 帧/秒（50 Hz），F1.0，双麦克风阵列（48 kHz 采样），存储卡最大 512 GB，PoE 802.3af（最大 12.5 W），IP67",
           "8 MP, 1/1.8\", 3840×2160 @25 fps (50 Hz), F1.0, dual-microphone array (48 kHz sampling), memory card up to 512 GB, PoE 802.3af (max 12.5 W), IP67")
    chk = ("部分核实：规格按海康官方规格书（2026-07）；订货型号标「海外标配」，国内有没有货要问经销商",
           "Partly verified: specs from the official Hikvision data sheet (Jul 2026); the ordering model is marked as the overseas standard version, so ask the dealer whether it is sold in China")
    return [
        (("固定摄像机", "Fixed cameras"), ("室内摄像机（2.8 mm）", "Indoor camera (2.8 mm)"), ("海康威视 DS-2CD3T87G3-LISUY(2.8mm)", "Hikvision DS-2CD3T87G3-LISUY(2.8mm)"),
         (cam[0] + "；水平视场角 108.8°", cam[1] + "; horizontal field of view 108.8°"), N_IN, ("台", "pcs"), chk,
         ("每层 5 台，位置按《施工前先装摄像机点位图》的 E1–E5。国内没有这款，就按「800 万、3840×2160@25 帧、带麦克风的筒机」让经销商推荐同档的国内型号",
          "Five per floor, at positions E1–E5 of the Early-Install Camera Plan. If this model is not sold in China, ask the dealer for an equivalent domestic 8 MP bullet with 3840×2160 @25 fps and a microphone")),
        (("固定摄像机", "Fixed cameras"), ("室外摄像机（4 mm）", "Outdoor camera (4 mm)"), ("海康威视 DS-2CD3T87G3-LISUY(4mm)", "Hikvision DS-2CD3T87G3-LISUY(4mm)"),
         ("同上，镜头 4 mm，水平视场角 93.3°", "As above, 4 mm lens, horizontal field of view 93.3°"), N_OUT, ("台", "pcs"), chk,
         ("两栋西外墙各 2 台（W1、W2）", "Two on each building's west wall (W1, W2)")),
        (("固定摄像机", "Fixed cameras"), ("带 PoE 的小录像机", "Small recorder with PoE ports"),
         ("8 路、8 个 PoE 口、2 个盘位的 4K 录像机；参考海康威视 DS-7808N-K2/8P", "8-channel 4K recorder with 8 PoE ports and 2 disk bays; reference: Hikvision DS-7808N-K2/8P"),
         ("支持 800 万、25 帧的摄像机；PoE 总功率够带 %d 台（每台最大 12.5 W，802.3af），合计约 %.0f W" % (MAX_PER_FLOOR, MAX_PER_FLOOR * 12.5),
          "Must take 8 MP 25 fps cameras; PoE budget enough for %d cameras (12.5 W max each, 802.3af), about %.0f W in total" % (MAX_PER_FLOOR, MAX_PER_FLOOR * 12.5)),
         FLOORS, ("台", "pcs"),
         (no[0] + "：参考型号的 PoE 总功率、支不支持 800 万没有查到（同系列机型 PoE 总功率 ≤120 W）。下单前让经销商确认",
          no[1] + ": the reference model's PoE budget and 8 MP support were not found (a model of the same series has ≤120 W). Have the dealer confirm before ordering"),
         ("每层 1 台，放在本层楼梯间门口附近。本层的摄像机各用一根网线接到它，供电和录像都走这根线，不用另外的交换机。1F 带 %d 台，其余每层 5 台" % MAX_PER_FLOOR,
          "One per floor, near that floor's stair door. Each of the floor's cameras connects to it by one network cable, which carries both power and recording; no separate switch is needed. "
          "The 1F unit carries %d cameras, the others 5" % MAX_PER_FLOOR)),
        (("固定摄像机", "Fixed cameras"), ("监控硬盘", "Surveillance hard disk"), ("西部数据 紫盘 WD85PURZ（8 TB）", "Western Digital WD Purple WD85PURZ (8 TB)"),
         ("8 TB，CMR，监控级", "8 TB, CMR, surveillance grade"), FLOORS * 2, ("块", "pcs"),
         (ok[0] + "：西部数据官网；录像机单盘能装多大要确认", ok[1] + ": Western Digital website; confirm the largest disk the recorder accepts"),
         ("每台录像机 2 块。按每台 %.0f Mbps、每天录 %d 小时、%d 天估：5 台约 %.0f TB，1F 的 %d 台约 %.0f TB" % (MBPS, HOURS, DAYS, tb(5), MAX_PER_FLOOR, tb(MAX_PER_FLOOR)),
          "Two per recorder. At %.0f Mbps per camera, %d hours a day for %d days: about %.0f TB for 5 cameras and about %.0f TB for the %d on 1F" % (MBPS, HOURS, DAYS, tb(5), tb(MAX_PER_FLOOR), MAX_PER_FLOOR))),
        (("固定摄像机", "Fixed cameras"), ("六类网线", "Cat 6 cable"), ("六类非屏蔽，纯铜", "Cat 6 UTP, solid copper"), ("每台按 %d m 估" % CABLE_M, "Estimated at %d m per camera" % CABLE_M),
         boxes, ("箱（%d m）" % BOX_M, "boxes (%d m)" % BOX_M), spec,
         ("沿柱子和墙明敷，扎带固定，不要横在地面和通道上。长度是估算；单根不超过 90 m", "Surface-run along columns and walls with ties, never across the floor or walkways. Lengths are estimates; no single run over 90 m")),
        (("固定摄像机", "Fixed cameras"), ("水晶头、扎带", "RJ45 plugs and cable ties"), ("六类水晶头；尼龙扎带", "Cat 6 RJ45 plugs; nylon ties"), "",
         100, ("个（水晶头）", "plugs"), spec, ("每根线两头各 1 个，多备一些；扎带按现场用量买", "Two per cable plus spares; buy ties to suit the site")),
        (("固定摄像机", "Fixed cameras"), ("柱用抱箍", "Column clamps"), ("不锈钢抱箍或扎带，配抱柱支架", "Stainless clamps or straps with a pole-mount bracket"), "",
         N_COL, ("套", "sets"), spec,
         ("%d 台在结构柱上，用抱箍，不打孔；另外 %d 台在外墙内侧，各打 4 个膨胀螺丝" % (N_COL, N_IN - N_COL),
          "%d cameras go on structural columns with clamps, no drilling; the other %d go on the inside of the outer walls with four anchors each" % (N_COL, N_IN - N_COL))),
        (("固定摄像机", "Fixed cameras"), ("电源线盘", "Extension reel"), ("30 m，带漏电保护", "30 m, with residual-current protection"), "",
         FLOORS, ("个", "pcs"), spec, ("每层 1 个，只给录像机供电；摄像机走网线供电", "One per floor, for the recorder only; the cameras are powered over the network cable")),
        (("固定摄像机", "Fixed cameras"), ("显示器和鼠标", "Monitor and mouse"), ("任意 HDMI 显示器", "Any HDMI monitor"), "", 1, ("套", "set"), na,
         ("录像机第一次设置和回看用，六台轮着用", "For first set-up and playback of the recorders; shared between the six")),
        (("360 走拍", "360 walks"), ("全景相机", "360 camera"), ("影石 Insta360 X6", "Insta360 X6"), ("8K 全景", "8K 360 video"), 1, ("台", "pc"),
         (part[0] + "：2026-08 已发布，国行价没查到", part[1] + ": launched Aug 2026; no China price found"),
         ("每天早晚各一次，按同一条路线把每层和楼梯间走拍一遍。固定摄像机看不到的角落和楼梯间靠它补", "Twice a day, morning and evening, along the same route through every floor and the stairs. It fills in the corners and stairwells the fixed cameras do not see")),
        (("360 走拍", "360 walks"), ("自拍杆、备用电池、存储卡", "Selfie stick, spare batteries, memory cards"), ("X6 的官方配件；microSD 512 GB", "Official X6 accessories; microSD 512 GB"), "",
         2, ("套", "sets"), (no[0] + "：X6 支持的最大卡容量买前看官网", no[1] + ": check the X6's maximum card size before buying"), ("走拍时相机举到 1.6 m 眼高", "Hold the camera at 1.6 m eye height on the walk")),
        (("360 走拍", "360 walks"), ("全景声录音机", "Ambisonic (360) audio recorder"), ("Zoom H3-VR，配防风罩", "Zoom H3-VR with windscreen"), "", 1, ("台", "pc"),
         (no[0] + "：国内有没有货、多少钱没查", no[1] + ": availability and price in China not checked"), ("Alain 要 360 度声音。和相机固定在同一根杆上", "Alain asked for 360-degree sound. Fix it on the same pole as the camera")),
        (("360 走拍", "360 walks"), ("素材备份硬盘", "Backup disks for footage"), ("桌面硬盘，每块 8 TB 以上", "Desktop hard disks, 8 TB or more each"), "", 2, ("块", "pcs"), spec,
         ("每天把走拍的素材拷两份，一块放到别处", "Copy each day's walk footage to both; keep one off site")),
        (("现场", "Site"), ("视频监控告知牌", "CCTV notice signs"), ("A3，中英文", "A3, bilingual"), "", 14, ("块", "pcs"), na, ("各入口和每层电梯厅；数量是估的", "Every entrance and each floor's lift lobby; quantity is an estimate")),
        (("现场", "Site"), ("拍摄同意书", "Filming consent form"), ("模板", "Template"), "", 1, ("份", "template"), na, ("工人入场时签", "Signed at site induction")),
    ]


NOTES = [
    ("1. 这是临时拍摄用的一套，从简：每层 5 台摄像机 + 1 台带 PoE 口的小录像机，六层一样；两栋 1F 各多接 2 台室外的。共 %d 台摄像机。" % (N_IN + N_OUT),
     "1. This is a deliberately simple temporary filming kit: five cameras and one small PoE recorder on each floor, the same on all six; the two 1F recorders each take two outdoor cameras as well. %d cameras in all." % (N_IN + N_OUT)),
    ("2. 覆盖：砌墙前每层看到 93–97%。看不到的是柱子、楼梯间背后的零碎角落，靠每天早晚的 360 走拍补。要到 99% 得装 68 台以上，临时的不值得。",
     "2. Coverage: 93–97% of each floor before the partitions are built. What is missed is odd corners behind columns and stair cores, which the twice-daily 360 walks pick up. Reaching 99% would take 68 cameras or more, not worth it for a temporary set-up."),
    ("3. 隔墙砌起来以后：哪台被新墙挡住，就挪到挡住的那间房里。临时安装可以挪，每台录像机也还空着 1–3 个口。",
     "3. Once partitions go up: any camera a new wall blocks is moved into the room behind it. A temporary installation can be moved, and each recorder still has one to three spare ports."),
    ("4. 设置：录像机按 07:00–19:00 录，每台摄像机 4K 25 帧、8 Mbps、H.265（不用 H.265+）、关补光灯、开 50 Hz 防闪烁、固定曝光和白平衡；音频用 AAC、48 kHz。",
     "4. Settings: record 07:00–19:00; each camera at 4K 25 fps, 8 Mbps, H.265 (not H.265+), supplementary lights off, 50 Hz anti-flicker on, fixed exposure and white balance; audio AAC at 48 kHz."),
    ("5. 这一套里不买的：64 路录像机、24 口交换机、UPS、机柜、16 TB 硬盘、存储卡、房间里和楼梯间的摄像机。这些留给以后的正式监控。",
     "5. Not bought for this kit: the 64-channel recorders, 24-port switches, UPS units, cabinets, 16 TB disks, memory cards, and the cameras inside rooms and stairwells. Those belong to the permanent system later."),
    ("6. 摄像机 12-18 换成 DS-2CD3T87G3-LISUY：4K 25 帧（原来那款只有 20 帧），F1.0，双麦克风。点位图是按原来那款的视场角（2.8 mm 102°）算的；新款 2.8 mm 是 108.8°，画面更宽，"
     "但同一标准下看清人在做什么的距离从约 25 m 缩到约 22 m，各层覆盖率会有一点出入，点位不用改。",
     "6. On 18 Dec the cameras were changed to DS-2CD3T87G3-LISUY: 4K 25 fps (the previous model managed 20 fps), F1.0, dual microphones. The camera plan was worked out with the previous model's "
     "field of view (102° at 2.8 mm); the new one is 108.8°, so the picture is wider, but on the same standard the distance at which a person's actions can be made out drops from about 25 m to about 22 m. "
     "Coverage per floor may shift slightly; the positions stay."),
    ("7. 价格都没有核实，表里不写单价。", "7. No prices were verified, so the list carries no unit prices."),
]


def main():
    font = "微软雅黑"
    f_n, f_b, f_t = Font(name=font, size=10), Font(name=font, size=10, bold=True), Font(name=font, size=14, bold=True)
    fill_h, fill_w = PatternFill("solid", fgColor="E8EAED"), PatternFill("solid", fgColor="FFF4E5")
    thin = Side(style="thin", color="C8CCD0")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")
    j2 = lambda v: v if not isinstance(v, tuple) else ("%s\n%s" % v if v[0] != v[1] else v[0])
    wb = Workbook()
    ws = wb.active
    ws.title = "临时拍摄设备清单 Temporary kit"
    ws.cell(1, 1, "稔田厂区临时拍摄设备清单（%s）\nRentian Plant temporary filming kit (%s)" % (DATE, DATE)).font = f_t
    ws.cell(1, 1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[1].height = 42
    head = [("序号", "No."), ("类别", "Category"), ("名称", "Item"), ("品牌型号", "Brand / model"), ("关键规格", "Key specification"), ("数量", "Qty"), ("单位", "Unit"),
            ("型号核实情况", "Model check"), ("备注", "Remarks")]
    for j, h in enumerate(head, 1):
        c = ws.cell(3, j, j2(h))
        c.font, c.fill, c.border, c.alignment = f_b, fill_h, bd, wrap
    rr = rows()
    for i, r in enumerate(rr, 1):
        warn = isinstance(r[6], tuple) and r[6][0].startswith(("未核实", "部分核实"))
        for j, v in enumerate((i,) + r, 1):
            c = ws.cell(3 + i, j, j2(v))
            c.font, c.border, c.alignment = f_n, bd, wrap
            if warn:
                c.fill = fill_w
    for j, w in enumerate([6, 12, 22, 40, 40, 7, 12, 46, 60], 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "D4"
    r0 = 5 + len(rr)
    ws.cell(r0, 1, "说明 Notes").font = f_b
    for i, n in enumerate(NOTES, 1):
        c = ws.cell(r0 + i, 1, j2(n))
        c.font, c.alignment = f_n, Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r0 + i, start_column=1, end_row=r0 + i, end_column=9)
        ws.row_dimensions[r0 + i].height = 46
    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "稔田厂区临时拍摄设备清单（中英）_%s.xlsx" % TAG)
    tmp = path + ".tmp"
    wb.save(tmp)
    os.replace(tmp, path)
    print("saved", path, "行数", len(rr))


if __name__ == "__main__":
    main()
