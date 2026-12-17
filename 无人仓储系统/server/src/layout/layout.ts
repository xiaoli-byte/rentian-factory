/**
 * 稔田厂区（宝安区福海街道稔田社区工业区 28 号园区）两栋首层的平面几何（单一来源：后端仿真和前端数字孪生都用它）。
 * 规划依据：10-29《新厂房各部门需求调查（总表）》——26栋1F 科孚注塑车间，28栋1F 仓库（智能仓储）。
 * 楼栋对应（2026-10-29 确认）：26栋 = 厂区模型（模型/build_campus.py）的 1栋（靠 G107 大门、西侧有装卸口，即 1幢消防图那栋）；
 * 28栋 = 模型的 2栋（北边）。两栋结构都按 1幢一层消防疏散平面图：柱网、南北两端附房、楼梯、货梯、出口位置不动
 * （28栋没有消防图，按同结构假设）。
 * 世界坐标：x 向东、y 向北（米；y 是厂房长轴），h 为高度。26栋 x 0–27、y -30–20；28栋 x 0–26.69、y 30–79.07（11-17 按实测外壳）。
 * 楼内局部坐标 (lx, ly)：lx 从西墙往东 0–27，ly 从南墙往北 0–50；世界 = 局部 + 楼栋原点 (ox, oy)。
 * 仓库（28栋）的货架、通道、工作站、输送线等常量都用局部坐标；AMR 环线、门、注塑单元用世界坐标。
 */
import { PLANT26 } from './plant26';
import * as WH_CUR from './wh28';
import * as WH_UN from './wh28_unmanned';

/**
 * 28栋1F「无人 / 少人」版开关（2026-11-10「我希望仓库是无人/少人的，包材和成品现在都还没有智能化设备管理」→「做进系统」）。
 * true：原成品仓改西区货架（西边加 2 排、R3 加西面）、原包材仓改北区货架（R5–R9 往北接第二段；R5 是 11-10 16:50 截图后加的），工作站 5 台南北一列紧挨检验区东边，
 *       分区取 wh28_unmanned.ts；南区货架、北主通道、南墙 AMR 区和现行版一样。排号从西往东 R1–R9（现行版的 R1–R7 = 这里的 R3–R9）。
 * false：现行版（成品托盘货架 + 包材层板，分区取 warehouse_28.py 生成的 wh28.ts），和加开关之前完全一样。
 */
export const UNMANNED: boolean = true;
/** 无人版西边多出来的排数：下面凡是按现行版排号 / 巷道号写的地方都加上它 */
/** 无人版西区（原成品仓）是不是机器人货架。11-12 截图「这里全部放带卡板和成品的大货货架」：西南角改回成品托盘货架（wh28_unmanned.ts 的
 *  成品仓 + SHELVES28），西边那两排机器人货架和 R3 的西面撤掉 → false。true = 11-10 的做法（西区 768 箱位）。 */
export const WEST_ACR: boolean = false;
const OFFK = UNMANNED && WEST_ACR ? 2 : 0;
const WHD = UNMANNED ? WH_UN : WH_CUR;
const { ACR_RULE, FLOOR_PALLETS28, SHELF_TYPES, SHELVES28, WH28_DESKS, WH28_POINTS, WH28_WS } = WHD;
const WH28_ROOMS = WHD.ROOMS28;

export const XS = [0, 9, 18, 27];
export const YB = [0, 3.6, 10.7333, 17.8667, 25.0, 32.1333, 39.2667, 46.4, 50];
/** 28栋 实测外壳（11-17 按装修公司实测图《凯颜集团稔田厂区项目》V.1 2026-11-13 重排 1F）：外皮 26.69 × 49.07、外墙厚 0.2。
 *  上面的 XS / YB 是 26栋（和旧的 27 × 50 模型）用的柱网；26栋 1F 还没按实测重排 */
export const SHELL28 = { w: 26.69, d: 49.07, t: 0.2 };
/** 26栋 实测外壳（11-18「重排，连实测一起」）：外皮 27.05 × 50.07、外墙厚 0.2；1F 柱子（实测填充框，局部）：内柱 0.72 × 0.52，柱中心 lx 8.98 / 18.00、
 *  ly 11.02 / 18.02 / 25.02 / 32.04 / 39.04；外墙上的柱往里凸 0.62–0.69。26栋 车间、机台由 模型/layout_26.py fire() 按它排（plant26.ts） */
export const SHELL26 = { w: 27.05, d: 50.07, t: 0.2 };
export const COLS26: number[][] = [
  ...[[8.62, 9.34], [17.64, 18.36]].flatMap(([x0, x1]) => [[3.74, 4.26], [10.76, 11.28], [17.76, 18.28], [24.76, 25.28], [31.78, 32.30], [38.78, 39.30], [45.8, 46.32]].map(([y0, y1]) => [x0, y0, x1, y1])),
  ...[[3.74, 4.26], [10.76, 11.28], [17.76, 18.28], [24.76, 25.28], [31.78, 32.30]].flatMap(([y0, y1]) => [[0.0, y0, 0.62, y1], [26.36, y0, 27.05, y1]]),
  ...[[38.78, 39.30], [45.8, 46.32]].flatMap(([y0, y1]) => [[0.0, y0, 0.65, y1], [26.4, y0, 27.05, y1]]),
  [0.0, 0.0, 0.6, 0.47], [8.71, 0.0, 9.24, 0.42], [17.72, 0.0, 18.25, 0.42], [26.45, 0.0, 27.05, 0.47],
  [0.0, 49.63, 0.63, 50.07], [8.66, 49.63, 9.29, 50.07], [17.67, 49.63, 18.3, 50.07], [26.4, 49.63, 27.05, 50.07],
];
/** 28栋 1F 柱子（实测 1F 原始平面图的柱填充框，局部 [lx0, ly0, lx1, ly1]）：内柱约 0.72（东西）× 0.42（南北），柱中心 lx 8.81 / 17.68、
 *  ly 10.76 / 17.64 / 24.52 / 31.40 / 38.28；外墙上的柱往里凸（西 0.63、东 0.75、南北 0.43），南端附房北墙、北端核心筒南墙上各两根 */
export const COLS28: number[][] = [
  [0.0, 0.0, 0.63, 0.43], [8.45, 0.0, 9.09, 0.43], [17.35, 0.0, 18.04, 0.43], [26.03, 0.0, 26.69, 0.43],
  [0.0, 3.61, 0.75, 4.13], [25.94, 3.61, 26.69, 4.13], [8.45, 3.69, 9.17, 4.13], [17.32, 3.69, 18.04, 4.09],
  ...[[10.49, 11.01], [17.37, 17.89], [24.25, 24.77], [31.13, 31.65], [38.01, 38.53]].flatMap(([y0, y1]) => [[0.0, y0, 0.63, y1], [25.94, y0, 26.69, y1]]),
  ...[[10.55, 10.97], [17.43, 17.85], [24.31, 24.73], [31.19, 31.61], [38.07, 38.49]].flatMap(([y0, y1]) => [[8.45, y0, 9.17, y1], [17.32, y0, 18.04, y1]]),
  [0.0, 44.79, 0.63, 45.47], [8.45, 44.85, 9.17, 45.47], [17.32, 44.85, 18.04, 45.37], [26.07, 44.78, 26.69, 45.41],
  [0.0, 48.64, 0.63, 49.07], [8.45, 48.64, 9.17, 49.07], [17.32, 48.64, 18.04, 49.07], [26.03, 48.64, 26.69, 49.07],
];
/** 合规间距（11-17「根据合规，货架是不是必须离墙体有一些距离？」→「按这个重排」）：《仓库防火安全管理规则》第十八条——
 *  货垛与墙 ≥ 0.5 m、与梁柱 ≥ 0.3 m、垛与垛 ≥ 1 m、主要通道 ≥ 2 m。货架上的货、托盘、料箱架都按「垛」算；隔墙（防静电房、化学品间、检验区）也按墙算 */
export const CLEAR = { wall: 0.5, col: 0.3 };
/** 楼栋原点：26栋 = 模型 1栋，28栋 = 模型 2栋 */
export const B26 = { ox: 0, oy: -30 };
// 11-17 按装修公司实测图（匠芯 V.1 2026.11.13）：两张图里两栋之间的院墙对得上——26栋图上院子西边线从 26栋西墙一直拉到围墙，
// 28栋图上院墙从 28栋西南角往南出去、和 28栋西墙齐平，东头院墙两边只差 0.3 m → 两栋西墙对齐。原来的 ox -2 是照片定位的估计，作废。
export const WH = { ox: 0, oy: 30 };
// 11-11「AMR 通道可以做成直的吗」→「改成直的」：直通道是一条 1.75 m 的单车道，AMR 进出共用、一次只走一个方向（LINK_LOCK）；人和地牛不走连廊去 26栋。
// 11-17 按实测图重定门洞：28栋南墙原来的门洞（lx 16.0–17.75）压在实测柱上（柱 lx 17.32–18.04）→ 改用南墙现成的窗洞 lx 14.15–15.92（窗台拆到地面），
// 门洞取 lx 14.16–15.91；两栋西墙对齐，26栋北墙门洞也是 lx 14.16–15.91（货梯井东墙 lx 12.67 和柱 lx 17.67 之间，骑在两扇高窗中间的窗间墙上）。
// 11-17「这个连廊不能再扩大吗？像我框出来这样」（框到 28栋南墙实测柱 lx 17.32 西面）：连廊加宽到 lx 13.96–17.32，两头门洞 lx 14.16–17.12（2.96 m）——
// 28栋把现成窗洞往东一直开到离柱 0.2 m，26栋把两扇高窗中间的窗间墙和东边那扇高窗一起开掉（柱在 lx 17.67）。AMR 进、出各一条车道（回 28栋走西边 lx 15.035，去 26栋走东边 lx 16.37），
// 连廊里不再一次只走一个方向；28栋 AMR 间里放箱、取空箱那一段还是一次一台（LINK_LOCK）。
// 11-19「中间连廊最大可做的宽度是多少？」→「加宽到 4.65 m」：直通连廊最宽只能 lx 12.67–17.32——西边是 26栋货梯井东墙（lx 12.47–12.67，不能动），
// 东边是 28栋南墙那根柱（lx 17.32–18.04，后面是电房，不能拆）；两栋其余的端墙对不上（28栋往西能开到 9.09，26栋往东过柱还能开，但对面是电房）。
// 连廊 lx 12.67–17.32（4.65 m），两头门洞 lx 12.87–17.12（4.25 m，两边各留 0.2 m 墙垛）。两条 AMR 车道不动，西边多出来约 1.7 m
// 给地牛和人走（中线 lx 13.72，正对 AMR 间北墙检修门），26栋 楼上下来的成品托不再借 AMR 去 26栋 的东车道。
// 28栋 AMR 间：原来离门最近的 1 号充电车位（lx 13.26）落进门洞，车位整排往西挪一格（12.11 / 10.96 / 9.81），西头那个预留车位没了。
export const LINK_X: [number, number] = [12.87, 17.12]; // 26栋北墙 AGV 门洞（世界 x = 局部 lx）
export const LINK28_X: [number, number] = [12.87, 17.12]; // 28栋南墙 AGV 门洞（世界 x；28栋局部 lx = 世界 x − WH.ox）
export const YARD_GAP: [number, number] = [12.67, 17.32]; // 连廊（含两侧）占的宽度；围墙已整道拆除，这里只给连廊宽度用
/** 11-19 连廊里的地牛 / 人行道（世界 x 中线、宽）：西边门垛 lx 12.87 到 AMR 回 28栋 那条车道车身西沿 14.585 之间 */
export const LINK_WALK = { x: 13.72, x0: 12.87, x1: 14.5 };
/** 两院之间的围墙（世界坐标）。实测在 26栋北墙外 4.87 m、28栋南墙外 4.89 m，厚 0.20，从 lx 0 到 33.05。
 *  11-17「中间那个外墙要完完全全的拆除」→ 整道拆掉，两栋之间成一个院子：YARD_WALL = null（前端、厂区模型都不画）；
 *  YARD_WALL_REMOVED 是拆掉的那道墙（实测长度，给询价、采购表用）。26栋这边室外厕所（lx 22.05–33.05）贴着它，厕所后墙要留着或另砌。 */
export const YARD_WALL: { x0: number; x1: number; y0: number; y1: number } | null = null;
export const YARD_WALL_REMOVED = { x0: 0, x1: 33.05, y0: 24.9, y1: 25.1, len: 33.05, t: 0.2 };
/** AGV 连廊（带顶棚）：26栋北墙 → 两栋之间 → 28栋南墙 */
export const LINK_RECTS: Array<[number, number, number, number]> = [[12.67, 20.07, 17.32, 29.76]];   // 11-18：26栋 北墙外皮按实测在 y 20.07；11-19 加宽到 4.65 m

// ======================================================================== 28栋 仓库（局部坐标）
// （以下几段是 10-29 到 11-09 的沿革；现行布局见下面「11-10」那段）
// 箱式机器人货架：7 排、单段 26 列、8 层。排距 3 m（巷道 1.74 m），R2、R5 压在 lx 9、18 的柱列上，柱子不进巷道；
// 柱子所在那一列箱位不能用（SLOT_SKIP）。北主通道 NY 在 ly 25.0 那排柱子以南。
// 11-09 选方案 C：电池仓挪到东北角，原电房隔墙拆掉，AMR 排队充电靠南墙、入库输送线和空箱回流架紧挨着它一排，
// 南主通道 SY 往南移到 ly 5.95，货架往南加 6 列（20 → 26 列）。南主通道只从第 3 条巷道往东才有（SY_FROM），
// 西头两条巷道南头贴着南侧人行通道和出货待发区，只从北主通道进出。工作站、ACR 待命充电在北侧，再往北是各功能间。
// 11-09 晚截图「按这样分区调整」（东西分）：货架挪到东半边，5 排（lx 12–24，R3 压在 lx 18 柱列上）、每排加长到 46 列（ly 8.12–31.52），
// 箱位约 3,580；成品仓放西半边一直到西南出货门。南主通道从最西的巷道起（两头都通），北主通道挪到 ly 33.6，
// 工作站朝北排在货架北头（机器人从北主通道直接往北停靠，操作员面朝南、背后是备料 / 发料区），充电桩在工作站东边，待命位在南边输送线前。
// 11-10「重排现有所有设计，不要浪费空间」+「为什么需要两条 ACR 缓冲区」：
// ① 货架两头各加一排单面：最西一排压在 lx 9 柱列上（背靠成品仓东排托盘货架），最东一排贴东墙。巷道还是 6 条，每条两面都有货架（原来最外两条只有一面）；
// ② 货架一直排到南墙的入库输送线（ly 3.9 起，41 列）；南主通道做成参数 SOUTH_FROM，三种做法的箱位和仿真效率见 模型/warehouse_28.py 文件头：
//    6 = 取消南主通道，全部巷道尽头式，入库取箱口、空箱回流架在巷道南头；
//    3 = 只留东边三条巷道的南主通道（入库口、空箱架挪到东头），西边三条巷道尽头式；
//    1 = 除最西一条外都通南主通道（和 11-09 一样两条横通道）；
// ③ 整个机器人区往南收，北头腾出来给包材仓（需求 200 ㎡）、检验区（50 ㎡）。
// 排号从西往东 R1–R7：R1 只有东面、R7 只有西面，R2–R6 双面；R4 压在 lx 18 柱列上。巷道 1.69–1.74 m。
// 11-11「两栋楼的电房都不能够拆除，都需要还原回去」：东南角电房 [18.0, 0.2, 26.8, 3.8] 恢复（11-09 方案 C 拆掉的那间），
// 南墙根的 AMR 区只剩门洞里那一间（lx 9.2–18.0）。做法（只按 SOUTH_FROM = 3 排了）：
// ① 入库输送线改成贴电房北墙的一条长线（ly 3.95–4.85，lx 12.45–24.4，上层进满箱、下层回空箱）：AMR 在门洞那一间里从南面放满箱、取空箱（同一处停车），
//    仓储机器人还是在东边三条巷道的南主通道上从北面取箱、放空箱；
// ② 东边取箱位、南主通道、货架南头跟着北移 0.9 m（取箱位 ly 5.8、SY 8.0、货架从第 12 列起，少 2 列）；
// ③ 输送线横在 R2–R3、R3–R4 两条尽头式巷道的南头，这两条巷道南头 3 列机器人够不着，不用；R3、R4 的货架从第 3 列起（输送线从它们南头穿过去）；
// ④ AMR 5 台都停在这一间里：停车点 1 个 + 排队充电位 4 个（放箱车道 2 个、回程车道 2 个）。（11-12：改成直进直出 + 靠南墙的充电位；台数 5 → 3，见 AMR_COUNT）
// 11-17 按装修公司实测图（28栋外皮 26.69 × 49.07、柱距 6.88、柱子 0.72 × 0.42）重排，同时按合规离墙 0.5 m、离柱 0.3 m（CLEAR）：
// R1 背靠 lx 8.81 柱列、只有东面；R4 压在 lx 17.68 柱列上；中间两排等分 → 排距 2.957 m、巷道 1.63 m（此前 3.0 m / 1.67 m）。
// 原来贴东墙的 R7（只有西面）撤掉：东墙壁柱凸到 lx 25.94，货要离柱 0.3、离墙 0.5，一排货架加一条巷道放不下；R6 东面由贴东墙的一条巷道取货（巷道东边到壁柱）。
// 排号从西往东 R1–R6：R1 只有东面，R2–R6 双面。
// 11-19「这些通道可以压缩到1.2m」（截图框住南段机器人货架区和防静电房）：西边三条巷道夹在 lx 8.81、17.68 两条柱列之间（R1、R4 压在柱上），
// 压窄了也多放不下一排、柱子还会落进巷道 → 照旧 1.63 m；东边三条（R4–R5、R5–R6、R6–R7）压到 1.25 m，贴东墙加回 R7（只有西面，背离东墙壁柱 0.52 m）。
// 用户选「加 R7，化学品间不动」：防静电房西墙 lx 20.09 不动，R5 北移后东面离它不到 0.5 m → R5 北段撤掉，防静电房里是 R6 两面 + R7 西面。
// 11-19e「电子仓的货架要再加一排」（截图：防静电房西墙到 R6 之间一条空地）：R5–R7 整体东移、R5–R6、R6–R7 两条巷道 1.25 → 1.18 m：
// R5 中心 20.63（东面料箱离西墙内皮 0.5 m，墙厚 0.1）、R6 23.14、R7 25.65（料箱背离东墙壁柱 0.30 m）；R4–R5 巷道 1.25 → 1.62 m。R5 北段东面进房 → 房里四面货架，电子仓 672 → 896 箱位（估要 894）。
// 巷道守 1.2 m 的话 R7 要贴近壁柱、柱边箱位扣掉，全仓只有 3,424、电子仓 848（不够）→ 取 1.18 m；A42 车宽 1.0 m、两边各 9 cm，要海柔确认。
export const RACK_CX = [8.81, 11.767, 14.723, 17.68, 20.63, 23.14, 25.65];
/** 每排有哪几面：'E' 只有东面（中心线西侧没有货架）、'W' 只有西面、'WE' 双面 */
export const RACK_SIDES = ['E', 'WE', 'WE', 'WE', 'WE', 'WE', 'W'];
const HALF = 0.665; // 货架中心线到外侧面
const rackX0 = (k: number) => RACK_CX[k] - (RACK_SIDES[k].includes('W') ? HALF : 0);
const rackX1 = (k: number) => RACK_CX[k] + (RACK_SIDES[k].includes('E') ? HALF : 0);
/** 最东一排的东边（11-19 起 R7 只有西面、背靠东墙，最东一条巷道是 R6–R7 之间；R7 东边不是巷道） */
const LAST_E = RACK_SIDES[RACK_SIDES.length - 1].includes('E');
export const EAST_AISLE_X1 = LAST_E ? 25.94 : rackX0(RACK_CX.length - 1);
export const AX = [...RACK_CX.slice(0, -1).map((_, k) => +((rackX1(k) + rackX0(k + 1)) / 2).toFixed(3)), ...(LAST_E ? [+((rackX1(RACK_CX.length - 1) + 25.94) / 2).toFixed(3)] : [])]; // 巷道中心 lx（6 条）
/** 巷道 a 东边那一面的 lx（没有对面货架的最东一条到壁柱） */
export const aisleX1 = (a: number) => (a + 1 < RACK_CX.length ? rackX0(a + 1) : 25.94);
/** 南主通道从第几条巷道（0 起）往东才有；等于巷道数（6）= 没有南主通道。只能取 0、1、3、6（见上）。
 *  11-12 晚截图（货架南头那一条红框）：「这里可以空出来做动线通道」→ 0：R1–R4 的货架南头（ly 3.9–9.4）和东排托盘货架南头两格撤掉，
 *  南主通道从最西一条巷道起、往西一直通到出货装卸区，6 条巷道两头都通（此前是 3：只有东边三条巷道通南主通道） */
export const SOUTH_FROM: number = 0;
const HAS_SY = SOUTH_FROM < AX.length - OFFK;
/** 南主通道（ly），没有时是 null；SY_FROM 以西的巷道只通北主通道 */
// 11-17 实测：南端附房北墙内皮 ly 3.94、墙上的柱子凸到 4.09，输送线北移到 ly 4.12–5.02 → 取箱停靠位 5.97、南主通道 8.17（原 5.8、8.0，关系不变）
export const SY: number | null = HAS_SY ? 8.17 : null;
export const SY_FROM = SOUTH_FROM + OFFK;
export const SY_X0: number | null = HAS_SY ? AX[SOUTH_FROM + OFFK] - 0.5 : null;
/** 每段的列数（南段；北段的列号从 COLS_PER_SEG + 1 起）。11-17：41 → 40（南段从第 12 列起有货架，到北主通道车道前） */
export const COLS_PER_SEG = 40;
export const SLOT_PITCH = 0.5;
// 南段 ly 4.07 起算列号（第 12 列 = ly 9.57 起有货架），北头收到 ly 24.37，北主通道 NY = 26.12（两条车道车身 25.02–27.22，ly 24.52 那排柱子北沿 24.73 在货架头和车道之间）；
// 北段从 ly 27.57 起（NY + 1.45），29 列到 ly 42.37。北段哪几面有货架、到第几列见 NORTH_FACE（11-18j 一度把防静电房接到电池仓墙、到 33 列，同日改回）
const SEG0_Y0 = 4.07, NORTH_COLS = 29;
const SEG0_Y1 = +(SEG0_Y0 + COLS_PER_SEG * SLOT_PITCH + 0.3).toFixed(2), NORTH_Y0 = +(SEG0_Y1 + 1.75 + 1.45).toFixed(2);
export const SEGY: [number, number][] = [[SEG0_Y0, SEG0_Y1], ...(UNMANNED ? [[NORTH_Y0, +(NORTH_Y0 + NORTH_COLS * SLOT_PITCH + 0.3).toFixed(2)] as [number, number]] : [])];
/** 北段每一面用第几列到第几列（北段内 1 起；没写的面北段没有货架）。键 = 排号（1 起）+ 面。
 *  R1 北段没有（11-18 前西边是工作站、东边是工作站车道）；R2 只有东面（西面对着工作站车道）；R2 东面、R3 两面、R4 西面 20 列到 ly 37.57，北边是齐套区、化学品间；
 *  R4 东面 11-18 也收到 20 列（原来 29 列一直到北头，和化学品间一起把洗手间门前到电池仓的通道挤得只剩 1.7 m）；R5 西面撤掉——防静电房西墙在 R5 背后 0.5 m（R5 东面、R6 两面围在防静电房里）；
 *  防静电房里的三面最南一列不用：仓储机器人取最南一列时车身伸到房门外。
 *  11-18「化学品间需要15个平方」：化学品间挪到 R3–R5 北头（ly 36.9–40.6），R3 东面、R4 两面收到 17 列（料箱离化学品间南墙 ≥ 0.5 m，
 *  R3–R4、R4–R5 两条巷道北头被南墙封住，机器人取第 17 列车身离墙约 1 m，同防静电房门口的规则）。
 *  11-18 下午「把工作站操作区往北挪」（第 1 种）：R2 东面、R3 西面北段撤掉（包材北段第一条巷道，320 箱位），腾出来的地方是 3 台工作站的机器人车道
 *  （wh28_unmanned.ts WH28_WS），工作站排在备料区南边、朝北；R1、R2 北段都没有货架了。
 *  11-18 下午「可以靠电池仓通道吗？然后恢复之前的那些包材货架」：化学品间北移到 ly 38.5–42.3，R3 东面、R4 两面北段退回 20 列（到 ly 37.87）。
 *  11-18 下午截图圈住包材北段「这里也换成大件包材」：R3 东面、R4 两面北段撤掉（432 箱位），改放大件包材托盘货架（wh28_unmanned.ts PK_NORTH），
 *  北段只剩防静电房里的三面 */
// 11-19 东边巷道压到 1.25 m：R5 北段撤掉（东面离防静电房西墙不到 0.5 m），R7 西面进房 → 防静电房里 R6 两面 + R7 西面
// 11-19e R5 整体东移 0.37 m 后东面料箱离防静电房西墙 0.5 m → R5 北段东面加回（28 列）
// 11-19k「你看这些怎么最大利用，要保证大件包材」→ 方案「按这个排」：原大件包材货架和它东边的叉车巷道改回包材机器人货架 R4 北段两面（大件包材挪到叉车通道两边）。
// R4 西面由 2 号工作站车道（lx 16.202 = R3–R4 巷道中线）取货，只到第 19 列（ly 36.82，再往北是工作站停靠位）；东面由 R4–R5 巷道（到防静电房西墙）取货，到第 24 列（ly 39.32）
// 11-19l 用户「这一排也要是大货包材」：R4 北段两面又撤掉，改回大件包材托盘货架（wh28_unmanned.ts PK_NORTH）
// 11-27 防静电房西墙北头开人员门（wh28_unmanned.ts ESD28.pdoor）：R5 东面北段收到第 28 列，货架头 ly 41.87 到北墙内皮约 0.97 m 走道；同日「开2m」→ 门 2.0 m，收到第 26 列（货架头 ly 40.87，走道约 1.97 m）
const NORTH_FACE: Record<string, [number, number]> = UNMANNED ? { '5E': [2, 26], '6W': [2, 29], '6E': [2, 29], '7W': [2, 29] } : {};
const northFace = (rack: number, side: 'W' | 'E') => NORTH_FACE[`${rack}${side}`];
/** 每排有哪几段货架 */
export const RACK_SEGS = RACK_CX.map((_, k) => (northFace(k + 1, 'W') || northFace(k + 1, 'E') ? [0, 1] : [0]));
/** 个别排的某一段和整排不一样（只有一面、长度短）：键 = `排号(0 起):段号`，画货架、算巷道时用它覆盖 RACK_SIDES / SEGY。
 *  yW / yE：只有这一面短的时候，这一面的北头 */
export const RACK_SEG_GEO: Record<string, { sides: string; y1: number; yW?: number; yE?: number }> = {};
RACK_CX.forEach((_, k) => {
  const w = northFace(k + 1, 'W'), e = northFace(k + 1, 'E');
  if (!w && !e) return;
  const end = (r?: [number, number]) => (r ? +(NORTH_Y0 + r[1] * SLOT_PITCH + 0.3).toFixed(2) : 0);
  const y1 = Math.max(end(w), end(e)), sides = (w ? 'W' : '') + (e ? 'E' : '');
  RACK_SEG_GEO[`${k}:1`] = { sides, y1, ...(w && e && end(w) < y1 ? { yW: end(w) } : {}), ...(w && e && end(e) < y1 ? { yE: end(e) } : {}) };
});
const COL_S = 12; // 南段货架从第 12 列（ly 9.57）起，前 11 列的位置是南主通道和输送线前的取箱停靠位
const CONV_CUT = SOUTH_FROM === 3 || SOUTH_FROM === 0; // 电房恢复以后的排法（输送线贴电房北墙、AMR 在门洞那一间里）
/** 每排从第几列开始有货架（1 起） */
export const RACK_FROM = RACK_CX.map(() => COL_S);
/** 主通道两条车道离通道中心线的距离、通道半宽（11-10 按海柔 A42 车宽 1.0 m：车道中心距 1.2 m，车身之间 0.2 m） */
export const LANE_OFF = 0.6, LANE_HALF = 1.1;
export const NY = +(SEGY[0][1] + 1.75).toFixed(2); // 北主通道 ly 26.12（两条车道 NY ± 0.6，车身 25.02–27.22）
/** 主通道车道画到哪里（东头）：最东一条巷道中线再往东 0.6 */
export const LANE_X1 = 25.7; // 11-19 R7 加回后最东巷道中线西移到 24.13（11-19e 24.395），主通道车道照旧画到 25.7（东头空箱回流口 lx 25.6 在南主通道上）
export const RACK_MID = (SEGY[0][0] + SEGY[SEGY.length - 1][1]) / 2;
export const LEVELS = 9;   // 11-30「加一层」：A42-G-E4S 取货高度 400–3200（象田参数表），箱底 0.4–3.2 m 共 9 层（原 8 层到 2.85）；货架顶约 3.6 m，一层最低梁底 4.285 m
export const LEV = Array.from({ length: LEVELS }, (_, l) => +(0.4 + 0.35 * l).toFixed(2)); // 箱底标高
/**
 * 梁下净高：楼面到最低那根梁的梁底（m）。2026-11-13：「一层最低的梁是4.3米，二层最低是3.2米，三层最低是3.6米高度」；同日确认 26栋、28栋「两栋一样」。
 * 一层 4.3：货架 8 层箱顶 3.13 m、机器人 3.6 m 都在梁下；海柔 A42 标准高 4.32 m 放不下，必须定制（见 ROBOT_SPEC）。
 * 二层 3.2、三层 3.6：天车轨道、小车和吊着的箱子都要在梁下（网页/campus-src/overhead.ts 按二层定轨道高度）。
 * 楼板底的高度（层高）没有实测，模型里还是照片估算的 4.8 / 4.2 / 4.2 m。
 */
export const BEAM_CLEAR = { F1: 4.3, F2: 3.2, F3: 3.6 };
export const N_RACKS = RACK_CX.length;

const slotLy = (col: number) => {
  const j = Math.floor((col - 1) / COLS_PER_SEG), i = (col - 1) % COLS_PER_SEG;
  return SEGY[j][0] + 0.25 + SLOT_PITCH * i;
};
/** 矩形之间的净距（重叠为 0） */
export const rectGap = (a: number[], b: number[]) => Math.hypot(Math.max(b[0] - a[2], a[0] - b[2], 0), Math.max(b[1] - a[3], a[1] - b[3], 0));
/** 一个箱位里料箱占的范围（局部）：沿货架方向 0.4 m（箱位间距 0.5），进深 0.62 m */
const toteRect = (rack: number, side: 'W' | 'E', ly: number) => {
  const cx = RACK_CX[rack - 1];
  return side === 'W' ? [cx - 0.63, ly - 0.2, cx - 0.01, ly + 0.2] : [cx + 0.01, ly - 0.2, cx + 0.63, ly + 0.2];
};
/** 不能用的箱位列：[排, 列] 两面、各层都不用；[排, 列, 面] 只这一面不用 */
export const SLOT_SKIP: Array<[number, number] | [number, number, 'W' | 'E']> = [];
// 承重柱：货架排压在柱列上（R1、R4），柱子落在货架里。11-17 起按合规离柱 0.3 m：料箱离柱子不到 0.3 m 的箱位不用（每根柱子每面约 3 列；货架立柱、背拉怎么让柱子待厂家确认）
RACK_CX.forEach((_, k) => {
  for (const side of ['W', 'E'] as const) {
    if (!RACK_SIDES[k].includes(side)) continue;
    for (let col = RACK_FROM[k]; col <= SEGY.length * COLS_PER_SEG; col++) if (COLS28.some((c) => rectGap(toteRect(k + 1, side, slotLy(col)), c) < CLEAR.col - 1e-6)) SLOT_SKIP.push([k + 1, col, side]);
  }
});
// 第二段（北段）：只有 NORTH_FACE 里写的面、写的那几列有货架
RACK_CX.forEach((_, k) => {
  for (const side of ['W', 'E'] as const) {
    if (!RACK_SIDES[k].includes(side)) continue;
    const r = northFace(k + 1, side);
    for (let i = 1; i <= COLS_PER_SEG; i++) if (!r || i < r[0] || i > r[1]) SLOT_SKIP.push([k + 1, COLS_PER_SEG + i, side]);
  }
});
const skipped = (rack: number, col: number, side?: 'W' | 'E') =>
  col < RACK_FROM[rack - 1] || SLOT_SKIP.some(([r, c, sd]) => r === rack && c === col && (!sd || !side || sd === side));
const hasSide = (rack: number, side: 'W' | 'E') => RACK_SIDES[rack - 1].includes(side);

// ======================================================================== 货架按物料类别分区
/** 机器人货架按物料类别分区（11-10「现在都被统一成了机器人货架区，没有按照包材、成品这些分类了」「我还是想看哪些区域是包材、
 *  哪些区域是成品」「以及哪些区域是电子仓」）。一条巷道的一段（0 = 南段、1 = 北段）整条归一类：机器人进一条巷道只拣一类货，地面上也好画线。
 *  A / B / C（slotZone）是每一类里面按出库频次再分的远近，照旧。
 *  - 成品 = 西边两条巷道（原成品仓的位置，挨着出货待发区和西南门）+ 北段最西两条巷道（11-11「划给成品」：成品估要约 2,800 箱，
 *    西边只有 768；这两条离 1–2 号出货码托站最近）；包材 = 北段中间两条巷道（原包材仓的位置）+ 南段从西数第二条（11-17 电子仓挪走后）；
 *    电子仓 = 北段最东两条巷道（11-17 挪到东北角电池仓南边、围成防静电房；同日按实测外壳重排后防静电房围两条巷道、三面货架，包材北段只剩 R4 东面）。一类货可以有几片（parts），每片各自标箱位数；
 *  - 南段其余巷道从西往东：五金 / 半成品、包材（南）、线材、硅胶、塑胶（塑胶两条，挨着南头的入库输送线，注塑件从 26栋 过来就近上架）。
 *  need = 估要的箱数，basis 是估法：小件料按金蝶 KY 数据的料号数估（呆滞不搬、慢动照搬；每料号一格、A 类两格，按每箱格数折箱，合计 4,081），
 *  不是按库存量；成品、包材没有外箱尺寸和每托箱数，只有假设。 */
type Segs = Array<[number, number]>;
const one = (segs: Segs) => [{ tag: '', segs }];
const CAT_DEF: Array<{ key: string; name: string; color: string; need: number; basis: string; parts: Array<{ tag: string; segs: Segs }> }> = [
  // 11-18「成品只进托盘货架」（成品仓单独一间）：机器人货架里不再有成品分区，原来北段最西两条巷道给包材
  { key: 'hw', name: '五金 / 半成品', color: '#7fcfc9', need: 531, basis: '按料号数估，呆滞不搬', parts: one([[OFFK, 0]]) },
  // 11-17 电子仓挪到东北角（电池仓南边，围成防静电房 wh28_unmanned.ts ESD28）：北段最东两条巷道（R5 东面、R6 两面）；原来南段从西数第二条巷道给包材
  { key: 'elec', name: '电子仓', color: '#7fb2e8', need: 894, basis: '按料号数估，呆滞不搬', parts: one(UNMANNED ? [[AX.length - 2, 1], [AX.length - 1, 1]] : [[OFFK + 1, 0]]) },
  { key: 'wire', name: '线材', color: '#c9a3e0', need: 856, basis: '按料号数估，呆滞不搬', parts: one([[OFFK + 2, 0]]) },
  { key: 'sil', name: '硅胶', color: '#f0a3b5', need: 465, basis: '按料号数估，呆滞不搬', parts: one([[OFFK + 3, 0]]) },
  { key: 'pla', name: '塑胶', color: '#f2e07a', need: 1335, basis: '按料号数估，呆滞不搬', parts: one([[OFFK + 4, 0], [OFFK + 5, 0]]) },
  ...(UNMANNED ? [{ key: 'pack', name: '包材', color: '#e8b96a', need: 1440, basis: '每料号 1 箱起，大件另放整托区',
    parts: [{ tag: '南', segs: [[OFFK + 1, 0]] as Segs }] }] : []),   // 11-19l R4 北段又改回大件包材，包材机器人货架只剩南段   // 11-18 北段两条巷道先后撤掉（工作站车道、大件包材托盘货架），机器人货架里的包材只剩南段
];
const CAT_OF = new Map<string, string>();
for (const d of CAT_DEF) for (const p of d.parts) for (const [a, j] of p.segs) CAT_OF.set(`${a}:${j}`, d.key);
/** 箱位属于哪一类（CAT_ZONES 的 key）：按它所在的巷道和南 / 北段；没有分类时是空串 */
export const slotCat = (aisle: number, col: number) => CAT_OF.get(`${aisle}:${Math.floor((col - 1) / COLS_PER_SEG)}`) ?? '';

