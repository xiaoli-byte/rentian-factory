import { Injectable, Logger } from '@nestjs/common';
import { AMR_COUNT, SHIP, SLOT_COUNT, WORKSTATIONS, allCells, allSlots } from '../layout/layout';
import { PrismaService } from './prisma.service';
import { hashPassword } from './security';

/** 布局版本：layout.ts 改了箱位或注塑单元时加 1，已有数据库启动时按新布局重建箱位、注塑单元和示例库存 */
export const LAYOUT_VERSION = '2026-11-27k 28栋1F 原 ACR 充电区放回大件包材 PK10（63 托位）；此前 2026-11-27j 28栋1F 南侧通道西段收到 3.3 m、南边 1.6 m 做地牛道（26栋 成品托不再走仓储机器人南车道），大件包材中排南头加 PK11（57 托位）；此前 2026-11-27i 28栋1F 大件包材中排 PK03–05 东移 1.02 m（lx 12.72–13.92），工作站车道东移到 14.52 / 15.62 / 16.72（间距 1.1 m），叉车借最东车道叉贴墙东排；此前 2026-11-27h28栋1F 大件包材东排 PK06–09 挪到防静电房西墙边（lx 18.34–19.54，朝西；柱子在巷道里，北边 3 格叉车到不了，看效果用）；此前 2026-11-27g28栋1F 撤掉 27f 放在叉车通道南段西边的托盘货架 PK10（叉车过不去），那条并回叉车通道，大件包材回到 51 托位；此前 2026-11-27e 28栋1F 仓储机器人 3 个充电位挪到南头原 AMR 间西段（车头朝南贴南墙，北墙西段拆掉朝南侧通道敞开，东边护栏隔开去检修门的地牛道），叉车通道西边原充电区并回叉车通道，仓储机器人不再进叉车通道；此前 2026-11-27d 28栋1F 工作站操作区东扩到防静电房西墙（约 19.6 ㎡），大件包材东排北头单托格 PK10 撤掉（54 → 51 托位）；此前 2026-11-27a 电池仓并进南边通道东段（约 52 ㎡，门开西段对主通道），防静电房北墙人员门取消；此前 2026-11-21c 搬运 AMR 3 台加到 4 台（26栋 注塑机 21 台时 3 台偏紧），26栋 东南角充电位加到 4 个；此前：2026-11-21b 26栋注塑机 16 台加到 21 台（加未来增量 5 台，按 180T 留位），仍两排：东排 11、中排 10，机身到机身 ≥ 1.95 / 2.21 m（参考 260203 布置图的 1.8 m），东墙边功能区和三条 2 m 通道不动；此前：2026-11-21a 连廊改双层辊道输送线（中线 x 16.7、宽 0.8，上层满箱 26栋 → 28栋 接入库线西头，下层空箱 / 齐套箱回 26栋）：AMR 只在 26栋 里跑、北头对接台放满箱取空箱，充电位挪到 26栋 东南角（东侧通道东边 3 个），28栋 原 AMR 间不再进车；空箱回流按整条回流线算（18 / 低于 8 补）；此前：2026-11-19m 连廊加宽到 4.65 m（lx 12.67–17.32，门洞 12.87–17.12、4.25 m）：西边加地牛 / 人行道（地牛不再借 AMR 东车道），AMR 充电车位西移一格（12.11 / 10.96 / 9.81），预留车位取消；此前：2026-11-19l 28栋 R4 北段改回大件包材托盘货架（东排 24 托位），大件包材三排共 54 托位（西 12、中 18、东 24），叉车通道北段 lx 9.30–11.70，工作站车道退回原位，全仓 3,512 箱位；此前：2026-11-19k 28栋北中重排：大件包材两排夹着叉车通道北段（西移到 lx 9.66–12.06，西排 12 + 东排 18 = 30 托位）；工作站车道东移 0.362 m（3 台不变）；原大件包材货架和东边叉车巷道改回包材机器人货架 R4 北段两面；此前：2026-11-19j 28栋大件包材两排：贴防静电房西墙加一排托盘货架（30 托位，和北货架面对面，中间 0.7 m 叉车进不去，待定）；西边整托 / 大件包材区（12 托位）撤掉并进叉车通道；大件包材 54 托位，箱位不变；此前：2026-11-19h 28栋大件包材托盘货架北头加 2 个单托格（夹着 ly 38.07 柱子），18 → 24 托位，箱位不变；此前：2026-11-19g 28栋化学品间搬出楼外，改用楼东南角外、贴东院墙的现有小房（北间，净约 15.1 ㎡，原顶 4.6 m）作化学品仓，西墙 1.8 m 门洞装甲级防火门，洗眼器在门外；楼里原来那块并进大件包材区（叉车巷道北头打通到主通道）和电池仓通道，箱位不变；此前：2026-11-19f 28栋1F 大件包材北货架往西挪 0.64 m（lx 16.44–17.64），东边叉车巷道 1.76 → 2.4 m（量到防静电房西墙面），3 条工作站车道间距 1.2 → 1.17 m；托位、箱位不变。此前：2026-11-19e 28栋电子仓防静电房加一排：R5–R7 东移，R5–R6、R6–R7 巷道 1.25 → 1.18 m，R5 北段东面加回（房里四面货架），电子仓 672 → 896、全仓 3,288 → 3,512 箱位。此前：2026-11-19d 26栋1F：模仓、修模间往西收 1 m，物流通道 2.0 → 3.0 m，模具周转区跟着西移；中排日精 180T、第一台 130T 往南挪，货梯门前空出约 4 m；原料 / 中央供料区确认要留。此前：2026-11-19c 28栋1F：仓储机器人 3 个充电位挪到北主通道北边、成品仓东墙和叉车通道之间（车头朝西，从叉车通道南段进出），叉车通道（仍 2.4 m）和 3 条工作站车道东移 1.33 m，大件包材北货架改朝东、叉车走货架东边 1.81 m，化学品间西墙东移到 lx 16.6、南墙到 ly 37.9（约 15.1 ㎡），楼上空箱缓存架挪到主通道北边；东边三条机器人巷道 1.63 → 1.25 m，贴东墙加回 R7 西面，R5 北段撤掉，防静电房西墙不动，箱位 3,288；此前：2026-11-19b 26栋 成品托改走 1F 室内连廊（东车道 → 28栋 AMR 间 → 北墙检修门放宽到约 1.25 m → 南侧通道 → 成品仓），过的时候系统让开 AMR、仓储机器人、叉车；此前：2026-11-19a 28栋叉车通道放宽到 2.4 m（lx 9.17–11.57）、成品仓 AGV 门 2.4 m（往北让开柱子），3 台工作站和车道东移 0.7 m，备料区东头推车位、空箱缓存架挪位；仿真加成品待放行区（放行后叉车上架）；此前：2026-11-18o 28栋包材北段机器人货架（R3 东面、R4 两面，432 箱位）撤掉，改大件包材托盘货架一排 3 格 18 托位（叉车从北主通道西段进巷道），全仓 3,056 箱位；此前：2026-11-18n 28栋整托 / 大件包材区由 4 个落地托位改成 3 层托盘货架 2 格 12 托位（叉车机器人从叉车通道叉）；此前：2026-11-18m 28栋化学品间北移靠电池仓通道（L 形约 15.2 ㎡，门开北墙），包材北段 R3 东面、R4 两面退回 20 列（3,488 箱位）；备料区东边那个推车位挪到工作站一排东头；此前：2026-11-18l 28栋1F：工作站挪到备料区南边一排、朝北（撤掉包材北段第一条巷道两面货架腾出 3 条机器人车道，3,416 箱位）；成品仓隔墙往北到检验区南墙、托盘货架往北加长（114 托位），中间横通道、东墙 AGV 门；原工作站车道改叉车通道（成品仓 ↔ 货梯），原工作站操作区改整托 / 大件包材区；齐套区名字改回备料区；此前：2026-11-18k 28栋电池仓通道保留（防静电房回到约 101 ㎡、3,736 箱位），防静电房北墙开一樘人员门（R5–R6 巷道北口，申请进入、和机器人联锁）；此前：2026-11-18j 28栋电池仓通道东段并进电子仓防静电房（约 114 ㎡，房里三面货架北段到 33 列），电池仓门挪到南墙最西头；此前：2026-11-18i 28栋化学品间扩到约 15.5 ㎡（挪到包材北段货架北头、主通道南边，R3 东面、R4 两面北段收到 17 列）；此前：2026-11-18h 26栋中排注塑机掉头（射台朝西、出货口朝参观通道），AMR 只在参观通道停靠、物流通道单向回程；此前：2026-11-18g 26栋1F 按装修公司实测外壳重排、16 台改两排（东排 8、中排 8，台间通道约 2.2–2.6 m，离柱 ≥ 0.3 m），西墙边放模具周转区、不合格品区；28栋 化学品间挪到洗手间东南边、货梯门前留空到主通道（R4 东面北段收短，3,808 箱位）；此前：2026-11-18f 26栋注塑机按 16 台摆（现有 11、新增 5；未来增量、扩产新增撤掉），东排 12、西排 4，中排留作增量预留，模具周转区搬回车间；此前：2026-11-18e 成品待放行区挪到成品区南头、紧挨出货装卸区（2 托）；此前：2026-11-18d 成品仓隔墙撤掉改地面划线（按 ISO 13485，待合规人员答复）、加成品待放行区 3 托；此前：2026-11-18c 1 号工作站改包材拣选（不再出货码托，码托位撤掉）；此前：2026-11-18b 成品仓围成单独一间（成品只进托盘货架 108 托位，机器人货架原成品巷道改给包材）、退货区挪到成品仓南墙外；此前：2026-11-18a 28栋1F 按装修公司实测外壳（26.69 × 49.07、柱距 6.88）重排，货离墙 ≥ 0.5 m、离柱 ≥ 0.3 m：机器人货架 6 排 3,856 箱位（原 7 排 5,064）、成品托盘 114 托位（原 156）、防静电房围两条巷道；此前：2026-11-17k 连廊两条车道各走各的：回来的车在 28栋 南墙门里排队，只锁 AMR 间放箱取箱那一块；此前：2026-11-17j 28栋垂直输送机只到 2F；两个包装车间线尾加封箱机、码垛 / 缠膜区（码垛位 2、缠膜机 1）；此前：2026-11-17i 楼上空箱回流（28栋垂直输送机 1F 口双向，空箱放齐套区缓存架给 2 号站再用）；26栋 注塑原料 / 中央供料区（建议，待注塑部确认：南端楼梯和电房之间那一间）；此前：2026-11-17h 齐套区按金蝶一年领料重算：齐套料箱架加到 2 个；26栋 对接口改双向（楼上空箱下来交给 AMR）；此前：2026-11-17g 齐套区：备料 / 发料区改名齐套区、按去向划地面位（料箱架、推车、整托、去 26栋）；26栋垂直输送机东面加齐套箱 AMR 对接口；此前：2026-11-17f 电子仓防静电房挪到东北角：机器人货架北段最东一条巷道整条围起来（电池仓南边、隔着电池仓通道，不合成一间；南头一樘快速卷帘门，北墙挡住最北一列，电子仓 496 箱位）；原来南段那条巷道给包材，全仓 5,064 箱位；此前：2026-11-17e 电子仓单独做防静电房：机器人货架南段电子仓那条巷道整条围起来（隔断装在两边货架中缝、两头快速卷帘门），机器人照常进出；此前：2026-11-17d 连廊加宽到 lx 13.96–17.32、门洞 14.16–17.12，AMR 进出各一条车道；两栋之间的院墙整道拆除；此前：2026-11-17b 连廊按装修公司实测图：两栋西墙对齐（28栋原点 x -2 → 0），两头门洞改到 lx 14.16–15.91（28栋南墙现成窗洞），两院之间围墙挪到两栋正中，AMR 车位全在门洞西边（3 + 预留 1）；此前：2026-11-17a 品质反馈：28栋1F 补退货区（出货装卸区中间、中排托盘货架南头前，约 6 ㎡）和不合格品区（收货区北边贴楼梯间南墙，约 6 ㎡），地面红线划区；此前：2026-11-16d 品质反馈：26栋1F 加不合格品区（西侧装卸口旁），28栋货架电子区改名电子仓；此前：2026-11-16c 化学品间挪到洗手间正南边、成品货架北头（R3、R4 西面第 67 列往北拆掉；成品少 112 箱位、包材恢复 1,512）；此前：2026-11-16b 28栋东北角加化学品间（R6 东面、R7 第 67 列往北拆掉，包材少 112 箱位）；此前：2026-11-16a 26栋注塑机 13 台改 29 台三排（东排 13、中排 12、西排 4；设备清单 16 台＋未来增量 5 台＋扩产新增 8 台 180T），模具周转区挪进修模间；此前：2026-11-12f 搬运 AMR 5 台改 3 台（充电位 3 个，西头 2 个车位预留）；此前：2026-11-12e 货架南头空出来、南主通道往西打通到出货装卸区；两排托盘货架往北延长（156 托位）；机器人待命充电位挪到南边；此前：2026-11-12d 28栋南端重排：西南门里留出货装卸区（托盘货架 132 托位、备货位 6 托），AMR 直进直出、5 个充电位靠南墙；此前：2026-11-12c 整托区托盘靠北一排、南边留 2.3 m 叉车通道；此前：2026-11-12b 托盘货架巷道 2.05 m、搬整托换成海康 F4U-1000；此前：2026-11-12a 西南角改成成品托盘货架（西区机器人货架撤掉）；此前：2026-11-11e AGV 连廊改直（单车道 1.75 m）；此前：2026-11-11d 两栋电房恢复（28栋 AMR 排队充电收进南墙门洞那一间、入库输送线贴电房北墙、东边货架南头少 2 列）；此前：2026-11-11c 只留 3 台工作站、桌面连成一排；此前：2026-11-11b 工作站靠检验区墙、车道东边加 R4 北段一排单面货架；此前：2026-11-10e 无人 / 少人版按截图调整：检验区贴西墙、工作站紧挨检验区东边、北区加 R5 一排货架；此前：2026-11-10d 无人 / 少人版（layout.ts UNMANNED）：成品仓、包材仓改机器人货架，9 排 5,800 箱位，工作站 5 台；此前：2026-11-10c 按海柔真实车身（A42 / A3-G）重排停靠位、车道、南墙 AMR 区，货架南头少 1 列；28栋重排：ACR 7 排（两头单面）41 列、南主通道只留东边三条巷道；货架北头让开 ly 25 那排柱子、R4 西面柱边箱位照用（3,312 箱位）；包材仓 200 ㎡、检验区 50 ㎡';

