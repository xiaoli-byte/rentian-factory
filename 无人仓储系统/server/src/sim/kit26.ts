/**
 * 11-17 去 26栋 2F / 3F 的齐套箱（仿真用的参数和齐套单发生器；搬运逻辑在 sim.engine.ts）。
 * 流程：2 号站（备料 / 齐套）装好齐套箱 → 仓储机器人送到空箱回流架（STAND，和空箱共用位置）→ AMR 回程带去 26栋 →
 * 走完车间一圈、出物流通道北头时停在垂直输送机东面的对接口（layout.ts DOCK26）放上辊道，上楼。
 * 楼上用完的空箱从同一个对接口下来（≈ 送上去的箱数），路过的 AMR 车上没有空箱就带走，下一圈给注塑机。
 * 需求按金蝶 KY 一年的生产领料（两班 16 小时）：平均每天约 24.4 张齐套单（P90 37），每单约 1.5 箱 → 平均约 2.3 箱 / 时；
 * P90 日按一行一箱算约 16.6 箱 / 时（最坏，37 单 / 天 → 每单约 7.2 箱）。
 * 齐套单由仓储管理（WMS）下：演示页 live.ts 按 KIT26 的速率下单；后端 WMS 没有接，不下单就没有齐套箱，仿真照旧。
 * 仿真对比时在 SimEngine.start 之前改 KIT26。
 */
export const KIT26_RATES = {
  off: { rate: 0, perOrder: 1 },
  avg: { rate: 2.3, perOrder: 1.5 },   // 平均日
  p90: { rate: 16.6, perOrder: 7.2 },  // P90 日、一行一箱（最坏）
};

export const KIT26 = {
  /** 齐套站（2 号站） */
  station: 2,
  /** 齐套箱 / 时（默认平均日，演示页看得到；0 = 不下齐套单）。12-02 晚 26栋 垂直输送机拆掉（楼上齐套箱改推车走货梯，不进仿真）→ 0；
   *  原来 KIT26_RATES.avg.rate */
  rate: 0,
  /** 每张齐套单平均几箱 */
  perOrder: KIT26_RATES.avg.perOrder,
  /** 一张单里一箱一箱装，相邻两箱装好的间隔（秒，假设） */
  packS: 60,
  /** AMR 行驶中最多带几箱：1 = 一趟一箱（带齐套箱就不带空箱、不取满箱，专跑一趟），2 = 空箱 + 齐套箱一起带（要海柔确认 A3-G）。
   *  在注塑机前换箱时先取满箱再放空箱，那一下另占一个位置（同原来的两个箱位），所以车上箱位 = amrTrays + 1 */
  amrTrays: 1,
  /** 齐套箱送上楼到用完、空箱从垂直输送机下来（秒，假设） */
  upLagS: 1800,
  /** 对接口（辊道台 + 输送机下行段）最多存几个楼上下来的空箱；满了楼上先存着 */
  dockCap: 4,
};

/** 11-17「一个AMR可以带3-4箱呢？」：一趟最多顺路取几个满箱（1 = 原来一趟一箱）。大于 1 时：取完一个满箱，
 *  如果还没装满，就领环线上前面最近一台有满箱的注塑机，顺路再取（给它放一个空箱）；到 28栋 一次放完，再按这个数带空箱回去。
 *  车上能带几箱 = max(这个数, KIT26.amrTrays)。仿真对比时在 SimEngine.start 之前改 */
export const AMR_BATCH = { totes: 1 };

/** 给齐套单发生器单独用的随机数（mulberry32）：小概率逐步抽样时比乘法溢出 2^53 的 LCG 可靠 */
export const kitRand = (seed: number) => () => {
  seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

/** 齐套单发生器：单按泊松到达（平均 rate / perOrder 单 / 时），每单 perOrder 箱（取整、按小数部分随机多一箱），
 *  一箱一箱按 packS 装好。step 返回这一步装好的箱数 */
export class KitFeed {
  /** 已下单、还没装好的箱数 */
  queue = 0;
  orders = 0;
  private packT = 0;
  constructor(private rand: () => number) {}
  step(dt: number): number {
    const k = KIT26, lam = k.rate > 0 ? k.rate / Math.max(1, k.perOrder) / 3600 : 0;
    if (lam > 0 && this.rand() < lam * dt) {
      const n = Math.max(1, Math.floor(k.perOrder) + (this.rand() < k.perOrder - Math.floor(k.perOrder) ? 1 : 0));
      this.queue += n; this.orders++;
    }
    this.packT -= dt;
    if (this.queue > 0 && this.packT <= 0) { this.queue--; this.packT = k.packS; return 1; }
    return 0;
  }
}