export interface SlotGeo {
  code: string; rack: number; side: 'W' | 'E'; col: number; level: number;
  aisle: number; x: number; y: number; ly: number; h: number;
  /** ACR 分区 A / B / C（slotZone） */
  zone: 'A' | 'B' | 'C';
  /** 物料类别分区（CAT_ZONES 的 key，如 fg 成品、pack 包材、elec 电子） */
  cat: string;
}

export function slotCode(rack: number, side: 'W' | 'E', col: number, level: number) {
  return `R${rack}-${side}-${String(col).padStart(2, '0')}-${level}`;
}

/** 生成全部箱位：排 × 2 面 × 段 × 列 × 层，去掉柱子占的列；x、y 为世界坐标，ly 为 28栋局部 */
export function allSlots(): SlotGeo[] {
  const out: SlotGeo[] = [];
  for (let k = 0; k < N_RACKS; k++) {
    const cx = RACK_CX[k];
    for (const side of ['W', 'E'] as const) {
      if (!hasSide(k + 1, side)) continue;
      const s = side === 'W' ? -1 : 1;
      for (let col = 1; col <= SEGY.length * COLS_PER_SEG; col++) {
        if (skipped(k + 1, col, side)) continue;
        const ly = slotLy(col);
        for (let l = 0; l < LEVELS; l++) {
          out.push({
            code: slotCode(k + 1, side, col, l + 1), rack: k + 1, side, col, level: l + 1, zone: slotZone(col, l + 1),
            aisle: side === 'W' ? k - 1 : k, cat: slotCat(side === 'W' ? k - 1 : k, col),
            x: +(cx + s * 0.33 + WH.ox).toFixed(3), y: +(ly + WH.oy).toFixed(3), ly: +ly.toFixed(3), h: LEV[l],
          });
        }
      }
    }
  }
  return out;
}
export const SLOT_COUNT = allSlots().length;
/** 各类别分区：箱位数、范围（局部坐标矩形：巷道西边那排的东面 + 巷道 + 东边那排的西面，南北到这一段有箱位的地方）、标签位置。
 *  parts = 这一类的每一片（成品有西、北两片），各有自己的箱位数、范围和标签位置；rects / slots 是整类合计 */
export const CAT_ZONES = CAT_DEF.map((d) => {
  const mine = allSlots().filter((s) => s.cat === d.key);
  const segOf = (s: SlotGeo) => Math.floor((s.col - 1) / COLS_PER_SEG);
  const parts = d.parts.map((p) => {
    const rects: number[][] = [];
    const segs = p.segs.filter(([a, j]) => mine.some((s) => s.aisle === a && segOf(s) === j));
    for (const [a, j] of segs) {
      const face = (side: 'W' | 'E'): [number, number] | null => {
        const ys = mine.filter((s) => s.aisle === a && s.side === side && segOf(s) === j).map((s) => s.ly);
        return ys.length ? [Math.min(...ys) - SLOT_PITCH / 2, Math.max(...ys) + SLOT_PITCH / 2] : null;
      };
      const e = face('E'), w = face('W'); // 巷道西边那排的东面、东边那排的西面
      const both = [e, w].filter((q): q is [number, number] => q != null);
      const y0 = Math.min(...both.map((q) => q[0])), y1 = Math.max(...both.map((q) => q[1]));
      const xa = RACK_CX[a] + HALF, xb = aisleX1(a);
      if (e && w && e[0] === w[0] && e[1] === w[1]) rects.push([RACK_CX[a], y0, RACK_CX[a + 1], y1]);
      else { if (e) rects.push([RACK_CX[a], e[0], xa, e[1]]); rects.push([xa, y0, xb, y1]); if (w) rects.push([xb, w[0], RACK_CX[a + 1], w[1]]); }
    }
    if (!rects.length) return null;
    const bx = [Math.min(...rects.map((q) => q[0])), Math.min(...rects.map((q) => q[1])), Math.max(...rects.map((q) => q[2])), Math.max(...rects.map((q) => q[3]))];
    return {
      tag: p.tag, segs, slots: mine.filter((s) => segs.some(([a, j]) => s.aisle === a && segOf(s) === j)).length,
      rects: rects.map((q) => q.map((v) => +v.toFixed(3))), label: [+((bx[0] + bx[2]) / 2).toFixed(2), +((bx[1] + bx[3]) / 2).toFixed(2)] as [number, number],
    };
  }).filter((p): p is NonNullable<typeof p> => p != null);
  return {
    key: d.key, name: d.name, color: d.color, need: d.need, basis: d.basis, slots: mine.length, parts,
    segs: parts.flatMap((p) => p.segs), rects: parts.flatMap((p) => p.rects), label: (parts[0]?.label ?? [0, 0]) as [number, number],
  };
}).filter((z) => z.slots > 0);

/** 箱位编码 → 几何（x 为局部 lx，给仓储机器人用） */
export function parseSlot(code: string) {
  const m = /^R(\d)-([WE])-(\d{2})-(\d)$/.exec(code);
  if (!m) return null;
  const rack = +m[1], side = m[2] as 'W' | 'E', col = +m[3], level = +m[4];
  if (rack < 1 || rack > N_RACKS || col < 1 || col > SEGY.length * COLS_PER_SEG || level < 1 || level > LEVELS || !hasSide(rack, side) || skipped(rack, col, side)) return null;
  const cx = RACK_CX[rack - 1], s = side === 'W' ? -1 : 1, ly = slotLy(col);
  return { code, rack, side, col, level, aisle: side === 'W' ? rack - 2 : rack - 1, x: cx + s * 0.33, y: ly + WH.oy, ly, h: LEV[level - 1] };
}

type Zone = 'N' | 'S' | 'A';
// 南墙根：AMR 在南面车道放箱，入库输送线在它北边一排，两个取箱口在输送线北面给仓储机器人取，空箱回流架在东头。
// 没有南主通道时（SOUTH_FROM = 6）：两个取箱口、空箱回流架各对着一条巷道的南头，机器人从北主通道进这条巷道一直开到头取箱
// （zone 'A' + aisle，占着这条巷道的锁）。有南主通道时：机器人从南主通道停靠（zone 'S'），位置在通的那几条巷道范围里。
// 11-11 电房恢复（只排了 SOUTH_FROM = 3，另外两种做法的数还是电房拆掉时的，要用得重排）：输送线 lx 12.45–24.4 贴电房北墙，AMR 在西头（门洞那一间里）
// lx 12.8 放满箱、往前 0.2 m 到 lx 13.0 从下层取空箱（standAmr）；仓储机器人的两个取箱口、空箱口（stand）还在东边南主通道上，位置没变。
// 满箱从西头往东送：两个取箱口前面的箱子都排在它西边（sim.engine Conveyor.target 按放箱点在哪一边算）。
/** 11-21「中间的连廊是不是可以用传送带？」→「画进去并仿真」（用户另补「还需要考虑到空物料箱回流」）：连廊改双层辊道输送线（LINK_CONV，见下）。
 *  上层满箱 26栋 → 28栋（接到入库输送线西头），下层空箱 / 齐套箱 28栋 → 26栋（空箱口 → 入库线下层往西 → 连廊下层往南 → 26栋 北头对接台）。
 *  AMR 只在 26栋 里跑，在北头对接台放满箱、取空箱，不再过连廊、不进 28栋。false = 回到 11-19m 的 AMR 过连廊（两条车道 + 28栋 AMR 间） */
const USE_LINK_CONV = true;
const LINK_C = USE_LINK_CONV && CONV_CUT;
/** 连廊输送线中线（世界 x，两栋西墙对齐所以也是 28栋局部 lx）：宽 0.8（lx 16.3–17.1），贴门洞东边（门洞 12.87–17.12），西边留约 3.4 m 给地牛和人 */
const LC_X = 16.7;
const PORTS: { x0: number; x1: number; A: number; B: number; drop: number; capA: number; capB: number; stand: number; standAmr?: number; turn: number; aisle?: { A: number; B: number }; standAisle?: number } =
  !HAS_SY ? { x0: AX[2] - 0.5, x1: AX[4] + 0.5, A: AX[2], B: AX[4], drop: 18.4, capA: 4, capB: 7, stand: AX[5], turn: 26.05, aisle: { A: 2, B: 4 }, standAisle: 5 }
    // 11-21 连廊输送线：入库线西头收到连廊输送线西沿（lx 16.3），连廊上来的满箱在 lx 16.7 转进来（顶升移载），原来 AMR 放箱的西头那 1.9 m 拆掉；
    // 空箱照旧由仓储机器人放到东头空箱口（stand），沿下层往西到 lx 16.7 转进连廊下层
    : LINK_C ? { x0: LC_X - 0.4, x1: 24.4, A: 19.4, B: 23.9, drop: LC_X, capA: 4, capB: 4, stand: 25.6, standAmr: LC_X, turn: 10.5 }
    // 11-11 连廊改直：门洞在局部 lx 16.0–17.75，AMR 进门直走到输送线前放箱（lx 16.875），往西挪半个车位取空箱（16.4），输送线西头收到 16.2
    // 11-17 门洞按实测图挪到 lx 14.16–15.91：输送线西头跟着往西接长 1.84 m 到 14.36，放箱点 15.035（门洞中线）、取空箱 14.56，还是进门直走、原地掉头直接出去
    // （试过输送线不动、AMR 进门往东开 1.8 m 去放箱：四小时仿真转运 295 箱，比改前 325 少 9%；接长后 322，持平）
    : CONV_CUT ? { x0: 14.36, x1: 24.4, A: 19.4, B: 23.9, drop: 15.035, capA: 4, capB: 4, stand: 25.6, standAmr: 14.56, turn: 10.5 }
      : { x0: 13.9, x1: 21.6, A: 14.4, B: 21.1, drop: 16.6, capA: 4, capB: 9, stand: 23.3, turn: 24.8 };
const PORT_ZONE: Zone = HAS_SY ? 'S' : 'A';
/** 输送线中心线 ly、仓储机器人取箱 / 放空箱的停靠 ly（11-11 电房恢复：输送线贴电房北墙，停靠位 = 中心线 + 1.4）。
 *  11-17 实测：电房北墙内皮 ly 3.94，墙上那根柱子（lx 17.32–18.04）凸到 ly 4.09 → 输送线 ly 4.12–5.02（中心 4.57，原 3.95–4.85） */
const CONV_LY = CONV_CUT ? 4.57 : 3.5, PORT_DOCK = +(CONV_LY + 1.4).toFixed(2);
export const INBOUND = { ly: CONV_LY, h: 0.76, drop: PORTS.drop, x0: PORTS.x0, x1: PORTS.x1, pick: { A: PORTS.A, B: PORTS.B }, aisle: PORTS.aisle ?? null, capA: PORTS.capA, capB: PORTS.capB, dockLy: PORT_DOCK, zone: PORT_ZONE, face: -Math.PI / 2 };
/** x = 仓储机器人放空箱的位置（东头）；amrX = AMR 取空箱的位置（空箱从输送线下层回到西头） */
/** cap = 空箱口（回流架）上最多放几箱；pool / low = 仓储管理按「空箱回流」一共有几箱来管：拣空的箱子在不到 pool − 1 时送回流、否则存货架，不到 low 时从货架补空箱。
 *  11-21 连廊输送线：空箱要沿入库线下层、连廊下层走约 25 m（约 50 秒）才到 26栋，在路上的也算在回流里，pool 8 → 18、low 3 → 8（仿真里 8 / 3 时 AMR 到对接台常常没空箱拿） */
export const STAND = { x: PORTS.stand, amrX: PORTS.standAmr ?? PORTS.stand, aisle: PORTS.standAisle ?? null, ly: CONV_LY, h: 0.76, dockLy: PORT_DOCK, cap: 8, pool: LINK_C ? 18 : 8, low: LINK_C ? 8 : 3, zone: PORT_ZONE, face: -Math.PI / 2 };
/**
 * 11-21 连廊输送线（世界坐标；null = 不用，AMR 过连廊）。双层辊道，中线 x，宽 w：
 * - 上层（满箱，hUp）从 26栋 端头 y26（北端通道里，离 26栋 北墙内皮约 1.6 m）一直往北，穿两栋门洞、连廊、28栋 原 AMR 间，到入库线 y28 顶升移载转进去（往东送到取箱口）；
 * - 下层（空箱 / 齐套箱，hDn）：仓储机器人放到东头空箱口 → 入库线下层往西 lin 米 → 转进连廊下层往南 → 26栋 端头，AMR 在对接台取。
 * dock = AMR 在 26栋 停靠的位置（车头朝北对着端头，车头离端头 0.35 m，同 28栋 原来放箱时离输送线的距离）；j = 北横通道上拐进对接台的点；
 * wait = 对接台有车时在北横通道上等的位置（让开 j 点原地转身的圆）。v、pitch = 辊道速度、箱距（假设，待输送线厂家）；capUp / capDn = 两层最多存几箱。
 * 两头门洞的防火卷帘要能落下：卷帘下面那一段输送线做断开段、火警时先清空（待消防设计确认）
 */
/** 12-02 夜「改并补上」：洁净区缩回机台区，北头洁净横隔墙（世界 y，墙南面）PART_N26；AMR 北横通道中线 N_AISLE26（原来 15.0）——
 *  西头物流通道北端拐弯的圆（半径 0.825）要在横隔墙西段以南、北头预留机位（东排北沿 9.65）以北，只能在 10.52–10.72 之间 */
export const PART_N26 = 15.9, N_AISLE26 = 10.65;   // 12-03 晚「无尘车间方案的过道需要满足AMR的条件」：北横通道 ly 40.75 → 40.65——在 A01 那段车身离机身 0.47、离北隔墙 0.50，两边都不到 ISO 3691-4 表 A.1 的 > 0.5 m；
// 南移 0.1 以后北隔墙一侧 0.60 m（人躲车的一侧，地面划线），A01 一侧 0.37；四个拐角和对接台转身圆离北隔墙 0.12 → 0.22 m。上一版 10.75 // 12-03 按无尘车间草图：台阶以东那段北隔墙在 ly 45.9（核心筒南墙线），AMR 北横通道 ly 40.75。此前 13.95 / 10.62
/** 12-02 夜 用户「你货梯通道至少保持3m吧」：横隔墙在连廊输送线以西那一段（lx 0.2–16.0）南移到 y 12.74–12.80，货梯门前到隔墙净 3.0 m
 *  （从核心筒南墙上的柱面世界 y 15.8 量；货梯门那段墙面 15.9，净 3.1 m）；输送线和货淋门那一段（lx 16.0–20.36）还在 PART_N26，中间在 lx 16.0 折一下 */
// 12-02 夜 货淋门挪到货梯旁：横隔墙西段（12.74）只到货梯门前那一段东头 lx 12.75（货梯门 10.27–11.87，核心筒东沿 12.57），东边折到 13.95，货淋门 1 坐在折过去的那段里。此前折点 lx 16.0
/** 12-07 用户截图（东排最北那台 + 一条横穿两排的框）「这一台机器也去掉吧，然后给AMR做过道」：AMR 北横通道（世界 y）挪到去掉的那台的位置，ly 37.8（通道 ly 37.2–38.4，1.2 m）——
 *  车身 37.35–38.25 离 9、18 号柱列最北那排柱子南面（ly 38.78）0.53 m；西车道 → 横通道 → 东车道一条直线，西北角绕行段（JOG26_*）去掉。提升机挪进洁净区以后原北横通道（N_AISLE26 ly 40.65）不再走车 */
export const X_AISLE26 = 7.8;
export const PART_N26W = 11.7, PART_STEP26 = 14.6;   // 12-03 按无尘车间草图：北隔墙西段 ly 41.7（货梯前留 4.2 m 非洁净通道，西北卷帘门整樘在通道里），台阶在 lx 14.6。此前 12.74 / 12.75
export const LINK_CONV = LINK_C ? (() => {
  // 12-02 夜 连廊输送线往南接长穿过北头横隔墙（穿墙口分段，检查要点指南一.25「不同空气洁净级别区域之间物料传递…采用传送带时应分段传送」），
  // 端头在隔墙南边 0.2 m（y26 13.75），对接台（车头朝北、离端头 0.35）挪进洁净区 y 12.52，拐点 j / 等候点 wait 跟着北横通道南移。此前 y26 18.3、dock y 17.1、j / wait y 15.0
  const y26 = 9.5 /* 12-07 晚 用户截图（框住北隔墙外面那台输送线货淋门，配西北角货淋室的图）「这个货淋门能否也做进车间呢？和图二的一样」：输送线货淋门挪进洁净区、贴北隔墙里面（ly 40.42–41.7，长 1.28 m），
    提升机跟着往南让 1.22 m（ly 39.5–40.4，顶面接货淋门出口），对接台 ly 38.27——AMR 车身南半截压在北横通道上（停靠时横通道这一段被占，同 12-03 版对接台在横通道上往北 0.25 的做法）。此前 10.72 */ /* 12-07 用户截图（框住墙外的提升机，箭头指进墙里的对接台）「提升机做到车间内部，并且高度调整为2.4米」：提升机挪进洁净区、贴北隔墙里面（ly 40.72–41.62，北面离隔墙南面 0.08），
    架高输送线从隔墙上的高位穿墙口进来直接落到提升机顶上；对接台跟着到 ly 39.49，AMR 从北横通道（X_AISLE26 ly 37.8）往北拐 1.7 m 进去，车头离提升机 0.4 m。此前 11.98（提升机在墙外，隔着低位传递口交接） */ /* 12-05 北隔墙拉直、提升机留墙外：端头 ly 42.23 → 41.98（提升机南面离隔墙北面 0.22），对接台跟着 41.0 → 40.75，车头离隔墙南面约 0.12 m，隔着传递口交接。12-03 按无尘车间草图：端头 ly 42.23，对接台 ly 41.0（北横通道 40.75 上往北 0.25）。此前 PART_N26 - 0.2 */, y28 = +(CONV_LY + WH.oy).toFixed(3), len = +(y28 - y26).toFixed(3), lin = +(PORTS.stand - LC_X).toFixed(3), pitch = 0.7;
  return {
    x: LC_X, w: 0.8, y26, y28, len, lin, hUp: 0.76, hDn: 0.36, v: 0.5, pitch,
    // 12-03「这里做抬高式的运输，2m高，不要遮挡过道」（截图框住的是输送线从连廊到洁净区端头这一整段）：从 26栋 对接台到连廊北头（28栋 南墙外）整段架高——
    // 下层机架底 2.02 m（净高 clear 2.0）、下层台面 dn 2.14、上层台面 up 2.54（层距照旧 0.4），箱顶约 2.85 m；两栋门洞高 3.6 m、洁净吊顶 4.25 m 都够，连廊顶棚净高没量过。
    // 两头各一台提升机（lift = 沿线占 0.9 m）：y0 = 26栋 端头（AMR 对接台还在 0.76 / 0.36 m 交接），y1 = 连廊北头；28栋 里面照旧走低位。升降用提升机是我定的，型式、节拍待厂家
    // 12-04 用户「提到 2.2 m」：东北出口保留卷帘门以后，东隔墙 A 门出来的疏散路线要沿北头通道往西、从输送线底下过，疏散走道净高要 ≥ 2.1 m（GB 55037，待设计核）→
    // 底下净高 2.0 → 2.2 m，两层台面一起抬 0.2（dn 2.34、up 2.74），箱顶约 3.05 m，仍低于两栋门洞 3.6 m、连廊顶棚 3.75 m、洁净吊顶 4.25 m。此前 up 2.54 / dn 2.14 / clear 2.0
    // 12-07「高度调整为2.4米」：底下净高 2.2 → 2.4 m，两层台面一起抬 0.2（dn 2.54、up 2.94），箱顶约 3.25 m、提升机顶 3.49 m，仍低于两栋门洞 3.6 m、连廊顶棚 3.75 m、洁净吊顶 4.25 m。此前 up 2.74 / dn 2.34 / clear 2.2
    // 12-15 施工协调会后用户定连廊门洞高 3.2 m（会上说 3.0）：按 2.4 m 箱顶约 3.25 过不去 →「调到 2.2 米」：底下净高 2.4 → 2.2 m，两层台面一起降 0.2（dn 2.34、up 2.74，同 12-04 的数），
    // 箱顶约 3.05 m（离 3.2 m 洞口顶 0.15）、提升机顶约 3.29 m；底下仍满足疏散净高 ≥ 2.1 m。此前 up 2.94 / dn 2.54 / clear 2.4。12-16 两栋连廊门洞高（OPEN28、layout_26.py）也改成 3.2
    hi: { y0: y26, y1: +(LINK_RECTS[0][3] - 0.1).toFixed(2), up: 2.74, dn: 2.34, clear: 2.2, lift: 0.9 },
    capUp: Math.floor(len / pitch) + 1, capDn: Math.floor((len + lin) / pitch) + 1,
    dock: { x: LC_X, y: +(y26 - 1.23).toFixed(2) }, j: [LC_X, X_AISLE26] as [number, number], wait: [15.0, X_AISLE26] as [number, number],   // 12-07 拐点、等候点挪到新北横通道。此前 N_AISLE26
  };
})() : null;
/** 工作站：dir = 1 表示机器人从南面（北主通道）停靠、操作员在北面 */
// 11-06「工作站移到靠门口」；11-07「工作站就是仓库办公区」：三台南北一列靠西墙，机器人沿东边车道 laneX 开上来，横移到 (x, dockLy) 停靠、
// 车头朝西，操作员在西边面朝东（wh28.ts WH28_WS）。u = (ux, uy) 是机器人 → 操作员方向，v = (uy, ux) 是货架上两个箱位的排列方向。
// 11-09「工作站靠墙边」：操作员背靠西墙，人行通道挪到车道东边、南头横穿车道；waitLy 是机器人等本站空出来的位置（1 号站的不压斑马线）
// shelf = 两个箱位的局部坐标；face = 停靠时车头朝向；dir、shelfLy 留给旧代码（u 沿 y 时才有意义）
// 11-09 晚：dockX、laneX 可以是每站一个（工作站沿 x 排成一行、朝北）
const perWs = (v: number | number[], i: number) => (Array.isArray(v) ? v[i] : v);
export const WORKSTATIONS = WH28_WS.dockLy.map((dockLy, i) => {
  const { ux, uy } = WH28_WS, x = perWs(WH28_WS.dockX, i);
  const P = (o: number, s = 0): [number, number] => [+(x + ux * o + uy * s).toFixed(3), +(dockLy + uy * o + ux * s).toFixed(3)];
  return {
    id: i + 1, tableHalf: (WH28_WS as { tableHalf?: number }).tableHalf ?? 0.9, x, dockLy, waitLy: WH28_WS.waitLy?.[i] ?? dockLy - 1.4, ux, uy, laneX: perWs(WH28_WS.laneX, i), face: Math.atan2(uy, ux), dir: 1 as 1 | -1, zone: 'N' as Zone,
    // 11-10 真实车身：A42 车头在停靠点前 0.875 m，货架前沿从 0.7 让到 0.9（货架深 0.8 → 0.6，后沿 1.5、操作台、操作员位置不动）
    shelfLy: dockLy + uy * 1.2, shelfH: 1.25, slots: [-0.33, 0.33], shelf: [P(1.2, -0.33), P(1.2, 0.33)], op: P((WH28_WS as { opOff?: number }).opOff ?? 2.95),
  };
});
/** 仓储机器人待命位、充电桩（11-10 重排）：都在北主通道北边、和工作站停靠位排成一行（南边没有横通道了）。
 *  开局 6 台机器人各占一个待命位，至少要 6 个 */
const DOCK_LY = WH28_WS.dockLy[0];
const PARK_LY = UNMANNED ? +(NY + 2.15).toFixed(3) : DOCK_LY; // 待命 / 充电位的 ly（无人版工作站不在这一排）
// 11-10 真实车身（车宽 1.0 m）：间距 1.1 → 1.25 m；充电位停靠点往南 0.1 m，充电桩（车头前 0.9–1.2 m）不进包材仓
// 无人版：待命 / 充电一排在北主通道北边、工作站南边，西头 3 个是充电位。11-10 16:50 工作站西移后这一排只能排到工作站车道（lx 11.6）西边：
// lx 3.2–10.1 七个（间距 1.15，车身之间 0.15），另外两个待命位放南头两个取箱口之间（lx 20.65、21.9，从南主通道停靠）
const PARK_X = UNMANNED ? Array.from({ length: 7 }, (_, i) => +(3.1 + 1.1 * i).toFixed(2)) : [16.0, 17.25, 18.5, 19.75, 21.0, 22.25, 23.5, 24.75, 26.0];
const IDLE_X = UNMANNED ? PARK_X.slice(3) : PARK_X.slice(0, 6), CHG_X = UNMANNED ? PARK_X.slice(0, 3) : PARK_X.slice(6);
// 11-12 晚 南主通道往西打通（SOUTH_FROM = 0）：待命 / 充电位从北主通道北边挪到南主通道南边、AMR 间北墙外（lx 10.3–15.8，原来 R2–R4 货架南头的位置），
// 车头朝南、充电桩贴着 AMR 间北墙；腾出来的西北角给托盘货架往北延长（「这里可以用起来」）。西头 3 个是充电位
// 11-17 实测：AMR 间北墙上有两樘门（lx 9.76–11.12、13.43–14.32）和一扇窗。西头那樘门在充电位后面封掉；lx 13.43–14.32 那樘留作检修门（人从仓库进 AMR 间），
// 待命位跳过它：充电位 3 个在门西边，待命位 3 个在门东边（输送线前），另外两个在两个取箱口之间
const PARK_S = UNMANNED && SOUTH_FROM === 0, PARK_SX = [10.3, 11.4, 12.5, 14.95, 16.05, 17.15];
export const IDLE = PARK_S
  ? [...PARK_SX.slice(3), 20.65, 21.9].map((x) => ({ x, ly: INBOUND.dockLy, zone: 'S' as Zone, face: -Math.PI / 2 }))
  : [
    ...IDLE_X.map((x) => ({ x, ly: PARK_LY, zone: 'N' as Zone, face: Math.PI / 2 })),
    ...(UNMANNED ? [20.65, 21.9].map((x) => ({ x, ly: INBOUND.dockLy, zone: 'S' as Zone, face: -Math.PI / 2 })) : []),
  ];
// 11-19c「ACR机器人全在这里充电」：无人版 3 个充电位挪到北主通道北边、成品仓东墙和叉车通道之间（wh28_unmanned.ts ACR_CHG），车头朝西；
// via = 先开到这个 lx（叉车通道南段中线）再横着进充电位，充完原路倒出来（sim.engine goCharge）。南侧通道原来的 3 个充电位空出来
// 11-27「充电区域挪一下是不是更好？现在不会挡住AMR通道了」：连廊输送线模式下充电位挪进南头原 AMR 间西段（wh28_unmanned.ts ACR_CHG），车头朝南，
// 从南主通道开到本位正北再直着开进去（goTo zone 'S'，不走 via），充完直着倒回南主通道。切回 AMR 过连廊（LINK_CONV = null）时那一间要停 AMR，充电位回南侧通道（PARK_S）
export const CHARGERS: Array<{ id: number; x: number; dockLy: number; zone: Zone; face: number; via?: number }> = UNMANNED && WH_UN.ACR_CHG && LINK_CONV
  ? WH_UN.ACR_CHG.x.map((x, i) => ({ id: i + 1, x, dockLy: WH_UN.ACR_CHG.ly, zone: WH_UN.ACR_CHG.zone as Zone, face: WH_UN.ACR_CHG.face }))
  : PARK_S
    ? PARK_SX.slice(0, 3).map((x, i) => ({ id: i + 1, x, dockLy: +(INBOUND.dockLy - 0.1).toFixed(3), zone: 'S' as Zone, face: -Math.PI / 2 }))
    : CHG_X.map((x, i) => ({ id: i + 1, x, dockLy: +(PARK_LY - 0.1).toFixed(3), zone: 'N' as Zone, face: Math.PI / 2 }));

/** 仓储机器人台数（仿真开局用；待命位 + 充电位一共 9 个，超过 9 台的停在工作站车道北头） */
export const ACR_COUNT = 6;
/** 搬运 AMR 台数（26栋注塑 ↔ 28栋入库）。11-12：5 台改成 3 台（在「工厂布局与产线规划讨论」会话里定的）。
 *  仿真核对（两小时、注塑满箱约 60 箱 / 时）：5 台时车只有约 38% 的时间在跑任务；3 台的数见 seed.service.ts 的布局版本说明和需求分配表 */
// 11-21 傍晚 26栋 注塑机加到 21 台 + 连廊输送线：仿真里 3 台忙碌约 84 %、电量一路掉，4 台约 65 %、满电 → 用户定「加到 4 台」。
// 充电位跟着是 4 个（26栋 西北角，见 BAY26_LX；12-04 下午此前在东南角）。切回 AMR 过连廊（USE_LINK_CONV = false）时 28栋 AMR 间只排了 3 个车位，要先改回 3 台或加车位
export const AMR_COUNT = 4;
/**
 * 成品出货（只有无人版）：1–2 号工作站是出货码托站，操作员每确认一箱就码到本站的码托位上，码满 cartonsPerPallet 箱后
 * （11-11 试过把 2 号站改成备料站：仿真里吞吐不变、码托量减半，瓶颈在机器人不在备料站数量，没采用）
 * 由潜伏顶升 AGV（海柔 K1200）钻到托盘底下顶起来：码托位 → 整托区中间通道（aisleLy）→ 西墙通道（laneX）→ 出货待发区的空位（东边的先放）。
 * 待发区放满 truckEvery 托算一车，装车后清空。每托 16 箱、K1200 速度 1.2 m/s 都是假设（手册没给 K1200 的速度，箱数要仓库给）。
 */
export const SHIP = UNMANNED ? {
  // 11-11 下午只留 3 台工作站：1 号（ly 33.2，挨着整托区）出货码托，码托位在它西南
  // 11-18「改包材拣选」：成品不进机器人货架以后，1 号站不再出货码托（stations、build 清空），改做包材拣选；成品托盘从楼上包装车间码好缠膜、货梯下来直接进成品仓
  stations: [] as number[], cartonsPerPallet: 16, truckEvery: WEST_ACR ? 9 : 3, speed: 1.2,
  // 11-17 按实测外壳重排：码托位在整托区那一排东头（lx 4.95–6.15、ly 30.85–31.85，离检验区南墙 0.5 m），1 号站操作员西南边
  build: [] as Array<{ station: number; x: number; ly: number }>,
  // 11-12 西南角改成成品托盘货架：K1200 把码好的托盘送到西南门里的 3 个交接位（门两边），再由叉车上架或直接装车；
  // 路线：整托区南侧通道（aisleLy，11-12 重排后宽 2.3 m）→ 西墙通道（laneN）→ ly jogLy 处拐进托盘货架的西巷道（laneX）往南
  staging: WEST_ACR ? [0, 1, 2].flatMap((j) => [2, 1, 0].map((i) => ({ x: +(3.6 + 1.4 * i).toFixed(2), ly: +(9.0 + 1.2 * j).toFixed(2) })))
    // 11-12 南端重排：出货装卸区里 6 个地面备货位（= 一车）：5 个靠楼梯北墙排一排，1 个在门北边；货车没到先把货备在这里，卸车也先卸到这里
    // 11-17 按实测外壳 + 离墙 0.5 m 重排：靠楼梯北墙那一排挪到离墙 0.5 m（ly 4.51–5.51），让开实测的西南楼梯进大厅的门（lx 2.21–3.15）→ 这一排 5 个；
    // 第 6 个在西、东两条巷道中间、退货区南边（ly 8.05–9.05），从横向车道朝北叉
    // 11-18 成品仓围成单独一间：第 6 个挪到成品仓里北头的横向通道（从西巷道朝东叉），原位置给退货区
    // 11-18 下午成品仓往北扩、托盘货架往北加长：第 6 个挪到成品仓中间横通道的西头（西排货架南北两段中间，从西巷道朝西叉）
    : [[1.35, 5.01], [4.05, 5.01], [5.35, 5.01], [6.65, 5.01], [7.95, 5.01], [1.53, 25.0]].map(([x, ly]) => ({ x, ly })),
  // 11-12 晚：西墙那排托盘货架往北延长以后，西墙通道没有了，叉车从西巷道（laneX）一直往北到整托区南侧通道，待命位在通道西头巷道口
  // 11-17 按实测外壳重排：西巷道 lx 2.03–4.08（中线 3.055），整托区南侧通道 ly 28.5–30.85（中线 29.675）
  laneX: WEST_ACR ? 1.45 : 3.055, laneN: WEST_ACR ? 1.45 : 3.055, jogLy: WEST_ACR ? 25.0 : 29.0, aisleLy: 29.9, park: WEST_ACR ? { x: 1.45, ly: 20.0 } : { x: 3.055, ly: 29.9 },
} : null;

/**
 * 成品托盘货架的托位和货车（11-12：「做一个演示动画：成品出库入库时大货车过来下货上货，然后做入库出库动画」）。
 * 托位：每格 2 托 × 3 层，层高同三维里画的横梁（0 / 1.4 / 2.7 m，最上层在 F4U-1000 的 3.0 m 举升以内）；
 * x / ly = 托盘中心（28栋局部），ax = 叉车在巷道里正对托位时的 x，dir = 叉取时车头朝向（1 朝东、-1 朝西），h = 托盘底面高度。
 */
export const FG_LEVELS = [0, 1.4, 2.7];
/** 出货装卸区里的横向车道（= 西南门南半边那条线，ly 6.57）：西巷道、东巷道的南头在这里连通，叉车沿它去靠墙那排备货位。
 *  11-12 南端重排以前是托盘货架南头 1.6 m 的横通道（ly 4.6） */
/** 11-18 叉车机器人通道（成品仓东墙 AGV 门 → 叉车通道 → 货梯门前），没有时 null。见 wh28_unmanned.ts FORK28 */
export const FORK: { door: number[]; spine: number[]; spineN?: number[]; lift: number[]; cross: number } | null = UNMANNED ? WH_UN.FORK28 : null;
/** 11-19 26栋 成品托走 1F 室内连廊：地牛路线、AMR 间检修门、放行时的禁入区（见 wh28_unmanned.ts PASS28），没有时 null */
// 11-21 连廊输送线：AMR 不进连廊、不进 28栋，AMR 的禁入区只剩 26栋 北头地牛横过北横通道、走北端通道西边那一块（对接台在东边 x 16.25 起，不挡）
// 11-27 晚 地牛道：连廊输送线模式下地牛出检修门就走地牛道，仓储机器人只挡充电位进出口那一段（PASS28）；切回 AMR 过连廊用 11-19 的做法（PASS28_AMR）
export const PASS: { route: number[][]; door: number[]; zones: Record<string, number[][]> } | null = UNMANNED
  ? (LINK_CONV ? WH_UN.PASS28 : WH_UN.PASS28_AMR) : null;
export const FG_CROSS_LY = 7.0;   // 11-17：备货位离楼梯北墙 0.5 m 以后跟着北移（6.57 → 7.13，和西南门中线 7.17 差不多）
export const FG_POS = (UNMANNED && !WEST_ACR ? SHELVES28.filter((s) => s.block === 'FG') : []).flatMap((s) => {
  const [x0, y0, x1, y1] = s.rect, half = (y1 - y0) / 2, east = s.face === 'E';   // face = 货架朝巷道的那一面
  return [0, 1].flatMap((k) => FG_LEVELS.map((h, lv) => ({
    code: `${s.code}-${k + 1}-${lv + 1}`, x: +((x0 + x1) / 2).toFixed(3), ly: +(y0 + 0.15 + k * half + (half - 0.3) / 2).toFixed(3), h,
    ax: +(east ? x1 + 1.025 : x0 - 1.025).toFixed(3), dir: (east ? -1 : 1) as 1 | -1,
  })));
});
/** 11-19 成品待放行区的两个落地托位（wh28_unmanned.ts FLOOR_PALLETS28 里的 HOLD）：26栋3F 包装车间的成品托由人用地牛
 *  经 28栋 西南门、成品仓南墙快速门推进来放这里；品质放行后叉车机器人从离它近的那条巷道叉走上架。字段同 FG_POS（落地，没有 h） */