const SKUS = [
  ['SK-A01', '示例 外壳上盖', 'PC/ABS 白', 60], ['SK-A02', '示例 外壳底座', 'PC/ABS 白', 50], ['SK-A03', '示例 导光罩', 'PC 透明', 120],
  ['SK-B01', '示例 按键帽', 'ABS 灰', 400], ['SK-B02', '示例 电池盖', 'ABS 白', 200], ['SK-B03', '示例 支架', 'PA66+GF', 150],
  ['SK-C01', '示例 面罩框', 'PC/ABS 黑', 40], ['SK-C02', '示例 灯板支架', 'PBT', 180], ['SK-C03', '示例 防滑垫', 'TPE', 300], ['SK-C04', '示例 卡扣', 'POM', 500],
] as const;

/**
 * 首次启动时初始化：用户、示例物料、注塑单元、箱位、设备、工作站，以及一批示例库存。
 * 物料和库存都标为「示例」，接入真实物料主数据和盘点数据后替换。
 * 已有数据库但布局版本不同（例如从 1栋/2栋 初稿换到 26栋/28栋 规划）：保留用户、物料、设备、设置、操作记录和告警，
 * 清掉箱位、周转箱、任务、出库单、产量计数，按新布局重新生成。
 */
const AMR_IDS = Array.from({ length: AMR_COUNT }, (_, i) => `AMR-${i + 1}`);