export const HOLD_POS = FG_POS.length ? FLOOR_PALLETS28.filter((p) => p.block === 'HOLD').map((p, i) => {
  const x = +((p.rect[0] + p.rect[2]) / 2).toFixed(3), ly = +((p.rect[1] + p.rect[3]) / 2).toFixed(3);
  const ax = [...new Set(FG_POS.map((q) => q.ax))].reduce((a, b) => (Math.abs(b - x) < Math.abs(a - x) ? b : a));
  return { code: `HOLD-${i + 1}`, x, ly, ax, dir: (x > ax ? 1 : -1) as 1 | -1 };
}) : [];
/** 路线抹圆：长段先切成 ≤ 8 m，再按 Catmull-Rom 样条加密（货车这种长车拐弯用） */
function smoothPath(src: [number, number][], n = 8): [number, number][] {
  const p: [number, number][] = [src[0]];
  for (let i = 1; i < src.length; i++) {
    const a = src[i - 1], b = src[i], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 8));
    for (let j = 1; j <= k; j++) p.push([a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k]);
  }
  const out: [number, number][] = [];
  for (let i = 0; i < p.length - 1; i++) {
    const p0 = p[Math.max(0, i - 1)], p1 = p[i], p2 = p[i + 1], p3 = p[Math.min(p.length - 1, i + 2)];
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      out.push([0, 1].map((a) => +(0.5 * (2 * p1[a] + (p2[a] - p0[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2 + (3 * p1[a] - p0[a] - 3 * p2[a] + p3[a]) * t3)).toFixed(3)) as [number, number]);
    }
  }
  out.push(p[p.length - 1]);
  return out;
}
/**
 * 货车（演示用的示意，不是实际车型）：6.8 m 厢式货车。11-12：「机器人不会出门口，货车需要停放在门口」「货车是那种厢式货车」。
 * 12-04 起从 26栋大门进（28栋大门只走人），沿 26栋西墙车道往北进 28栋西院，往西拐停住（此前从 28栋大门进院往南开），然后直线倒车，把车尾停到西南门口（门洞 ly 5.07–9.27，上面是雨棚，
 * 净高约 4.45 m；车厢顶约 3.85 m）。叉车机器人不出门：在门里朝西把货叉伸到车尾，叉取车尾那一排（南、北各 1 托）；
 * 车厢里面的托盘一排排往车尾挪（装车时往里挪）——实际要司机用手动液压车拉，画面上只画托盘移动。一车 6 托 = 3 排。
 * 车长、装载量、路线、车速都是假设。park / inPath / outPath 是厂区坐标（x 东、y 北）；inPath 走完以后从它的终点直线倒车到 park；
 * slots 相对车身中心（f 沿车头方向，s 朝车的右侧为正，row 0 = 车尾那一排）；doorLy = 门洞中线，standX = 叉车在门里升叉的位置（28栋局部）。
 */
export const TRUCK = UNMANNED && !WEST_ACR ? {
  L: 9.0, W: 2.55, cab: 2.0, deck: 1.25, box: 6.8, boxH: 2.6, perTruck: 6, cartons: 16, speed: 3.5, backSpeed: 1.2,
  park: { x: +(WH.ox - 4.55).toFixed(2), y: 37.17, yaw: Math.PI },   // 车尾（车身中心往东 4.5 m）到 28栋西墙
  rows: 3, pitch: 1.05,
  slots: [0, 1, 2].flatMap((row) => [0.6, -0.6].map((s) => ({ f: +(-4.5 + 0.5 + 1.05 * row).toFixed(2), s, row }))),
  // 12-04 室外目视化（网页/campus-src/site_vm.ts）按部门需求表人车分流：28栋大门只走人（人脸识别），货车走 26栋大门——
  // G107 进 26栋大门（南半边进）→ 往东 → 沿 26栋西墙车道往北（靠右，x −3.5）→ 进 28栋西院往西拐停住，直线倒车到西南门口（同前）；
  // 出来往西、左拐掉头回到南行车道（x −6.5）→ 26栋大门北半边出（伸缩门收在北柱边，大门净宽约 5.5 m，货车单向通过）→ 右拐上 G107 往北。
  // 此前（11-19）从 28栋大门（y 52.15–60.82）进出：inPath [-47, 0] … [-22, 58.8] … [-16.5, 37.17]，outPath … [-39, 58.8], [-47, 68], [-47, 125]
  inPath: smoothPath([[-47, -110], [-47, -46], [-45.6, -38.5], [-42, -33.4], [-38, -32.5], [-12, -32.5], [-7, -31.2], [-4.2, -28], [-3.5, -24], [-3.5, 18], [-4.5, 24], [-8, 29.5], [-12, 34], [-14.5, 36.6], [-16.5, 37.17]]),
  outPath: smoothPath([[+(WH.ox - 4.55).toFixed(2), 37.17], [-11, 37.17], [-14.5, 36], [-16, 33], [-14.5, 29.5], [-10.5, 27.3], [-7.2, 24], [-6.5, 18], [-6.5, -24], [-7.5, -27.5], [-10, -29.6], [-14, -29.9], [-38, -29.9], [-42, -29.2], [-45.5, -25], [-47, -18], [-47, 125]]),
  doorLy: 7.17, standX: 0.9,
} : null;

/**
 * 28栋功能间、货架（2026-11-06 按 11-05 工厂布局会议纪要和金蝶 KY 仓库数据重排，组装物料仓、成品 / 半成品仓、ACR 三类都调，全部放 28栋1F）。
 * 数据在 wh28.ts（生成文件，来自 模型/warehouse_28.py）：药房式拣选区（A 类小件一料一位、NFC）、包材拣选区、成品托盘货架、西侧层板、电池仓。
 * kind：wall 隔墙房间 | open 开敞区 | walk 通道 | core 现有楼梯、货梯、电房。rects 为局部 [lx0, ly0, lx1, ly1]，doors 为墙上的门（局部线段）。
 */
/** fence：不砌墙、四边可上锁围网（11-09 退货区、不合格品区），doors 为围网门 */
/** holes：房间里另算面积的一块（11-18 成品仓里的成品待放行区），面积扣掉、墙不画 */
export interface Room { name: string; kind: 'wall' | 'open' | 'walk' | 'core'; need?: number; note?: string; rects: number[][]; doors?: number[][]; fence?: boolean; holes?: number[][]; racks?: number[][]; benches?: number[][]; glazing?: 'full' | 'upper'; windows?: number[][] }   // windows：11-27 实体隔墙上的观察窗 [x0, y0, x1, y1]（墙线上的一段，窗台 0.9 m、窗顶 2.4 m，钢化玻璃固定窗）；glazing：11-27 玻璃隔断（full 整面玻璃 + 踢脚，upper 下部 1.2 m 实体 + 上部玻璃）；racks：11-19 26栋模仓的模具架；benches：11-21 模具保养维修区的台子、柜子 [x0, y0, x1, y1, 高]
// 11-21 连廊输送线：原 AMR 间里没有 AMR 了，只剩连廊输送线穿过和地牛 / 人走检修门那条路
// 11-27 ACR 充电位挪进原 AMR 间西段（wh28_unmanned.ts ACR_CHG）：这一间西边界收到护栏 lx 12.87；切回 AMR 过连廊时没有这块 ACR 充电区（充电位在南侧通道）
export const ROOMS28: Room[] = LINK_CONV
  ? WH28_ROOMS.map((r) => (r.name !== 'AMR 排队充电 / 入库输送线' ? r : {
    ...r, name: '入库输送线 / 连廊输送线接入', rects: UNMANNED ? [[WH_UN.ACR_CHG.fence, r.rects[0][1], r.rects[0][2], r.rects[0][3]], ...r.rects.slice(1)] : r.rects,
    note: '11-21 连廊改双层辊道输送线：AMR 不再过连廊、不进 28栋。原 AMR 间（lx 8.9–17.58）只剩连廊输送线穿过（lx 16.3–17.1，从南墙门洞直到北墙，穿北墙处开传递口、' +
      '在入库线 ly 4.57 顶升移载转进去）和地牛 / 人从连廊西边走到北墙检修门（lx 13.1–14.35）那条路；原来 3 个 AMR 充电车位撤掉（AMR 充电位挪到 26栋 东南角）。' +
      '11-27 西段（lx 8.9–12.87）改 ACR 充电区（仓储机器人 3 个充电位，北墙西段拆掉朝南侧通道敞开），和这一间之间在 lx 12.87（连廊门洞西沿）装一道护栏。' +
      '入库输送线贴电房北墙（lx 16.3–24.4、ly 4.12–5.02）：上层满箱从西头往东送到两个取箱口，下层空箱从东头空箱口往西回到 lx 16.7 转进连廊下层送去 26栋',
  }))
  // 切回 AMR 过连廊：没有 ACR 充电区、地牛道（11-27 晚），南侧通道回到原来的范围（充电位、待命位在它南边靠原 AMR 间北墙）
  : WH28_ROOMS.filter((r) => r.name !== 'ACR 充电区' && r.name !== '地牛道').map((r) => (UNMANNED && r.name === '南侧通道' ? { ...r, rects: WH_UN.SOUTH_WALK_AMR } : r));
export { SHELVES28, SHELF_TYPES, FLOOR_PALLETS28, ACR_RULE, WH28_POINTS, WH28_DESKS };
/** ACR 箱位分区：A 北头（靠工作站）、C 南头和最顶层、其余 B（规则见 wh28.ts ACR_RULE） */
export function slotZone(col: number, level: number): 'A' | 'B' | 'C' {
  if (level >= ACR_RULE.cLevel || col <= ACR_RULE.cCol) return 'C';
  if (col >= ACR_RULE.aCol && level <= ACR_RULE.aMaxLevel) return 'A';
  return 'B';
}
/** 机器人作业区围栏（局部折线）。11-04：先拆了楼梯口通道那圈，后来（截图「这些隔断也需要拆除」）货架区西边、北边也拆掉，
 *  现在不设围栏；货架区边界只在地面画线，安全靠机器人自身的避障和工作站的防护（待设备厂家确认）
 *  11-27 ACR 充电区挪进原 AMR 间西段：东边 lx 12.87（连廊门洞西沿）从南墙到原北墙线一道护栏，隔开地牛 / 人走检修门那条路
 *  11-27 晚 地牛道：充电区北边线到 ly 4.66（地牛道南边线），护栏跟着接到那里（出检修门往北、拐向西那一段地牛道在护栏东边） */
export const FENCE28: number[][][] = LINK_CONV && UNMANNED ? [[[WH_UN.ACR_CHG.fence, 0.2], [WH_UN.ACR_CHG.fence, WH_UN.ACR_CHG.rect[3]]]] : [];
/** 垂直输送机（11-04 加过、同日删掉；11-05「现在可以加上打通天花板的那个运输机了」恢复）：每栋一台料箱提升机，1F 装箱 → 2F / 3F 出箱
 *  （楼上部分见 模型/floors_upper.py 的 VLIFT，同一位置）。世界坐标 [x0, y0, x1, y1]；inSide 是 1F 进箱口朝向：
 *  28栋朝东对着齐套区，26栋朝西（卷帘门那边，东边是 2 m 物流通道不占；11-17 东面另加齐套箱的 AMR 对接口 DOCK26）。
 *  11-17「多余的提升机需要移除掉」：28栋这台只到 2F，3F 不停（楼上部分见 floors_upper.py VLIFT_STOPS）。
 *  11-17 28栋这台的 1F 口也是双向的（建议，要输送机厂家确认）：齐套料箱从这里上楼，楼上用完的空箱从这里下来，放齐套区的楼上空箱缓存架（wh28_unmanned.ts KIT28 的 empty） */
export const VLIFTS: Array<{ b: '26' | '28'; name: string; rect: number[]; inSide: 'E' | 'W' }> = [
  // 11-17 按实测图：28栋 这台就在楼上布置图那个井道位置（北楼梯南墙外 lx 4.97–6.17、ly 44.04–45.04，楼上 floors_upper.py 同一处），1F 进箱口朝东
  { b: '28', name: '垂直输送机', rect: [4.97 + WH.ox, 44.04 + WH.oy, 6.17 + WH.ox, 45.04 + WH.oy], inSide: 'E' },
  // 12-02 晚 用户截图框住 26栋 那台「不要这个提升机了」→ 选「整台拆，改走货梯」：26栋 1F–3F 这台整台拆掉（原 lx 5.07–6.27、ly 44.92–45.9），
  // 楼上 2F / 3F 的齐套箱改推车从北头物流区进货梯上楼，楼上天车接料位改成原出箱口位置的人工接料台（网页 vlift.ts）；AMR 不再去对接口（DOCK26 不画，KIT26.rate = 0）
  // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：8775 用回原来的井道（1F 在北隔墙外的货梯前通道）。8776 不装
  // 12-03 晚 用户「这里的垂直输送机是给外面仓库的货物送上楼用的」：1F 进箱口就在货梯前通道（非洁净）、井道东面一段辊道台（朝东，对着连廊、货梯来的方向），
  // 28栋仓库的货由地牛 / 推车经连廊推过来，在这里装箱送上 2F / 3F，不经过洁净区。原来接进洁净区的提升机、架高辊道、北隔墙凸口撤掉（见下面 VLIFT26_LINK 的注释）。
  // 1F 口做双向（楼上空箱从这里下来、推回仓库）是建议，待输送机厂家确认
  { b: '26', name: '垂直输送机', rect: [5.07 + B26.ox, 44.92 + B26.oy, 6.27 + B26.ox, 45.9 + B26.oy], inSide: 'E' },
];
// 12-03 晚 撤掉（用户「这里的垂直输送机是给外面仓库的货物送上楼用的」）：原来 26栋垂直输送机 1F 从井道南面架高辊道接进洁净区——
// VLIFT26_LINK = { lifter: 北隔墙凸口里的提升机 lx 5.1–6.2、ly 41.78–42.68（高 2.45），bridge: 架高辊道 lx 5.3–6.0、ly 42.68–44.92（z 2.05–2.3），
// bay: 北隔墙往北凸到 ly 42.8（lx 4.9–6.4），dock: AMR 在北横通道 lx 5.65 侧向取放箱 }。北隔墙回到 ly 41.7 一条直线
/** 11-17 齐套箱 AMR 对接口（26栋垂直输送机东面）：28栋齐套区配好的去 26栋 的料箱，由 AMR 回程带过来，AMR 走完一圈从物流通道（lx 7.5）往北出车间之前
 *  在这里停一下、侧向把齐套箱放上辊道，进垂直输送机上 26栋2F / 3F。辊道台从输送机东面伸进物流通道 0.6 m（物流通道 6.5–8.5 剩 1.5 m，AMR 车身 7.05–7.95）；
 *  原来西面的进箱口（人工放箱）照旧。对接口是双向的：26栋 楼上用完的空箱从垂直输送机下来，AMR 放下齐套箱后顺手带走空箱，下一圈给注塑机，
 *  少从 28栋 带空箱。世界坐标；输送机开两个进出箱口、AMR 一车带两箱（空箱 + 齐套箱）要输送机厂家、海柔确认 */
// 11-18 按实测：辊道台贴垂直输送机东面（lx 6.27–6.87），AMR 停在物流通道车道（lx 7.55）、北横通道那个拐角（ly 45.0；核心筒南墙实测 ly 45.9，车身不碰墙）
export const DOCK26 = { rect: [6.27 + B26.ox, 44.6 + B26.oy, 6.87 + B26.ox, 45.5 + B26.oy].map((v) => +v.toFixed(2)), amrX: 7.55 + B26.ox, amrY: +(45.0 + B26.oy).toFixed(2) };
/** 11-17 注塑原料、干燥、中央供料的建议位置（26栋局部）：南端楼梯和电房之间那一间，详见下面 RAW26 */
// 12-02 夜 用户截图把东南角 AMR 充电区框起来「扩给原料」：供料区南沿 ly 9.1 → 4.04（电房北墙），4.6 × 22.46 ≈ 103 ㎡；充电位挪到东侧通道南头（BAY26_*）。此前 [22.25, 9.1, 26.85, 26.5]
// 12-02 夜「这样按柱子分」：北沿 26.5 → 25.02（东墙壁柱那条线），北边两跨给模仓 / 模具保养维修；4.6 × 20.98 ≈ 96.5 ㎡
const RAW26_L = [22.25, 4.04, 26.85, 25.02];   // 11-21 晚「模仓、保养维修间、原料 / 中央供料区域移到这里来」：车间里东墙边那一条（截图上方）的南段，4.6 × 17.4 ≈ 80 ㎡；北边依次是模具保养维修、模仓（layout_26.py），西边 2 m 东侧通道。中间放过楼外附房（理解错，撤回）。此前 [0.2, 24.75, 5.55, 39.7]：// 11-20「中央供料区要80个平方，和修模间互换」：搬到西墙边原模仓 / 修模间的位置（5.35 × 14.95 = 80 ㎡），东沿 = 物流通道西沿；修模间去了南端那一间。此前 [9.11, 0.2, 17.93, 4.04]：// 11-18 按实测：西南楼梯东墙 lx 8.99–9.11、电房西墙 17.93–18.05，原盐雾室 / 品检室的北隔墙（ly 3.98–4.10）拆掉
const RAW26_NAME = '中央供料区';
// 12-03 用户问「这里不做墙会影响消防吗？」→ 选「砌防火墙小间」：原料托盘 + 层板架收进 FIRE26_L（东墙柱列 ly 11.02–25.02 之间，按丙类中间仓库，见 FIRE26），
// 南边一跨 FEED26_L 是中央供料区（干燥、除湿、真空泵、分配站，地面划线不砌墙）。RAW26_L 还是整条（x 位置给东侧通道、洁净隔墙用）
// 12-04 下午 用户截图（东墙边从南往北「品质」「40m 原料仓」「80m 供料系统」「模具仓+保养」）：原材料仓改整宽一间 ly 9.1–15.26（6.49 × 6.16 ≈ 40 ㎡）；供料间改到东侧通道东边 lx 22.02–26.85、ly 15.26–31.68
// （4.83 × 16.42 ≈ 79 ㎡，北墙贴东墙壁柱 31.78 南面，整根壁柱归模仓）；东南角 ly 4.1–9.1 隔品质室（QC26_L，约 32 ㎡）。此前 FIRE26_L = [22.25, 4.04, 26.85, 12.74]（L 形主块）、FEED26_L = [20.36, 12.74, 26.85, 24.66]
// 12-04 晚 用户截图（供料间连同西边的东侧通道一起框住）「供料区域把过道合并进来」→ 问过选「按框做约 107 ㎡」：供料间西扩到洁净东隔墙 lx 20.36（西墙同时是洁净区的边），
// 6.49 × 16.42 ≈ 107 ㎡；东侧通道只剩供料间北墙（ly 31.78）往北那段，北墙西头 1.6 m 门（lx 20.56–22.16，标注图上的「宽1600」）正对它。此前 FEED26_L = [22.02, 15.26, 26.85, 31.68]（约 79 ㎡）
// 12-05 用户截图「80平方供料」「20平方品质」→ 问过选「北墙往南收」「并给原材料仓」：供料间北墙 ly 31.68 → 27.6（6.49 × 12.34 ≈ 80 ㎡），空出来的 ly 27.7–31.78 并给北边模仓（东侧通道跟着往南接到供料间北墙）；
// 品质室北墙 ly 9.1 → 7.2（6.49 × 3.1 ≈ 20 ㎡），原材料仓南墙跟着南移到 7.2（6.49 × 8.06 ≈ 52 ㎡）。此前 FIRE26_L[1] 9.1、FEED26_L[3] 31.68、QC26_L[3] 9.1
// 12-05 用户「多分一点给模具仓吧，原材料保持40㎡」：原材料仓回到 6.16 m 长（ly 7.2–13.36，≈ 40 ㎡），供料间整体南移 1.9 m（ly 13.36–25.7，仍 ≈ 80 ㎡），
// 模仓往南接到供料间北墙北面 25.8（约 73 ㎡）。此前（同日）FIRE26_L [20.36, 7.2, 26.85, 15.26]（52 ㎡）、FEED26_L [20.36, 15.26, 26.85, 27.6]
// 12-07 用户截图（框住供料间北墙和南边那根东墙壁柱）「这个墙壁做给模具外面，然后行车拉到这个柱子这里来」：供料间北墙 ly 25.7 → 壁柱（ly 24.76–25.28）南面，墙中线 24.66（墙 24.56–24.76），
// 整根壁柱归模仓，行车 3 东轨南头坐它的牛腿（同 12-04「这个柱子分给模具仓库和保养吧」）；供料间 6.49 × 11.3 ≈ 73 ㎡（此前 ≈ 80），设备都在 ly ≤ 23.1 不用挪；模仓 ≈ 78 ㎡。此前 FEED26_L[3] 25.7
// 12-17 用户三维页截图（原材料仓、品质室框成一块标「原材料仓库」，南头办公室标「这里还原回去原来的两间布局」「品质办公室 14平米」）：
// 品质室并进原材料仓（ly 4.1–13.36，6.49 × 9.26 ≈ 60 ㎡），品质改到南头那间（品质办公室，见 WALL26）；原品质室的隔墙、疏散门、观察窗去掉。此前 FIRE26_L[1] 7.2、QC26_L = [20.36, 4.1, 26.85, 7.2]
// 12-17 用户三维页截图（原材料仓里从东墙壁柱往西墙画一条线）「原材料仓库的那个柱子左边划线给中央供料」→ 问过选「防火墙挪到壁柱北面」：
// 原材料仓 / 供料间之间的防火墙（连同 2.4 m 甲级防火门）从 ly 13.36 挪到东墙壁柱（ly 10.76–11.28）北面，墙中线 11.38（墙 11.28–11.48）；
// 原材料仓 6.49 × 7.28 ≈ 47 ㎡（此前 60）、供料间 6.49 × 13.28 ≈ 86 ㎡（此前 73）。此前 FIRE26_L[3] = FEED26_L[1] = 13.36
const FIRE26_L = [20.36, 4.1, 26.85, 11.38], FEED26_L = [20.36, 11.38, 26.85, 24.66];   // 此前那一行的注释：   // 12-04 用户截图（圈住供料间北墙和东墙壁柱那里）「这个柱子分给模具仓库和保养吧，因为要做行车」：北墙从壁柱中线（25.02）挪到壁柱南面（墙中线 24.66，墙 24.56–24.76，北面贴壁柱南面 24.76），整根壁柱归模仓，行车 3 东轨南头坐在它的牛腿上；供料间约 80 → 77 ㎡，北门照旧正对东侧通道   // 12-04 用户截图「墙做到这个柱子吧」：供料间北墙 ly 26.5 → 25.02，压在东墙柱（ly 24.76–25.28）那排柱子的中线上，约 89 → 80 ㎡；北门照旧正对东侧通道   // 12-04「只西移 0.2 m」：供料间西墙跟着东隔墙 20.55 → 20.36   // 12-04「能再缩小一些分一些给图片上面（供料房、模具那一块）」→ 选「人行道收回 0.8 m」：供料间西墙跟着东隔墙 20.95 → 20.55（约 81 → 87 ㎡）   // 12-03 晚「加到1.2」（东侧人行道）：供料间西墙跟着东隔墙 20.55 → 20.95   // 12-03 晚「让这边的过道最低要2米」「0.8人行道+1.2AMR通道」：供料间西墙对齐东隔墙 20.55。此前 19.95   // 12-03 晚「8775 的通道也改成 1.4+1.6」：供料间西墙跟着东隔墙 20.2 → 19.95
   // 12-03 按无尘车间草图：原材料仓在东南角（另加通道南头 lx 20.2–22.25、ly 9.1–12.74 那一块，L 形约 47 ㎡），中央供料并进东侧通道南段（约 92 ㎡）。此前 [22.25, 11.02, 26.85, 25.02] / [22.25, 4.04, 26.85, 10.92]
/** 11-27 AMR 充电区（26栋局部）：东墙边一条最南头，供料区南墙 ly 9.1 到电房北墙 ly 4.04，西沿 = 东侧通道东沿 lx 22.25。
 *  上午隔成过「AMR 充电间」，下午用户「AMR充电不需要单独隔间」→ 不砌墙，敞开地面（北边是供料区南墙） */
// 12-02 夜 充电区挪到东侧通道南头（东侧隔墙 lx 20.02 到供料区西墙 22.25、大厅南墙到 ly 9.1，洁净区里），约 11 ㎡。此前 [22.25, 4.04, 26.85, 9.1]
// 12-04 下午 用户截图西北角「AGV充电位」、中排最北那台打叉：充电区挪到去掉的那台的位置（北横通道南边，lx 3.75–8.15、ly 37.55–39.7，见 BAY26_LX）。此前 [19.56, 4.1, 22.25, 9.1]（东车道南头东边）
// 12-04 晚「充电位按框放」：充电区贴北隔墙，lx 2.8–6.78、ly 39.6–41.7（用户框的位置，北横通道西段让到南边 ly 38.75）。此前 [3.75, 37.55, 8.15, 39.7]
const CHG26_L = [2.8, 39.6, 7.1, 41.7];   // 12-07 车位中心距 1.1 m 以后东沿 6.78 → 7.1   // 此前：   // 12-04「只西移 0.2 m」：充电区西沿跟东车道东沿 19.75 → 19.56   // 12-03 晚「加到1.2」（东侧人行道）：东侧人行道南头到 ly 9.1 为止，充电区西沿到东车道东沿 19.75（车身 20.27–21.92 都在区里）。此前 20.55   // 12-03 晚「让这边的过道最低要2米」「0.8人行道+1.2AMR通道」：西沿对齐 20.55（深 1.7 m，AMR 车长 1.65）。此前 19.95   // 12-03 晚「8775 的通道也改成 1.4+1.6」：西沿跟着东隔墙 20.2 → 19.95
   // 12-03 按无尘车间草图：东隔墙 lx 20.2。此前 20.02
/** 12-02 夜「东排掉头，去掉参观通道」+ 用户截图（货淋门从东南角挪到隔墙上、供料区南头外面那一段）「AMR这样子走，只在车间内部」：
 *  货淋室挪到东侧通道里、紧挨供料区南头（CARGO26），它南边那一块——东侧通道南头 + AMR 充电区（lx 20.3–26.85、ly 4.1–9.1，约 33 ㎡）并进洁净区（POCKET26_L），
 *  这一段洁净隔墙拆掉、和车间连通：AMR 充电位留在原地，车从东车道直接拐进去，不出洁净区；模具车 / 物料车过了货淋室也从这一块进车间 */
const POCKET26_L = [20.3, 4.1, 26.85, 9.1];
export const areaOf = (r: Room) => +([...r.rects.map((q) => [q, 1] as const), ...(r.holes ?? []).map((q) => [q, -1] as const)]).reduce((s, [[a, b, c, d], k]) => s + k * (c - a) * (d - b), 0).toFixed(1);

// ======================================================================== 26栋 注塑车间（按 1幢消防图，plant26.ts）
const { U0, V0 } = PLANT26.frame;
/** 26栋车间平面 (u, v) → 世界 (x, y) */
export const P26 = (u: number, v: number): [number, number] => [+(V0 - v + B26.ox).toFixed(3), +(U0 - u + B26.oy).toFixed(3)];
const rect26 = ([u0, v0, u1, v1]: number[]) => { const [xa, ya] = P26(u0, v0), [xb, yb] = P26(u1, v1); return [Math.min(xa, xb), Math.min(ya, yb), Math.max(xa, xb), Math.max(ya, yb)]; };
/** 隔间门 [边, 起, 止]（u/v）→ 世界线段 */
const door26 = (r: number[], [side, s0, s1]: [string, number, number]) => {
  const [u0, v0, u1, v1] = r;
  const seg = side === 'top' ? [s0, v0, s1, v0] : side === 'bottom' ? [s0, v1, s1, v1] : side === 'left' ? [u0, s0, u0, s1] : [u1, s0, u1, s1];
  const [xa, ya] = P26(seg[0], seg[1]), [xb, yb] = P26(seg[2], seg[3]);
  return [Math.min(xa, xb), Math.min(ya, yb), Math.max(xa, xb), Math.max(ya, yb)];
};
const KIND26: Record<string, Room['kind']> = { core: 'core', open: 'open' };   // 11-19 模仓开放式
/** 26栋隔间（世界坐标 rects/doors），含消防图上的现有楼梯、货梯、电房（南端品检室、盐雾室 11-04 拆掉；电房当时也拆了，11-11「电房不能拆」恢复） */
export const ROOMS26: Room[] = PLANT26.rooms.map((r) => ({
  name: r.name, kind: KIND26[r.kind] ?? 'wall', note: r.note, rects: [rect26(r.rect)], doors: r.doors.map((d) => door26(r.rect, d as [string, number, number])),
  ...(r.racks?.length ? { racks: r.racks.map(rect26) } : {}),
  ...(r.benches?.length ? { benches: r.benches.map((b) => [...rect26(b.slice(0, 4)), b[4]]) } : {}),
}));
export const ZONES26 = [
  ...PLANT26.zones.map((z) => ({ name: z.name, kind: z.kind, rect: rect26(z.rect), slots: z.slots.map(rect26) })),
  // 11-17 注塑原料（建议，待注塑部确认）：地面划区，kind 'raw'。plant26.ts 是 模型/layout_26.py 生成的排机结果，建议的东西不进那边，在这里加
  // 12-03 划线区只剩南边一跨的中央供料区（原料托盘进了原料暂存间 FIRE26）。此前整条 RAW26_L、名字 RAW26_NAME
  { name: '中央供料区', kind: 'raw', rect: [FEED26_L[0] + B26.ox, FEED26_L[1] + B26.oy, FEED26_L[2] + B26.ox, FEED26_L[3] + B26.oy], slots: [] as number[][] },
  // 11-27 AMR 充电区（东墙边一条最南头，不隔间）：只放标签，地面、车位框、充电桩照旧按 AMR_QUEUE 画
  // 11-27 AMR 充电区（东墙边一条最南头，不隔间）：只放标签，地面、车位框、充电桩照旧按 AMR_QUEUE 画。12-02 夜 这一块并进洁净区（POCKET26_L）
  { name: 'AMR 充电区', kind: 'charge', rect: [CHG26_L[0] + B26.ox, CHG26_L[1] + B26.oy, CHG26_L[2] + B26.ox, CHG26_L[3] + B26.oy], slots: [] as number[][] },
];
/**
 * 11-27 截图框住东墙边一条（模仓、模具保养维修、原料 / 中央供料）标「砌墙隔离开」，旁边充电位标「充电区域挪进去」：
 * 这一条朝车间砌墙（墙高 3 m，同 26栋其他隔墙；管道离地 3.9 m 从墙上方过），北头在模仓北沿 ly 43.9。
 * 上午把原来在墙外的 AMR 充电位（供料区南边那一段）圈进墙里隔成「AMR 充电间」；下午用户「AMR充电不需要单独隔间」→ 充电间的墙拆掉，
 * 墙只砌到供料区南沿 ly 9.1（供料区南墙保留），南边到电房北墙是敞开的 AMR 充电区（车位、充电桩位置不变）。
 * 模仓和保养维修之间不隔（11-19 起模仓和修模就是连通的）；11-27 下午截图框住保养维修和供料区之间「这里加隔断」→ ly 26.5（RAW26_L[3]）砌一道横墙，
 * 东墙到朝车间那道墙通长、不开门（两边各走自己朝东侧通道的门；保养台子南头到 ly 26.5 还有 2 m，供料托盘北头离墙 0.4 m）。
 * 门（各 2 m，地牛、模具车）：模仓开在两排模具架中间的口（ly 39.8–41.8），保养维修开在北头（ly 31.3–33.3），
 * 供料区开在地牛进料路线拐进去的地方（ly 21.0–23.0，同 RAW26.route）。只砌墙、只画三维；平面图、PDF、CAD 没重出。
 * 每项 = 一个只画墙的"房间"（世界坐标 rects / doors，同 Room），没有地面、没有标签；scene.ts、walk.ts 用 wallSegments 画墙、做碰撞（贴外墙的边自动不画）。
 * 两间分开写才画得出中间那道横墙（同一房间两块矩形的共用边按连通处理、不画）；共用边两间各画一次，重合的同一块墙，不影响显示和碰撞
 */
// 12-02 夜 用户截图框住东墙边这一条「这里的墙也没必要砌了」→ 模仓 / 模具保养维修 / 原料·中央供料朝东侧通道的 3 m 墙和保养、供料之间的横墙都不砌，
// 回到地面划线（WALL26 = []）；原来的定义留在 WALL26_OLD。充电区（洁净）和供料区（非洁净）之间那一段仍是洁净隔墙（PART26「充电区东边」）
const WALL26_OLD: Room[] = (() => {
  const R = (q: number[]) => [q[0] + B26.ox, q[1] + B26.oy, q[2] + B26.ox, q[3] + B26.oy].map((v) => +v.toFixed(3));
  const xw = RAW26_L[0], vdoor = (y0: number, y1: number) => R([xw, y0, xw, y1]);
  return [
    { name: '模仓 / 模具保养维修隔墙', kind: 'wall', rects: [R([xw, RAW26_L[3], 26.85, 41.7])], doors: [vdoor(35.6, 37.6), vdoor(31.3, 33.3)] },   // 12-02 夜 货淋门做大：模仓北墙 42.4 → 41.7、模仓门 36.3–38.3 → 35.6–37.6。   // 12-02 夜 货淋门挪到北头：模仓北墙 ly 43.9 → 42.4、模仓门 37.8–39.8 → 36.3–38.3（跟着架子缺口南移 1.5 m）。再往前：   // 12-02 模仓门 39.8–41.8 → 37.8–39.8：原来门后正对一格靠通道的模具架（架子缺口实际在 37.8–39.8），模具车出不去
    { name: '原料 / 中央供料区隔墙', kind: 'wall', rects: [R(RAW26_L)], doors: [vdoor(21.0, 23.0)] },
  ];
})();
void WALL26_OLD;
// 12-03 按无尘车间草图：两间办公室的墙做防火隔墙到楼板（GB 50016 3.3.5）。h = 墙高
export const WALL26: Array<Room & { h?: number; win?: number[][] }> = [
  // 12-03 晚 用户截图「这个门开的太小了，给1.5m的门」：东墙朝过道那樘 0.9 → 1.5 m（ly 46.6–48.1）。此前到 47.5
  // 同晚 用户「改名并加观察窗」（用户叫它「注塑车间的办公室」）：会议室改叫注塑车间办公室（此前 name '会议室防火隔墙'）；南墙两樘观察窗各 2.4 m（窗台 1.0、窗顶 2.2，固定式乙级防火窗）——
  // 西樘 lx 18.5–20.9 隔着北头通道对着洁净隔墙（北）的观察窗 17.8–20.2，看得到车间；东樘 21.3–23.7 对着东侧通道、模具保养区。西头让开墙包的 18 号柱列那根柱子（lx 18.36）
  // 12-03 夜 用户截图「尽量包住柱子，这样空间大一点」：西墙 lx 18.25 → 17.64、南墙 ly 46.06 → 45.8（柱子外侧面），两根柱子包进墙里，约 26 ㎡（同 layout_26.py）；观察窗跟着南墙到 45.8
  // 12-04 下午 用户截图「模具仓+保养」框到北墙 → 问过选「去掉办公室」：注塑车间办公室的防火隔墙、观察窗、门都去掉（那一条并进通东北出口的过道）。此前（局部坐标）：
  //   { name: '注塑车间办公室防火隔墙', kind: 'wall', rects: [[17.64, 45.8, 24.0, 49.87]], doors: [[24.0, 46.6, 24.0, 48.1]], h: 4.6, win: [[18.5, 45.8, 20.9, 45.8], [21.3, 45.8, 23.7, 45.8]] }
  // 12-04 下午 用户截图东南角「品质」「观察窗」「1.2疏散门」：品质室（QC26_L）墙做到楼板（h 4.6，同两间办公室）；西墙对东侧人行道——北段观察窗 2.4 m（ly 6.4–8.8，窗台 1.0、窗顶 2.2），
  // 南段 1.2 m 疏散门（ly 4.6–5.8，双扇平开、往车间开，兼日常进出）。北墙和原料仓南墙（FIRE26 防火墙）重合，东边外墙、南边电房北墙都是现有墙
  // 12-05 品质室缩到 ly 4.1–7.2：西墙只剩 3.1 m——疏散门 1.2 m 挪到 ly 4.3–5.5，观察窗缩成 1.2 m（ly 5.8–7.0）。此前门 4.6–5.8、窗 6.4–8.8（2.4 m）
  // 12-17 品质室并进原材料仓（用户框成「原材料仓库」），这间隔墙去掉；西墙那樘疏散门封掉，原材料仓西墙接着排观察窗（问过选「门封掉，接着排观察窗」，见 FIRE26 RAW_WIN）。此前：
  //   { name: '品质室隔墙', kind: 'wall', rects: [[20.36, 4.1, 26.85, 7.2]（局部）], doors: [[20.36, 4.3, 20.36, 5.5]], h: 4.6, win: [[20.36, 5.8, 20.36, 7.0]] }
  // 12-03 晚 用户截图（办公室（南）北墙西头）「1.5米的门」：北墙西头开一樘 1.5 m 乙级防火门通车间（lx 9.55–11.05，西边让开 9 号柱列那根柱子和回风柱包边 9.42；门上方管廊底 2.25 m）。此前 doors: []
  // 12-03 晚 用户「常闭只疏散」（办公室（南）北墙那樘门）：平时关着、只做疏散（车间 → 办公室 → 南外墙独立出口），往办公室里开、推杠 + 开门报警；日常进出洁净区还是走楼梯间更衣 + 风淋室
  // → 同晚用户截图「这个是要用于通行的」：改成日常通行门、兼作疏散；带闭门器、过人后自己关上（洁净区保压，不做常开），去掉推杠 + 开门报警；门位、宽度、开向（往办公室里开）不变
  // → 同晚用户「我们办公室是只从风淋门进入的，通向楼栋外的那个门不要」：南外墙那樘门去掉（XDOOR26），办公室只经风淋室 → 车间 → 这樘门进出，并进洁净区（CEIL26）；这樘门是办公室唯一的门
  // 同晚用户「注塑车间的办公室都是要加观察窗」：北墙（对车间）门东边两樘观察窗，各 2.4 m、窗台 1.0、窗顶 2.2（同洁净隔墙的观察窗），防火隔墙上做固定式乙级防火窗。
  // win = [x0, y, x1, y, 窗台, 窗顶]（世界坐标，墙线上的一段；窗台 / 窗顶缺省 1.0 / 2.2）
  // 同晚「图纸差异对比」会话核实测图：这道北墙是原有 120 墙（ly 3.98–4.10），原有窗洞 lx 9.48–11.59、13.55–15.63（CH 1900 / LD 880 = 洞高 1.9、窗台 0.88）、门洞 12.12–13.03（0.91 m）；
  // 原来两樘 2.4 m 窗（lx 11.6–14.0、14.6–17.0）和原洞口错开，墙要切改 9 段 → 用户「改用原洞口」：窗 1 = 原门洞改窗（补窗下墙，窗顶按原门洞顶约 2.1 m 估，待现场核），
  // 窗 2 = 原窗洞原样换固定式乙级防火窗（0.88–2.78 m）；门 1.5 m 还在西头原窗洞里（9.48–11.59，拆窗下墙、东边补 0.54 m）
  // 12-17 用户三维页截图（南头办公室框住，标「这里还原回去原来的两间布局」「开门 注塑办公室」「品质办公室 14平米」）：还原成两间。
  // 实测原有两间（原盐雾室 / 品检室，11-04 拆）中间是 100 隔墙 lx 12.0–12.1，西间只有约 11 ㎡ → 问过选「挪到 lx 13.03，约 14.7 ㎡」：
  // 隔墙中线 lx 13.09（墙 13.03–13.15，西面贴 0.91 m 窗的东边洞口，压在原有北墙 13.03–13.55 那段窗间墙上），到楼板（同两间的防火隔墙）。
  //   西间 品质办公室 lx 9.11–13.03 × ly 0.22–3.98 ≈ 14.7 ㎡：北墙西头 1.5 m 乙级防火门（原有，lx 9.55–11.05）+ 0.91 m 观察窗（原门洞改窗）；
  //   东间 注塑办公室 lx 13.15–17.93 ≈ 18.0 ㎡：北墙 2.08 m 观察窗（原窗洞）+ 东头新开 0.9 m 单扇乙级防火门（问过选 0.9 m；lx 16.55–17.45，原有 120 墙上开洞，
  //   东边离电房西墙那根柱子 17.64 留 0.19 m 门垛；往办公室里开，不扫 AMR 南横通道）。两间都在洁净区里、只从车间进出（独立出口问题同此前，见 make_fire_dxf）。
  // 此前一间：{ name: '办公室（南）防火隔墙', rects: [[9.11, 0.2, 17.93, 4.04]], doors: [[9.55, 4.04, 11.05, 4.04]], h: 4.6, win: 两樘同下 }
  // 同日用户三维页截图（框住南头两间）问「这里原来的那个门大小是多大？」→ 答实测原门洞 910 → 用户「两个门都按照原来未拆的大小来！」→ 问过选「回到原门洞，不拆」：
  // 品质办公室门回到原门洞 lx 12.12–13.03（910，东边就是两间的隔墙）、西头原窗洞恢复成窗（2.11 m，窗台 0.88、窗顶 2.78，原样换固定式乙级防火窗）——北墙三个原洞口都不改；
  // 注塑办公室东头新开的门 0.9 → 0.91 m（同原门洞，lx 16.54–17.45）。此前品质办公室门 1.5 m 在原窗洞里（9.55–11.05）、原门洞改 0.91 m 窗（0.88–2.1）
  { name: '品质办公室防火隔墙', kind: 'wall', rects: [[9.11 + B26.ox, 0.2 + B26.oy, 13.09 + B26.ox, 4.04 + B26.oy]], doors: [[12.12 + B26.ox, 4.04 + B26.oy, 13.03 + B26.ox, 4.04 + B26.oy]], h: 4.6,
    win: [[9.48 + B26.ox, 4.04 + B26.oy, 11.59 + B26.ox, 4.04 + B26.oy, 0.88, 2.78]] },
  { name: '注塑办公室防火隔墙', kind: 'wall', rects: [[13.09 + B26.ox, 0.2 + B26.oy, 17.93 + B26.ox, 4.04 + B26.oy]], doors: [[16.54 + B26.ox, 4.04 + B26.oy, 17.45 + B26.ox, 4.04 + B26.oy]], h: 4.6,
    win: [[13.55 + B26.ox, 4.04 + B26.oy, 15.63 + B26.ox, 4.04 + B26.oy, 0.88, 2.78]] },
];
/** 12-03 按无尘车间草图：外墙上新开的门（厂区外壳模型没开洞，三维页画一片深色门洞 + 往外开的门扇）：⑤ 办公室（南）南墙、⑧ 会议室北墙、⑨ 西北卷帘门旁的平开疏散门、⑩ 原材料仓东墙进料门 */
export const XDOOR26: Array<{ name: string; name_en: string; rect: number[]; h: number; wall: 'W' | 'E' | 'S' | 'N' }> = [
  // 12-03 晚 用户「我们办公室是只从风淋门进入的，通向楼栋外的那个门不要」：⑤ 办公室（南）南外墙的新开门去掉（外墙不开洞）。
  // 此前 { name: '办公室（南）新开门', name_en: 'New door, office (south)', rect: [12.9 + B26.ox, 0.18 + B26.oy, 13.9 + B26.ox, 0.22 + B26.oy], h: 2.1, wall: 'S' }
  // 12-04 下午 注塑车间办公室去掉：北外墙新开门跟着去掉。此前 { name: '注塑车间办公室新开门', rect: [21.0, 49.85, 22.2, 49.89]（局部）, h: 2.1, wall: 'N' }
  // 12-03 晚 消防报建底图核出「首层外门最小净宽 1.20 m」（GB 50016 3.7.5），原 0.9 m（44.75–45.65）不够：放宽到 1.2 m（44.5–45.7，北边到 45.8 的壁柱留 0.1 m 门垛）；
  // 西北卷帘门洞北端补墙 0.4 m（卷帘门洞改 41.84–44.24、2.4 m，仍盖住货淋室西门 42.2–44.2），两樘门之间 0.26 m 门垛
  // 12-16 同上「保持原样」：外墙不新开这樘疏散门（26栋1F 安全出口 3 → 2 个，最远点 32.1 m、疏散宽度 4.66 m 都满足，消防报建底图已复核）。此前：
  // { name: '西北卷帘门旁疏散门', name_en: 'Exit door beside the NW roller door', rect: [0.18 + B26.ox, 44.5 + B26.oy, 0.22 + B26.ox, 45.7 + B26.oy], h: 2.1, wall: 'W' },
  // 12-04 下午 原材料仓挪到 ly 9.1–15.26：进料门跟着挪到它的东外墙 ly 12.6–14.6（东墙壁柱 10.76–11.28 北边，离北墙内皮 0.56 m）。此前 ly 4.6–6.6（现在是品质室）
  // 12-05 原材料仓收到 ly 7.2–13.36：进料门挪到东墙壁柱（10.76–11.28）南边 ly 8.95–10.75（1.8 m，壁柱北边到原料仓北墙只剩 1.98 m，放不下 2.0 m 门）。此前 ly 12.6–14.6（2.0 m）
  // 12-17 用户三维页截图（框住这樘门）「这个门也不要了」：原材料仓东外墙进料门去掉（外墙不开洞），原料改从东北出口进、经东侧通道和供料间进仓（FIRE26 / RAW26 route）。此前：
  //   { name: '原材料仓进料门', name_en: 'Raw-material store delivery door', rect: [26.83, 8.95, 26.87, 10.75]（局部）, h: 2.5, wall: 'E' }
];
/**
 * 12-02 26栋1F 货淋门（用户截图框了 4 处「这4个区域做货淋门」）：货淋室 = 不锈钢小间，两头各一樘快速卷帘门（互锁，一头开另一头关），
 * 两侧内壁喷嘴吹淋，门都和 AMR / 地牛进出联动（画成门开着）。世界坐标：rect = 外皮 [x0, y0, x1, y1]；axis = 货走的方向
 * （'x'：两头门墙在 x0、x1，门洞是 y 段；'y'：门墙在 y0、y1，门洞是 x 段）；open = 两头同样的门洞 [起, 止, 门高]；H = 外皮高；
 * t = 壁厚；seal = 楼外墙门洞比货淋室高的那一截封板 [墙面坐标, 起, 止, 下, 上]。尺寸是我按门洞和周边设备定的，待厂家出图。
 * 高度：西墙两处在行车 2 轨道梁下（梁底 3.2 m、吊钩最低 3.05 m）→ 外皮 2.9 m、门净高 2.5 m（原卷帘门 3.0、装卸口 4.7 m 高的门洞上面封板）。
 * 第 4 处（东侧通道南头）墙上没有门洞，用户答「是在靠近过道那里做一个」→ 放在东侧通道南头西边、AMR 环线拐进南横通道的那一段上：
 * AMR 从这里穿过去（车宽 0.9，门净宽 1.2；车在通道中线原地转向的圆离货淋室东头 0.18 m），北边离东排 A11 机身 0.19 m、南边贴着柱子。
 * 同日用户「整个注塑1F都要做成无尘车间」「按照百万无尘标准」；西南那一框原意是人走的风淋门：「楼梯区域可以更衣，侧门做风淋」，
 * 「这个（西侧装卸口的货淋门）是当时搞错了……不要开这个门了，把墙封掉」→ 装卸口货淋门去掉、门洞封墙（SEAL26），
 * 西南楼梯进车间那樘门做人员风淋室（kind 'person'，同一套画法：两头门、两侧喷嘴，不画卷帘箱），楼梯间首层做更衣（GOWN26）。
 */
export interface CargoShower { name: string; name_en: string; at: string; at_en: string; rect: number[]; axis: 'x' | 'y'; open: number[][]; H: number; t: number; seal?: number[]; kind?: 'cargo' | 'person'; ports?: Array<[string, number, number, number]>; z0?: number }   // 12-04 下午 z0：整个货淋室的底高（架在输送线上的那个 2.2 m），缺省 0   // 12-03 ports：门不在一条直线上时 [哪面墙 W/E/S/N, 起, 止, 门高]
// 12-03 按无尘车间草图：货淋室只留东北角一个（lx 17.4–20.2、ly 42.3–45.9）——东面从东侧通道进、南面出到洁净区（AMR 东北拐角北边），模具、物料都走这里；
// 人员风淋室挪到西南角新隔的更衣间北墙（单人）。此前（12-02 夜 / 12-03「保持两樘」）：货梯旁一樘（物料）+ 东北角一樘（模具）+ 西南楼梯门口的风淋室
export const CARGO26: CargoShower[] = [
  // 12-03「货淋门移动到另外一边」（截图：框住东北角货淋室，箭头指到西北角）：东北角的货淋室去掉，只留西北角这一个，模具、物料都走这里。
  // 此前 { …at: '洁净区东北角（模具、物料进）', rect: [17.4, 12.3, 20.2, 15.9], ports: [['E', 13.95, 15.85, 2.5], ['S', 17.8, 19.8, 2.5]] }
  // 12-03「这里是要开一个货的风淋门」（截图框的是北隔墙西头 / 西北卷帘门那个角）：西北角再加一个货淋室，在货梯前非洁净通道里、贴西墙（lx 0.2–3.0、ly 41.7–44.5，外皮 2.8 × 2.8 m）——
  // 西门接西北卷帘门（楼外来的货直接进货淋）、东门朝货梯前通道（货梯来的货；连廊输送线把通道隔断了，到不了东北角那个）、南门在北隔墙线上，出去就是洁净区的物流通道。
  // 门都按 2.0 × 2.5 m（南门 1.8 m，对着 1.6 m 物流通道）。三樘门要互锁；尺寸待厂家。北边到核心筒南墙还剩 1.4 m，西北楼梯门和卷帘门旁的疏散门照走
  // 12-04 晚 用户截图（框住西北角货淋室，箭头指到北隔墙南边那块）「改到车间内部，不挡卷帘门过道」：货淋室整个挪进洁净区，贴西墙、北面就是北隔墙——
  // lx 0.2–2.75、ly 39.75–41.7（外皮 2.55 × 1.95 m；南面离西北角往东拐的 AMR 车身 0.55 m），南北直通：北门开在北隔墙上（从货梯前通道 / 西北卷帘门进来的货），南门出到人行通道北头；两樘门互锁。
  // 卷帘门里面那块（货梯前通道西头）空出来，卷帘门、西北楼梯门前不再有东西挡着。门 2.4 m（lx 0.275–2.675）：东边紧挨充电位（车身从 lx 2.85 起），宽不了 2.5；
  // 南边让开西车道往东拐的转身圆（ly 39.575，余 0.13 m）。此前（12-04 下午）在北隔墙北边 rect [0.2, 11.7, 3.0, 14.5]、西 / 东门 2.0、南门 2.5 m（ports W / E / S）
  { name: '货淋门', name_en: 'Cargo air shower', at: '西北角北隔墙里面（模具、物料进）', at_en: 'Inside the north partition, NW corner (moulds and materials in)', rect: [0.2, +(39.75 + B26.oy).toFixed(2), 2.75, PART_N26W], axis: 'y',
    open: [[0.275, 2.675, 2.5]], H: 3.0, t: 0.08 },
  // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：风淋室挪到西南楼梯进车间那樘门（车间一侧，lx 0.75–1.75、ly 4.1–5.4），楼梯间首层更衣。此前在更衣间北墙 rect [5.75, -25.25, 6.75, -23.79]
  // 12-04 用户截图框住风淋室和楼梯间更衣「这里还是做进里面吧」：风淋室整个缩进楼梯间，北头出口门在楼梯门洞里、和车间墙面齐平（ly 2.8–4.1），车间一侧不再凸出；
  // 楼梯门洞（1.18 m）剩下两边各 0.09 m 补墙，原楼梯门扇不再画（风淋室两头门兼作楼梯间门，接火警自动打开）。此前 rect [0.75, -25.9, 1.75, -24.6]（车间一侧 ly 4.1–5.4）
  // 12-04 下午 用户截图（框住连廊输送线进北隔墙提升机凹口的那一头）「不要影响到过道，做物料输送的货淋门」：输送线式货淋通道，架在输送线上、贴凹口北墙外面
  // （lx 16.05–17.35、ly 43.19–44.79，长 1.6 × 宽 1.3 m），底板和输送线底一样高（2.2 m，下面货梯前通道照走人、疏散净高不变），顶 3.65 m（风机过滤箱到 3.77），吊杆吊在楼板上、地上不立柱。
  // 两头各一樘快速卷帘门（0.9 × 1.1 m，底 2.2、顶 3.3，南头那樘对着凹口北墙的穿墙口 2.15–3.35），互锁；通道里自带一段辊道（分段传送：箱子进来停住、两侧喷嘴吹 10–15 s、再往前送），
  // 上下两层台面（2.34 / 2.74）都从里面过，空箱回程也吹。规格、吹淋时间待厂家；输送线节拍要跟着核（每箱多停十几秒）
  ...(LINK_CONV?.hi ? [{ name: '输送线货淋门', name_en: 'Conveyor air shower', at: '连廊输送线进洁净区（架高，底下走人）', at_en: 'Link conveyor into the clean zone (raised, walkway below)',
    rect: [LC_X - 0.65, 10.42, LC_X + 0.65, PART_N26W] /* 12-07 晚「这个货淋门能否也做进车间呢？和图二的一样」：挪进洁净区、北面贴北隔墙南面（进口快速门对着墙上的高位穿墙口 2.35–3.55），南面出口落到提升机顶上；长 1.6 → 1.28 m（一箱 + 两头快速门），省出来给对接台。此前 [11.78, 13.38]（墙外） */ /* 12-07 提升机挪进洁净区：货淋通道贴北隔墙北面（墙外、非洁净一侧），出口快速门对着墙上的穿墙口。此前 12.94–14.54（贴墙外提升机北面）；13.19–14.79 */, axis: 'y' as const, open: [[LC_X - 0.45, LC_X + 0.45, 1.1]], H: 1.45, t: 0.06, z0: LINK_CONV.hi.clear }] : []),
  // 12-07 晚 用户截图（楼梯间西半边北半截画红框「风淋门」+ 两个小框「衣柜」）「风淋门+更衣，一个独立的室」：风淋室往南接长到隔墙（ly 2.3–4.1，1.0 × 1.8 m），
  // 改成转角风淋室——进门在东面（ly 2.8–3.6，对着更衣风淋室），出门照旧在北头楼梯门洞里、和车间墙面齐平（12-04「做进里面」，不往车间凸）。
  // 此前 rect [0.75, -27.2, 1.75, -25.9]、axis 'y'、open [[0.85, 1.65, 1.95]]（南进北出）
  { name: '风淋室', name_en: 'Air shower', at: '楼梯间首层更衣风淋室 → 洁净区（单人转角式，东进北出）', at_en: 'Gowning room in the SW stair → clean zone (one person, corner type: in on the east, out on the north)', kind: 'person',
    rect: [0.75, -27.78, 1.75, -25.9] /* 12-07 晚 出 CAD 时按实测图：南面贴到楼梯下小间南墙那条线的北面 ly 2.22（此前 2.3） */, axis: 'y', open: [], ports: [['E', -27.2, -26.4, 1.95], ['N', 0.85, 1.65, 1.95]], H: 2.2, t: 0.08 },
];
/** 12-02 西侧装卸口封墙（门洞在厂区模型里还开着，三维页补一块墙）：rect = 墙体范围（世界），h = 原门洞高 */
// 12-02 夜 西北卷帘门（世界 y 11.84–14.64，高 3.0）卷帘拆掉：中间 1.5 m 双扇平开疏散门（EXIT26，直通室外，平时关闭），两边和门上封墙；楼外货淋门不要了
// 12-03 按无尘车间草图：西北卷帘门留着（在货梯前非洁净通道里，旁边另加平开疏散门 XDOOR26 ⑨），西侧装卸口不封（用户「这个门要打开」）→ 没有封墙了
export const SEAL26: Array<{ name: string; name_en: string; rect: number[]; h: number }> = [
  // 12-03「这里是要开一个货的风淋门」：门洞 ly 41.84–44.64 比货淋室多出来的那截封掉（原 44.5–44.64）。
  // 12-03 晚 消防：旁边疏散门放宽到 1.2 m（XDOOR26 ly 44.5–45.7），卷帘门洞改 41.84–44.24（2.4 m，仍对准货淋室西门 42.2–44.2），补墙改成 ly 44.24–44.5（两樘门之间的门垛）
  // 12-16 用户在拆除墙体图上框西北卷帘门「这个门也不需要动吧......保持原样不行吗？」→ 补墙取消，卷帘门洞保持原样 ly 41.84–44.64（2.8 m）。
  // 补这截墙原是为了对准货淋室西门，12-04 货淋室挪进车间里面以后已经用不着。此前：
  // { name: '西北卷帘门洞北端补墙（卷帘门改 2.4 m）', name_en: 'NW roller door opening, north end infilled (roller door now 2.4 m)', rect: [-0.25, 14.24, SHELL26.t + B26.ox, 14.5], h: 3.0 },
];
/**
 * 12-02 人员入口更衣（用户「楼梯区域可以更衣，侧门做风淋」）：西南楼梯间首层（楼梯脚到西墙那一段，lx 0.2–4.0，按装修公司 11-28 图：
 * 楼梯第一跑从 lx 4.0 往东上，北半边 lx 2.7–4.0 是楼梯下一个带门的小间）。人从南墙西南楼梯外门进 → 南半边一更（外衣柜、换鞋）→
 * 跨换鞋凳 → 北半边二更（洁净服柜、洗手消毒）→ 风淋室 → 车间。楼上下来的人从楼梯脚沿南半边到外门疏散，这条 1.2 m 以上不放东西。
 * 首层这一段约 12 ㎡，只够一班十来人；人多要用楼梯下小间、隔壁办公室（南）放柜子。楼梯间里放柜子要消防设计确认。
 * keep = 画成实心块的楼梯部分（梯段 + 楼梯下小间），代替原来整间一块；wallN = 朝车间那面墙的门洞（风淋室进门）。尺寸是我按图量的，未现场核。
 */
const GOWN26_OLD = {
  name: '更衣', name_en: 'Gowning', stair: [0.2, -29.8, 9.05, -25.96], rect: [0.2, -29.8, 4.0, -25.96],
  keep: [[4.0, -29.8, 9.05, -25.96], [2.7, -27.82, 4.0, -25.96]], doorN: [0.86, 2.7],
  lockers: [[0.2, -29.35, 0.65, -28.15, 1.8], [0.2, -27.55, 0.65, -26.35, 1.9]], bench: [0.25, -28.05, 2.65, -27.7, 0.45], sink: [2.45, -27.3, 2.7, -26.6, 0.9], area: 12.0,
};
void GOWN26_OLD;
// 12-03 按无尘车间草图：封闭楼梯间里不能放更衣柜、墙上不能另开门（GB 50016 6.4.1 / 6.4.2）→ 楼梯间不再做更衣，更衣间在西南角新隔一间（layout_26.py 的房间「更衣间」）
// 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：西南楼梯间首层重新做更衣，但楼梯间里不放柜子（封闭楼梯间不放可燃物），只留换鞋凳、洗手台；衣柜（一更）挪到楼梯外门外面，
// 贴南外墙（lx 2.2–5.8，深 0.45、高 1.8），上面加雨棚（outCanopy）；风淋室在楼梯进车间那樘门的车间一侧（CARGO26）。人走：外门外衣柜 → 外门 → 楼梯间首层换洁净服、换鞋 → 风淋室 → 车间
// 12-07 晚 用户截图（楼梯间西半边北半截画红框，里面「风淋门」一框、北墙边两小框「衣柜」）「风淋门+更衣，一个独立的室」（西墙外黑框是现有建模，不管）：
// 楼梯间西半边北半截（lx 0.2–3.99、ly 2.18–4.04，含楼梯下小间）隔成一间更衣风淋室——沿楼梯下小间南墙那条线（ly 2.18–2.30）往西补隔墙到西墙，
// 楼梯下小间西墙拆掉并进来，门用小间原来那樘（lx 3.02–3.88，往里开）；南半截（ly 0.2–2.18，净约 2.0 m）只留楼梯通道（楼上下来的人走第一跑脚 → 南墙外门）。
// 屋里：西头风淋室（转角式，东进北出，CARGO26）；北墙边一排衣柜（lx 2.2–3.85，深 0.45、高 1.8，放洁净服、鞋）；隔墙边换鞋凳（门旁）和洗手台（风淋室进门前）。
// 人走：楼梯外门 → 楼梯厅 → 更衣风淋室门 → 换鞋、换洁净服 → 洗手 → 风淋室 → 车间。门外那排衣柜、雨棚去掉（衣柜挪进屋里）。
// 12-07 晚 出 CAD 时对实测原始平面图（凯颜20261114.dxf）：楼梯下小间实际是 lx 2.61–6.51、ly 2.10–3.98（整个第二跑底下，西墙 2.61–2.73 带 1.1 m 小窗、南墙 2.10–2.22、东边 6.51 一道），
// 不是三维页原来画的 2.7–3.99（STAIRS1F room 是简化的）→ 更衣风淋室按实测：lx 0.2–6.51、ly 2.10–4.04，净约 6.3 × 1.76 ≈ 11 ㎡（含风淋室）；新砌隔墙只有 lx 0.18–2.61 那段（newX），
// 东段是小间原有南墙；拆的只有小间西墙（ly 2.22–3.98，含小窗）；门用小间原有那樘（lx 3.02–3.87），换乙级防火门。衣柜沿北墙加长到 lx 5.8（约 27 格），换鞋凳挪到门东边（第二跑底下，净高够）。
// 此前（同晚）rect [0.2, -27.82, 3.99, -25.96]、门 3.02–3.88、衣柜 2.2–3.85、换鞋凳 [2.3, -27.68, 2.95, -27.33]、洗手台 [1.8, -27.68, 2.25, -27.25]、area 6.2
// 面积小（净约 6 ㎡、柜子约 12 格；上面那条改过以后约 11 ㎡、27 格），只够一班十来人；隔墙、门开在封闭楼梯间里（GB 50016 6.4.2 楼梯间墙上不应另开门），门做乙级防火门、隔墙做不燃，要消防设计确认。
// 此前（12-04 ~ 12-07）：楼梯间西半边整块（lx 0.2–4.0、ly 0.2–4.04，约 10.8 ㎡）敞开做更衣，不隔墙；换鞋凳 [0.25, -28.4, 2.65, -28.05]、洗手台 [2.45, -27.3, 2.7, -26.6]、门外衣柜 + 雨棚
export const GOWN26: (typeof GOWN26_OLD & { outLockers?: number[][]; outCanopy?: number[]; part?: { door: number[]; t: number; newX: number[]; demo: number[] }; merged?: boolean }) | null = {
  ...GOWN26_OLD, name: '更衣风淋室', name_en: 'Gowning room', rect: [0.2, -27.9, 6.51, -25.96], doorN: [0.75, 1.75],
  // part = 南面隔墙（rect 的 y0 起、厚 t）和门 [x0, x1]；newX = 新砌的那段 [lx0, lx1]（其余是原有墙）；demo = 拆掉的小间西墙 [lx0, ly0, lx1, ly1]（局部）；
  // merged = 楼梯下小间并进来（三维页不画小间、东墙 6.39–6.51 照画，高到第二跑底）
  part: { door: [3.02, 3.87], t: 0.12, newX: [0.18, 2.73] /* 到小间西墙东面，补上拆墙后的墙角 */, demo: [2.61, 2.22, 2.73, 3.98] }, merged: true,
  lockers: [[2.2, -26.47, 5.8, -26.02, 1.8]], bench: [4.0, -27.76, 5.4, -27.41, 0.45], sink: [1.85, -27.76, 2.35, -27.31, 0.9, 1] /* 第 6 个 = 镜子在南面（贴隔墙） */, area: 11.1,
};
/**
 * 12-04 用户截图框住两栋 1F 西北楼梯间「为什么这一块不按照实际来建模呢？这一块是有通道的，你直接做成了方块」：
 * 四个楼梯间首层按匠芯 11-13 实测原始平面图（凯颜20261114.dxf，读线）画，不再是 4.8 m 实心块。四个都是同一种格局：
 * 西头楼梯厅（通道：外门 ↔ 楼梯厅 ↔ 车间门），中间双跑梯——第一跑从楼梯厅往东上、第二跑从东头休息平台往西上，东头平台。
 *  局部坐标（lx 从西墙外皮往东、ly 从南墙外皮往北）：a = 第一跑那半边的 ly 范围，b = 第二跑那半边（两半中间是梯井），
 *  fx0 = 第一跑起步线，fx1 = 平台边，land1 = 平台东头（东墙里皮），na / nb = 两跑踏步数（照图数；第二跑往西 nb 级，踏步宽同第一跑），
 *  H = 层高（26栋 5.32、28栋 5.21，两跑按级数均分），east = 楼梯间东墙（西南两个；西北两个东边是楼梯 / 货梯隔墙，另画），
 *  room = 楼梯下小间 [lx0, ly0, lx1, ly1, 门 lx0, 门 lx1]（26栋 西南，CH1080 小窗、2.0 m 门）。
 *  首层图上的踏步数是示意（26栋西南 9 + 9 级、28栋西北 12 + 12 级摊到 5 m 多层高，偏陡），平面位置照图；三维剖到 4.8 m。
 *  外门：26栋西北 = 西墙 3.31 m 门洞（ly 46.32–49.63），26栋西南 = 南墙 1.35 m 门，28栋西南 = 西墙玻璃双开门（门廊），28栋西北 = 12-03 新开西墙门（XDOOR28）。
 */
export interface Stair1F { b: '26' | '28'; name: string; H: number; fx0: number; fx1: number; land1: number; a: number[]; b2: number[]; na: number; nb: number; east?: number[]; room?: number[] }
export const STAIRS1F_LOCAL: Stair1F[] = [
  { b: '26', name: '西北楼梯', H: 5.32, fx0: 3.53, fx1: 6.51, land1: 8.86, a: [48.09, 49.86], b2: [46.11, 47.88], na: 13, nb: 13 },
  { b: '26', name: '西南楼梯', H: 5.32, fx0: 3.99, fx1: 6.51, land1: 8.99, a: [0.22, 2.04], b2: [2.22, 3.98], na: 9, nb: 9, east: [8.99, 9.11], room: [2.7, 2.18, 3.99, 4.04, 3.02, 3.88] },
  { b: '28', name: '西北楼梯', H: 5.21, fx0: 3.2, fx1: 6.55, land1: 8.83, a: [47.17, 48.87], b2: [45.24, 46.95], na: 12, nb: 12 },
  { b: '28', name: '西南楼梯', H: 5.21, fx0: 1.8, fx1: 7.2, land1: 8.7, a: [0.2, 1.9], b2: [2.12, 3.81], na: 19, nb: 9, east: [8.7, 8.9] },
];
/**
 * 12-02「接着做」：人走风淋室、货走货淋门以后，车间其他通外面的门平时关闭，只做疏散门（只出不进，推杠锁、声光报警，消防联动解锁）：
 * 东北出口（东墙 ly 47.33–48.83，原门洞 3.0 m 高 → 1.5 m 双扇门高 2.1 m、上面封板）、西北楼梯进车间那樘门（楼梯 / 货梯核心筒南墙 lx 1.2–2.5）。
 * 世界坐标：rect = 门扇所在的一条（门洞宽 × 门扇厚），face = 门扇朝车间那面的法向（'x' 门在东西向墙上 / 'y' 在南北向墙上），h = 门扇高，hOpen = 原门洞高（上面封板到这里）。
 * 货梯门（lx 10.27–11.87）不在这里：楼上下来的货直接进洁净区，要加缓冲间或货淋，待定。
 */
// 12-02 洁净区缩到机台区以后，东北出口在洁净区外，恢复成平时走的门（东侧通道这边的人、原料、模具从这里进出）；
// 北头划出洁净区时西北楼梯门开在北头物流区里、恢复过平时走的门；12-02 晚 垂直输送机拆掉、北头物流区缩到货梯门东边以后，这樘门又开在洁净区里 → 平时关闭、只做疏散
// 12-02 夜「改并补上」：洁净区缩回机台区后的疏散（GB 50016 3.7.2 丙类厂房每层 > 250 ㎡ 或 > 20 人要 ≥ 2 个安全出口；7.4.12 疏散门平开、往疏散方向开，不用推拉 / 卷帘 / 吊门 / 转门；
// 货淋门、风淋室、快速门不算疏散门）：① 原西北卷帘门改的双扇疏散门（直通室外）；② 西南楼梯风淋室旁的旁通门（→ 更衣 → 楼梯外门）；③ 东侧隔墙中段一樘（→ 东侧通道 → 东北出口）。
// 都平时关闭、推杠锁、火警联动解锁。西北楼梯门在北头非洁净区里，回到平时走的门（此前「西北楼梯（平时关闭）」）；东北过道那樘（上一版）跟着隔墙拆掉。
// push = 推杠在门扇哪一面：-1 = rect 的 x0 / y0 那面（默认），1 = x1 / y1 那面（朝洁净区那面）
// 12-04 晚「充电位按框放」：4 个充电位贴北隔墙 lx 2.85–6.74，原来 lx 3.3–4.5 那樘疏散门被车位挡住 → 东挪到 lx 8.2–9.4（9 号柱列北边，离东隔墙 A 门约 14.5 m）
const EXIT_N26W = [8.2, 9.4];   // 此前 [3.3, 4.5]   // 12-03「这里是要开一个货的风淋门」：原来 lx 1.0–2.2 的位置给货淋室南门，疏散门往东挪到货淋室旁边
// 12-04 用户看过草图（26栋1F_无尘车间草图_20261204.png 的门 A）「补 A 门」：洁净区原来只有北隔墙西头一樘合格疏散门（风淋室不算、旁通门 12-03 晚去掉），
// 东隔墙中段补一樘——ly 29.9–31.1（东隔墙第 1、2 樘观察窗 27.4–29.8 / 31.2–33.6 之间），1.2 m 双扇平开、平时关闭、往东侧通道开（疏散方向），
// 出门沿东侧通道往北 → 东北出口；和北隔墙那樘相距约 20 m（GB 50016 3.7.1 ≥ 5 m）。世界 y；XE26 = 东隔墙西面（同 PART26 xE）
const XE26 = 20.36 /* 12-04「只西移 0.2 m」：东隔墙 20.55 → 20.36 */, EXIT_E26 = [+(32.3 + B26.oy).toFixed(2), +(33.5 + B26.oy).toFixed(2)];   // 12-04 晚 供料间西扩到东隔墙、东隔墙南头退到 ly 31.78：A 门北挪到 ly 32.3–33.5（还是往东侧通道开）。此前 29.9–31.1
export const EXIT26: Array<{ name: string; name_en: string; at: string; at_en: string; rect: number[]; face: string; h: number; hOpen: number; sign: number[]; push?: number }> = [
  // 12-03 按无尘车间草图：洁净区的平开疏散门只剩两樘——北隔墙西头（往货梯前通道开，出去是西北楼梯 / 卷帘门旁的疏散门）、风淋室旁的旁通门（往更衣间开，出去是西南楼梯外门）；西侧装卸口开着。
  // 此前：原西北卷帘门改的疏散门、北头横隔墙西头、西南楼梯旁通门、东侧隔墙中段
  { name: '疏散门', name_en: 'Emergency exit', at: '北隔墙西段、充电位东边（平时关闭）', at_en: 'North partition, east of the charging bays (normally closed)', rect: [EXIT_N26W[0], PART_N26W, EXIT_N26W[1], PART_N26W + 0.06], face: 'y', h: 2.1, hOpen: 5.32, sign: [(EXIT_N26W[0] + EXIT_N26W[1]) / 2, PART_N26W - 0.03] },
  // 12-04「补 A 门」：东隔墙中段，推杠在洁净区那面（x0，默认 push），门往东（东侧通道）开
  { name: '疏散门', name_en: 'Emergency exit', at: '东隔墙中段（平时关闭）', at_en: 'Middle of the east partition (normally closed)', rect: [XE26, EXIT_E26[0], XE26 + 0.06, EXIT_E26[1]], face: 'x', h: 2.1, hOpen: 5.32, sign: [XE26 - 0.03, (EXIT_E26[0] + EXIT_E26[1]) / 2] },
  // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：更衣间去掉，旁通门跟着去掉（楼梯间墙上不能另开门，风淋室两头门接火灾报警自动打开当疏散门用）。此前 { name: '旁通门', at: '风淋室旁 · 更衣间', rect: [4.4, -23.85, 5.3, -23.79] … }
];
/**
 * 12-16 用户「注塑车间不做吊顶了」：洁净区保留、不做吊顶（CEIL26.none），下面关于吊顶的说明是 12-02 ～ 12-15 的做法。
 * 12-02 洁净吊顶（百万级，约 ISO 9；非单向流）：洁净区（同日缩到机台区 + 北端通道，见 PART26）做彩钢板吊顶，底面 h = 4.25 m——最低梁底 4.3 m（11-13 用户），
 * 行车主梁顶 4.18 m（CRANE26.z.gir1）只剩约 7 cm，要行车厂家核（或吊顶在行车跨里局部做到梁间）；中央供料管 3.9 m、2.8 m 在吊顶下面。
 * 送风：吊顶上高效送风口（带 HEPA 箱），按约 3.3 × 3.8 m 一个排，避开柱子；回风：低位回风口——西墙内侧、东边洁净隔墙里侧，
 * 车间中间两列柱子包成回风柱。台数、风量都是示意，待暖通按 21 台注塑机的散热、换气次数算。压差：洁净区对室外 ≥ 10 Pa、对非洁净区 ≥ 5 Pa（GB 50073）。
 * 会议室自带吊顶，不在这块里。装修公司图上的吊灯、10 台空调天花机要换成洁净灯（吸顶）和净化空调送风。
 * 12-03 晚 用户「我们办公室是只从风淋门进入的」：办公室（南）并进洁净区（只经风淋室 → 车间进出，南外墙不开门），吊顶、送风口一起做（2 个，示意）。此前办公室自带普通吊顶、不在洁净区
 */