@Injectable()
export class SeedService {
  private log = new Logger('Seed');
  constructor(private db: PrismaService) {}

  async ensure() {
    if ((await this.db.user.count()) > 0) {
      const v = await this.db.setting.findUnique({ where: { key: 'layout.version' } });
      if (v?.value !== LAYOUT_VERSION) await this.rebuildLayout(v?.value ?? '1栋/2栋 布局初稿');
      await this.syncFleetRows();
      return false;
    }
    this.log.log('数据库为空，开始初始化……');
    const pw = (k: string) => process.env[k] || `init-${Math.random().toString(36).slice(2, 10)}`;
    const users = [
      { username: 'admin', displayName: '系统管理员', role: 'admin', pw: pw('SEED_ADMIN_PASSWORD') },
      { username: 'manager', displayName: '仓库主管', role: 'manager', pw: pw('SEED_MANAGER_PASSWORD') },
      { username: 'operator', displayName: '工作站操作员', role: 'operator', pw: pw('SEED_OPERATOR_PASSWORD') },
    ];
    for (const u of users) await this.db.user.create({ data: { username: u.username, displayName: u.displayName, role: u.role, passwordHash: hashPassword(u.pw) } });
    await this.db.sku.createMany({ data: SKUS.map(([code, name, spec, units]) => ({ code, name, spec, unitsPerTote: units, isExample: true })) });
    await this.db.station.createMany({ data: [1, 2, 3].map((id) => ({ id, name: `工作站 ${id}`, mode: 'auto' })) });
    await this.db.robot.createMany({
      data: [
        ...AMR_IDS.map((id) => ({ id, kind: 'AMR', model: '辊筒式搬运 AMR（示意，型号待定）' })),
        ...[1, 2, 3, 4, 5, 6].map((i) => ({ id: `ACR-${i}`, kind: 'ACR', model: '箱式仓储机器人 低机身（示意，型号待定）' })),
      ],
    });
    await this.db.setting.createMany({ data: [{ key: 'sim.autoOrders', value: '1' }, { key: 'sim.speed', value: process.env.SIM_SPEED || '1' }] });
    const n = await this.seedLayout();
    await this.syncFleetRows();
    await this.db.auditLog.create({ data: { user: '系统', action: '初始化', target: '数据库', detail: `箱位 ${n.slots}，周转箱 ${n.totes}（示例库存）` } });
    this.log.log(`初始化完成：箱位 ${n.slots}，周转箱 ${n.totes}，用户 ${users.length}`);
    if (!process.env.SEED_ADMIN_PASSWORD) this.log.warn('没有在 .env 里设置 SEED_*_PASSWORD，已生成随机初始密码；请在 .env 里设置后删除 data/wms.db 重新初始化');
    return true;
  }