/**
 * 12-02 洁净区范围（用户截图红框 + 「是要做一些隔断墙面」）：机台区 = 西墙到东排射台头（lx 0.2–20.3）、南墙到北头横通道（ly −25.9 … 15.9），
 * 再加北端通道（连廊货淋门、AMR 对接台、输送线端头在这里，货淋门才是洁净区的边）。东侧通道、东墙边模仓 / 模具保养维修 / 原料·中央供料 / AMR 充电区、
 * 会议室、过道（通东北出口）都在外面。
 * PART26 = 新砌的洁净隔墙（彩钢板到吊顶 4.25 m）：rect 墙体、win 观察窗段 [起, 止, 窗台?, 窗顶?]（沿长边，窗台缺省 1.0、窗顶缺省 2.2，参观的人在东侧通道隔着玻璃看；12-17 东隔墙南段 3 樘窗台 0.8）。
 * 东边隔墙在 lx 20.3（450T、350T 射台头在 20.25，贴着墙，射台检修、拔螺杆的位置要注塑部核）；南头、北头的口是两个货淋门的门。
 */
/*
 * 12-02 晚 用户「北头划出洁净区」：货梯门正对参观通道北头，门前做缓冲间（要 ~2.4 m 深）会挡住 AMR 北头拐弯，所以北头横通道整条划出来做非洁净的
 * 「北头物流区」（BAND26）：货梯门前、垂直输送机和它的 AMR 对接口、北端通道（连廊输送线端头、AMR 对接台）、西北楼梯门都在这里，货梯门不用缓冲间。
 * 北边隔墙在 ly 13.6（东排第一台 450T 的取件 / 装箱单元北沿约 13.15，AMR 在 A01 停靠点 (10.75, 12.68) 原地转向的圆到 13.5）；
 * 西头在西北卷帘门货淋门东边往北折到 14.84（货淋门的里门 y 11.84–14.64 整樘在洁净区这边），再往西接货淋门北沿；
 * AMR 从参观通道北头出洁净区：隔墙上开一樘快速卷帘门（lx 10.1–11.4，和 AMR 联动，只出），出来走北头物流区去垂直输送机、对接台，
 * 再经东侧通道往南、从南头货淋门回洁净区。行车轨道北头（到 ly 15.8）被隔墙截在 13.6，行车开不过来（北头第一台的模具位在 ~11，够得到）。
 */
/*
 * 12-02 晚 垂直输送机整台拆掉（用户「不要这个提升机了」「包括墙面也要考虑」）：北头物流区只留货梯门前到东头（不用再包输送机和它的 AMR 对接口），
 * 西半边（lx 0.2–9.7：物流通道北头、西北楼梯门前、西北卷帘门货淋门北边）并回洁净区，原来绕输送机、绕货淋门的那两段折墙拆掉。
 * 北边隔墙改成：从核心筒南墙（货梯井西段，lx 9.7）往南到 ly 13.6，再往东到东边隔墙；AMR 快速门照旧 lx 10.1–11.4。
 * AMR 出快速门到 (10.75, 15) 原地转向的圆离隔墙西段 0.165 m、离核心筒南墙 0.075 m；西北楼梯门又在洁净区里 → 平时关闭（EXIT26）。
 */
/*
 * 12-02 晚 用户「我能不能不要这个墙」→ 选「货梯加快速门」：北边隔墙整道拆掉，北头（货梯门前、北端通道、连廊输送线端头和 AMR 对接台）并回洁净区，
 * 没有北头物流区了（BAND26 = null）；货梯门外加快速卷帘门、和轿厢门互锁（LIFTFAST26，轿厢当缓冲）；连廊货淋门重新是洁净区的边。
 * 东边隔墙一直砌到北头（ly 15.9），再往西补一小段到会议室西墙（lx 18.25），会议室、过道（通东北出口）、东侧通道在外面；
 * AMR 出洁净区的快速门挪到东边隔墙北头（ly 14.4–15.6，AMR 从对接台往东走 ly 15.0 穿过去；东侧通道拐弯的圆离隔墙 0.065 m）。
 */
export const PART26_NY = PART_N26W as number | null;   // 12-02 夜 横隔墙西段南移，行车轨道截到 12.74（此前 PART_N26 13.95）   // 洁净区北边隔墙的世界 y（行车轨道截到这里）；12-02 夜 恢复北边隔墙，此前 null
/** 12-02 夜 北头非洁净区（三维页只放标签）：横隔墙以北到核心筒南墙，货梯门、西北楼梯门、北端通道都在这里；连廊输送线在 lx 16.3–17.1 把它隔成东西两段 */
export const BAND26: { name: string; name_en: string; rects: number[][] } | null = { name: '货梯前通道（非洁净）', name_en: 'Lift lobby passage (non-clean)', rects: [[SHELL26.t + B26.ox, PART_N26W + 0.06, 20.2, 15.9]] };   // 12-03 按无尘车间草图：北隔墙以北、台阶以西（深 4.2 m）。此前「北头物流区（非洁净）」两块
/*
 * 12-02 夜「这样可以吗？省两个风淋门」（用户截图：东侧补一道隔墙、北头横着一道隔墙、横隔墙上一樘风淋门、东车道「1.4m的AMR单向通道」）→ 问过消防 / 洁净室合规 →「改并补上」：
 * 洁净区缩回机台区。洁净隔墙（彩钢板岩棉芯到吊顶 4.25 m）：
 *  北头横隔墙 y 13.95–14.01，西墙到 lx 20.36——在货梯门（15.9）、西北楼梯门、北端通道南边；西头落在原西北卷帘门（改疏散门）北边那段封墙上；
 *   开两个口：货淋室外门（lx 17.8–19.8）、连廊输送线穿墙口（lx 16.2–17.2，口高 1.3 m，带快速卷帘，fast）。
 *  东侧隔墙 lx 19.96–20.02（1.4 m 东车道外沿），北头 y 9.5 以北让到 lx 20.3（AMR 在东北角原地转身的圆到 20.085），南头到 y −20.9 再往东接东外墙（充电区北边），
 *   东侧通道南头 + AMR 充电区仍在洁净区里，AMR 充电不出洁净区；中段开一樘疏散门（EXIT26，y −2.0 … −0.8）。
 * 东侧通道、模仓 / 模具保养维修 / 原料·中央供料（打磨、开袋的粉尘不进洁净区）、会议室、北头物流区都在外面。
 * 此前（同晚）：整个大厅都是洁净区，只在货淋室南边过道砌一段隔墙 + 模仓北墙加高（CARGO_N26 / MOLD_N26 / EXIT_N26）
 */
// 12-03 按无尘车间草图：北隔墙西段 ly 41.7（西头疏散门 lx 1.0–2.2）→ 台阶 lx 14.6 → 台阶以东 ly 45.9 到会议室西墙 lx 18.25（连廊输送线穿墙口）；东隔墙 lx 20.2，从原材料仓北墙 ly 12.74 到会议室南墙 46.06
// （货淋室那一段只补货淋室顶上）；更衣间北墙 ly 6.15（旁通门 4.4–5.3、风淋室 5.75–6.75）、东墙 lx 7.0。原材料仓靠洁净区的那几段是防火墙（FIRE26），不在这里。z0 = 底高。
// 此前（12-02 夜）：北隔墙 12.74 / 13.95、东隔墙 lx 19.96（北端 20.3）带疏散门、充电区北边 / 东边两段
/** 12-03 晚「开一些观察窗」（截图圈了东隔墙、北隔墙）：洁净隔墙上的观察窗（世界坐标，沿墙起止）。北隔墙看得到货梯前通道，东隔墙看得到东侧通道 */
// 12-03 晚 加了垂直输送机凸口（lx 4.9–6.4）以后第 1 樘被截成 1.5 m、第 4 樘只有 2.0 m → 四樘都排成整 2.4 m：凸口和提升机凹口之间三樘、凹口东边一樘。
// 此前 [[5.5, 7.9], [9.5, 11.9], [13.2, 15.6], [17.6, 19.6]]。同晚凸口撤掉（垂直输送机改在货梯前通道装箱），窗位不动
// 12-04 晚 疏散门挪到 lx 8.2–9.4：第 1 樘窗挪到充电位上方（窗台 1.0 m，充电桩约 0.45 m 高，不碍事），第 2 樘让开门。此前 [[7.0, 9.4], [10.3, 12.7], [13.4, 15.8], [17.8, 20.2]]
// 12-17 用户「我们注塑车间的观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」：北隔墙 4 樘也改窗台 0.8、窗顶 2.6（第 3、4 位）；充电桩约 0.45 m 高，仍在窗台下。此前缺省 1.0 / 2.2
const WIN_N26 = [[4.0, 6.4], [9.8, 12.2], [13.4, 15.8], [17.8, 20.2]].map(([a, b]) => [a + B26.ox, b + B26.ox, 0.8, 2.6]);
// 12-04 晚 东隔墙南头退到 ly 31.78（南段由供料间西墙顶替）：观察窗 3 → 2 樘，排在 A 门北边。此前 [[27.4, 29.8], [31.2, 33.6], [35.0, 37.4]]
// 12-17 用户三维页截图（红框从 A 门南边一直框到品质室北墙）「这里全部都要开观察窗，离地面80的距离开始装」：A 门南边这段东隔墙（ly 24.76–32.3，对东侧通道南头，此前实墙）
// 开 3 樘，每樘 2.1 m（2.4 m 排不下 3 樘），窗间墙 0.3、两头离供料间北墙 / A 门门框约 0.32 m；窗台 0.8、窗顶 2.2（第 3、4 位 = 窗台 / 窗顶，缺省 1.0 / 2.2）。
// 南边接着供料间、原材料仓西墙的 6 樘（FIRE26 RAW_WIN / FEED_WIN）。A 门北边那两樘不在框里，照旧窗台 1.0
// 12-17 同日「观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」：东隔墙 5 樘（A 门北边两樘也算）都改窗台 0.8、窗顶 2.6。此前南 3 樘 0.8 / 2.2、北 2 樘缺省 1.0 / 2.2
const WIN_E26 = [[25.08, 27.18], [27.48, 29.58], [29.88, 31.98], [34.1, 36.5], [37.1, 39.5]].map(([a, b]) => [a + B26.oy, b + B26.oy, 0.8, 2.6]);
export const PART26 = (() => {
  const t = 0.06, none = [] as number[][], H = 5.32 /* 12-16 洁净区不吊顶：隔墙封到楼板底（实测 5.32），梁下那段现场按梁底收口。此前 4.25 到吊顶 */, xNE = 20.36, yNE = 40.1 + B26.oy, xE = 20.36 /* 12-04「只西移 0.2 m」：东车道贴 18 号柱列东面（18.36–19.56）+ 人行道 0.8，东隔墙 20.55 → 20.36 */ /* 12-04「能再缩小一些分一些给图片上面」→「人行道收回 0.8 m」：东隔墙 20.95 → 20.55（AMR 东北角转身圈到 19.975，离墙 0.57） */ /* 12-03 晚「加到1.2」（东侧人行道）：东隔墙 20.55 → 20.95 */ /* 12-03 晚「让这边的过道最低要2米」「0.8人行道+1.2AMR通道」：东隔墙 19.95 → 20.55，东北角不再留凸角（xNE = xE）。此前 xNE 20.2、xE 19.95 */ /* 12-03 晚「8775 的通道也改成 1.4+1.6」：东车道收到 1.4 m，东隔墙 20.2 → 19.95 */, conv = [16.2, 17.2], yG = -23.85, xG = 7.0, bay = [conv[0] - 0.05, conv[1] + 0.05], yB = 13.13;
  const hx = (name: string, y: number, a: number, b: number, z0 = 0) => ({ name, rect: [a, y, b, y + t], h: H, z0, win: none, fast: none });
  const vy = (name: string, x: number, a: number, b: number, z0 = 0) => ({ name, rect: [x, a, x + t, b], h: H, z0, win: none, fast: none });
  return [
    // 12-03「拉成一个包括提升机的墙」：北隔墙沿 ly 41.7 一条直线到东隔墙，只在提升机那里往北包一个凹口（bay，到提升机北面 yB，架高输送线从凹口北墙 1.95–3.15 m 的口进来）；
    // 台阶墙（lx 14.6）、台阶以东那段（ly 45.9）、东隔墙 41.7 以北那截都拆，那一块变回非洁净通道，和东侧通道连通
    // 12-03 晚「开一些观察窗」（截图圈了东隔墙、北隔墙）：北隔墙 4 樘（各 2.4 m，窗台 1.0、窗顶 2.2，让开疏散门和提升机凹口），东隔墙 3 樘；scene.ts 按段裁
    // 12-03 晚「无尘车间方案还需要加上垂直输送机，你自己找合适的位置放」：垂直输送机提升机那一块往北凸到 ly 42.8（lx 4.9–6.4，两边、北面三段墙，北面中间留架高辊道的口 2.0–2.4 m）；
    // 同晚 用户「这里的垂直输送机是给外面仓库的货物送上楼用的」→ 输送机改在货梯前通道装箱，凸口撤掉，北隔墙回到一条直线
    ...subtractSpan(SHELL26.t + B26.ox, xNE + t, [[0.2, 2.75] /* 12-04 晚 货淋室挪进来、北面就是隔墙。此前 [0.2, 3.0] */, EXIT_N26W, conv /* 12-05 凹口去掉，这里是传递口。此前 bay */]).map(([a, b]) => ({ ...hx('洁净隔墙（北）', PART_N26W, a, b), win: WIN_N26 })),
    hx('洁净隔墙（北）', PART_N26W, 0.2, 2.75, 3.0),   // 西北角货淋室那一段只补货淋室顶上（12-04 晚 货淋室挪进洁净区，北门在这段墙上）
    // 12-05 用户截图（框住提升机凹口）「这里墙做平到内」→ 问过选「墙拉直，提升机留外面」：北隔墙在 ly 41.7 拉成一条直线，凹口两边、北面三段墙拆掉；
    // 提升机（ly 41.98–42.88）留在墙外非洁净区，墙上 lx 16.2–17.2 开低位传递口（底 0.3、顶 1.15 m，两层辊道 0.36 / 0.76 都过得去，带快速卷帘、和提升机联动），
    // AMR 在墙里对接台隔着传递口取满箱、放空箱。此前 vy(bay[0] - t …) / vy(bay[1] …) 两段侧墙到 yB 43.13
    // 12-03「这里做抬高式的运输，2m高，不要遮挡过道」：输送线架高，穿墙口抬到 1.95–3.15 m（仍分段传送），口下面是墙。此前口在地面到 1.3 m（fast + fastLab「连廊输送线穿墙口」）
    // 12-04「提到 2.2 m」：输送线底净高 2.0 → 2.2，穿墙口跟着抬 0.2 到 2.15–3.35 m。此前 1.95–3.15
    // 12-07「提升机做到车间内部，并且高度调整为2.4米」：提升机挪进墙里，低位传递口封掉，改成架高输送线的穿墙口 2.35–3.55 m（输送线底净高 2.4，机架底 2.42、箱顶约 3.25；仍分段传送，
    // 墙外贴着输送线货淋门）。此前（12-05）低位传递口 0.3–1.15 m
    // 12-15「调到 2.2 米」：输送线底净高 2.4 → 2.2，穿墙口跟着降 0.2 到 2.15–3.35 m（机架底 2.22、箱顶约 3.05）。此前 2.35–3.55
    { name: '洁净隔墙（北）', rect: [conv[0], PART_N26W, conv[1], PART_N26W + t], h: 2.15, z0: 0, win: none, fast: none }, hx('洁净隔墙（北）', PART_N26W, conv[0], conv[1], 3.35),   // 12-07 穿墙口下面、上面两截。此前 12-05 传递口 h 0.3 / z0 1.15；凹口北墙 yB 上 0–2.15 / 3.35–4.25 两截
    // 12-03 晚 东隔墙西移到 19.95 以后，AMR 在东北角（北横通道 ly 40.75 拐进东车道，中线 19.25）原地转身扫到 lx 20.08 → 最北那 1.6 m（ly 40.1–41.7）隔墙还在 lx 20.2（xNE），
    // 中间一小段横墙接上；隔墙外的东侧通道在这 1.6 m 长里窄到约 1.29 m
    // 12-04「补 A 门」：东隔墙在疏散门 EXIT_E26 那里断开（门扇、门头封板由 EXIT26 画）
    ...subtractSpan(FEED26_L[3] + 0.1 + B26.oy /* 12-04 晚 供料间西扩到东隔墙：东隔墙南头接供料间北墙（ly 31.78），南段由原料仓、供料间西墙（200 砌块）顶替。12-04 下午 FIRE26_L[3]（原料仓北墙 15.36） */, yNE, [EXIT_E26]).map(([a, b]) => ({ ...vy('洁净隔墙（东）', xE, a, b), win: WIN_E26 })), hx('洁净隔墙（东）', yNE, xE, xNE + t), vy('洁净隔墙（东）', xNE, yNE, PART_N26W + t),   // 12-03 晚 供料间砌墙：南段（ly 12.74–26.5）由供料间西墙顶替。此前从 −17.26（ly 12.74）起   // 12-03「拉成一个包括提升机的墙」：东隔墙只到北隔墙。此前到会议室南墙 16.06
    // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：更衣间隔墙去掉。此前 ...subtractSpan(SHELL26.t + B26.ox, xG, [[4.4, 5.3], [5.75, 6.75]]).map(([a, b]) => hx('更衣间隔墙', yG, a, b)), hx('更衣间隔墙', yG, 5.75, 6.75, 2.2), vy('更衣间隔墙', xG, -25.9, yG + t),
  ];
})();
/** 12-02 晚 货梯门快速卷帘门（和轿厢门互锁：轿厢门开时快速门关、快速门开时轿厢门关，轿厢当缓冲；平时关着，画成关着的 PVC 帘）：
 *  rect = 门帘那一条（世界，贴核心筒南墙车间这面，货梯门 lx 10.27–11.87 两边各让 0.1）、h = 门洞高（货梯门高图上没写，按 2.3 估）
 *  同晚 用户「进入这个区域的人、货物、模具都需要风淋」→ 货梯门改风淋门：门洞两侧墙垛里（jambs = 两侧门洞面 lx，reveal = 门洞进深 ly）各装一列喷嘴、门头一排，
 *  对着轿厢吹：轿厢到 1F、厅门开、快速门关着 → 吹淋十几秒 → 快速门开、货拉出来（轿厢当风淋室）。喷嘴不凸出墙面，北头 AMR 拐弯不受影响。风量、时间待厂家 */
// 12-02 夜 货梯门在北头非洁净区里，货梯风淋门不要了（LIFTFAST26 = null）。原来的定义留着（LIFTFAST26_OLD），不导出
const LIFTFAST26_OLD = { name: '货梯风淋门', name_en: 'Lift air-shower door', note: '轿厢当风淋室 · 快速门和轿厢门互锁', note_en: 'car used as the shower · fast door interlocked with the car door',
  rect: [10.17, 15.84, 11.97, 15.9], h: 2.3, jambs: [10.27, 11.87], reveal: [15.9, 16.12] };
void LIFTFAST26_OLD;
export const LIFTFAST26: typeof LIFTFAST26_OLD | null = null;
function subtractSpan(a: number, b: number, cuts: number[][]) {
  let segs = [[a, b]];
  for (const [c0, c1] of cuts) segs = segs.flatMap(([s0, s1]) => (c1 <= s0 || c0 >= s1 ? [[s0, s1]] : [[s0, c0], [c1, s1]].filter(([p, q]) => q - p > 0.05)));
  return segs;
}
export const CEIL26 = (() => {
  // 12-03 按无尘车间草图：洁净区 = 西墙到东隔墙 lx 20.2、更衣间北墙 ly 6.15 到北隔墙 41.7，加更衣间东边那一条（ly 4.1–6.15）、台阶以东那一块（到 ly 45.9）、通道南头的充电位；约 770 ㎡。
  // 此前（12-02 夜）：到东侧隔墙 lx 19.96、北头横隔墙 12.74 / 13.95，约 785 ㎡
  const xE = 20.36, yG = -23.85, xG = 7.0;   // 12-04「只西移 0.2 m」：东隔墙 20.55 → 20.36   // 12-04「人行道收回 0.8 m」：东隔墙 20.95 → 20.55   // 12-03 晚「加到1.2」（东侧人行道）：东隔墙 20.55 → 20.95   // 12-03 晚「让这边的过道最低要2米」「0.8人行道+1.2AMR通道」：东隔墙 19.95 → 20.55   // 12-03 晚「8775 的通道也改成 1.4+1.6」：东隔墙 20.2 → 19.95
  // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：更衣间去掉，洁净吊顶从楼梯间北墙（ly 4.1）起整块。此前 [0.2, yG, xE, PART_N26W] + [xG, -25.9, xE, yG]
  // 12-16 用户「注塑车间不做吊顶了」（问过：只取消吊顶，洁净隔墙 / 风淋 / 货淋 / 更衣照旧）：不吊顶 → none: true、h: null；top = 洁净隔墙封到的高度（楼板底 5.32，实测）；
  // low = 洁净区顶上的灯、高效送风口、管线最低点（行车主梁顶 CRANE26.z.gir1 4.18 + 0.15 取整到 4.35）。送风口改明装在梁窝里，位置不变。此前 h = 4.25 彩钢板吊顶
  const rects = [[0.2, -25.9, xE, PART_N26W] /* 12-03 晚 垂直输送机提升机凸口（lx 4.9–6.4 到 ly 42.8）同晚撤掉 */, /* 12-05 凹口去掉，北隔墙一条直线。此前凹口吊顶 [16.15, PART_N26W, 17.25, 13.13] */ /* 12-17 品质室并进原材料仓（洁净区外），这块不再算洁净区。12-04 下午起是 [20.36, 4.1, 26.85, 7.2]（局部，品质室） */
    [9.11 + B26.ox, 0.2 + B26.oy, 17.93 + B26.ox, 4.04 + B26.oy] /* 12-03 晚 用户「我们办公室是只从风淋门进入的」：办公室（南）并进洁净区 */];
  const cols = COLS26.map((c) => [(c[0] + c[2]) / 2 + B26.ox, (c[1] + c[3]) / 2 + B26.oy]);
  const hepa: number[][] = [];
  for (let x = 1.9; x < 19.5; x += 3.33) for (let y = -24.0; y < PART_N26W - 0.5; y += 3.8) {
    void xG; void yG;   // 12-03 晚「衣柜可以搬到门外，然后更衣在楼梯间，做风淋门」：更衣间去掉，这里不再跳过
    if (cols.some(([cx, cy]) => Math.abs(cx - x) < 0.8 && Math.abs(cy - y) < 0.8)) continue;
    hepa.push([+x.toFixed(2), +y.toFixed(2)]);
  }
  // 12-17 品质室并进原材料仓（洁净区外）：它的 2 个送风口去掉。此前 hepa.push([22.3, -23.4], [25.0, -23.4])
  hepa.push([11.9 + B26.ox, 2.1 + B26.oy], [15.1 + B26.ox, 2.1 + B26.oy]);   // 12-03 晚 办公室（南）并进洁净区：2 个送风口（示意）；12-17 拆成两间后正好一间一个（品质办公室 / 注塑办公室）
  const inner = COLS26.filter((c) => c[0] > 1 && c[2] < 26 && c[1] > 4.5 && c[3] < 45.5).map((c) => [c[0] + B26.ox, c[1] + B26.oy, c[2] + B26.ox, c[3] + B26.oy]);
  const grilles: number[][] = [];          // [x0, y0, x1, y1]：低位回风口（离地 0.1–0.6 m）
  for (let y = -22.0; y < 11.0; y += 4.0) if (!(y + 0.4 > 5.41 + B26.oy && y - 0.4 < 9.71 + B26.oy)) grilles.push([0.2, y - 0.4, 0.26, y + 0.4]);   // 西墙（让开西侧装卸口）
  for (let y = -16.5; y < 11.0; y += 4.0) grilles.push([+(xE - 0.06).toFixed(2), y - 0.4, xE, y + 0.4]);   // 东隔墙里侧
  const area = +rects.reduce((s, r) => s + (r[2] - r[0]) * (r[3] - r[1]), 0).toFixed(0);
  return { cls: '百万级（ISO 9）', cls_en: 'Class 1,000,000 (ISO 9)', none: true as boolean, h: null as number | null, top: 5.32, low: 4.35, rects, area, hepa, grilles, colWraps: inner.map((c) => [c[0] - 0.08, c[1] - 0.08, c[2] + 0.08, c[3] + 0.08]) };
})();
/** 外墙开洞（局部坐标，沿墙从 0 起，[起, 止, 高]）。26栋 = 消防图上的出口 + 北墙 AGV 门；28栋 = 模型 2栋现有门洞 + 南墙 AGV 门（东北角没有出口，11-09 按实拍纠正） */
export const OPEN26: Record<string, Array<[number, number, number]>> = {};
for (const d of PLANT26.doors) (OPEN26[d.wall] ??= []).push([d.s0, d.s1, d.h]);
// 11-07：西墙南端原来封住的门洞（门廊左边雨棚下，同 26栋 西侧装卸口位置）重新打开，做 RFID 出库门；西北卷帘门只进
export const OPEN28: Record<string, Array<[number, number, number]>> = {
  // 11-17 按实测图：西墙 = 西南楼梯外门 1.14–2.91、西南出货门（重新开的门洞）5.07–9.27、西北卷帘门 41.14–44.47；南墙 = 连廊门洞、电房两樘双开门。
  // 原来西墙北头 47.0–49.4、南墙 3.6–5.4 两个门洞实测图上没有，删掉；门高图上都没有，照旧
  W: [[1.14, 2.91, 2.6], [5.07, 9.27, 3.6], [41.14, 44.47, 4.2]],
  // 12-15 用户定连廊门洞高「按照3200」（26栋 那头同样 3.2，layout_26.py）：南墙连廊门洞 3.6 → 3.2 m（现有窗洞拆到地面，窗洞顶高现场核）。此前 3.6
  S: [[LINK28_X[0] - WH.ox, LINK28_X[1] - WH.ox, 3.2], [19.55, 21.33, 2.4], [22.99, 24.74, 2.4]],
};
/** 12-03 晚 消防报建底图核出：28栋1F 只有西南楼梯外门 1 处能算疏散门（西墙两樘卷帘门不算，GB 50016 6.4.11），北楼梯首层实测图上没有直通室外的门。
 *  改：① 西北楼梯首层西墙新开平开外门 1.5 m（ly 46.0–47.5，在两根壁柱 44.79–45.47 / 48.64–49.07 之间；原模型这里有门洞、实测图没有，先按新开，现场核实）；
 *  ② 西南出货门洞（5.07–9.27）北端 1.2 m 改平开疏散门（8.07–9.27），卷帘门改 2.8 m（5.07–7.87，≥ 2.4 m 叉车门，货车倒车停靠照旧），中间 0.2 m 门垛。世界坐标，同 XDOOR26
 *  12-03 晚 用户在报建差异确认页（28-1F-5）选按匠芯 11-30：② 不做，西南出货门洞照原样整樘卷帘门。28栋1F 的两个安全出口 = 西南楼梯外门 + ① 西北楼梯外门（都在西墙，相距约 45 m，GB 50016 3.8.2）；
 *  ① 现场核实开不了的话，② 必须加回来（报建提交文件清单会话核过）。 */
export const XDOOR28: Array<{ name: string; name_en: string; rect: number[]; h: number; wall: 'W' | 'E' | 'S' | 'N' }> = [
  { name: '西北楼梯首层外门（新开）', name_en: 'New external door, NW stair ground floor', rect: [0.18 + WH.ox, 46.0 + WH.oy, 0.22 + WH.ox, 47.5 + WH.oy], h: 2.1, wall: 'W' },
];

// ---------------- 注塑单元（20 台）
export interface CellGeo {
  id: string; kind: string; brand: string; ton: string; row: string; moved: boolean; size: string;
  /** 现有 / 新增 / 未来增量 / 扩产新增（11-16 的 29 台清单，见 模型/layout_26.py） */
  status: string;
  /** 机身：注射端 x、朝锁模端方向 d、中心 y、长 L（沿 x）、宽 W（沿 y）、高 H */
  wx: number; d: 1 | -1; yc: number; L: number; W: number; H: number;
  /** 取件机械手 x、输送线所在 y、输送线两端 x、视觉 x、不良品盒 x、装箱位 x、满箱缓存架 x */
  xr: number; ly: number; c0: number; ce: number; xv: number; xn: number; xb: number; xs: number;
  /** AMR 在环线上的停靠点（朝向缓存架）和所在通道 */
  lane: 'visit' | 'logi' | 'west' | 'east'; stop: { x: number; y: number; yaw: number };
}
// 12-02 用户「按官方尺寸更新」：整机高按官方规格书（取各注射单元里最高的，含料斗）：住友 SE130EV-A 1977、SE180EV-A 2007、SE250EV-A-HD 2025、
// SE350EV-A-HD 2147、SE450EV-A-HD 2235 mm；日精 NEX180Ⅳ 约 1.90–1.99 m（同用 180T）；震雄 JM128-MK6 约 1.8 m（120T）。型号按吨位推的，见 layout_26.py SIZE_29。
// 此前（估的）：120T 2.0、130T 2.0、180T 2.2、250T 2.4、350T 2.5、450T 2.7。80T（立式，已不用）、90T 照旧
// 12-03 用户给设备清单尺寸「把尺寸替换成这些」：高 130T 1.75、180T（住友 / 日精）1.85、250T 2.1、350T 2.2、450T 2.3；120T 清单里没有，照旧。
// 此前（12-02 官方规格书）：130T 1.98、180T 2.01、250T 2.03、350T 2.15、450T 2.24
// 12-03 下午 新设备表（《注塑部新厂机台需求明细》）：130T 1.82、住友 180T 1.88、日精 180T 1.7、250T 2.3、280T 双色机 2.4、350T 2.2、450T 2.3（日精按 '日精 180T' 单独查）。
// 此前（12-03 上午）：130T 1.75、180T 1.85、250T 2.1
const HT: Record<string, number> = { '80T': 2.8, '90T': 1.9, '120T': 1.8, '130T': 1.82, '180T': 1.88, '日精 180T': 1.7, '250T': 2.3, '280T': 2.4, '350T': 2.2, '450T': 2.3 };
const X26 = (v: number) => +(V0 - v + B26.ox).toFixed(3), Y26 = (u: number) => +(U0 - u + B26.oy).toFixed(3);

const SIDE_E26 = true;   // 12-03 晚「8775 的通道也改成 1.4+1.6」：东车道 1.4 m，AMR 不原地转身、侧向取放箱（待厂家确认）。此前 false
const _SIDE_E26_OLD = false; void _SIDE_E26_OLD;   // 12-03 按无尘车间草图：东车道 1.85 m（缓存架东面到东隔墙），AMR 原地转向对着缓存架取放箱，不再侧向取放。此前 true（1.4 m 车道）
export function allCells(): CellGeo[] {
  return PLANT26.machines.map((m) => {
    const [u0, v0, u1, v1] = m.rect, w = +(u1 - u0).toFixed(2), l = +(v1 - v0).toFixed(2), R = PLANT26.rows[m.row];
    const flip = m.inj === 'W';   // 11-18 中排掉头：射台在 v1 那头（西），合模、出货口朝东
    const moldV = flip ? v1 - 0.66 * l : v0 + 0.66 * l; // 机身从射台那一端起，锁模区在 0.5–0.98 L
    const boxV = R.standV - R.flow * 0.85, ceV = boxV - R.flow * 0.4, c0V = moldV - R.flow * 0.5;
    const c0 = X26(c0V), ce = X26(ceV), span = ce - c0;
    const ly = Y26(m.side === 'N' ? u0 - R.off : u1 + R.off), xs = X26(R.standV), sx = X26(PLANT26.lanes[R.lane]!);
    return {
      id: m.id, kind: `${m.brand} ${m.ton}`, brand: m.brand, ton: m.ton, row: m.row, moved: m.moved, status: m.status, size: `${w}×${l} m`,
      wx: X26(flip ? v1 : v0), d: (flip ? 1 : -1) as 1 | -1, yc: Y26((u0 + u1) / 2), L: l, W: w, H: HT[m.brand === '日精' ? `日精 ${m.ton}` : m.ton] ?? HT[m.ton] ?? 2.0,
      xr: X26(moldV), ly, c0, ce, xv: +(c0 + 0.38 * span).toFixed(3), xn: +(c0 + 0.62 * span).toFixed(3), xb: X26(boxV), xs,
      // 12-02 夜 东车道 1.4 m：AMR 不原地转身，车头朝南停、侧向取放箱（SIDE_E26，待 AMR 供应商确认能侧向移载）
      lane: R.lane, stop: { x: sx, y: ly, yaw: R.lane === 'east' && SIDE_E26 ? -Math.PI / 2 : R.lane === 'west' ? Math.PI / 2 /* 12-03 西车道压到 1.2 m：车头朝北停、侧向取放箱（待 AMR 供应商确认） */ : xs > sx ? 0 : Math.PI },
    };
  });
}

// ---------------- 行车（12-02「做两排行车」：截图上东排、中排各框了一个框）
/**
 * 两台电动单梁行车（示意）。行车开不过柱子，只能各占一个柱跨——9、18 号两条柱列正好是截图上两个框的分界：
 *  行车 1 管东排：轨道在 9 号柱列东侧、18 号柱列西侧（跨度约 7.8 m），吊钩够得到参观通道（模具车停这里）和东排的模具位；
 *  行车 2 管中排：轨道在西墙壁柱东侧、9 号柱列西侧（跨度约 7.5 m），吊钩够得到物流通道、西侧装卸口 / 西北卷帘门里面和中排的模具位。
 * 轨道梁（H 型钢）坐在每根柱子上新加的钢牛腿上（柱距约 7 m），轨道中心离柱面 CR_OFF；要结构复核现有柱子能不能挂。
 * 高度按一层最低梁底 4.3 m（BEAM_CLEAR.F1）：主梁顶 4.18、轨顶 3.68；葫芦用低净空型，吊钩收到最高约 3.05 m（CR_Z，都是估的，待厂家）。
 * 吊钩离轨道中心最近 CR_APPROACH（极限位置，估的）；端梁长 CR_CAR。
 * 南北行程：北头端梁到核心筒南墙（柱面 ly 45.8）为止，中排那台的主梁还要让开垂直输送机（ly 44.92）；南头让开沿 ly 4.6 横穿的供料管（RAW26）。
 * 吨位（东排 5 t、中排 3 t）是按机台吨位估的，待注塑部按最重的模具定。
 * 行车 3（12-02 加，12-02 夜 – 12-04 曾改成移动龙门架，12-04 改回）：东墙边模仓 + 模具保养维修那一条，3 t、跨度 3.75 m——东轨坐东墙三根壁柱上新加的牛腿、北头 1 根钢柱，
 *  西轨坐 4 根新立的独立钢柱（sup / postMask；西轨一跨柱间交叉支撑 braces，北头横梁 ties）。
 * 世界坐标；park = 三维页上画的停放位置（主梁中线 ly、葫芦 lx）；molds = 这一排每台机的模具位（CellGeo.xr）离吊钩极限位置还有多少（负数 = 够不着）
 */
const CR_Z = { beam0: 3.2, beam1: 3.6, rail: 3.68, car0: 3.62, car1: 3.98, gir0: 3.7, gir1: 4.18, hoist0: 3.22, hook: 3.05 };
const CR_OFF = 0.25, CR_APPROACH = 0.6, CR_CAR = 2.5, CR_GIR_W = 0.32;
/** 12-03 晚 用户「这台机无法被行车覆盖换模」：行车 1、2 轨道梁北头只做到最北那排柱子（ly 38.78–39.30）的北面，不往北悬挑（北隔墙前那 2.4 m 下面没有柱子）；小车中心最北 = 39.30 − 0.05 − 2.5 / 2 = ly 38.0（layout_26.py check_fire CRANE_LY 同步） */
const CR_RUN_N26 = 39.30;
/** 12-02 晚 用户截图框住中排和参观通道之间那一条「在这一横排做供料系统」（中排掉头后射台、料斗都在东头，这一条空出来）：
 *  中排的供料主管不再走射台上方（行车 2 跨里），改沿 9 号柱列东面、参观通道西沿以内走（lx 9.6，冷却水供管西沿离回风柱包边 0.01、回水管东沿伸进参观通道上方 0.02），
 *  高 2.8 m（行车 1 轨道梁底 3.2 m 以下；行车 1 吊钩最西到 lx 10.19、行车 2 最东 7.77，都碰不到）；每台一根支管往西接到料斗。
 *  同一条再走冷却水（供 / 回）和电缆桥架（UTIL26，三维示意），每台机一处落下来。 */