  /** 工作站、搬运 AMR、叉车机器人的记录按布局补齐；工作站、AMR 多出来的记录删掉（台数减了以后不再给它们派任务、设备页也不再列） */
  private async syncFleetRows() {
    // 11-12 AMR 5 台改 3 台：AMR-4、AMR-5 的设备记录删掉（只有里程、运行时间这些统计，没有别的表引用）；以后台数加回来会自动补建
    await this.db.robot.deleteMany({ where: { kind: 'AMR', id: { notIn: AMR_IDS } } });
    for (const id of AMR_IDS) if (!(await this.db.robot.findUnique({ where: { id } }))) await this.db.robot.create({ data: { id, kind: 'AMR', model: '辊筒式搬运 AMR（示意，型号待定）' } });
    await this.db.station.deleteMany({ where: { id: { notIn: WORKSTATIONS.map((w) => w.id) } } });   // 11-11 工作站从 5 台减到 3 台：多出来的记录删掉，免得再给它们派任务
    for (const w of WORKSTATIONS) if (!(await this.db.station.findUnique({ where: { id: w.id } }))) await this.db.station.create({ data: { id: w.id, name: `工作站 ${w.id}`, mode: 'auto' } });
    if (SHIP && !(await this.db.robot.findUnique({ where: { id: 'AGV-1' } }))) await this.db.robot.create({ data: { id: 'AGV-1', kind: 'AGV', model: '海康 F4U-1000 叉车机器人（搬整托）' } });
    if (SHIP) await this.db.robot.updateMany({ where: { id: 'AGV-1' }, data: { model: '海康 F4U-1000 叉车机器人（搬整托）' } });   // 11-12 由海柔 K1200 换成海康叉车机器人
  }

  /** 布局换了：清掉和位置有关的数据，按新布局重建 */
  private async rebuildLayout(from: string) {
    this.log.warn(`布局版本 ${from} → ${LAYOUT_VERSION}：重建箱位、注塑单元和示例库存（用户、物料、设备、设置、操作记录保留）`);
    const db = this.db;
    await db.$transaction([
      db.pick.deleteMany(), db.orderLine.deleteMany(), db.outboundOrder.deleteMany(), db.task.deleteMany(), db.toteMove.deleteMany(),
      db.tote.deleteMany(), db.slot.deleteMany(), db.cell.deleteMany(), db.productionCount.deleteMany(),
      db.robot.updateMany({ data: { lastFault: null } }),
    ]);
    const n = await this.seedLayout();
    await db.auditLog.create({ data: { user: '系统', action: '布局更新', target: '数据库', detail: `${from} → ${LAYOUT_VERSION}；箱位 ${n.slots}，周转箱 ${n.totes}（示例库存），原任务、出库单、产量计数已清空` } });
    this.log.log(`布局重建完成：箱位 ${n.slots}，周转箱 ${n.totes}`);
  }

  /** 注塑单元、箱位和示例库存（约 66% 有箱），写入布局版本 */
  private async seedLayout() {
    let s = 20261029;
    const rand = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
    const cells = allCells();
    await this.db.cell.createMany({ data: cells.map((c, i) => ({ id: c.id, kind: c.kind, skuCode: SKUS[i % SKUS.length][0] })) });
    const slots = allSlots();
    if (slots.length !== SLOT_COUNT) throw new Error(`箱位数 ${slots.length} ≠ ${SLOT_COUNT}`);
    let n = 0;
    const code = () => `T${String(++n).padStart(6, '0')}`;
    const now = Date.now();
    const slotRows: any[] = [], toteRows: any[] = [];
    for (const sl of slots) {
      const occ = rand() < 0.66;
      let toteCode: string = null;
      if (occ) {
        // 示例库存按 ACR 分区放：A 区放 SK-A*、B 区 SK-B*、C 区 SK-C*（同 wms.service 的入库选位）
        const pool = SKUS.filter((k) => k[0].startsWith(`SK-${sl.zone}`)), sku = pool[Math.floor(rand() * pool.length)], units = sku[3];
        const partial = rand() < 0.15;
        const produced = new Date(now - rand() * 30 * 86400000);
        const cell = cells[Math.floor(rand() * cells.length)].id;
        toteCode = code();
        toteRows.push({
          code: toteCode, state: partial ? 'partial' : 'full', skuCode: sku[0], qty: partial ? Math.max(1, Math.round(units * (0.2 + rand() * 0.6))) : units,
          batch: `${cell}-${produced.toISOString().slice(0, 10).replace(/-/g, '')}`, machine: cell, producedAt: produced, locType: 'slot', locRef: sl.code,
        });
      }
      slotRows.push({ code: sl.code, rack: sl.rack, side: sl.side, col: sl.col, level: sl.level, aisle: sl.aisle, x: sl.x, y: sl.y, h: sl.h, status: occ ? 'occupied' : 'empty', toteCode });
    }
    // 产线和周转中的空箱：每台机装箱位 1 个、缓存位 1 个空箱；AMR 各带 1 个；空箱回流架 5 个
    for (const c of cells) {
      toteRows.push({ code: code(), state: 'filling', locType: 'cell', locRef: `${c.id}:box` });
      toteRows.push({ code: code(), state: 'empty', locType: 'cell', locRef: `${c.id}:buf0` });
    }
    for (const id of AMR_IDS) toteRows.push({ code: code(), state: 'empty', locType: 'amr', locRef: `${id}:0` });
    for (let i = 0; i < 5; i++) toteRows.push({ code: code(), state: 'empty', locType: 'stand', locRef: null });
    for (let i = 0; i < toteRows.length; i += 500) await this.db.tote.createMany({ data: toteRows.slice(i, i + 500) });
    for (let i = 0; i < slotRows.length; i += 500) await this.db.slot.createMany({ data: slotRows.slice(i, i + 500) });
    await this.db.setting.upsert({ where: { key: 'layout.version' }, update: { value: LAYOUT_VERSION }, create: { key: 'layout.version', value: LAYOUT_VERSION } });
    return { slots: slotRows.length, totes: toteRows.length };
  }
}