// 12-02 夜「东排掉头，去掉参观通道」：东排射台也朝这一条（射台头 lx 10.15，中排 8.70，背对背隔 1.45 m）→ 两排共用这一条主管，支管往东接东排料斗、往西接中排料斗
/* 12-02 夜 用户发来别家注塑车间的实拍（两排射台背对背，中间一条架空管廊：不锈钢供料管、蓝 / 红冷却水、黄色压缩空气、电缆桥架，底下银色封板；每台机旁边落一组阀门 + 压力表）
 * 「照照片改」→ 这一条画成管廊（RAW26.util，scene.ts 画）：中线 lx 9.76、宽 0.6（9.46–10.06）——西边让开 9 号柱列的回风柱包边（到 9.42），东边不进行车 1 吊钩的范围（最西 10.19）；
 * 底 2.25 m、顶 2.75 m：在行车 1 西轨道梁的牛腿（2.8–3.2 m）下面穿过，机台射台头（≤ 2.0 m）上面。照片里管廊是从楼板吊下来的；这里上面是行车，吊不了，
 * 改成搭在 9 号柱列每根柱子东面新加的牛腿上（柱距 7 m，管廊两侧纵梁跨过去；和行车牛腿一样要结构复核）。物料主管在管廊里走 2.6 m（此前 2.8 m）。
 * 每台机一组阀组吊在管廊下面（东排在东半边、中排在西半边），在机台操作侧（取件单元对面）离机身 0.2 m，不挡射台头正后方（拔螺杆）。
 * 此前：lx 9.6，一根物料主管 + 冷却水供 / 回 + 桥架，吊架示意 */
const FEED_STRIP26: Record<string, number> = { '下排': 9.76, '上排': 9.76 };
const RACK26 = { w: 0.6, z0: 2.25, z1: 2.75 };   // 12-03「供料系统管线是沿着这一排柱子做集中供料的」：管廊回到原来的 0.6 m 宽（lx 9.46–10.06），机台让它
const CR_FEED_LY = 4.6, CR_LOW_LX = 4.5, CR_LOW_H = 2.6;   // 12-02 夜 主管进管廊：2.8 → 2.6 m   // 去中排的供料管：横穿的 ly、落下来的 lx（12-02 中排西移后 4.9 → 4.5，在射台上方）、中排主管高度（见 RAW26）
/** 12-02 模具（估的，换模动画和吊得出吊不出的核对用）：[厚（沿机台轴向）, 宽, 高]；吊具（吊环 + 链）高 CR_RIG。
 *  模具中心在定模板面（射台端起 0.56 L，同 scene.ts 画的定模板）往锁模端 厚 / 2 */
const MOLD_DIM: Record<string, [number, number, number]> = { '120T': [0.35, 0.45, 0.4], '130T': [0.35, 0.45, 0.4], '180T': [0.4, 0.5, 0.45], '250T': [0.45, 0.6, 0.55], '280T': [0.5, 0.65, 0.6], '350T': [0.5, 0.7, 0.65], '450T': [0.6, 0.8, 0.75] };
const CR_RIG = 0.2;
export const CRANE26 = (() => {
  const W = (lx: number, ly: number): [number, number] => [+(lx + B26.ox).toFixed(3), +(ly + B26.oy).toFixed(3)];
  const inRun = (c: number[]) => c[1] > 3 && c[3] < 47;                                  // 车间里那几排柱（不含南北外墙上的）
  const c9 = COLS26.filter((c) => inRun(c) && c[0] > 8 && c[2] < 10), c18 = COLS26.filter((c) => inRun(c) && c[0] > 17 && c[2] < 19);
  const cW = COLS26.filter((c) => inRun(c) && c[0] === 0);                                // 西墙壁柱
  const yRun: [number, number] = [Math.max(...c9.filter((c) => c[1] < 5).map((c) => c[3])), Math.min(...c9.filter((c) => c[1] > 45).map((c) => c[1]))];   // 4.26–45.8
  const cy = (cs: number[][]) => cs.map((c) => +((c[1] + c[3]) / 2 + B26.oy).toFixed(3));
  // 12-02 晚 26栋 垂直输送机拆掉：行车 2 北头原来停在输送机南边（ly 44.92 − 0.1 − 半个主梁宽），现在和行车 1 一样到北头；
  // 行车 1 的跨（lx 9.59–17.39）被洁净区北边隔墙（PART26_NY，世界 ly 13.6，西头从 lx 9.7 起）截住，北头只到隔墙南边
  const yPart = PART26_NY == null ? Infinity : PART26_NY - B26.oy - 0.1 - CR_CAR / 2;   // 12-02 晚 让的是半个端梁（端梁 2.5 m 长，原来只让半个主梁宽，端梁北头会穿过隔墙）；同晚北边隔墙拆掉 → 不截
  const yS = CR_FEED_LY + 0.15 + CR_CAR / 2, yN = yRun[1] - 0.05 - CR_CAR / 2;
  const cells = allCells();
  // o（12-02 行车 3 用）：rails 直接给两条轨道中心 lx；run 轨道南北 ly；approach 吊钩极限位置；car 端梁长；posts = 轨道梁坐新立的独立钢柱（不坐现有柱子牛腿），brackets 给钢柱 ly
  type Opt = { rails?: [number, number]; run?: [number, number]; runEnd?: number; approach?: number; car?: number; posts?: number[]; postRails?: [boolean, boolean]; gantry?: boolean;
    sup?: [Array<[number, 0 | 1]>, Array<[number, 0 | 1]>]; beams?: [[number, number], [number, number]]; braces?: [number[], number[]]; ties?: number[] };
  // 12-04 行车 3：sup = 每条轨道的支点 [ly, 1 = 新立独立钢柱 / 0 = 现有柱子（东墙壁柱）上加牛腿]；beams = 每条轨道梁的南北（轨道梁要伸到支点上，可以比 run 长）；
  // braces = 每条轨道哪几跨加柱间交叉支撑（第 k 跨 = 这条轨道第 k、k+1 个支点之间）；ties = 哪几个 ly 在两条轨道梁下面加横梁（两边钢柱连成门式框架）   // gantry：移动式龙门架（rails = 两条腿的 x，run = 地面上推得到的南北范围，car = 底梁长）   // postRails：哪条轨道坐独立钢柱（另一条坐柱子牛腿）
  const mk = (name: string, name_en: string, t: number, row: string, faceW: number, colsW: number[][], faceE: number, colsE: number[][], yMax: number, parkLy: number, parkX: number, o: Opt = {}) => {
    const rails = o.rails ? o.rails.map((v) => +(v + B26.ox).toFixed(3)) : [+(faceW + CR_OFF + B26.ox).toFixed(3), +(faceE - CR_OFF + B26.ox).toFixed(3)];
    const ap = o.approach ?? CR_APPROACH, car = o.car ?? CR_CAR, run = o.run ?? (o.runEnd != null ? [yRun[0], o.runEnd] : yRun);   // runEnd：只截轨道梁北头
    const hookX = [+(rails[0] + ap).toFixed(3), +(rails[1] - ap).toFixed(3)];
    const travel = [W(0, o.run ? run[0] + 0.05 + car / 2 : yS)[1], W(0, Math.min(o.run || o.runEnd != null ? run[1] - 0.05 - car / 2 : yN, yMax))[1]];   // 12-03 晚「这台机无法被行车覆盖换模」：截了轨道梁北头（runEnd）小车也只能走到那里。此前 runEnd 只截梁、不截小车行程
    return {
      name, name_en, t, row, rails, span: +(rails[1] - rails[0]).toFixed(2), faces: [faceW + B26.ox, faceE + B26.ox],
      brackets: o.sup ? o.sup.map((r) => r.map(([v]) => +(v + B26.oy).toFixed(3)))
        : o.posts ? [o.posts.map((v) => +(v + B26.oy).toFixed(3)), o.posts.map((v) => +(v + B26.oy).toFixed(3))]
        : [cy(colsW), cy(colsE)].map((bs) => bs.filter((b) => b - B26.oy >= run[0] - 0.3 && b - B26.oy <= run[1] + 0.3)),   // 轨道梁截短时，范围外那根柱子不做牛腿
      ...(o.posts || o.sup?.some((r) => r.some((q) => q[1])) ? { posts: true } : {}), ...(o.postRails ? { postRails: o.postRails } : {}), ...(o.gantry ? { gantry: true } : {}), ...(o.car ? { car } : {}),
      ...(o.sup ? { postMask: o.sup.map((r) => r.map((q) => q[1] === 1)) } : {}), ...(o.beams ? { beams: o.beams.map(([a, b]) => [+(a + B26.oy).toFixed(3), +(b + B26.oy).toFixed(3)]) } : {}),
      ...(o.braces ? { braces: o.braces } : {}), ...(o.ties ? { ties: o.ties.map((v) => +(v + B26.oy).toFixed(3)) } : {}),   // 12-04 行车 3：postMask 每个支点是钢柱（true）还是牛腿（false）   // posts：轨道坐独立钢柱（brackets 给钢柱 y）
      runway: [W(0, run[0])[1], W(0, run[1])[1]], travel, hookX, park: { y: W(0, parkLy)[1], x: parkX },
      // 12-02 每台的模具：中心 x、尺寸、中心高（上下拉杆中间）；m = 离吊钩够得到的边还有多少（负 = 够不着）；
      // lift = 吊钩收到最高时模具底比拉杆顶（H − 0.21）高多少（负 = 吊不出拉杆）；over = 比机台顶 H 高多少（负 = 不能从机台上方平移，要往操作侧挪出去）
      molds: cells.filter((c) => c.row === row).map((c) => {
        const [t, w, h] = MOLD_DIM[c.ton] ?? MOLD_DIM['180T'], x = +(c.wx + c.d * (0.56 * c.L + t / 2)).toFixed(3), bot = CR_Z.hook - CR_RIG - h;
        return { id: c.id, ton: c.ton, x, y: c.yc, t, w, h, z: +((1.15 + c.H - 0.25) / 2).toFixed(3), d: c.d, H: c.H, W: c.W, op: Math.sign(c.ly - c.yc) > 0 ? -1 : 1,
          m: +Math.min(x - hookX[0], hookX[1] - x, c.yc - travel[0], travel[1] - c.yc).toFixed(2), lift: +(bot - (c.H - 0.21)).toFixed(2), over: +(bot - c.H).toFixed(2) };
      }),
    };
  };
  // 12-02 夜 参观通道去掉：行车 1 的葫芦停在跨中（两条轨道中间）
  // 12-03 西墙边分成 1.6 m 竖向通道（物流通道）+ 西车道（AMR）：行车 2 的葫芦停在西车道上方。此前停物流通道中线
  const logi = (ZONES26.find((z) => z.name === '西车道（AMR）') ?? ZONES26.find((z) => z.name === '人行通道') ?? ZONES26.find((z) => z.name === '物流通道')!).rect;
  const park1 = +((Math.max(...c9.map((c) => c[2])) + Math.min(...c18.map((c) => c[0]))) / 2 + B26.ox).toFixed(3);
  // 12-04 行车 3 东轨借的东墙壁柱（模仓 / 保养那一条里的三根：ly 25.02、32.04、39.04，柱面 lx 26.36–26.4）
  const pE = COLS26.filter((c) => c[0] > 26 && c[1] > 24 && c[3] < 47 /* 12-07「行车拉到这个柱子这里来」：再借南边 25.02 那根，一共 4 根（25.02 / 32.04 / 39.04 / 46.06）。此前 c[1] > 31 */ /* 12-04 下午 东轨借 32.04 / 39.04 / 46.06 三根壁柱（办公室去掉以后 46.06 那根空出来了）。此前 25.02 / 32.04 / 39.04 */).map((c) => +((c[1] + c[3]) / 2).toFixed(2));
  return {
    z: CR_Z, beam: BEAM_CLEAR.F1, car: CR_CAR, girW: CR_GIR_W, approach: CR_APPROACH,
    cranes: [
      // 停放：东排 A05 / A04 之间（ly 29.2）、葫芦在参观通道上方；中排 B07 / B06 之间（ly 21.2）、葫芦在物流通道上方
      mk('行车 1（东排）', 'Crane 1 (east row)', 5, '上排', Math.max(...c9.map((c) => c[2])), c9, Math.min(...c18.map((c) => c[0])), c18, Math.min(yN, yPart), 29.2, park1, { runEnd: PART26_NY == null ? undefined : CR_RUN_N26 }),   // 12-03 晚 用户「这台机无法被行车覆盖换模」：轨道梁截到最北那排柱子北面（此前越过柱子悬挑到北隔墙 PART26_NY − 0.05）
      mk('行车 2（中排）', 'Crane 2 (middle row)', 3, '下排', Math.max(...cW.map((c) => c[2])), cW, Math.min(...c9.map((c) => c[0])), c9, Math.min(yN, yPart), 21.8 /* 12-03 中排重排后台间通道在 ly 21.18–22.38，此前 21.2 */, +((logi[0] + logi[2]) / 2).toFixed(3), { runEnd: PART26_NY == null ? undefined : CR_RUN_N26 }),   // 12-03 晚 用户「这台机无法被行车覆盖换模」：同行车 1。此前截到北头横隔墙
      // 12-02 用户「还想要模仓和模具保养维修做一个行车」：东墙边模仓 + 模具保养维修那一间（lx 22.25–26.85、ly 26.5–43.9，3 m 隔墙围着，两间中间不隔）里做一台轻型单梁行车，
      // 跨度约 3.6 m。12-02 夜 用户「你确定能在没有柱子的承重下这么做？」：原来画成轨道吊在楼板梁下，吊点是按 3.5 m 随手放的，2F 梁位不知道、梁能不能挂也没核 →
      // 改成两条轨道各坐一排新立的独立钢柱（站在 1F 地面，柱脚独立基础 / 化学锚栓，沿轨道方向加剪刀撑），不吊楼板、不靠 3 m 隔墙；钢柱避开两樘门
      // （保养门 ly 31.3–33.3、模仓门 37.8–39.8），西排贴隔墙（靠通道那排模具架往里让到 lx 22.65），东排在东墙壁柱和贴墙模具架之间。
      // 吊钩极限离轨道 0.4 m、端梁 1.2 m（轻型小车，估的）。只在房间里干活：从模具架、保养台吊上吊下，放上门口的模具车（3 m 隔墙挡着，吊着模具过不去）。
      // 不跨 18 号柱列、不过 lx 20.3 的洁净隔墙。吨位按最重的模具定（估 3 t）。钢柱、基础、剪刀撑由行车厂家出图、结构复核
      // 12-02 夜「这样按柱子分，还能装行车借用里面的那个柱子」：轨道 25.02–39.04（东墙壁柱 25.02 / 32.04 / 39.04 之间两跨），东轨坐这三根壁柱新加的牛腿（柱面 lx 26.36–26.4），
      // 西轨坐 3 根新立的独立钢柱（同样在 25.02 / 32.04 / 39.04，模具架、保养台都让开）；停在模仓中间。此前轨道 26.6–41.6、两边各 6 根钢柱
      // 12-02 夜 用户「你确定行车能这样装吗？」（西轨 3 根细钢柱没支撑、东轨挂外墙壁柱没核过）→ 选「改移动龙门架」：不装行车、不要轨道 / 牛腿 / 钢柱，
      // 一台移动式龙门架（约 3 t，可调高度，带脚轮，电动葫芦）：两条腿（底梁 1.5 m 长、两头脚轮）在两排模具架外侧——西腿 lx 22.45（东侧通道东沿和西排架子之间），
      // 东腿 lx 26.2（东排架子和东墙之间，过东墙壁柱那里离柱面 0.1 m），跨度 3.75 m；沿这一条（模仓 + 模具保养维修，ly 25.3–38.8）推着走，葫芦在横梁上左右走。
      // 高度、跨度、吨位是估的，按最重一副模具和模具架高度选型。此前：行车 3 轨道 25.02–39.04，东轨东墙壁柱牛腿、西轨 3 根独立钢柱
      // 12-04 用户截图（模仓上方的移动龙门架）「然后这里还是去做行车，不搞龙门架」→ 改回行车 3（电动单梁，3 t，跨度 3.75 m）；
      // 同一轮用户「里面那个柱子不是可以利用起来吗」→ 东轨借东墙壁柱（同 12-02 夜「还能装行车借用里面的那个柱子」）：
      //  东轨（lx 26.2）坐东墙三根壁柱（ly 25.02 / 32.04 / 39.04）上新加的钢牛腿，和行车 1、2 一样借现有柱子；轨道梁南头伸到 24.86（供料间北墙挪到 25.02 那根壁柱南面以后，牛腿整个在模仓这边）。
      //  保养维修在北头（钳工台到 ly 43.1），39.04 往北没有壁柱（下一根 46.06 在会议室墙上）→ 东轨北头加 1 根独立钢柱（ly 43.05，在钳工台和东墙之间）。
      //  西轨（lx 22.45，东侧通道东沿和西排模具架之间）没有柱子可借，坐 4 根新立的独立钢柱：26.95、32.95、36.75、43.05——让开西排架子中间那个 2 m 口（ly 30.8–32.8），
      //  南头那根不往南挪：供料间北墙的甲级门在 lx 20.56–22.56（门口正对这条线）。32.95–36.75 那一跨（模具架背后，不挡人进出）加柱间交叉支撑；北头 43.05 两根钢柱之间加横梁连成门式框架。
      //  12-02 夜「你确定行车能这样装吗？」说的西轨细钢柱没支撑、东轨挂外墙壁柱没核过：这次西轨加了支撑；东轨牛腿和行车 1、2 的牛腿一样要结构复核。
      // 轨道 ly 26.8–43.2、端梁 1.5 m、吊钩极限离轨道 0.4 m、停放（跨中、ly 35.6）都和移动龙门架时一样，吊钩范围 lx 22.85–25.8（盖住两排模具架和保养台）。
      // 钢柱截面、柱脚、牛腿、支撑由行车厂家出图，牛腿和柱脚、地面承载要结构复核
      // 12-04 下午 东墙边重新分：模仓 ly 31.78–41.0、模具保养维修 41.0–45.8 → 行车 3 跟着往北：东轨坐 32.04 / 39.04 / 46.06 三根东墙壁柱的牛腿（北头不用再立钢柱），
      //  西轨（lx 22.45）4 根独立钢柱 32.15、37.2、41.4、45.55——让开西排模具架中间的 2 m 口（ly 34.9–36.9），北头那根在保养区里（不进北边过道）；37.2–41.4 那一跨加柱间交叉支撑。
      //  北头东边是壁柱、不再有钢柱，原来北头两根钢柱之间的横梁（ties）去掉。轨道 ly 32.25–45.45，小车中心约 33.0–44.7：南头那格模具架、北头钳工台都吊得到。
      //  此前 run [26.8, 43.35]、西轨钢柱 26.95 / 32.95 / 36.75 / 43.25、东轨壁柱 25.02 / 32.04 / 39.04 + 北头钢柱 43.25、ties [43.25]、停放 ly 35.6
      mk('行车 3（模仓 / 保养）', 'Crane 3 (mould store / maintenance)', 3, '模仓', 22.42, [], 26.4, [], 99, 36.0, 24.55,
        // 12-16 用户三维页截图「这里通道往上扩到2米」：东侧通道东沿 22.02 → 22.42（1.6 → 2.0 m），西轨 lx 22.45 的钢柱（柱脚板 ±0.15）会伸进通道 →
        //  西轨连同 5 根钢柱东移 0.4 到 22.85（柱脚板 22.70–23.00，离通道东沿 0.28 m；靠通道那排模具架同步东移到 lx 23.05–24.05），跨度 3.66 → 3.26 m，
        //  吊钩范围 lx 23.25–25.71（两排模具架中线 23.55 / 25.55、保养台都够得到）；东轨、轨道南北、钢柱 ly、支撑那一跨不变。faceW 22.25 → 22.42（这一条的西沿）。此前 rails [22.45, 26.11]
        // 12-07 用户「这个墙壁做给模具外面，然后行车拉到这个柱子这里来」：轨道往南接到东墙 25.02 那根壁柱（供料间北墙挪到它南面，整根在模仓这边）——东轨南头坐这根壁柱的牛腿，
        //  西轨南头加 1 根独立钢柱（ly 25.02，和壁柱对齐；供料间北门 lx 20.56–22.16 东边 0.19 m，门往供料间里开，不碍）；两条轨道梁南头 24.86（离供料间北墙北面 0.1 m），
        //  轨道 ly 24.9–45.45，小车中心约 25.7–44.7：模仓南段（原来吊不到的约 7 m）也盖住了。西轨支撑那一跨还是 37.2–41.4（编号顺延成第 2 跨）。
        //  此前 run [32.25, 45.45]、西轨钢柱 32.15 起、beams [[32.15, 45.55], [31.88, 46.2]]、braces [[1], []]
        { rails: [22.85, 26.11], run: [24.9, 45.45], approach: 0.4, car: 1.5,
          sup: [[[25.02, 1], [32.15, 1], [37.2, 1], [41.4, 1], [45.55, 1]], pE.map((y): [number, 0] => [y, 0])],
          beams: [[24.86, 45.55], [24.86 /* 12-07 南头接到 25.02 壁柱。12-05 31.88 */, 46.2]], braces: [[2], []] }),
      // 12-04 用户要行车参数（「告诉我做行车所需要的参数：长宽高等等」），出参数前核净距：东轨 lx 26.2 是沿用移动龙门架东腿的位置，端梁外缘（轨道中心 + 0.13）到壁柱面（26.36）只剩约 25 mm，
      //  起重机运动部件和柱子之间要留安全距离 → 东轨西移到 26.11（离柱面 0.25 m，同行车 1、2 的 CR_OFF），端梁外缘离柱面约 0.12 m，跨度 3.75 → 3.66 m，吊钩东极限 25.8 → 25.71（东排架子中线 25.55 仍够得到）；
      //  东轨北头钢柱跟着西移以后柱脚板会压到钳工台（lx 25.3–26.05、ly 41.1–43.1）北头 → 北头两根钢柱、横梁 43.05 → 43.25，轨道北头 43.2 → 43.35。此前 rails [22.45, 26.2]、run [26.8, 43.2]、北头钢柱 43.05   // 12-04「这个柱子分给模具仓库和保养吧」：东轨轨道梁南头伸到 24.86（供料间北墙挪到壁柱南面以后，整根壁柱 24.76–25.28 在模仓这边）。此前 25.15
      // 此前（12-04 同一轮，用户问「里面那个柱子」之前）：两条轨道都坐钢柱 { posts: [26.95, 32.95, 36.75, 43.05], braces: [1] }，两头横梁
      // 此前（12-02 夜 – 12-04）移动龙门架：mk('移动龙门架（模仓 / 保养）', 'Mobile gantry (mould store / maintenance)', 3, '模仓', 22.25, [], 26.4, [], 99, 35.6, 24.55, { rails: [22.45, 26.2], run: [26.8, 43.2], approach: 0.4, car: 1.5, gantry: true })
      // 12-04「人行道收回 0.8 m」：东侧通道西移 0.4，西沿 22.65 → 22.25   // 12-03 晚「加到1.2」（东侧人行道）：西沿 22.25 → 22.65、停在跨中
      // 12-02 夜 模仓北墙往南让 1.5 m（货淋门挪到北头）：轨道北头 43.8 → 42.3，钢柱跟着改（避开保养门 31.3–33.3、模仓门 36.3–38.3）。此前 run [26.6, 43.8]、posts [26.75, 30.9, 33.7, 37.6, 40.0, 43.65]
      // 12-02 夜 货淋门做大、模仓北墙再南移 0.7 m：轨道北头 42.3 → 41.6，钢柱避开保养门 31.3–33.3、模仓门 35.6–37.6。此前 run [26.6, 42.3]、posts [26.75, 30.9, 33.7, 36.0, 38.6, 42.15]
      // 12-04「人行道收回 0.8 m」：东侧通道回到 20.61–22.21，西腿 22.85 → 22.45，跨度 3.75 m   // 12-03 晚「加到1.2」（东侧人行道）：西腿 22.45 → 22.85（东侧通道挪到 21.01–22.61），跨度 3.35 m,   // 12-03 模仓 / 保养对调后范围 ly 26.5–43.5。此前 run [25.3, 38.8]。   // 此前 { rails: [22.55, 26.15], run: [24.85, 39.2], approach: 0.4, car: 1.2, posts: [25.02, 32.04, 39.04], postRails: [true, false] }
    ],
  };
})();

// ---------------- 注塑原料、干燥、中央供料（11-17 建议，待注塑部确认）
/**
 * 11-17「26栋 注塑原料放哪里」：车间排了 29 台机，没有原料、干燥、中央供料的位置（10-30 初稿 模型/factory_layout.py 有「原料区 + 中央供料」「装卸口：原料进」，
 * 11-04 重排以后没了）。建议放南端楼梯和电房之间那一间（局部 lx 9.2–18.0、ly 0.2–3.6，约 30 ㎡）：11-04 原盐雾室、品检室拆掉以后一直空着，
 * 柱子只在四角，不动结构，也不占机台和通道。另两个做法没选：西墙外搭棚——西侧装卸口南北两边是货车倒车、掉头的地方，北边还有停车位；
 * 车间里——29 台排满了。
 *  布置：西头贴楼梯墙一个色母 / 嵌件层板架；原料托盘 5 托一排靠南墙（1.0 × 1.2 m，叉口朝北，地牛从北边进）；东头挨着电房是集中干燥 4 套 + 除湿机组、
 *  真空泵 3 台、分配站（接电近；南墙那扇窗改百叶，排干燥机、真空泵的热风）。不砌墙：地面黄线划区、挂状态牌（待检 / 合格 / 不合格分开放）。
 *  区线北边收在 ly 3.6 柱列线上：北边是南头横通道，AMR 在 ly 4.05–4.95 走、拐弯扫到 ly 3.675。
 *  进料（route）：货车倒到西侧装卸口（雨棚下）卸车 → 地牛进门往南、贴楼梯北墙往东（lx 7.5 以东和 AMR 共用南头横通道约 3 m）→ 原料区 → 拆袋投进干燥桶；
 *  装卸口净空只穿过、不放东西。供料：真空泵经分配站把料吸到每台机料斗上的吸料机，管道离地约 3.9 m（梁底 4.3 m 以下）：
 *  供料站上一根立管接横管（ly 5.0），再分三根主管沿东、中、西三排机台往北，每台一根支管（pipes，示意）。
 *  数量都是假设（没有数据）：29 台平均每台约 5 kg/h、两班 16 h、开机率七成 → 一天约 1.6 t；放 3 天约 5 t ≈ 5 托（25 kg × 40 袋 / 托）；
 *  要干燥的料按 4 种、各一套干燥桶；真空泵 3 台（每台带约 10 台机）。料种多、要放一周的话这一间放不下，可以在南墙外加钢结构雨棚
 *  （lx 9.2–18、外挑约 4 m，约 35 ㎡）放原料托盘，这一间只放干燥和供料站（南墙那扇窗改门，待定）。
 *  全部世界坐标；dryers = [x, y, 半径]，hoppers = 每台机料斗（同 cell2 / scene.ts 画的干燥料斗，x = wx + d·0.3·L），pipeH = 管道离地高度
 */
export const RAW26 = (() => {
  const W = (lx: number, ly: number): [number, number] => [+(lx + B26.ox).toFixed(3), +(ly + B26.oy).toFixed(3)];
  const R = (q: number[]) => [...W(q[0], q[1]), ...W(q[2], q[3])];
  const hop = allCells().map((c) => ({ row: c.row, x: +(c.wx + c.d * 0.3 * c.L).toFixed(3), y: c.yc, top: Math.min(c.H, 2.3), w: c.W, cell: c.ly }));   // top = 料斗顶（同 scene.ts 画的料斗）
  const mains = [...new Set(hop.map((h) => h.row))].map((row) => {
    const hs = hop.filter((h) => h.row === row);
    let x = hs.reduce((s, h) => s + h.x, 0) / hs.length;
    // 12-02 主管压在柱列上（东排西移以后料斗平均落在 18 号柱列里）→ 挪到那列柱的东面 0.15 m
    const col = COLS26.find((c) => c[1] > 3 && c[3] < 47 && c[0] > 1 && c[2] < SHELL26.w - 1 && x + B26.ox > c[0] - 0.1 && x + B26.ox < c[2] + 0.1);
    if (col) x = col[2] + 0.15 + B26.ox;
    return { row, x: +x.toFixed(2), y0: Math.min(...hs.map((h) => h.y)), y1: Math.max(...hs.map((h) => h.y)) };
  });
  // 11-21 晚 东墙边：分配站在供料区南头（lx 24.05–24.45），立管在站上，横管 ly 10.4（u 35.5，东排、中排都是台间通道，离柱 0.36 m）往西穿过车间
  // 12-02 加行车（CRANE26）：3.9 m 高的管子不能横在行车跨里（挡主梁），每台机往下接的下料管也会挡。东排主管在 18 号柱列东边、行车 1 跨外，不动；
  // 横管只到东排主管。中排：东排主管往南接到 ly 4.6（行车端梁挡块以南，大梁到不了），沿 ly 4.6 往西横穿两跨到 lx 4.9，
  // 落到 2.8 m（吊钩收起约 3.05 m，行车开动时从上面过），沿中排射台那头往北，每台一根支管（pipesMid）
  // 12-02 晚 东排锁模端贴参观通道以后整排进了行车 1 跨，东排也走低处（同中排）：哪排主管落在行车跨里就走低处；
  // 低处主管的 x = 这一排各台射台（注射端起 0.46 L）共同覆盖那一段的中点（主管在射台上方，不压模具位）。
  // 都走低处时，横管从供料站往西到 18 号柱列东面 0.15 m（行车 1 跨外、洁净隔墙 lx 20.3 以内），往南到 ly 4.6，再沿南头往西，每排落一根立管
  const hiRow = (m: { x: number }) => !CRANE26.cranes.some((c) => m.x > c.rails[0] - 0.3 && m.x < c.rails[1] + 0.3 && c.row !== '模仓');
  const cs26 = allCells();
  const lowX = (row: string) => {
    if (FEED_STRIP26[row] != null) return FEED_STRIP26[row];   // 12-02 晚「在这一横排做供料系统」
    const sp = cs26.filter((c) => c.row === row).map((c) => [Math.min(c.wx, c.wx + c.d * 0.46 * c.L), Math.max(c.wx, c.wx + c.d * 0.46 * c.L)]);
    return +((Math.max(...sp.map((s) => s[0])) + Math.min(...sp.map((s) => s[1]))) / 2).toFixed(2);
  };
  // 12-03 分配站跟着供料设备往南挪 4.65 m（立管 ly 10.4 → 5.75），横管还在 ly 10.4：立管上去以后沿 lx 24.25 往北到横管
  const [rx, ry] = W(24.25, 16.1), HY = W(0, 16.1)[1], FY = W(0, CR_FEED_LY)[1];   // 12-05 分配站跟供料间南移 1.9 m。此前 18.0
  // 12-03 晚 用户截图红线「我说的是供料管道」「管道走线要沿着墙走最好」：主管贴墙走（局部坐标折线，离墙面约 0.1 m）——立管 → 原材料仓北墙（供料间一侧 ly 12.95）往西、穿供料间西墙 →
  // 贴 L 形那块西墙往南（lx 20.85）→ 贴充电区北墙往东（ly 8.9）→ 贴原材料仓西墙往南（lx 22.15）→ 沿南墙往西（ly 4.6）到管廊。
  // 此前：横管 ly 14.0 横穿供料间、东侧人行道、东车道到 lx 18.51，再沿 18 号柱列东面往南（下面 wallSegs 为 null 时的那几段）
  // 12-04「人行道收回 0.8 m」：东隔墙 20.95 → 20.55，贴墙那段 lx 20.85 → 20.45
  // 12-04「只西移 0.2 m」：东隔墙 20.36，贴墙那段 lx 20.45 → 20.26
  // 12-04 下午 供料间挪到 lx 22.02–26.85、ly 15.26–31.68：立管（lx 24.25、ly 18.0）→ 贴原料仓北墙（供料间一侧 ly 15.46）往西、穿供料间西墙、东侧通道、东隔墙 →
  // 贴原料仓 / 品质室西墙在车间一侧往南（lx 20.26）→ 沿南墙往西（ly 4.6）到管廊。此前 [[24.25, 14.0], [24.25, 12.95], [20.26, 12.95], [20.26, 8.9], [22.15, 8.9], [22.15, 4.6], [9.76, 4.6]]
  const FEED_WALL26: number[][] | null = [[24.25, 18.0], [24.25, 15.46], [20.26, 15.46], [20.26, CR_FEED_LY], [9.76, CR_FEED_LY]];
  const hiMains = mains.filter(hiRow), loMains = mains.filter((m) => !hiRow(m)).map((m) => ({ ...m, lx: lowX(m.row) }));
  const loX = [...new Set(loMains.map((m) => m.lx))];   // 12-02 夜 两排共用一条主管：同一个 lx 只画一根
  const A = hiMains[0] ?? { x: W(18.51, 0)[0], y0: HY, y1: HY };
  const BX = loMains.length ? Math.min(...loMains.map((m) => m.lx)) : 0;
  const xs = [A.x, rx];
  const loHop = hop.filter((h) => loMains.some((m) => m.row === h.row)), hiHop = hop.filter((h) => !loHop.includes(h));
  const wallPts = FEED_WALL26 ? FEED_WALL26.map(([x, y], i) => (i === FEED_WALL26.length - 1 && BX ? [BX, W(0, y)[1]] : W(x, y))) : null;
  const wallSegs = wallPts ? wallPts.slice(1).map((q, i) => { const p = wallPts[i]; return [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])]; }) : null;
  return {
    name: RAW26_NAME, rect: R(FEED26_L), area: +((FEED26_L[2] - FEED26_L[0]) * (FEED26_L[3] - FEED26_L[1])).toFixed(1),   // 12-03 中央供料区（并进东侧通道南段）。此前整条 RAW26_L
    // 11-17 合规离墙 0.5 m；11-21 晚 东墙边：托盘 1.2（东西）× 1.0（南北）贴东墙一排、离东墙 0.8 m（离墙上柱子 0.31 m），叉口朝西，地牛从东侧通道进；
    // 往南依次层板架、干燥 4 套、除湿机组、真空泵 3 台都贴东墙，分配站在除湿机、真空泵前面
    // 12-02 夜 南边并进来的那一段（ly 4.04–9.1）再放 4 托原料，贴东墙（最南一托离东墙柱 0.49 m）
    // 12-02 夜 北沿退到 25.02：北段从 8 托减到 6 托（离北沿 0.5 m 起，到层板架北边为止）
    // 12-03 原料暂存间（防火墙小间 FIRE26）：10 托贴东墙一排，北头离北墙内皮（24.92）0.5 m 起、间距 1.03，最南一托到 14.15；离东墙壁柱 0.31 m。
    // 层板架也进这一间，在南头（离南墙内皮 11.12 0.5 m）。干燥 4 套、除湿机、真空泵、分配站整体往南挪 4.65 m 到南边一跨（中央供料区）。
    // 此前：北段 6 托 ly 18.25–24.5（间距 1.05）+ 南段 4 托 ly 4.75–8.9；层板架 15.6–17.4；干燥 14.0 / 14.9；除湿 11.4–13.2；泵 9.25–11.0；分配站 9.6–11.95
    // 12-03 按无尘车间草图：整托树脂放原材料仓（8 托，离墙 ≥ 0.5 m）：西墙边 4 托、通道南头那一块 2 托、东墙边（进料门北边）2 托；进料门 → 北墙防火门之间留 1.2 m 地牛的路
    // 12-03 晚 原材料仓门挪到西南角：通道南头那一块的 2 托（lx 20.9–22.1、ly 9.75–11.9）挪到北墙下（ly 11.1–12.1，离墙内皮 0.54 m），西南角门口空出来
    // 12-04 下午 原材料仓改 ly 9.1–15.26 整宽一间（约 40 ㎡）：7 托——西墙边一列 4 托（离墙 0.5 m，叉口朝东）、南墙边一排 3 托（叉口朝北）；进料门（东墙 ly 12.6–14.6）→ 北墙防火门（lx 22.9–25.3）之间空着走地牛。
    // 供料设备（干燥 4 套、除湿机组、真空泵 3 台、分配站、层板架）跟着供料间整体往北挪 4.0 m，南头进门那一段（ly 15.36–16.85）空着。此前托盘 8 个在 L 形原材料仓里，设备在 ly 12.85–21.0
    // 12-05 原材料仓南墙挪到 ly 7.2：西墙边一列 4 → 6 托（ly 7.8 起，间距 1.05）、南墙边 3 托跟着南移到 ly 7.8–9.0（离墙内皮 0.5）。此前西 4 托 ly 9.7 起、南 3 托 ly 9.7–10.9
    // 12-05 原材料仓回到 40 ㎡（ly 7.2–13.36）：7 托——西墙边 4 托（ly 7.8 起）、南墙边 2 托、东北角 1 托（让开东墙进料门 ly 8.95–10.75）。此前（同日 52 ㎡）西 6 托 + 南 3 托
    // 12-17 原材料仓北墙挪到 ly 11.38（墙内皮 11.28）：西墙边 4 托往南挪到 ly 5.2 起（离南墙内皮 1.0、北墙内皮 1.93），东北角 1 托挪到壁柱南边（离壁柱 0.56、东墙 0.65）；
    // 中间 2 托不动；地牛从北门 lx 22.8 进来停在 ly 10.0，不碰托盘。此前西 4 托 ly 7.8 起、东北角 [25.5, 11.76, 26.5, 12.76]
    pallets: [...[5.2, 6.25, 7.3, 8.35].map((y) => R([21.06, y, 22.26, y + 1.0])), ...[22.75, 23.9].map((x) => R([x, 7.8, x + 1.0, 9.0])), R([25.2, 9.2, 26.2, 10.2])],
    // 12-05 供料间整体南移 1.9 m：设备跟着挪。此前 shelf 23.2–25.0、dryers 22.5 / 21.6、dehum 19.0–20.8、pumps 18.6 / 18.0 / 17.4、station 17.2–19.55
    shelf: R([25.45, 21.3, 26.05, 23.1]),
    dryers: [[25.55, 20.6], [24.65, 20.6], [25.55, 19.7], [24.65, 19.7]].map(([x, y]) => [...W(x, y), 0.36]),
    dehum: R([25.55, 17.1, 26.05, 18.9]),
    pumps: [16.7, 16.1, 15.5].map((y) => R([25.55, y - 0.55, 26.05, y])),
    station: R([24.05, 15.3, 24.45, 17.65]),
    riser: [rx, ry],
    pipeH: 3.9,
    pipesLow: [] as number[][],
    pipes: [
      ...(wallSegs && !hiMains.length ? wallSegs : [   // 12-03 晚 用户截图红线「我说的是供料管道」「管道走线要沿着墙走最好」：贴墙那条（两排都走管廊时）；否则照旧
      [rx, ry, rx, HY],                                                  // 供料站上来 → 横管
      [Math.min(...xs), HY, Math.max(...xs), HY],                        // 横管（只到东排主管，12-02）
      ...hiMains.map((m) => [m.x, Math.min(HY, m.y0, ...(loMains.length && m === A ? [FY] : [])), m.x, Math.max(HY, m.y1)]),   // 高处主管（12-02 往南接到 ly 4.6）
      ...(loMains.length && !hiMains.length ? [[A.x, FY, A.x, HY]] : []),                                // 12-02 晚 都走低处：横管西头往南到 ly 4.6
      ...(loMains.length ? [[Math.min(BX, A.x), FY, Math.max(BX, A.x), FY]] : []),                     // 12-02 沿 ly 4.6 横穿行车跨的南头
      ]),
      ...hiHop.map((h) => { const m = mains.find((q) => q.row === h.row)!; return [Math.min(m.x, h.x), h.y, Math.max(m.x, h.x), h.y]; }),   // 每台一根支管
    ],
    hoppers: hiHop.map((h) => [h.x, h.y]),
    // 12-02 行车跨里的那排（中排）走低处：pipeMidH 高的主管和支管、从 3.9 m 落下来的立管 drops [x, y, 下, 上]、每台下料管 hoppersMid [x, y, 料斗顶]
    pipeMidH: CR_LOW_H,
    pipesMid: loX.flatMap((lx) => {
      const hs = loHop.filter((h) => loMains.some((m) => m.lx === lx && m.row === h.row));
      return [[lx, FY, lx, Math.max(...hs.map((h) => h.y))], ...hs.map((h) => [Math.min(lx, h.x), h.y, Math.max(lx, h.x), h.y])];
    }),
    drops: loX.map((lx) => [lx, FY, CR_LOW_H, 3.9]),
    hoppersMid: loHop.map((h) => [h.x, h.y, h.top]),
    // 12-02 晚 中排供料带（FEED_STRIP26）：物料主管之外，冷却水供 / 回和电缆桥架也沿这一条走；taps = 每台机落下来的 ly（同料斗支管）
    util: [...new Set(Object.values(FEED_STRIP26))].map((x) => {
      const rows = Object.keys(FEED_STRIP26).filter((r) => FEED_STRIP26[r] === x), hs = hop.filter((h) => rows.includes(h.row));
      const y1 = Math.max(...hs.map((h) => h.y));
      // 9 号柱列的柱子：[柱东面 x（含回风柱包边 0.08）, 柱中心 y]，管廊搭在这些柱子的牛腿上
      const cols = COLS26.filter((c) => c[1] > 3 && c[3] < 47 && c[0] > 8 && c[2] < 10).map((c) => [+(c[2] + 0.08 + B26.ox).toFixed(3), +((c[1] + c[3]) / 2 + B26.oy).toFixed(3)]).filter((c) => c[1] > FY && c[1] < y1 + 0.3);
      // 每台机 [料斗 x, 机台中心 y, 阀组 y, 东排 1 / 中排 −1]：阀组在操作侧（取件单元对面）离机身 0.2 m；正好压在牛腿上的再挪 0.3 m
      const taps = hs.map((h) => {
        const f = h.y >= h.cell ? 1 : -1; let py = h.y + f * (h.w / 2 + 0.2);
        if (cols.some((c) => Math.abs(c[1] - py) < 0.22)) py += f * 0.3;
        return [h.x, h.y, +py.toFixed(3), h.x > x ? 1 : -1];
      });
      return { row: rows.join(' / '), x, y0: FY, y1, h: CR_LOW_H, ...RACK26, cols, taps };
    }).filter((u) => u.taps.length),
    // 12-02 西侧装卸口封墙、洁净区缩到机台区：原料不进洁净区——货车停楼东北（东侧室外通道），地牛从东北出口进过道 → 往南到模仓北边 → 往西到东侧通道 → 往南进供料区。
    // 此前（11-21 晚）：货车停西侧装卸口，地牛进门往南、沿南头横通道往东，再沿东侧通道往北：[[-7.0, 7.56], [2.0, 7.56], [2.0, 4.7], [21.5, 4.7], [21.5, 22.0], [24.3, 22.0]]
    // 12-02 夜 洁净区扩到整个大厅、货淋室南边的过道砌了隔墙：地牛从东北出口进来 → 往南到货淋室东门外 → 穿过货淋室（中线 ly 44.82）→ 出里门往西到 lx 19.6 →
    // 往南绕过货淋室西南角 → 往东回到东侧通道 → 往南进供料区。此前：[[29.5, 48.08], [25.85, 48.08], [25.85, 42.7], [21.5, 42.7], [21.5, 22.0], [24.3, 22.0]]
    // 12-02 夜 洁净区缩回机台区：供料区在洁净区外，地牛从东北出口进来沿东侧通道（北头那段在 lx 20.36–22.25）往南进供料区，不过货淋门。此前（同晚）穿过东北货淋室绕一圈
    // 12-02 夜 东北角加了货淋门 2（ly 41.2–43.4）：地牛从它南边绕（ly 40.1，模仓北沿 39.04）。此前 ly 42.7
    // 12-04 下午 货车停楼东侧，地牛从原材料仓东外墙进料门（ly 12.6–14.6）进仓，再从北墙甲级防火门（lx 22.9–25.3）进供料间。此前 [[29.5, 5.6], [24.75, 5.6], [24.75, 10.4], [21.76, 10.4], [21.76, 13.6]]
    // 12-17「这个门也不要了」（原材料仓东外墙进料门）：货车停楼东北，地牛从东北出口（ly 47.33–48.83）进 → 门里净空往南到过道 ly 46.56 → 往西到东侧通道中线 lx 21.4 →
    // 往南穿过供料间北门（lx 20.56–22.16）→ 沿供料间西边空着的那一条往南 → 进原材料仓北门（lx 20.86–23.26，门扇开着贴两边），走 lx 22.8（西墙边那列托盘东沿 22.26、南边两托 22.75 起在 ly 9.0 以南）
    route: [[29.5, 48.08], [25.6, 48.08], [25.6, 46.56], [21.4, 46.56], [21.4, 16.0], [22.8, 16.0], [22.8, 10.0]].map(([x, y]) => W(x, y)),   // 此前（12-05，进料门 ly 8.95–10.75）[[29.5, 9.85], [24.1, 9.85], [24.1, 14.7]]
    // 12-04 下午 东墙边重新分：note 换成现状（此前那段从 11-21 晚一路累加的说明见 模型/layout_26.py changes）
    // 12-04 晚「供料区域把过道合并进来」：note 换成现状。此前「…lx 22.02–26.85…≈ 79 ㎡…西墙一樘 2.0 m 甲级防火门对东侧通道…」
    // 12-07 北墙挪到东墙壁柱南面（ly 24.66）：note 头一句换成现状。此前「12-05 缩到约 80 ㎡、整体南移：中央供料间 lx 20.36–26.85、ly 13.36–25.7，6.49 × 12.34 ≈ 80 ㎡（原材料仓保持 40 ㎡，省出来的都并给模仓）…」
    // 12-17「柱子左边划线给中央供料」：南墙挪到东墙壁柱北面，note 头一句换成现状。此前「12-07 北墙挪到东墙壁柱南面：中央供料间 lx 20.36–26.85、ly 13.36–24.66，6.49 × 11.3 ≈ 73 ㎡…西墙整段 4 樘观察窗（…2400 × 1400…）」
    note: '12-17 南墙挪到东墙壁柱（ly 10.76–11.28）北面：中央供料间 lx 20.36–26.85、ly 11.38–24.66，6.49 × 13.28 ≈ 86 ㎡（北墙在另一根东墙壁柱南面，壁柱整根归模仓，行车 3 南头坐它的牛腿），砌墙成间（200 厚砌块到楼板底），西墙同时是洁净区的边，' +
      '西墙整段 5 樘观察窗（固定式甲级防火窗 2250 × 1800，窗台 0.8 m）；' +
      '南墙是原材料仓北墙，一樘 2.4 m 甲级防火门通原材料仓（常开、火灾自动关）；北墙西头一樘 1.6 m 甲级防火门对东侧通道（往供料间里开），北边是模仓。' +
      '集中干燥 4 套、除湿机组、真空泵 3 台贴东墙，分配站在前面，层板架在北段；西边并进来的那一条（约 1.7 m 宽）空着走地牛和人。供料间在洁净区外：货车停楼东北，原料地牛从东北出口进、沿东侧通道进供料间北门，再穿过供料间进原材料仓（12-17 原材料仓东外墙进料门取消）；' +
      '开袋、真空泵排气要局部抽风。管道离地约 3.9 m：从分配站沿原料仓北墙往西，穿过供料间西墙（洁净区的边），贴原料仓西墙往南，到车间南头再往西进管廊（约 2.6 m 高），沿管廊往北，每台机一根支管。' +
      '托盘数、干燥机和真空泵台数是估的（用量没有数据），待注塑部定',
  };
})();

/** 12-03 原料暂存间（防火墙小间，按丙类中间仓库；世界坐标）：用户问「这里不做墙会影响消防吗？」→ 选「砌防火墙小间」。
 *  rect = 外包（西墙外皮 lx 22.25、南北墙中线在柱列 ly 11.02 / 25.02 上、东边到东外墙内皮 26.85）；walls = 三道防火墙（200 厚，西墙在门那里断开），
 *  top = 墙顶高（南北两道在柱列上、砌到主梁底 4.85；西墙不在梁下、砌到二层楼板底，层高 5.32 − 板厚约 0.15，估）；door = 西墙上的门洞 [x0, y0, x1, y1]（线段），
 *  门 2.0 × 2.4 m 双扇甲级防火门，常开、火灾时自动关闭；room = 给漫游碰撞 / CAD 用的房间外框 + 门。area = 净面积（墙内皮，不扣东墙壁柱） */
export const FIRE26 = (() => {
  const R = (q: number[]) => [q[0] + B26.ox, q[1] + B26.oy, q[2] + B26.ox, q[3] + B26.oy].map((v) => +v.toFixed(3));
  // 12-03 按无尘车间草图：原材料仓在东南角，L 形——主块 FIRE26_L（lx 22.25–26.85、ly 4.04–12.74）+ 通道南头那一块（lx 20.2–22.25、ly 9.1–12.74）；
  // 北墙一樘甲级防火门（lx 23.55–25.55，平时开着、报警自动关）通中央供料区，东外墙新开进料门（XDOOR26）。此前（12-03 上午）：原料暂存间在东墙柱列 ly 11.02–25.02 之间，门在西墙
  // 12-03 晚 用户截图「防火门两处」「2.4米」：通供料区那樘挪到西南角、加宽到 2.4 m（d0 / d1）。此前 d0 = 23.55, d1 = 25.55（2.0 m）
  // 12-04 下午 用户截图东墙边从南往北「品质」「40m 原料仓」「80m 供料系统」：原材料仓改整宽一间 FIRE26_L（lx 20.36–26.85、ly 9.1–15.26，约 40 ㎡），南边品质室、北边供料间。
  // 墙 200 厚：西墙（同时是洁净区的边）、南墙（和品质室共用）、北墙（2.4 m 甲级防火门 d0–d1 通供料间，常开、火灾自动关）；东外墙进料门挪到 ly 12.6–14.6（XDOOR26）。
  // 供料间 FEED26_L（lx 22.02–26.85、ly 15.26–31.68）：西墙 lx 22.02 开 2.0 m 甲级防火门（fd0–fd1，ly 24.0–26.0，往供料间里开），北墙 ly 31.68（东墙壁柱南面）；不再顶替洁净隔墙。
  // 这几道墙都不在主梁下，一律砌到楼板底（hSlab）。
  // 此前（12-03 ~ 12-04 上午）：L 形原材料仓（lx 22.25–26.85、ly 4.04–12.74 + lx 20.36–22.25、ly 9.1–12.74，约 47 ㎡），西南角 2.4 m 门通供料间；供料间 lx 20.36–26.85、ly 12.74–24.66，北门 2.0 m 对东侧通道
  // 12-16 用户（新建墙体图截图，框住这樘门、箭头往西）「门位置往下面移动一些」：北墙门从 lx 22.9–25.3 挪到西头 20.86–23.26（离西墙内皮 0.3 m 门垛），
  // 正对供料间西边那条地牛 / 人行道（约 1.7 m 宽）；原材料仓西墙边 4 托最北一托到 ly 11.95，离北墙约 1.3 m，不挡门。此前 d0 = 22.9, d1 = 25.3
  const [x0, y0, x1, y1] = FIRE26_L, t = 0.2, d0 = 20.86, d1 = 23.26, hSlab = 5.17;
  // 12-04 晚「供料区域把过道合并进来」：供料间西扩到 lx 20.36（西墙接原料仓西墙，同时是洁净区的边）；门改到北墙西头 1.6 m（fd0–fd1，lx 20.56–22.16，标注图上的「宽1600」），
  // 正对东侧通道，两扇往南（供料间里）开。此前西墙 lx 22.02 开 2.0 m 门（ly 24.0–26.0）
  const [fx0, fy0, fx1, fy1] = FEED26_L, fd0 = +(fx0 + t).toFixed(2), fd1 = +(fd0 + 1.6).toFixed(2);
  // 12-16 用户三维页截图（框住供料间西墙中北段）「这里也再开一些观察窗」：西墙（防火墙、同时是洁净区的边）开 2 樘固定式甲级防火窗 2400 × 1200
  // （窗台 1.0、窗顶 2.2，同洁净隔墙观察窗），ly 18.8–21.2、21.8–24.2；防火墙上开窗按 GB 50016 第 6.1.5 条用不可开启的甲级防火窗。
  // 墙在窗位分成窗台下 / 窗顶上两截（win: true：平面图不画这两截墙、画窗）；南段 ly 16.6 一带有穿墙的供料管（离地约 3.9 m），窗让开
  // 12-16 用户三维页截图（框住这两樘南边那段西墙）「这里也需要开」：南边再开一樘观察窗，同规格 2400 × 1200、同样隔 0.6 m 窗间墙，ly 15.8–18.2；
  // 同日用户「是观察窗，不是普通窗户」：这三樘都是观察窗（固定、不可开启，开在防火墙上所以用甲级防火玻璃），三维按本项目观察窗画、图纸 / 门窗表写「甲级防火观察窗」；
  // 穿墙供料管在 ly 16.6、离地约 3.9 m，在窗顶 2.2 m 上面约 1.7 m，不碰。南头剩约 2.3 m 实墙接原材料仓北墙。此前 [[18.8, 21.2], [21.8, 24.2]]
  // 12-17 用户三维页截图（红框从东隔墙 A 门南边一直框到品质室北墙：东隔墙南段、供料间西墙、原材料仓西墙）「这里全部都要开观察窗，离地面80的距离开始装」：
  // 供料间、原材料仓的西墙（同一条线 lx 20.36，防火墙、同时是洁净区的边）整段排观察窗，窗台 1.0 → 0.8 m、窗顶 2.2 不变（窗高 1.4 m），仍是固定式甲级防火观察窗。
  // 窗宽仍 2.4 m，窗间墙 0.6 → 0.3 m（做构造柱，待结构核），离横墙内皮 ≥ 0.3 m：供料间 3 → 4 樘（ly 13.76–24.26 排满 11.1 m 净长），
  // 原材料仓西墙新开 2 樘（ly 7.73–12.83；墙边整托离墙 ≥ 0.5 m，不挡窗）。穿墙供料管 ly 16.6 离地约 3.9 m，仍在窗顶上面。
  // 原材料仓北门（常开）西扇开着时立在供料间里离西墙 0.3 m（ly 13.46–14.66），挡住供料间第 1 樘的南头一截视线，不影响开窗。
  // 防火墙上大面积开窗（GB 50016 第 6.1.5 条「确需开设时」用不可开启的甲级防火窗）要消防设计 / 审图认可。东隔墙南段的 3 樘见 WIN_E26。
  // 此前（12-16）FEED_WIN = [[15.8, 18.2], [18.8, 21.2], [21.8, 24.2]]、winSill = 1.0，原材料仓西墙不开窗
  // 12-17 品质室并进原材料仓（西墙往南接到电房北墙 ly 4.1）→ 问过选「门封掉，接着排观察窗」：原品质室那樘 1.2 m 疏散门、1.2 m 观察窗去掉，
  // 南边再排一樘同规格的 ly 5.03–7.43（窗间墙 0.3，南头离电房北墙内皮约 0.8 m）。此前 RAW_WIN = [[7.73, 10.13], [10.43, 12.83]]
  // 12-17 用户「我们注塑车间的观察窗要从离地800mm开始，然后窗户要1.8m的竖向高度」：窗台 0.8、窗高 1.8 → 窗顶 2.2 → 2.6（穿墙供料管离地 3.9 m，仍在窗顶上面 1.3 m）。
  // 同日防火墙挪到 ly 11.38（「柱子左边划线给中央供料」）：两间西墙重新等分排满，窗间墙 0.3、两头离横墙内皮 ≥ 0.3——
  //   原材料仓（内皮 ly 4.2–11.28）3 樘 1.95 m；供料间（内皮 11.48–24.56）5 樘 2.25 m。原材料仓北门（常开）西扇开着时立在供料间第 1 樘窗里侧 0.3 m 处，只挡一截视线。
  // 此前（同日早些）RAW_WIN = [[5.03, 7.43], [7.73, 10.13], [10.43, 12.83]]、FEED_WIN = [[13.76, 16.16], [16.46, 18.86], [19.16, 21.56], [21.86, 24.26]]（2.4 m），winHead 2.2
  const RAW_WIN = [[4.5, 6.45], [6.75, 8.7], [9.0, 10.95]], FEED_WIN = [[11.78, 14.03], [14.33, 16.58], [16.88, 19.13], [19.43, 21.68], [21.98, 24.23]], winSill = 0.8, winHead = 2.6;
  // 西墙（原材料仓 + 供料间，lx 20.36 一条线，从电房北墙 ly 4.0（12-17 起；此前品质室北墙 7.1）到供料间北墙 24.76）在窗位分成窗台下 / 窗顶上两截。此前原材料仓西墙是整段一截、供料间西墙单独排（feedWest）
  const westWall: Array<{ side: string; rect: number[]; top: number; z0: number; win?: boolean }> = [];
  let wy = y0 - t / 2;
  for (const [a, b] of [...RAW_WIN, ...FEED_WIN]) {
    westWall.push({ side: 'W', rect: R([x0, wy, x0 + t, a]), top: hSlab, z0: 0 });
    westWall.push({ side: 'W', rect: R([x0, a, x0 + t, b]), top: winSill, z0: 0, win: true }, { side: 'W', rect: R([x0, a, x0 + t, b]), top: hSlab, z0: winHead, win: true });
    wy = b;
  }
  westWall.push({ side: 'W', rect: R([fx0, wy, fx0 + t, fy1 + t / 2]), top: hSlab, z0: 0 });
  return {
    name: '原材料仓', name_en: 'Raw-material store', kind: '丙类中间仓库', kind_en: 'class C intermediate store',
    rect: R(FIRE26_L), t,
    walls: [
      ...westWall,                                                                                                       // 西墙：原材料仓 + 供料间（同时是洁净区的边），12-17 整段开观察窗（甲级防火，窗台 0.8）
      { side: 'S', rect: R([x0, y0 - t / 2, x1, y0 + t / 2]), top: hSlab, z0: 0 },                                      // 南墙：12-17 起是电房北墙（现有墙，按防火墙要求核）。此前和品质室共用
      { side: 'N', rect: R([x0, y1 - t / 2, d0, y1 + t / 2]), top: hSlab, z0: 0 }, { side: 'N', rect: R([d1, y1 - t / 2, x1, y1 + t / 2]), top: hSlab, z0: 0 },
      { side: 'N', rect: R([d0, y1 - t / 2, d1, y1 + t / 2]), top: hSlab, z0: 2.5 },                                    // 北门门头
      { side: 'N', rect: R([fd1, fy1 - t / 2, fx1, fy1 + t / 2]), top: hSlab, z0: 0 },                                  // 供料间北墙
      { side: 'N', rect: R([fd0, fy1 - t / 2, fd1, fy1 + t / 2]), top: hSlab, z0: 2.5 },                                // 供料间北门门头
    ],
    door: R([d0, y1, d1, y1]), doorW: +(d1 - d0).toFixed(2), doorH: 2.5, doorX: [] as number[],
    leaves: [[...R([d0, y1 + t / 2, d0 + 0.05, y1 + t / 2 + (d1 - d0) / 2]), 2.5], [...R([d1 - 0.05, y1 + t / 2, d1, y1 + t / 2 + (d1 - d0) / 2]), 2.5],   // 两扇往北（供料间）开着
      // 12-16 用户三维页截图（框住这樘门两边、箭头从供料间里指向北边东侧通道）「往外开门」：两扇改往北（东侧通道，疏散方向）开着。此前往南（供料间里）开
      [...R([fd0, fy1 + t / 2, fd0 + 0.05, fy1 + t / 2 + (fd1 - fd0) / 2]), 2.5], [...R([fd1 - 0.05, fy1 + t / 2, fd1, fy1 + t / 2 + (fd1 - fd0) / 2]), 2.5]],   // 供料间北门两扇往北（东侧通道）开着
    feedDoor: R([fd0, fy1, fd1, fy1]), feedDoorW: +(fd1 - fd0).toFixed(2),   // 12-04 晚 供料间的门在北墙西头（线段）。12-04 下午在西墙
    feedDoorOut: true,   // 12-16「往外开门」：门扇往供料间外（北，东侧通道）开；CAD（make_cad_dxf）按这个画门扇。此前往供料间里开
    win: [...RAW_WIN, ...FEED_WIN].map(([a, b]) => R([x0 + t / 2, a, x0 + t / 2, b])), winSill, winHead,   // 西墙观察窗（甲级防火，线段，同 WALL26 win）：12-17 原材料仓 2 樘 + 供料间 4 樘，窗台 0.8。12-16 只有供料间 3 樘
    winRooms: [...RAW_WIN.map(() => '原材料仓西墙'), ...FEED_WIN.map(() => '中央供料区西墙')],   // 12-17 每樘窗在哪道墙（和 win 一一对应，门窗表 where 用）
    room: { name: '原材料仓', kind: 'wall', rects: [R(FIRE26_L)], doors: [R([d0, y1, d1, y1])] },
    area: +((x1 - x0) * (y1 - y0)).toFixed(1),
    // 12-17 品质室并进来、进料门取消：note 换成现状。此前「12-05 保持 40 ㎡、跟着品质室往南挪：东南角品质室北边，lx 20.36–26.85、ly 7.2–13.36，6.49 × 6.16 ≈ 40 ㎡，整托树脂 7 托（西墙边 4 托、南墙边 2 托…）…
    //   12-17 西墙开 2 樘观察窗…北墙一樘 2.4 m 甲级防火门通中央供料间…东外墙新开一樘 1.8 m 进料门（ly 8.95–10.75，东墙壁柱南边）货车直接进料——外墙开洞要结构确认…」
    note: '12-17 品质室并进来（用户框成「原材料仓库」），北墙挪到东墙壁柱北面（「柱子左边划线给中央供料」）：东南角，lx 20.36–26.85、ly 4.1–11.38，6.49 × 7.28 ≈ 47 ㎡，南边是电房；整托树脂 7 托（西墙边 4 托、中间 2 托、东北角 1 托，离墙 ≥ 0.5 m），'
      + '按丙类中间仓库做（塑料粒子是丙类，GB 50016 第 3.3.6 条：用防火墙和耐火极限 ≥ 1.50 h 的不燃楼板与其他部位分隔）；墙 200 厚砌块到楼板底，西墙同时是洁净区的边，'
      + '西墙 3 樘观察窗（固定式甲级防火窗 1950 × 1800，窗台 0.8 m，同供料间西墙），南墙是电房北墙（现有墙，按防火墙要求核）。'
      + '只有北墙一樘 2.4 m 甲级防火门通中央供料间（平时开着、报警自动关）：12-17 东外墙进料门取消，原料从东北出口进、经东侧通道和供料间进仓；面积 ≤ 100 ㎡ 设 1 个出口，请消防设计核。最终以消防设计 / 审图为准；托盘数是估的',
  };
})();

// ======================================================================== AMR：28栋 ↔ 26栋 单向环线
/**
 * 环线（世界坐标，首尾相连）：28栋南侧排队（兼充电）→ 南墙门 → 连廊 → 26栋北墙门 → 北侧走廊 → 车间内：
 * 参观通道往南（上排取箱）→ 南通道往西 → 物流通道往北（下排、第三排取箱）→ 北通道往东 → 北墙门 → 连廊 →
 * 28栋南墙门 → 入库输送线放箱 → 空箱回流架取空箱 → 掉头回排队。连廊里两条车道不交叉。
 */
const W28 = (lx: number, ly: number): [number, number] => [+(lx + WH.ox).toFixed(3), +(ly + WH.oy).toFixed(3)];
const XV = PLANT26.lanes.visit != null ? X26(PLANT26.lanes.visit) : NaN, XL = X26(PLANT26.lanes.logi);   // 12-02 夜 参观通道去掉：XV 只剩旧走法（过连廊）用
/** 12-02 夜 东车道（18 号柱列和洁净隔墙之间）里 AMR 往南、停靠收东排的车道 x；没有这条车道时 null */
const XE = PLANT26.lanes.east != null ? X26(PLANT26.lanes.east) : null;
/** 12-02 夜 南横通道（ly 5.0）走到这个 lx 往北拐到 SCROSS_W 那条线（物流通道南头正对着人员风淋室，车道不能一直到南墙）；拐弯的圆离 9 号柱列南墙那根柱 0.14 m、离南墙 0.075 m。
 *  风淋室出来到这个拐点之间（lx 2.3–7.2、南墙边约 2.5 m 深）没有车，人出风淋室先到这一块，再过车道 */
const XJ26 = 8.0;
/** 12-02 晚 物流通道（西墙边）里 AMR 往南、停靠收中排的车道 x（中排掉头后出货口朝西）；没有这条车道时 null */
const XW = PLANT26.lanes.west != null ? X26(PLANT26.lanes.west) : null;
// 12-02 晚 中排收完往东回参观通道那段的 ly（世界 −22.9）：拐弯点离南横通道拐弯点（−25）2.1 m，两车同时原地转向的圆（直径 1.65）不碰；
// 转向圆北沿 −22.075，离中排最南那台机身南沿 −21.93 还有 0.145；离人员风淋室北沿 −24.5 远。先试过 −23.5（两个拐弯点只隔 1.5 m，仿真里两车转向会擦到）
const SCROSS_W = 7.1;
// 11-11 电房恢复：AMR 只在南墙门洞那一间里（lx 9.2–18.0）转。放箱车道 ly 3.0（车身 2.55–3.45，离输送线南沿 0.5 m），回程车道 ly 1.1 不变（充电桩装南墙）；
// 进门往北到放箱车道 → 往东：lx 12.8 放满箱、13.0 取空箱 → 东头 lx 16.9 掉头（车身转到 lx 17.725，电房西墙内皮 17.9）→ 回程车道往西 → lx 13.4 出门。
// 排队充电位 4 个：回程车道 lx 14.05、16.0（最前面两个），放箱车道 lx 16.9、14.95（后面两个，充电桩在车和输送线之间）；车与车中心距 1.95 m
const IN28 = 12.0, OUT28 = 13.4, LANE_N28 = CONV_CUT ? 3.0 : 2.2, LANE_S28 = 1.1, TURN_MID28 = 1.65, TURN28 = PORTS.turn; // 11-10 A3-G 车宽 0.9 m：充电桩到 0.45、排队车道 0.65–1.55、放箱车道 1.75–2.65、输送线南沿 3.05； // 28栋：进 / 出车道 lx，放箱车道、排队车道 ly（11-09 方案 C 靠南墙）
const Q_S28 = [15.0, 13.0, 11.2], Q_N28 = [12.5]; // 11-11 连廊改直：排队位 lx，从前往后——回程车道（往东开）三个、放箱车道（往西开）一个
// 11-12 南端重排（「这一些动线明显规划的不合理」→ 草图确认）：AMR 进南门直走到输送线前放箱、取空箱，原地掉头直接出去，不在门里绕圈；
// 充电位改成靠南墙的车位（车头朝墙、充电桩装南墙），每台车一个，从门口往西排，不占车道。车位 lx 中心距 1.25 m（车宽 0.9），
// 车身 ly 0.425–2.075；车道 ly 2.95（车身 2.5–3.4，原地掉头扫到 2.125–3.775，北墙 3.8）。只按「电房恢复、南主通道留东半段」这种做法排了
// 11-17 门洞按实测图挪到 lx 14.16–15.91（南墙现成窗洞）：车位全在门洞西边，从门口往西 4 个（3 台 AMR + 1 个预留），中心距 1.15 m（车宽 0.9、车间 0.25），
// 离门洞 0.45 m、最西一个离 AMR 间西墙 0.16 m；输送线西头接长到 lx 14.36，放箱点 = 门洞中线（见 PORTS）
// 11-19 连廊加宽到 4.65 m、门洞西边到 lx 12.87：13.26 那个车位落进门洞，去掉；剩 3 个正好 3 台 AMR（1 号车身东沿 12.56，离门垛 0.31 m），没有预留车位了
const BAY_MODE = CONV_CUT, LANE28 = 2.95, BAY_LY = 1.25, BAY_X = [12.11, 10.96, 9.81];
const DOOR28 = 15.035, LINK_WX = +(DOOR28 + WH.ox).toFixed(3); // 回 28栋的车道（西）：28栋局部 lx / 世界 x（同一条线），对着放箱点
const EXIT28 = 16.37, LINK_WX_OUT = +(EXIT28 + WH.ox).toFixed(3); // 11-17 连廊加宽：去 26栋的车道（东），车身 15.92–16.82，离东门边 0.3 m、两车道之间 0.44 m
// 11-18 按实测：北端核心筒南墙内皮 ly 45.9（原 46.2）、南端附房北墙 4.10 和那排柱子 4.26（原 3.8）→ 北横通道 45.2 → 45.0、南横通道 4.5 → 5.0（拐弯扫到的圆离墙 ≥ 0.05）
const OUT26 = 14.2, IN26 = 17.0, NCROSS = +(N_AISLE26 - B26.oy).toFixed(2), SCROSS = 5.0;   // 12-02 夜 北横通道 ly 45.0 → 40.62（北头横隔墙南边） // 26栋：北墙门处出 / 进车道 lx，北、南横通道 ly
/** 11-21 晚 东墙边放模仓、修模、供料以后，两排机台和参观通道往西挪了 5.1 m，参观通道（lx 10.75）到了出车道（OUT26）西边。
 *  不交叉的走法只有一种：往南那条车道（lanes.logi）放到东侧通道（lx 21.25，在连廊进车道东边）——进门先往东 → 东侧通道往南（不停）→
 *  南横通道往西 → 参观通道往北（两排的缓存架都在这里停靠）→ 北横通道往东出门。进、出两段北横通道各在一边（lx 16.37–21.25 / 10.75–14.2），不交叉。
 *  垂直输送机对接口（DOCK26，lx 7.55）不在环线上了：要停的车走到参观通道北头往西拐 3.2 m 过去、再原路回来（DOCK26_STUB）。
 *  此前：进门往西 → 参观通道往南（停靠）→ 南横通道往西 → 物流通道往北（路过对接口）→ 北横通道往东 */
export const EAST26 = XL > LINK_WX_OUT;
export const DOCK26_STUB = EAST26;
/* 11-11 连廊改直以后的环线（16 个点，段号含义不变）：
 *  0 回程车道西头 → 1 门洞正上方 → 2 连廊中间 → 3 26栋北墙门内 → 4 进车道（IN26）→ 5–8 车间里（参观通道、南横通道、物流通道、北横通道）→
 *  9 出门前的等待点 → 10 26栋北墙门内 → 11 28栋南墙门内 → 12 → 13 放箱点（输送线前）→ 14 取空箱点 → 15 放箱车道西头 → 回 0。
 *  11-17 连廊加宽后进出两条车道：去 26栋走东边（点 0–3），回 28栋走西边（点 10–12）；只有 28栋 AMR 间一次一台（LINK_LOCK）。 */
const AMR_LOOP_LINK: Array<[number, number]> = [
  BAY_MODE ? W28(EXIT28, LANE28) : W28(TURN28, LANE_S28), W28(EXIT28, LANE_S28), [LINK_WX_OUT, 25.0], [LINK_WX_OUT, 19.3],
  ...((EAST26
    ? [[LINK_WX_OUT, NCROSS + B26.oy], [XL, NCROSS + B26.oy], [XL, SCROSS + B26.oy], [XV, SCROSS + B26.oy], [XV, NCROSS + B26.oy]]
    : [[IN26, 46.0 + B26.oy], [XV, NCROSS + B26.oy], [XV, SCROSS + B26.oy], [XL, SCROSS + B26.oy], [XL, NCROSS + B26.oy]]) as Array<[number, number]>),
  [OUT26, NCROSS + B26.oy], [LINK_WX, 18.0], W28(DOOR28, 0.6), W28(DOOR28, BAY_MODE ? LANE28 : 2.4),
  W28(INBOUND.drop, BAY_MODE ? LANE28 : LANE_N28), W28(STAND.amrX, BAY_MODE ? LANE28 : LANE_N28), BAY_MODE ? W28(STAND.amrX, LANE28) : W28(TURN28, LANE_N28),
];
/** 11-21 连廊输送线（LINK_CONV）：AMR 只在 26栋 里跑一圈（5 个点，世界坐标）——
 *  0 北横通道上拐进对接台的点（j，x 16.7）→ 1 东侧通道北头 → 东侧通道往南（不停，南头路过 AMR 充电位）→ 2 南横通道东头 → 往西 →
 *  3 参观通道南头 → 参观通道往北（两排缓存架都在这里停靠）→ 4 参观通道北头（往西拐 3.2 m 是垂直输送机对接口 DOCK26）→ 北横通道往东回 0。
 *  对接台在 0 点正北 2.1 m（车头朝北对着输送线端头）：进去放满箱、取空箱，倒车回 0 点再往东（sim.engine linkDock，一次一台）。
 *  只按 EAST26（东侧通道在连廊东边）这种走法排了 */
/*  12-02 晚「AMR改走下面的物流通道」：中排出货口朝西、AMR 在西墙边物流通道收中排（XW），东排还在参观通道收（XV）。一条环线（9 个点）走两遍参观通道、都往北，
 *  没有对开的路段：0 j → 1 东侧通道北头 → 东侧通道往南（充电位）→ 2 南横通道东头 → 往西过南头货淋门 → 3 参观通道南头 → 参观通道往北（东排停靠）→
 *  4 参观通道北头 → 北横通道往西 → 5 物流通道北头 → 物流通道往南（中排停靠）→ 6 物流通道南头 → 往东（ly −23.5）→ 7 参观通道南段 → 参观通道往北 → 8 参观通道北头 → 往东回 0。
 *  4 和 8 是同一个点：要去的地方不在 4–7 这一段（物流通道那一圈）时，sim follow 在 4 直接跳到 8（LOOP_SKIP），收东排的车不绕西边。 */
/*  12-02 夜「东排掉头，去掉参观通道」：东排出货口朝东、AMR 在东车道（XE）收东排，中排照旧在物流通道（XW）收。AMR 不出洁净区，一个圈（7 个点），不交叉、没有对开：
 *  0 j（对接台拐点）→ 往东 → 1 东车道北头 → 东车道往南（东排停靠；南头往东拐进充电位）→ 2 东南角 → 南横通道往西 → 3 (XJ26, 南横通道) → 往北 2.1 m → 4 → 往西 →
 *  5 物流通道南头 → 物流通道往北（中排停靠）→ 6 物流通道北头 → 北横通道往东（货梯门前）→ 回 0。 */
/*  12-03 晚「拉直，放回 18 台」：西南拐弯拉直，南横通道一直往西到西车道，中排南头空出约 2 m、放回第 9 台。环线 5 个点：
 *  0 j → 1 东车道北头 → 东车道往南（东排停靠、充电位）→ 2 东南角 → 南横通道往西 → 3 西车道南头 → 西车道往北（中排停靠）→ 4 西车道北头 → 北横通道往东回 0。
 *  西车道南头的拐弯点（lx 2.95、ly 5.0）就在楼梯门风淋室（lx 0.75–1.75）东边，人出风淋室往北走 1.6 m 竖向通道，不过车道。
 *  此前（12-02 夜 ~ 12-03 晚）7 个点：… 2 → 3 (XJ26 lx 8.0, 南横通道) → 往北 → 4 (XJ26, SCROSS_W ly 7.1) → 往西 → 5 西车道南头 → 6 */
/** 12-04 晚 用户「充电位按框放」（第一张标注图西北角框在北横通道上、北隔墙下面）：充电位贴北隔墙以后北横通道西段被占，环线在西北角往南绕——
 *  西车道往北只到 ly 38.75（JOG26_Y）→ 往东到 lx 7.66（JOG26_X）→ 往北回北横通道 ly 40.65 → 往东去对接台。环线 5 → 7 个点。
 *  JOG26_X 卡在 9 号柱列（lx 8.62–9.34、ly 38.78–39.30）西边：车身离柱 0.51 m、转身圆离柱 0.135 m；绕行段车身离北边停着的车 0.51 m，南边离 B01 单元约 2.7 m */
// const JOG26_Y = +(38.75 + B26.oy).toFixed(2), JOG26_X = +(7.66 + B26.ox).toFixed(2);   // 12-07 北横通道挪到 X_AISLE26（东排最北那台的位置），绕行段去掉
const AMR_LOOP_CONV: Array<[number, number]> = LINK_CONV
  ? (XE != null && XW != null
    // 12-07「这一台机器也去掉吧，然后给AMR做过道」：北横通道挪到 X_AISLE26（ly 37.8），环线回到 5 个点：0 j（提升机对接台拐点 lx 16.7）→ 1 东车道北头 → 东车道往南 → 2 东南角 → 南横通道往西 →
    // 3 西车道南头 → 西车道往北 → 4 西车道北头 → 北横通道往东（路过充电位）→ 回 0。此前 7 个点（12-04 晚 西北角往南绕）：[XW, JOG26_Y], [JOG26_X, JOG26_Y], [JOG26_X, NCROSS + B26.oy]，j 在 ly 40.65
    ? [LINK_CONV.j, [XE, X_AISLE26], [XE, SCROSS + B26.oy], [XW, SCROSS + B26.oy], [XW, X_AISLE26]]
    : XW != null
    ? [LINK_CONV.j, [XL, NCROSS + B26.oy], [XL, SCROSS + B26.oy], [XV, SCROSS + B26.oy], [XV, NCROSS + B26.oy],
      [XW, NCROSS + B26.oy], [XW, SCROSS_W + B26.oy], [XV, SCROSS_W + B26.oy], [XV, NCROSS + B26.oy]]
    : [LINK_CONV.j, [XL, NCROSS + B26.oy], [XL, SCROSS + B26.oy], [XV, SCROSS + B26.oy], [XV, NCROSS + B26.oy]])
  : [];
/** 12-02 晚 环线上的捷径：走到第 k 点时，要去的段不在 [k, LOOP_SKIP[k]) 里就直接当成到了第 LOOP_SKIP[k] 点（两点重合） */
export const LOOP_SKIP: Record<number, number> = LINK_CONV && XW != null && XE == null ? { 4: 8 } : {};
export const AMR_LOOP: Array<[number, number]> = LINK_CONV ? AMR_LOOP_CONV : AMR_LOOP_LINK;
/** 加锁段：走到环线第 at 个点之前要拿到锁，到第 until 个点放掉（11-17 起只管 28栋 AMR 间） */
// 充电位模式：进门那一段不自动放锁——AMR 间一把锁，车停进车位（或者领了任务又开出去到第 2 点）才放
// 11-17 连廊加宽成进出两条车道：锁只管 28栋 AMR 间（回来的车在 26栋门里第 10 点等，出去的车过了连廊中间第 2 点就放）
// 11-17「改成两车道」：上面那样回来的车要在 26栋 门里等、出去的车要走到连廊中间才放锁，整条连廊实际还是一次一台（仿真里每小时最多进出约 155–160 车次）。
// 现在锁只管 AMR 间里放箱、取空箱、掉头那一块：回来的车沿西边车道一直开到 28栋 南墙门里（第 11 点）排队，前后隔 LINK_GAP（先到先进），
// 出去的车开到门里第 1 点（东边车道）就放锁。两条车道各走各的，西边车道上排队的车不挡东边出去的车
export const LINK_LOCK: Array<{ at: number; until: number }> = LINK_CONV ? [] : [{ at: 1, until: 1 }, { at: 12, until: BAY_MODE ? -1 : 13 }];   // 11-21 连廊输送线：AMR 不过连廊，没有锁
/** 回来的车在西边车道上排队时前后的间距（A3-G 车长 1.65 m + 0.35 m） */
export const LINK_GAP = 2.0;
/** 环线上的关键段号：段 i 从 AMR_LOOP[i] 到 AMR_LOOP[i+1] */
const LOOP_SEG_LINK = { queue: 0, visit: EAST26 ? 7 : 5, logi: EAST26 ? 5 : 7, toDrop: 12, toStand: 13, afterStand: 14 };
// 11-21 连廊输送线：queue = 充电位所在的东侧通道（段 1），toDrop = 北横通道往东去对接台那一段（段 4）
export const LOOP_SEG = LINK_CONV
  ? (XE != null && XW != null ? { queue: 4 /* 12-04 下午 充电位挪到北横通道（段 4）南边。此前 1（东车道） */, visit: 1, logi: 3, toDrop: 4, toStand: 4 /* 12-07 环线回到 5 个点：北横通道往东去对接台是段 4（充电位也在这一段）。12-04 晚 7 个点时是 6 */, afterStand: 0 }   // 12-03 晚「拉直，放回 18 台」：环线 5 个点。此前 logi 5、toDrop / toStand 6
      // 12-02 夜 visit = 东车道（东排 lane east 停靠），充电位也从这一段进（queue）
    : XW != null ? { queue: 1, visit: 3, logi: 5, toDrop: 8, toStand: 8, afterStand: 0 }   // 12-02 晚 logi = 物流通道那一段（中排 lane west 停靠）
    : { queue: 1, visit: 3, logi: 1, toDrop: 4, toStand: 4, afterStand: 0 })
  : LOOP_SEG_LINK;   // 11-21 晚 EAST26：先走东侧通道（段 5）、再走参观通道（段 7）
/** 待命排队位（兼充电），从前往后。seg = 这个位置在环线的哪一段上，yaw = 停在那里时的车头朝向，py = 充电桩的 y（世界坐标） */
// 11-10 机器人按海柔真实尺寸：A3-G 车长 1.65 m，排队位间距 1.1 → 2.0 m（车头接车尾留 0.35 m）
// 11-11 电房恢复：回程车道只够 2 个（充电桩装南墙），另外 2 个在放箱车道上、取完空箱再往前（充电桩在车和输送线之间）
const amrSpot = (lx: number, ly: number, seg: number, yaw: number, pLy: number) => { const [x, y] = W28(lx, ly); return { x, y, py: +(pLy + WH.oy).toFixed(2), seg, yaw }; };
/** 11-21 连廊输送线：AMR 充电位挪到 26栋 东南角（东侧通道东边、原料 / 中央供料区南边那块空地，楼东墙这一段没有门），在环线上、紧挨着去取满箱的那一段前面。
 *  车头朝东、垂直于东侧通道，一字排（11-21 傍晚 AMR 加到 4 台，4 个；南北中心距 1.1，车身之间 0.2）：车在通道中线原地转向朝东、直着开进去，充电桩装在车头前；出来时倒回通道、转向朝南接着走。
 *  车身 x 22.4–24.05（离东侧通道东沿 0.15），y −25.25 … −21.05（北边离供料区南沿 −20.9 留 0.15；最南一个离大厅南墙内皮 −25.9 还有 0.65，车在通道上转向的圆离南墙 0.27）。
 *  ax = 车在通道上转向的点 x，cx = 充电桩 x。北头那个先用（离对接台近一点）
 *  11-27 下午 用户截图框住充电区里面那块空地「让车停进去可以吗」→ 车位整排往东挪到底：充电桩贴东墙（桩中心离东墙内皮 0.15），
 *  车身 x 24.93–26.58（原 22.4–24.05），车从通道中线转向朝东后直着开约 4.5 m 进去、出来倒回通道（同原来，只是更长）；南北位置不变
 *  （最南那个车位在通道上转向的圆离电房北墙只剩约 0.2 m，不能再往南）；最南车头离东墙柱（ly 3.74–4.26）0.49 m */
// 12-04 下午 用户截图西北角「AGV充电位」、中排最北那台（住友 130T）打叉：充电位 4 个挪到去掉的那台的位置——北横通道（ly 40.65）南边、中排北头那块空地，
// 车头朝南一字排（东西中心距 1.1 m，车身 0.9 宽、之间 0.2 m），车身 lx 3.85–8.05、ly 37.95–39.6，充电桩在车头前（ly 37.8）。用户框的位置正好是北横通道本身（车停那里会堵环线），所以放在它南边。
// 车在北横通道上开到本位正北（ax = 车位 x、ay = 北横通道）原地转向朝南、直着开约 1.9 m 进去；充完倒回北横通道，接着往东去对接台（sim.engine 按 BAYL 通用处理）。
// 转身圆（Ø1.65）离北隔墙 0.22 m（同北横通道各拐角），离旁边停着的车 ≥ 0.4 m。北头那个先用：lx 7.6（离对接台近）。东南角原充电区改品质室。
// 此前（12-02 夜 ~ 12-04）充电位在东车道南头东边，车头朝东，桩贴原料仓西墙；原来的定义注释在下面
// const BAY26_Y = [-21.5, -22.6, -23.7, -24.8];
// // 12-02 夜「扩给原料」：充电位整排挪到东侧通道南头，充电桩贴供料区西墙（墙面 lx 22.19，桩中心离墙 0.15），车身 x 20.27–21.92（离东侧隔墙 0.25）；
// // 车在东车道上原地转向朝东、直着开约 1.8 m 进去，出来倒回东车道。南北位置不变。此前充电桩贴东外墙（cx 26.70，车身 24.93–26.58）
// const BAY26_CX = +(RAW26_L[0] - 0.06 - 0.15 + B26.ox).toFixed(3), BAY26_X0 = +(BAY26_CX - 0.12 - 1.65).toFixed(3);
// /** 12-03 晚「无尘车间方案的过道需要满足AMR的条件」：进充电位的转向点从东车道中线（lx 19.15）往东挪 0.25 到 19.40（充电区里，人行道南头以南）。
//  *  原来 2、3 号车位（y −22.6 / −23.7）原地转身的圆（Ø1.65，海柔 A3-G-E2）离 A09 缓存架东面（lx 18.30）只有 0.03 m，挪后 0.28；
//  *  圆东沿 20.225 不碰旁边车位停着的车（车身 x 20.27 起，斜角距离 0.26 m 余量）。车从车道斜着开到转向点、转向朝东、直着开进车位 */
// const BAY26_AXOFF = 0.25;
// /** 12-02 夜 充电位留在原地（东墙边），那一块并进洁净区、和车间之间的隔墙拆掉：车在东车道（XE）上原地转向朝东、直着开约 6.4 m 进车位，出来倒回东车道（ax = XE）。
//  *  此前 ax = XL（东侧通道中线，在隔墙外） */
// const AMR_QUEUE_CONV: Array<{ x: number; y: number; py: number; seg: number; yaw: number; bay?: boolean; cx?: number; cy?: number; ax?: number; ay?: number }> =
//   BAY26_Y.slice(0, AMR_COUNT).map((y) => ({ x: +(BAY26_X0 + 0.825).toFixed(3), y, py: y, cx: BAY26_CX, ax: XE != null ? +(XE + BAY26_AXOFF).toFixed(3) : XL, seg: 1, yaw: 0, bay: true }));
// 12-04 晚「充电位按框放」：4 个车位贴北隔墙、车头朝北，车身 ly 39.71–41.36，充电桩贴墙（ly 41.39–41.66）；车在绕行段（ly 38.75）上开到车位正南、原地转向朝北直着开约 1.8 m 进去，充完倒回绕行段。
// 西边卡货淋室南门（lx 0.35–2.85，2.5 m 要全留），东边卡往北回北横通道的转身圆（JOG26_X），只剩 3.89 m：车位中心距 0.995 m，车之间只有约 0.1 m（此前 0.2），待海柔确认停车精度；
// 中心距 1.1 的话只放得下 3 个。东头那个先用。此前 [7.6, 6.5, 5.4, 4.3] / 38.775 / 37.8（北横通道南边、车头朝南）
// 12-07 北横通道挪到 ly 37.8、绕行段去掉：东边不再卡 JOG26_X 的转身圆，车位中心距 0.995 → 1.1 m（车之间 0.2 m，同 12-04 下午以前），车身 lx 2.85–7.05，东头离北隔墙疏散门（lx 8.2）1.15 m；
// 车在北横通道上开到车位正南、原地转向朝北直着开约 2.7 m 进去（此前 1.8 m）。此前 [6.285, 5.29, 4.295, 3.3]
const BAY26_LX = [6.6, 5.5, 4.4, 3.3], BAY26_LY = 40.535, BAY26_PLY = 41.51;
const AMR_QUEUE_CONV: Array<{ x: number; y: number; py: number; seg: number; yaw: number; bay?: boolean; cx?: number; cy?: number; ax?: number; ay?: number }> =
  BAY26_LX.slice(0, AMR_COUNT).map((lx) => ({ x: +(lx + B26.ox).toFixed(3), y: +(BAY26_LY + B26.oy).toFixed(3), py: +(BAY26_PLY + B26.oy).toFixed(3), ax: +(lx + B26.ox).toFixed(3), ay: X_AISLE26, seg: LOOP_SEG.queue, yaw: Math.PI / 2, bay: true }));   // 12-07 从新北横通道进（此前 ay: JOG26_Y）。12-04 晚 车头朝北、从绕行段进。此前 ay: N_AISLE26、yaw −π/2
export const AMR_QUEUE: Array<{ x: number; y: number; py: number; seg: number; yaw: number; bay?: boolean; cx?: number; cy?: number; ax?: number; ay?: number }> = LINK_CONV ? AMR_QUEUE_CONV : BAY_MODE
  ? BAY_X.slice(0, AMR_COUNT).map((lx) => ({ ...amrSpot(lx, BAY_LY, 15, -Math.PI / 2, 0.32), bay: true }))   // 充电位：每台车一个，从离门最近的排起；车头朝南墙；seg 15 = 出车位后回到取空箱点，接着走环线出门
  : CONV_CUT
  ? [...Q_S28.map((lx) => amrSpot(lx, LANE_S28, LOOP_SEG_LINK.queue, 0, 0.36)), ...Q_N28.map((lx) => amrSpot(lx, LANE_N28, LOOP_SEG_LINK.afterStand, Math.PI, LANE_N28 + 0.74))]
  : [15.2, 17.2, 19.2, 21.2].map((lx) => amrSpot(lx, LANE_S28, LOOP_SEG_LINK.queue, Math.PI, 0.36));
/** 充电位模式下 AMR 间里那条东西向车道（厂区坐标）：y、西头 x0、东头 x1（门洞中线）；不是这种模式为 null */
export const AMR_LANE = BAY_MODE && !LINK_CONV ? { y: +(LANE28 + WH.oy).toFixed(3), x0: +(Math.min(...BAY_X.slice(0, AMR_COUNT)) + WH.ox).toFixed(3), x1: +(Math.max(EXIT28, DOOR28, INBOUND.drop) + WH.ox).toFixed(3) } : null;
/** 预留的 AMR 车位（厂区坐标的车位中心）：AMR 从 5 台减到 3 台以后西头空出来的 2 个，没有装充电桩，另作他用待定 */
export const AMR_BAYS_SPARE: Array<[number, number]> = BAY_MODE && !LINK_CONV ? BAY_X.slice(AMR_COUNT).map((lx) => W28(lx, BAY_LY)) : [];
export const DOORS = [
  { id: 1, x: (LINK_X[0] + LINK_X[1]) / 2, y: SHELL26.d + B26.oy + 0.12, w: +(LINK_X[1] - LINK_X[0]).toFixed(2), name: '26栋北墙 AGV 门' },
  { id: 2, x: (LINK28_X[0] + LINK28_X[1]) / 2, y: WH.oy - 0.12, w: +(LINK28_X[1] - LINK28_X[0]).toFixed(2), name: '28栋南墙 AGV 门' },
];

// ======================================================================== 机器人机型和外形尺寸
/**
 * 供应商选用海柔创新（2026-11-10），外形按《海柔创新产品手册 20260310》参数表（米）：
 * ACR = HaiPick A42-G-E4S 抱取式箱式仓储机器人：长 1750 × 宽 1000，机械旋转直径 1750，标准高 4320（可定制 1920–6320）；
 *   11-30 象田智能（集成商）方案参数表：本项目定制高 3570，取货高度 400–3200（最高一层箱底 3.2 m），巷道 1110，货箱 600×400×300、单箱 ≤ 30 kg，整机 300 kg，背篓 6；
 *   （以下是 11-10 按手册写的）本项目货架最高一层箱底 2.85 m，高度按 3.6 m 定制（待海柔确认）；一层最低梁底 4.3 m（11-13，BEAM_CLEAR），标准高 4.32 m 进不去；背篓 6+1，仿真只用下面 3 层；取货 400–4000，单箱 30（可定制 50）kg，直行 ≤1.8 m/s，地面 ±4 mm/2.25㎡。
 * AMR = HaiPick A3-G-E2 托举式机器人：长 1650 × 宽 900（另有 1000），机械旋转直径 1650，高 1600–4300（这里取最矮 1.6 m、2 层背篓）；
 *   取货 330–4000，整机 300 kg、单箱 50 kg，直行 ≤1.57 m/s，地面 ±4 mm/2.25㎡。
 * 前端 web/src/twin/scene.ts 的 ROBOT_DIM、模型/factory_layout_v2.py 的 acr() / amr() 用同一组数，改这里要同步。
 */
export const ROBOT_SPEC = {
  ACR: { model: 'HaiPick A42-G-E4S', name: '海柔 A42 抱取式箱式仓储机器人', L: 1.75, W: 1.0, H: 3.57, turnDia: 1.75, vmax: 1.8, pick: [0.4, 3.2], trays: 6, aisle: 1.11, toteKg: 30 },   // 11-30 按象田参数表
  AMR: { model: 'HaiPick A3-G-E2', name: '海柔 A3-G 托举式机器人', L: 1.65, W: 0.9, H: 1.6, turnDia: 1.65, vmax: 1.57, pick: [0.33, 4.0], trays: 2 },
  /** 潜伏顶升（无人版搬整托）：手册只给了车体 1150 × 820 × 260、额定负载 1,200 kg，没给速度 */
  // 11-12 定：大货（卡板）用海康机器人的叉车机器人 F4U-1000（堆高式，1 t）。官网参数（11-12 截图，F4U-1000(3m)）：
  // 额定负载 1000 kg、最大提升 3000 mm、最小通道 1.8 m、外形 1570 × 1040 × 2434、1.2 m/s、2D/3D LSLAM、定位 ±10 mm ±1°。此前是海柔 K1200 潜伏顶升
  AGV: { model: 'F4U-1000', name: '海康机器人 F4U-1000(3m) 堆高式叉车机器人', L: 1.57, W: 1.04, H: 2.434, turnDia: 1.88, vmax: 1.2, pick: [0, 0], trays: 0 },
};

// ======================================================================== 数字孪生标签
function labels() {
  const inb = W28((INBOUND.pick.A + INBOUND.pick.B) / 2, INBOUND.ly), st = W28(STAND.x, STAND.ly), ws = W28(...WORKSTATIONS[1].shelf[1]);
  const ch = W28((CHARGERS[0].x + CHARGERS[CHARGERS.length - 1].x) / 2, CHARGERS[0].dockLy), q = AMR_QUEUE[0], q2 = AMR_QUEUE[1];
  const rk = W28((RACK_CX[0] + RACK_CX[RACK_CX.length - 1]) / 2, RACK_MID);
  const out: Array<[string, [number, number, number], boolean?]> = [
    ['26栋 · 科孚注塑车间', [13.5, -5, 6.2], true], ['AGV 连廊', [14.9, 24.8, 4.6], true], ['28栋 · 仓库（智能仓储）', [11.5, 55, 6.2], true],
    ['入库口', [inb[0], inb[1], 1.6]], ['空箱回流', [st[0], st[1], 2.9]], ['工作站', [ws[0], ws[1], 2.3]], ['机器人充电', [ch[0], ch[1], 1.4]],
    LINK_CONV ? ['AMR 充电位', [q.x, (AMR_QUEUE[0].y + AMR_QUEUE[AMR_QUEUE.length - 1].y) / 2, 1.3]] : ['AMR 排队充电', [(q.x + q2.x) / 2, q.y, 1.3]], [`货架 ${SLOT_COUNT.toLocaleString('en-US')} 箱位`, [rk[0], rk[1], 4.2]],
  ];
  // 11-21 连廊输送线、26栋 端头 AMR 对接台
  if (LINK_CONV) out.push(['连廊输送线（上满箱 / 下空箱）', [LINK_CONV.x, 24.9, 1.5]], ['AMR 对接台', [LINK_CONV.dock.x - 1.3, LINK_CONV.dock.y + 0.4, 0.9]]);
  // ACR 分区（11-06）：A 北头靠工作站、C 南头
  const zc: Record<string, number> = {};
  for (const s of allSlots()) zc[s.zone] = (zc[s.zone] ?? 0) + 1;
  const xr = AX[AX.length - 1];
  if (CAT_ZONES.length) { // 11-10 货架按物料类别分区：标每一类的箱位数（A / B / C 是每一类里面的远近，不再单独标）
    for (const z of CAT_ZONES) for (const p of z.parts) out.push([`${z.name} ${p.slots.toLocaleString('en-US')} 箱位`, [...W28(p.label[0], p.label[1]), 3.7] as [number, number, number]]);
  } else {
    out.push([`ACR A 区 ${zc.A} 箱位`, [...W28(xr, slotLy(COLS_PER_SEG - 4)), 0.4] as [number, number, number]]);
    out.push([`ACR C 区 ${zc.C} 箱位`, [...W28(xr, slotLy(1)), 0.4] as [number, number, number]]);
  }
  const ctr = (r: number[]) => [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2];
  for (const r of ROOMS28) {
    if (r.kind === 'walk' && !['人行通道', '主通道', '物流通道', '北侧走廊', 'AMR 通道'].includes(r.name)) continue; // 11-10 主通道取消，北头留物流通道
    const big = r.rects.reduce((p, s) => ((s[2] - s[0]) * (s[3] - s[1]) > (p[2] - p[0]) * (p[3] - p[1]) ? s : p));
    let [cx, cy] = ctr(big);
    if (r.name === '电子仓防静电房') cy = big[1] + 2.6;   // 11-17 防静电房：标在南头，中间是「电子仓 496 箱位」
    out.push([r.need ? `${r.name} ${Math.round(areaOf(r))}㎡` : r.name, [cx + WH.ox, cy + WH.oy, r.kind === 'wall' ? 3.2 : r.name.includes('电房') ? 5.0 : 1.2]]); // 电房是 4.8 m 实心块，字放块顶上
  }
  const chem = UNMANNED ? WH_UN.CHEM28 : null;   // 11-19g 化学品仓搬到楼外东南角小房（不在 ROOMS28 里），字放屋顶上（屋顶约 4.9 m）
  if (chem?.outdoor) out.push([`化学品仓 ${Math.round((chem.rect[2] - chem.rect[0]) * (chem.rect[3] - chem.rect[1]))}㎡`, [(chem.out[0] + chem.out[2]) / 2 + WH.ox, (chem.out[1] + chem.out[3]) / 2 + WH.oy, 5.4]]);
  const eb = UNMANNED ? WH_UN.KIT28.find((k) => k.kind === 'empty') : undefined;   // 11-17 齐套区的楼上空箱缓存架
  if (eb) out.push(['楼上空箱缓存', [(eb.rect[0] + eb.rect[2]) / 2 + WH.ox, (eb.rect[1] + eb.rect[3]) / 2 + WH.oy, 1.7]]);
  for (const r of ROOMS26) { const [cx, cy] = ctr(r.rects[0]); out.push([r.name, [cx, cy, r.kind === 'wall' ? 3.2 : r.name.includes('电房') ? 5.0 : 1.2]]); }
  for (const z of ZONES26) if (z.name && z.kind !== 'aisle') { const [cx, cy] = ctr(z.rect); out.push([z.name, [cx, cy, 0.6]]); }
  for (const c of allCells()) out.push([`${c.id} ${c.kind}`, [c.wx - c.L / 2, c.yc, c.H + 0.5]]);
  for (const v of VLIFTS) out.push([v.name, [(v.rect[0] + v.rect[2]) / 2, (v.rect[1] + v.rect[3]) / 2, 5.0]]);
  for (const c of CRANE26.cranes) out.push([`${c.name} ${c.t} t`, [(c.rails[0] + c.rails[1]) / 2, c.park.y, CRANE26.z.gir1 + 0.4]]);   // 12-02 行车
  return out;
}

// ======================================================================== 合规间距核对（11-17）
/** 28栋 1F 实测墙体（局部矩形）：外墙、南端附房北墙和隔墙、北端核心筒南墙和隔墙（11-27 电池仓南墙随东段通道一起取消，电池仓的墙按 ROOMS28 算）。新砌的隔墙另按 ROOMS28 里 kind = wall 的房间边线算 */
export const WALLS28: number[][] = [
  [0, 0, 0.2, 49.07], [26.49, 0, 26.69, 49.07], [0, 0, 26.69, 0.2], [0, 48.87, 26.69, 49.07],
  // 11-27 ACR 充电区挪进原 AMR 间西段：AMR 间北墙西段（lx 9.17–12.87）拆掉
  // 12-03 晚 用户在报建差异确认页（28-1F-1）选按匠芯 11-30：AMR 间北墙 lx 9.17–17.32 连检修门整段拆（匠芯拆除图「拆除原墙及门」约 8.2 m），连廊输送线模式下这一段不再有墙
  [0.2, 3.81, 8.45, 4.01], ...(LINK_CONV && UNMANNED ? [] : [[9.17, 3.79, 17.32, 3.94]]), [18.04, 3.79, 25.94, 3.94], [8.7, 0.2, 8.9, 3.81], [17.58, 0.2, 17.78, 3.79],
  [0.2, 45.04, 17.87, 45.24], [8.77, 45.24, 8.97, 48.87], [12.33, 45.24, 12.53, 48.87], [17.67, 45.24, 17.87, 48.87],
];
/** 逐件核对 28栋1F 的货（机器人货架每个箱位的料箱、托盘货架、层板、地面托盘、齐套区地面位、出货备货位、码托位）离墙 ≥ 0.5 m、离柱 ≥ 0.3 m；
 *  26栋 只核对原料区（RAW26，旧柱网）。返回不够的那些，正常应为空 */
function clearAudit() {
  const r2 = (v: number) => +v.toFixed(2);
  const roomWalls = ROOMS28.filter((r) => r.kind === 'wall').flatMap((r) => r.rects.flatMap(([x0, y0, x1, y1]) => [
    [x0 - 0.05, y0 - 0.05, x1 + 0.05, y0 + 0.05], [x0 - 0.05, y1 - 0.05, x1 + 0.05, y1 + 0.05], [x0 - 0.05, y0 - 0.05, x0 + 0.05, y1 + 0.05], [x1 - 0.05, y0 - 0.05, x1 + 0.05, y1 + 0.05],
  ].map((q) => ({ name: r.name, q }))));
  const walls = [...WALLS28.map((q) => ({ name: '墙', q })), ...roomWalls];
  const items: Array<{ name: string; q: number[] }> = [
    ...allSlots().filter((sl) => sl.level === 1).map((sl) => ({ name: `箱位 ${sl.code.slice(0, -2)}`, q: toteRect(sl.rack, sl.side, sl.ly) })),
    ...SHELVES28.map((sh) => ({ name: `货架 ${sh.code}`, q: sh.rect })),
    ...FLOOR_PALLETS28.map((fp) => ({ name: `地面托盘 ${fp.block}`, q: fp.rect })),
    ...(UNMANNED ? WH_UN.KIT28.map((k) => ({ name: `备料区 ${k.kind}`, q: k.rect })) : []),
    ...(SHIP ? [...SHIP.staging.map((st, i) => ({ name: `备货位 ${i + 1}`, q: [st.x - 0.6, st.ly - 0.5, st.x + 0.6, st.ly + 0.5] })), ...SHIP.build.map((b) => ({ name: '码托位', q: [b.x - 0.6, b.ly - 0.5, b.x + 0.6, b.ly + 0.5] }))] : []),
  ];
  const bad: Array<{ item: string; to: string; gap: number; need: number }> = [];
  for (const it of items) {
    for (const c of COLS28) { const g = rectGap(it.q, c); if (g < CLEAR.col - 1e-6) bad.push({ item: it.name, to: '柱', gap: r2(g), need: CLEAR.col }); }
    for (const w of walls) { const g = rectGap(it.q, w.q); if (g < CLEAR.wall - 1e-6) bad.push({ item: it.name, to: w.name, gap: r2(g), need: CLEAR.wall }); }
  }
  // 26栋 原料区（11-18 按实测柱子、外墙、西南楼梯东墙和电房西墙）
  const w26 = [[0, 0, SHELL26.w, 0.2], [0, 0, 0.2, SHELL26.d], [SHELL26.w - 0.2, 0, SHELL26.w, SHELL26.d]].map((q) => [q[0] + B26.ox, q[1] + B26.oy, q[2] + B26.ox, q[3] + B26.oy]);
  const c26 = COLS26.map((q) => [q[0] + B26.ox, q[1] + B26.oy, q[2] + B26.ox, q[3] + B26.oy]);
  w26.push(...FIRE26.walls.map((w) => w.rect));   // 12-03 原料暂存间的三道防火墙
  for (const [nm, q] of [...RAW26.pallets.map((pq, i) => [`26栋原料托盘 ${i + 1}`, pq] as [string, number[]]), ['26栋色母层板架', RAW26.shelf] as [string, number[]]]) {
    for (const c of c26) { const g = rectGap(q, c); if (g < CLEAR.col - 1e-6) bad.push({ item: nm, to: '柱', gap: r2(g), need: CLEAR.col }); }
    for (const w of w26) { const g = rectGap(q, w); if (g < CLEAR.wall - 1e-6) bad.push({ item: nm, to: '墙', gap: r2(g), need: CLEAR.wall }); }
  }
  return { rule: '《仓库防火安全管理规则》第十八条：货垛与墙 ≥ 0.5 m、与梁柱 ≥ 0.3 m', checked: items.length + RAW26.pallets.length + 1, bad };
}

/** 前端数字孪生用的静态布局 */
export function layoutJson() {
  return {
    units: 'm', note: '26栋1F 注塑（模型 1栋）、28栋1F 仓库（模型 2栋），11-18 起两栋结构都按装修公司实测图，功能间按 10-29 需求调查',
    buildings: [
      { id: '28栋', model: '2栋', use: '仓库（智能仓储）', ox: WH.ox, oy: WH.oy, w: SHELL28.w, d: SHELL28.d, open: OPEN28, cols: COLS28 },
      { id: '26栋', model: '1栋', use: '科孚注塑车间', ox: B26.ox, oy: B26.oy, w: SHELL26.w, d: SHELL26.d, open: OPEN26, cols: COLS26 },
    ],
    WH, B26, XS, YB, SHELL28, COLS28, SHELL26, COLS26, CLEAR, CLEAR_AUDIT: clearAudit(), EAST_AISLE_X1, LANE_X1, LINK_X, LINK28_X, YARD_GAP, LINK_WALK, YARD_WALL, YARD_WALL_REMOVED, LINK_RECTS, UNMANNED, WEST_ACR, RACK_SEGS, RACK_SEG_GEO, AX, SY, NY, LANE_OFF, LANE_HALF, SY_FROM, SY_X0, SOUTH_FROM, SEGY, LEV, BEAM_CLEAR, RACK_CX, RACK_SIDES, RACK_FROM, COLS_PER_SEG, SLOT_PITCH, SLOT_COUNT, SLOT_SKIP,
    INBOUND, STAND, IDLE, WORKSTATIONS, CHARGERS, AMR_QUEUE, AMR_LOOP, LINK_LOCK, DOORS, ROBOT_SPEC, SHIP, ACR_COUNT, AMR_COUNT, AMR_BAYS_SPARE, FG_POS, FG_LEVELS, FG_CROSS_LY, TRUCK, AMR_LANE,
    ROOMS28: ROOMS28.map((r) => ({ ...r, area: areaOf(r) })), FENCE28, VLIFTS, ROOMS26, WALL26, XDOOR26, XDOOR28, CARGO26, SEAL26, GOWN26, EXIT26, PART26, BAND26, LIFTFAST26, CEIL26, ZONES26, CHANGES26: PLANT26.changes,
    // 12-04 四个楼梯间首层（按实测图，见 STAIRS1F_LOCAL）：换成世界坐标
    STAIRS1F: STAIRS1F_LOCAL.map((s) => { const o = s.b === '26' ? B26 : WH; return { ...s, fx0: s.fx0 + o.ox, fx1: s.fx1 + o.ox, land1: s.land1 + o.ox, a: s.a.map((v) => v + o.oy), b2: s.b2.map((v) => v + o.oy),
      east: s.east?.map((v) => v + o.ox), room: s.room ? [s.room[0] + o.ox, s.room[1] + o.oy, s.room[2] + o.ox, s.room[3] + o.oy, s.room[4] + o.ox, s.room[5] + o.ox] : undefined }; }),
    SHELVES28, SHELF_TYPES, FLOOR_PALLETS28, ACR_RULE, CAT_ZONES, WH28_POINTS, DESKS28: WH28_DESKS,
    CHEM28: UNMANNED ? WH_UN.CHEM28 : null,   // 11-16 化学品间：rect / door / eyewash（洗眼器）；11-19g 起是楼外的化学品仓（outdoor、out = 外皮，28栋局部坐标）
    KIT28: UNMANNED ? WH_UN.KIT28 : [],       // 11-17 齐套区地面位（局部）：tote 料箱架 / cart 推车 / pallet 整托 / out26 去 26栋
    DOCK26: null,                             // 11-17 26栋垂直输送机东面的齐套箱 AMR 对接口（世界）；12-02 晚 26栋 垂直输送机拆掉，不画（常量留给仿真，KIT26.rate = 0 不会用到）
    RAW26,                                    // 11-17 26栋 注塑原料 / 中央供料区（建议，待注塑部确认；世界坐标，见上）
    // 12-03 晚 VLIFT26_LINK（垂直输送机接进洁净区的提升机 + 架高辊道）同晚撤掉：输送机改在货梯前通道装箱（VLIFTS 26栋 inSide 'E'）
    FIRE26,                                   // 12-03 26栋1F 原料暂存间（防火墙小间，丙类中间仓库；世界坐标，见上）
    CRANE26,                                  // 12-02 26栋 两排行车（电动单梁，示意；世界坐标，见上）
    ESD28: UNMANNED ? WH_UN.ESD28 : null,     // 11-17 电子仓防静电房（东北角）：rect / doors（南头一樘快速卷帘门）
    FORK28: UNMANNED ? WH_UN.FORK28 : null,
    LINK_CONV,                                // 11-21 连廊双层输送线（null = AMR 过连廊）
    PASS28: PASS,   // 11-19 26栋 成品托走 1F 室内连廊   // 11-18 叉车机器人通道：door = 成品仓东墙 AGV 门，spine = 原工作站车道那一条（成品仓 ↔ 货梯）
    cells: allCells(), labels: labels(),
  };
}
