# 稔田厂区 1F 自动化料箱仓储 + AGV/AMR 调研（资料汇编）

- 编制日期：2026-10-16（所有网页访问日期均为 2026-10-16）
- 对象：开颜集团稔田厂区，3 层既有厂房首层，约 27 m × 50 m，柱网 9 m × ~7.1 m，梁下净高估计 ~4 m（**未实测**），地坪为落地板（slab-on-grade）。存储注塑成品（600×400 mm 塑料周转箱），可能兼存原料树脂、包材；隔壁注塑车间约 10 m，拟建有顶 AGV 连廊；发货走装卸门。
- 用途：方案比选前的事实底稿。**不是报价，也不是设计结论。**

## 0. 使用说明（必读）

1. **可信度分级**
   - high：厂家官网产品页或规格书，或标准条文原文（含可信转载）。
   - medium：行业媒体、经销商或平台页面，或官方公告但代表性有限。
   - low：营销文、博客，或只读到搜索摘要。
2. **「snippet only」**：只读到搜索引擎摘要，没能打开原页面核对。
3. **「派生」**：只对已引用的数字做算术，例如加减或乘 2；算式写在备注里，不是来源数字。除此之外，本文件没有自行估算任何数。
4. **NOT FOUND — needs quote**：公开渠道没有找到可靠数值，需要向厂家询价或索取规格书。
5. **价格**：本文件没有一家主流厂商（海柔、极智嘉、快仓、海康）公开的设备单价。现有价格只有三类：
   - 一份政府采购中标明细，是教学实训项目，品牌为非主流厂商；
   - 招股书口径的混合均价（二手转述）；
   - 营销文摘要。

   详见第 7 节。**不得把这些数当作本项目的预算或报价。**
6. **调研受限**
   - 本轮网页搜索额度已用完。
   - hairobotics.com（国际站）、qviro.com、syscom.mx、businesswire、directindustry 的 PDF 页面无法访问。
   - 中文招投标网站检索效果差。
   - 第 9 节列出了没有覆盖到的内容。

---

## 1. 结论摘要（基于下列来源；最终需厂家现场勘测确认）

**1）净高约束（派生，需消防设计确认）**

- GB 50084-2017 表 7.1.8：标准覆盖面积喷头的溅水盘与保护对象（储物顶面）最小垂直距离为 **450 mm**；早期抑制快速响应（ESFR）和特殊应用喷头为 **900 mm**。
- 7.1.6 条：喷头溅水盘与顶板距离为 75–150 mm；在梁底下方的平面上布置时，与顶板距离不应大于 300 mm。
- 因此，梁下净高约 4 m 时，**储物顶面大致只能到「喷头溅水盘标高 − 0.45 m」**。例如溅水盘在 3.9 m 时，储物顶面不超过 3.45 m；这是算术示意，喷淋管、灯具、风管还会再占用空间。
- 机器人本体若高于货架顶层，本体也必须在这个包络以内。

**2）主流机型的本体高度与净高的冲突**

| 机型 | 机身/设备高度 | 与 ~4 m 净高的关系 |
|---|---|---|
| 海康 CTU F0-50DCH | 4565 mm | 超出 |
| 极智嘉 RS8-DA | 4700 mm | 超出 |
| 极智嘉 PopPick 工作站 | 4.2 m | 超出 |
| 海柔 A42 | 标准取放高度 0.4–6 m；官网称机身高度可定制，但没给数值 | 需厂家确认 |
| 海柔 A3-G | 3930 mm，取箱 330–3600 mm | 已贴近 4 m 上限 |

**3）与 ~4 m 净高相对匹配的系统类型（按资料充分程度排序）**

- **(a) 货架到人（潜伏顶升 AMR + 低货架）**
  - 机型：极智嘉 P 系列。
  - 货架：标准货架最高 2.8 m；PopPick 货架 3.6–3.8 m，但 PopPick 工作站高 4.2 m，需核实低矮版本。
  - 机器人：机身高 195–275 mm，与净高无冲突。
  - 地面要求：平整度 2 m² 内高差 8 mm，台阶 2 mm，缝宽 5 mm。
  - 最大爬坡：2.5°（4.4%）。
  - 缺点：存储密度最低。
- **(b) 箱式仓储机器人 ACR，选低机身版本**
  - 机型：海柔 A3-G（机身 3930 mm，取箱 330–3600 mm，巷道 1000 mm，地面 ±3 mm/2.25 m²）。
  - 或者把 A42 定制为低机身。
  - 需厂家确认 4 m 以下可用的最高取箱层。
- **(c) 挂轨/爬架式料箱机器人**
  - 机型：快仓 QuickBin Ultra A5，机器人高度 3000–12000 mm（可从 3 m 起），通道 860 mm。
  - 同类：海柔闪攀 HaiClimber（货架间距可缩至 0.85 m）、极智嘉 RS Air / RS Hyper。
  - 这类机器人挂在货架上，理论上不需要高于货架的桅杆，**最可能把 4 m 净高用到极限**。但最低货架高度、最小净高的公开数据都缺失，需询价确认。
- **(d) AutoStore 等立方体存储**
  - 只找到地面平整的定性要求，没有找到最低层高或密度数值。

**4）消防**

- 塑料制品和塑料周转箱属于「可燃固体」，即**丙类 2 项**（GB 50016 表 3.1.3）。
- 多层丙 2 项仓库（一、二级耐火）：每个防火分区 **1200 m²**，每座 **4800 m²**（表 3.3.2）。设置自动灭火系统时可增加 1.0 倍（3.3.3 条）。
- 本层约 1350 m²（派生：27 × 50），**超过 1200 m²，不足 2400 m²**。因此需要设喷淋，或者分区。
- 厂房内的中间仓库：要用**防火墙和 ≥1.50 h 的不燃楼板**与其他部位分隔（3.3.6 条）。
- GB 50084 附录 A/B：PP、PE、ABS、PC、PS 都属于 **A 组塑料**，对应**仓库危险级 Ⅲ 级**。
  - 表 5.0.4-3：Ⅲ 级货架储存，最大净空 4.5 m、储物高度 1.5–3.0 m 时，喷水强度 **12.0 L/(min·m²)**，作用面积 200 m²，持续 2 h，不需货架内置喷头。
  - 粉末、颗粒、压片状的 A 组塑料（树脂粒料）列在附录 B 的 B 组清单之后，可能按 Ⅱ 级处理，需消防设计确认。
- AGV 充电区的专门规定：**没有找到**。

**5）主要缺口**

- 所有主流厂商的设备单价和项目价：NOT FOUND — needs quote。
- 低净高版本的机身高度。
- 连廊坡度能力（只有极智嘉 P 系列给出 2.5°）。
- 存储密度（箱/m²）的可比口径。
- GB 55037-2022 原文。
- AGV 充电区的消防条文。
- 《仓库防火安全管理规则》的间距条款（页面证书错误，未读到）。

---

## 2. 料箱/货到人机器人系统（逐厂商）

### 2.1 海柔创新 HAI ROBOTICS（库宝 HaiPick / 闪攀 HaiClimber）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| HaiPick A42（多层料箱机器人） | 取放高度 | 0.4–6 | m | https://www.hairobotics.cn/products/haipick-a42 | date unknown | high | E6S 钩爪货叉 0.4–6 m；E4S 抱叉 |
| HaiPick A42 | 背篓数 | 6+1 | 箱 | 同上 | date unknown | high | |
| HaiPick A42 | 行走速度 | ≤1.8 | m/s | 同上 | date unknown | high | |
| HaiPick A42 | 续航 | ≥6.5 | h | 同上 | date unknown | high | 页面没给充电时间 |
| HaiPick A42 | 网络 | 5 GHz Wi-Fi（支持漫游） | — | 同上 | date unknown | high | |
| HaiPick A42 | 导航 | 二维码，可选 SLAM 激光 | — | 同上 | date unknown | high | |
| HaiPick A42 | 机身高度 | 可定制（无数值） | — | 同上 | date unknown | high | **低净高关键参数缺失 → NOT FOUND — needs quote** |
| HaiPick A42 | 多深位 | E4S 双深位，巷道面积约减少 50%；E6S 页面写最深 3 深，另一处写 5 深 | — | 同上 | date unknown | high | 页面自相矛盾 |
| HaiPick A42 | 取放高度（第三方） | 400–5200 | mm | https://qviro.com/product/hai-robotics/haipick-a42/specifications | date unknown | low | snippet only（qviro 无法访问）；与官网 0.4–6 m 不一致 |
| HaiPick A42-G（二手挂牌） | 外形 / 自重 / 最大举升 / 载重 | 1600×1000×5300 / 390 / 4870 / 50 | mm / kg / mm / kg | https://www.machineseeker.ie/hai+robotics-haipick+a42-g/i-22033598 | date unknown | low | snippet only；轴向未标明 |
| HaiPick A42T（伸缩升降料箱机器人） | 取放高度 | 0.35–12 | m | https://www.hairobotics.cn/products/haipick-a42t | date unknown | high | 页面图注另写 0.35–10 m |
| HaiPick A42T | 背篓数 | 8+1（1–8 层可配） | 箱 | 同上 | date unknown | high | |
| HaiPick A42T | 行走速度 | ≤1.5 | m/s | 同上 | date unknown | high | |
| HaiPick A42T | 续航 | ≥6.5 | h | 同上 | date unknown | high | 图注另写 ≥6 h |
| HaiPick A42T | 存储密度（E2 钩爪） | 50+ | 箱/m² | 同上 | date unknown | high（厂商宣称） | 支持 3 深位和背靠背货架，背靠背间距 0，箱间距 40 mm；**没说明对应货架高度**，与 4 m 净高不可直接比 |
| HaiPick A42T | 低净空通过 | 可穿越低矮门洞、低梁 | — | 同上 | date unknown | high | 定性描述，无数值 |
| HaiPick A42T | 网络 | 5 GHz Wi-Fi 漫游；5G 或 Wi-Fi+5G 可选 | — | 同上 | date unknown | high | |
| HaiPick A42T（2020 Modex） | 取放高度 | 0.25–6.5 | m | https://2020.modexshow.com/attendees/innovation-award.aspx?id=857 | 2020 | low | snippet only；旧款 |
| HaiPick A3-M（托举式） | 机身 L×W×H | 1520×700×1985 | mm | https://www.hairobotics.cn/products/haipick-a3 | date unknown | high | 适配箱 185–300×265–370 mm，**放不下 600×400 箱** |
| HaiPick A3-M | 取箱高度 / 巷道 / 单箱载重 / 总载重 | 465–2885 / 800 / 30 / 60 | mm / mm / kg / kg | 同上 | date unknown | high | |
| **HaiPick A3-G** | 机身 L×W×H | 1650×900×**3930** | mm | 同上 | date unknown | high | **与 ~4 m 净高最接近的公开 ACR 机型** |
| HaiPick A3-G | 取箱高度 | 330–3600 | mm | 同上 | date unknown | high | |
| HaiPick A3-G | 适配容器 | 非对接边 360–600 × 对接边 360–500 × 高 50–600 | mm | 同上 | date unknown | high | 可放 600×400 箱 |
| HaiPick A3-G | 单箱 / 整机载重 | 50 / 250 | kg | 同上 | date unknown | high | |
| HaiPick A3-G | 巷道宽度 | 1000 | mm | 同上 | date unknown | high | 回转直径 1650 mm |
| HaiPick A3-G | 地面平整度 | ±3 | mm / 2.25 m² | 同上 | date unknown | high | |
| HaiPick A3-G | 速度 / 自重 | 1.57 / 580 | m/s / kg | 同上 | date unknown | high | |
| HaiPick A3 系列 | 充电 | 满充 ≤1 h；快充 ≤32 min | — | 同上 | date unknown | high | 满充续航 ≥6.5 h，快充后 ≥4.0 h（A3-M/G） |
| HaiPick A3 系列 | 网络 / 导航 | 5 GHz 802.11n / 二维码 + 惯导 | — | 同上 | date unknown | high | 页面另写举升行程 0.33–4 m |
| HaiPick A3S-G | 机身 / 取箱高度 / 巷道 / 平整度 | 1210×650×2800 / 200–1830 / 850 / ±4 mm/2.25 m² | mm | https://www.hairobotics.cn/products/haipick-a3s | date unknown | high | 只适配积压框（stacking frame），载重 50 kg，SLAM + 二维码 |
| 闪攀 HaiClimber | 地面速度 / 爬升速度 | ≤4 / ≤1 | m/s | https://www.hairobotics.cn/robots/haiclimber | date unknown | high | 单系统最多 3000 台；没有货架高度、巷道数值 |
| 闪攀系统 | 吞吐 | 4000 箱/h（每 1000 m²） | 箱/h | https://www.tmtpost.com/7498237.html | 2025-03-18 | medium | 钛媒体独家报道 |
| 闪攀系统 | 货架间距 / 货架高度 / 库位 | 0.85 m / ≤12 m / 3 万库位每 1000 m² | — | 同上 | 2025-03-18 | medium | **没给最低货架高度** |
| 闪攀系统（客户案例） | 出库 / 入库 | 420 / 180 | 箱/h | https://www.hairobotics.cn/ | date unknown | high（厂商案例） | 单一客户项目数据，不是单机额定值 |
| HaiStation | 一对一高效工作站 / HaiPort 工作站 | ≤600 / ≤600 | 箱/h | https://www.hairobotics.cn/products/haistation | date unknown | high | HaiPort：8 箱上料 3 s、卸料 5 s；占地无数值 |
| HaiCharger | 充电时间 | 42 Ah 电池满充约 1 h；快充 32 min | — | https://www.hairobotics.cn/products/haicharger | date unknown | high | 功率、电压、占地均未给 |
| HaiPick K50（潜伏顶升） | 直线速度 | ≤4 | m/s | https://www.hairobotics.cn/products/haipick-k50 | date unknown | high | 钛锂电池 1 万次循环；载重、尺寸、爬坡均未给 |
| 系统级 | 存储高度覆盖 | 0.2–12 | m | https://www.hairobotics.cn/ | date unknown | high | 部署：2000 m² 仓库 7 天部署、约 1 个月上线（不含接口） |
| 每台/每工作站/项目价格 | — | **NOT FOUND — needs quote** | — | — | — | — | 见第 7 节 |

### 2.2 极智嘉 Geek+（货架到人 P 系列 / PopPick / RoboShuttle）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| P500R | 机身 / 自重 / 载重 / 顶升高度 | 950×702×275 / 144 / 600 / 60 | mm / kg / kg / mm | https://www.geekplus.com/hubfs/P-series-2.pdf | date unknown | high | 规格书 PDF；回转直径 950 mm；货架底高 300 mm |
| P800R | 机身 / 自重 / 载重 / 顶升高度 | 1095×830×195（PopPick 加厚版 275） / 142 / 1000 / 55 | mm / kg / kg / mm | 同上 | date unknown | high | 回转直径 1095 mm；标准货架 1220×1020 mm；货架底高 215 mm |
| P1200R | 机身 / 自重 / 载重 / 顶升高度 | 1325×1020×275 / 288 / 1200 / 60 | mm / kg / kg / mm | 同上 | date unknown | high | 回转直径 1325 mm |
| P 系列 | 速度（空载/满载） | P500R 2/1.5；P800R 2.3/2；P1200R 2.6/2.2 | m/s | 同上 | date unknown | high | 停止精度 ±10 mm、±1° |
| P 系列 | **地面要求** | 平整度：2 m² 内高差 8 mm；台阶 2 mm；缝宽 5 mm | mm | 同上 | date unknown | high | |
| P 系列 | 充电 | 充 10 min 可工作 1.5–2 h；车桩比 1:8–1:10（P1200R 1:6–1:8），另加 1 个备用桩 | — | 同上 | date unknown | high | 电池 51.1–51.8 V，27.9–40.3 Ah |
| P 系列 | **最大爬坡** | 2.5°（4.4%） | ° | https://www.geekplus.com/shelf-to-person-picking-0 | date unknown | high | **对楼间连廊坡道有参考价值** |
| P 系列 | 导航 | 惯导 + 二维码 | — | https://www.geekplus.com/hubfs/P-series-2.pdf | date unknown | high | |
| P 系列（另一官网页） | 载重 600 kg / 满载 2 m/s / 自重 170 kg（四个型号相同） | — | — | https://www.geekplus.com/technology-detail-page/p-series | date unknown | low（页面模板疑似错误） | 与规格书冲突，以规格书为准 |
| 货架到人 | 货架最高 | 标准 ≤2.8；PopPick ≤3.8 | m | https://geekplus.com/shelf-to-person-picking | date unknown | high | PopPick 工作站缓存 3 箱；PopPick Lite 2 人 2 h 安装 |
| PopPick | 工作站效率 | 650 | 箱/h/站 | https://www.newequipment.com/home/product/55112435/72521-geeks-next-generation-system-poppick-goods-to-person-picking-system | 2023-02-16 | medium | 双臂；单次取还 2 s |
| PopPick | 货架尺寸 / 每架箱数 | 1.3×1.2×3.6 m / 60 | — | 同上 | 2023-02-16 | medium | 派生：60 ÷ (1.3×1.2) ≈ 38 箱/m²（只算货架投影，不含通道与工作站） |
| PopPick | 料箱尺寸 / 单箱载重 | 600×400×340 / 20 | mm / kg | 同上 | 2023-02-16 | medium | 与本项目 600×400 箱一致 |
| PopPick | 工作站外形 L×W×H | 4.5×1.6×**4.2** | m | 同上 | 2023-02-16 | medium | **工作站高 4.2 m，超过 ~4 m 净高 → 需确认低矮版本** |
| PopPick | 取箱高度范围 | 450 mm–3.6 m | — | 同上 | 2023-02-16 | medium | X 轴 1.5 m/s，Z 轴 3 m/s，精度 ±1 mm |
| PopPick | 平均效率 | 500–600 | 箱/h | https://mhlnews.com/new-products/article/21246115/autonomous-mobile-robot | date unknown | low | snippet only |
| PopPick | 箱间距 / 工作站送箱 | 2 cm / 6.5 s 每箱 | — | https://www.geekplus.com/shelf-to-person-picking-0 | date unknown | high（厂商宣称） | 密度 3–5 倍（定性） |
| RS8-DA | 最大举升 / 外形 / 自重 | 7935 mm / 1800×1000×**4700** mm / 900 kg | — | https://www.geekplus.com/robot/rs-robot | date unknown | high | **机身 4.7 m，不适用于 4 m 净高** |
| RS11-DA | 最大举升 / 外形 / 自重 | 10765 mm / 1800×1000×6200 mm / 970 kg | — | 同上 | date unknown | high | 不适用 |
| RS 系列 | 载重 | 40 | kg | 同上 | date unknown | high | 速度：RS8 满载 1.5 / 空载 1.8 m/s |
| RS Air（挂轨） | 最小巷道 / 外形 / 速度 | 1015 mm / 1400×870×（定制） mm / 4 m/s | — | 同上 | date unknown | high | 高度定制，**低净高可行性需询价** |
| P40（RS 配套搬运） | 外形 / 载重 / 速度 / 顶升高度 | 650×450×386 mm / 40 kg / 3.5 m/s / 440 mm | — | 同上 | date unknown | high | 可作料箱搬运 AMR 参考 |
| RoboShuttle | 支持料箱尺寸 | 600×400、400×300 | mm | https://www.geekplus.com/roboshuttle | date unknown | high | 货架高度选项 5 / 8 / 11 m；部署 1–3 个月 |
| RS5（双深位） | 巷道 / 货架高 / 最低取箱 / 一次携带 | 1 m / 5 m / 215 mm / 5 箱 | — | https://www.logisticsmatters.co.uk/?p=953 | date unknown | low | snippet only |
| RS Hyper（爬架） | 爬升速度 | ≤1.5 | m/s | https://www.robotics247.com/article/geekplus-unveils-roboshuttle-hyper-tote-to-person-climbing-amr | 2026-08-13 | medium | 只锁 2 列货架 |
| RS Hyper | 吞吐 | 6000 箱/h（每 1000 m²）；Max 工作站双点位 >800 箱/h | — | 同上 | 2026-08-13 | medium | 货架高度、巷道、价格都没给 |
| 每台/工作站/项目价格 | — | **NOT FOUND — needs quote** | — | — | — | — | 招股书分产品单价未检索到 |

### 2.3 快仓 Quicktron（QuickBin / QuickBin Ultra）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| C56A(S)-BD1/BS1 | 载重 / 举升高度 / 背篓 | 50 / 7000 / 1–6 | kg / mm / 箱 | https://www.quicktron.com.cn/zh_CN/products/c-series | date unknown | high | 抱夹式；适配箱 300–650×210–440(或 200–500)×150–400 mm |
| C56A(S)-BV1/BX1 | 载重 / 举升高度 | 30 / 7000 | kg / mm | 同上 | date unknown | high | 吸盘式 |
| C56A(S)-*2 | 举升高度 / 背篓 | 12000 / 1–10 | mm / 箱 | 同上 | date unknown | high | |
| C56A(S) 全系 | 空载速度 / 续航 / 定位 / 导航 | 1.8 m/s / 6–8 h / ±10 mm / 二维码 | — | 同上 | date unknown | high | 页面没有机身尺寸、巷道、地面要求 |
| QuickBin Ultra A5（挂架机器人） | 外形 | 1884×831×（3000–12000） | mm | https://www.quicktron.com.cn/zh_CN/landing/quick-bin-ultra | date unknown | high | **高度可从 3 m 起，低净高候选** |
| QuickBin Ultra | 通道宽 | 860 | mm | 同上 | date unknown | high | 每通道 2–3 根轨道 |
| QuickBin Ultra | 最低取箱高度 | 390 | mm | 同上 | date unknown | high | |
| QuickBin Ultra | 料箱 | ≤850×650×400；侧向间距 ≥30，前后 0 | mm | 同上 | date unknown | high | |
| QuickBin Ultra | A5 行走/升降速度；A5 取放效率 | ≤3 m/s；200 次/h | — | 同上 | date unknown | high | |
| M5E（料箱搬运 AMR） | 外形 / 速度 / 效率 | 683×460×1150 mm / ≤4.5 m/s / 40–45 箱/h | — | 同上 | date unknown | high | 续航 ≤12 h，充电 ≤1.5 h |
| M5E / M5F | 载重 / 顶升高度 / 续航 | 50 kg、30 kg / 890 mm / 12 h、11 h | — | https://www.quicktron.com.cn/zh_CN/products/m-series | date unknown | high | 二维码 + 惯导 |
| M5E | 一次搬运 2 箱 | 2 | 箱 | https://industrialmachinerydigest.com/robotics-automation/assembly/quicktron-robotics-debuts-quickbin-ultra-and-quickcube-solutions-to-us-audience-at-modex-2026 | 2026 | low | snippet only |
| QuickBin | 单工作站出库 | 600 | 箱/h | 同上 | 2026 | low | snippet only |
| QuickBin 方案 | 存储量提升 / 回本周期 | 75% / 1–2 年 | — | https://www.quicktron.com.cn/zh_CN/solutions/quick-bin | date unknown | low（厂商营销） | |
| 价格 | — | **NOT FOUND — needs quote** | — | — | — | — | |

### 2.4 海康机器人 HIKROBOT（CTU 料箱机器人）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| F0-50DC | 取箱高度 / 巷道 / 外形 | 280–2087 / 1000 / 1730×850×2600 | mm | https://www.oskon.com.tr/en/mobile-robot/ctu | date unknown | medium | 经销商页面；5 箱，额定 250 kg，1.5 m/s |
| F0-50DCH | 取箱高度 / 巷道 / 外形 | 270–4000 / 1100 / 1730×950×**4565** | mm | 同上 | date unknown | medium | **机身 4565 mm，超过 ~4 m 净高**；7 箱，720 kg，1.8 m/s |
| F0-50DCH(D)/(A) | 取箱高度 / 巷道 | 300–4000 / 1100 | mm | 同上 | date unknown | medium | (A) 适配箱 450–620×200–450 mm |
| F0-50DCW | 取箱高度 / 巷道 | 300–4170 / 1270 | mm | 同上 | date unknown | medium | 大箱 630–800×550–600 mm |
| CTU 全系 | 升降速度 / 定位 / 充电 / 续航 | 500 mm/s / ±10 mm、±1° / ≤2 h / 6–8 h | — | 同上 | date unknown | medium | 无地面平整度数据 |
| F0-50SC（单箱） | 外形 / 载重 / 举升 / 最小巷道 | 945×680×2050 / 50 kg / 340–1450 / 900 | mm | https://prostech.vn/wp-content/uploads/2022/04/Carton-robots-TDS.pdf | PDF 创建于 2022-04-29 | medium | 海康 TDS（经销商托管）；回转直径 1065 mm；适配箱 (400–600)×400×(140–340) mm |
| F0-50DCSH | 外形 / 载重 / 举升 / 最小巷道 | 1730×950×4565 / 30×7 或 50×5 kg / 270–4000 / 1100 | mm | 同上 | 2022-04-29 | medium | 回转直径 1850 mm；1.5 m/s；续航 6–8 h；导航二维码/SLAM |
| 多箱料箱机器人 | 取货高度 | 最高 10 | m | https://news.pedaily.cn/20230529/59068.shtml | 2023-05-29 | low | snippet only |
| 官网 CTU 系列 | TP1 单箱 / TP5 多箱 / TP6 高密 / TP8 分拣站 | 仅系列名称 | — | https://www.hikrobotics.com/cn/mobilerobot/CTU | date unknown | high | 官网没有数值 |
| 价格 | — | **NOT FOUND — needs quote** | — | — | — | — | 混合均价见第 7 节 |

### 2.5 木蚁 Mushiny / AutoStore / 四向穿梭车（miniload）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 木蚁 Shuttle AMR Z50-S / Z50-SF | 全部规格 | **NOT FOUND** | — | https://www.mushiny.com/Shuttle-AMR.html | date unknown | high | 页面只写适用于小间距、低净空；另有 4-Way Shuttle 和 MIX Pro 页面，未取到数值 |
| AutoStore | 地面平整、水平度 | 只有定性要求（「flat, level, stable」） | — | https://www.swisslog.com/en-us/case-studies-and-resources/blog/autostore-system-flooring | 2024-10-01 | medium | 集成商博客；**最低层高、密度、价格都 NOT FOUND** |
| AutoStore | 每箱最大重量 / 16 层 × 30 kg 的地面荷载示例 | 30 kg / 2000 kg/m² | — | 搜索摘要（AutoStore FAQ） | date unknown | low | snippet only |
| 低净高四向穿梭车方案 | ZS Robotics 5.5 m 低层高方案 | 5.5 | m | https://kyodonewsprwire.jp/release/202609025154 | 2026-09 | low | snippet only；对象是日本仓库，**仍高于本项目的 4 m** |

### 2.6 低净高适配速查（只摘录上文已引用的数值）

| 机型 | 机身/设备高度 | 最高取箱/货架 | 巷道/通道 | 600×400 箱 | 来源 |
|---|---|---|---|---|---|
| 极智嘉 P 系列 + 货架 | 机器人 195–275 mm | 货架 ≤2.8 m（标准） | 回转直径 950–1325 mm | 是（货架隔层） | §2.2 |
| 极智嘉 PopPick | 工作站 4.2 m | 3.6 m | — | 是 | §2.2 |
| 海柔 A3-G | 3930 mm | 3600 mm | 1000 mm | 是 | §2.1 |
| 海柔 A42 | 可定制（无数值） | 标准 6 m | — | 是 | §2.1 |
| 快仓 QuickBin Ultra A5 | 3000–12000 mm | 最低取箱 390 mm | 860 mm | 是（≤850×650） | §2.3 |
| 海康 F0-50DC | 2600 mm | 2087 mm | 1000 mm | 是（≤620×450） | §2.4 |
| 海康 F0-50DCH | 4565 mm | 4000 mm | 1100 mm | 是 | §2.4 |
| 极智嘉 RS8-DA | 4700 mm | 7935 mm | — | 是 | §2.2 |

---

## 3. 楼间转运 AMR（注塑车间 → 连廊 → 仓库）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 快仓 M5E（料箱搬运） | 载重 / 速度 / 续航 / 充电 | 50 kg / ≤4.5 m/s / 12 h / ≤1.5 h | — | https://www.quicktron.com.cn/zh_CN/landing/quick-bin-ultra | date unknown | high | 外形 683×460×1150 mm；爬坡未给 |
| 极智嘉 P40（料箱搬运） | 载重 / 速度 / 外形 | 40 kg / 3.5 m/s / 650×450×386 mm | — | https://www.geekplus.com/robot/rs-robot | date unknown | high | 爬坡未给 |
| 极智嘉 P800R（潜伏顶升，可顶料车/货架） | 载重 / 速度 / 爬坡 | 1000 kg / 2.3 空载、2 满载 m/s / 2.5° | — | https://www.geekplus.com/hubfs/P-series-2.pdf ；https://www.geekplus.com/shelf-to-person-picking-0 | date unknown | high | 二维码导航，楼间连廊要铺码 |
| 快仓 M100 / M150（潜伏） | 载重 / 速度 / 续航 | 1000、1500 kg / 1.5 m/s / 7.5 h | — | https://www.quicktron.com.cn/zh_CN/products/m-series | date unknown | high | 二维码导航 |
| 快仓 H80 / H200（潜伏） | 载重 / 速度 / 续航 | 800、2000 kg / 1.5、1.2 m/s / >8 h | — | 同上 | date unknown | high | H200 可选 SLAM |
| 海柔 K50（潜伏顶升） | 速度 | ≤4 | m/s | https://www.hairobotics.cn/products/haipick-k50 | date unknown | high | 载重、坡度未给 |
| 海康 Q3-600 系列（潜伏） | 载重 / 顶升 / 速度 / 续航 / 充电 | 600 kg / 60 mm / 2 空载、1.8 满载 m/s / 6–8 h / ≤1.5 h | — | https://www.syscom.mx/products/208347 | date unknown | low | snippet only（页面 403）；坡度无数值 |
| 海康 潜伏系列 | 举升 / 底盘（可装辊筒） / 潜伏叉取 | 仅系列描述 | — | https://www.hikrobotics.com/cn/mobilerobot/LMR | date unknown | high | 官网无数值 |
| 辊筒顶升模块 Interroll LCP（MiR 生态） | 载重 / 尺寸 / 输送速度 | ≤50 kg / 420×800 或 620×1000 mm / 0.11–0.30 m/s | — | https://mobile-industrial-robots.com/products/mir-go/interroll-lcp-amr-top-module | date unknown | medium | 非国产，仅作辊筒式 AMR 参考；价格未给 |
| 国产辊筒 AMR | 全部规格、价格 | **NOT FOUND — needs quote** | — | https://www.hikrobotics.com/cn/mobilerobot/CMR | date unknown | high | 海康移载机器人页面产品列表加载失败 |
| 连廊坡度能力 | 除极智嘉 P 系列 2.5° 外 | **NOT FOUND — needs quote** | — | — | — | — | 连廊若有高差，必须向厂家确认坡度、坡长、过门槛缝 |

---

## 4. 发货区托盘 AGV / 无人叉车

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 快仓 FD140 | 额载 / 举升 / 空载速度 / 最小巷道 / 续航 | 1400 kg / 3000 mm / 1.3 m/s / 2500 mm / 8 h | — | https://www.quicktron.com.cn/zh_CN/products/f-series | date unknown | high | 托盘 1200×800、1200×1000 mm；SLAM；外形未给 |
| 快仓 FD150 | 额载 / 举升 / 空载速度 / 最小巷道 | 1500 kg / 3244 mm / 2 m/s / 2500 mm | — | 同上 | date unknown | high | 同上 |
| VisionNav VNP15（堆高） | 额载 / 举升 / 速度 | 1500 kg / 3000 mm 标准（可选 3500–4500） / 1.5 m/s | — | https://www.visionnav.com/product/detail/vnp15-pallet-stacker-agv | date unknown | high | 最小堆垛巷道 1424 mm；转弯通道 3300 mm；转弯半径 1490 mm；**门架收缩高度未给，需确认能否进 ~4 m 净高** |
| VisionNav VNST20（窄体搬运） | 额载 / 外形 / 速度 | 2000 kg / 1620×800×1830 mm / 1.8 m/s | — | https://www.visionnav.com/product/detail/vnst20-pallet-stacker-agv | date unknown | high | 起升 115 mm；堆垛巷道 2250 mm；转弯通道 1900 mm |
| VisionNav VNT30-01（托盘搬运） | 额载 / 速度 | 3000 kg / 1.6 m/s | — | https://www.visionnav.com/product/detail/vnt30-01palletjackagv | date unknown | high | 起升 125 mm；堆垛巷道 2600 mm；转弯通道 2300 mm |
| 海康 叉取系列 | 堆高 1–3 t、最高 6 m；搬运最高 2 m/s | — | — | https://www.hikrobotics.com/cn/mobilerobot/FMR | date unknown | high | 系列级描述，无型号参数 |
| REEMAN BBOT25F 托盘式全向堆高机器人 | 中标单价 | 322,500 | 元/台 | https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250928/8a69d6c0998b5e1a01998f0884c87d09.html | 2025-09-28 | high（公告）/ 代表性低 | 教学实训项目；含税与否公告未注明；技术参数未列 |
| 爬坡、门架收缩高度、价格（主流品牌） | — | **NOT FOUND — needs quote** | — | — | — | — | |

---

## 5. 配套：工作站、输送线、WMS/WCS、网络、充电

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 海柔 HaiStation 工作站 | 效率 | ≤600 | 箱/h | https://www.hairobotics.cn/products/haistation | date unknown | high | 占地只写「小」，无数值 |
| 极智嘉 PopPick 工作站 | 效率 / 外形 | 650 箱/h / 4.5×1.6×4.2 m | — | §2.2 newequipment 链接 | 2023-02-16 | medium | |
| 极智嘉 RS Hyper Max 工作站 | 效率 | >800 | 箱/h | §2.2 robotics247 链接 | 2026-08-13 | medium | |
| 网络（海柔） | Wi-Fi | 5 GHz、支持漫游；A42T 可选 5G | — | https://www.hairobotics.cn/products/haipick-a42t | date unknown | high | 覆盖密度、AP 数量**未给**，需厂家做网络勘测 |
| 网络 AP / 交换机（实训项目） | 中标单价 | 1,000 元/个（ONV-MAP3000GE-PXN）；6,200 元/台（交换机） | 元 | Sichuan 公告（见 §4） | 2025-09-28 | high（公告）/ 代表性低 | |
| 充电（海柔） | 满充 / 快充 | 约 1 h / 32 min | — | https://www.hairobotics.cn/products/haicharger | date unknown | high | |
| 充电（极智嘉 P 系列） | 车桩比 | 1:8–1:10，另加 1 个备用桩 | — | https://www.geekplus.com/hubfs/P-series-2.pdf | date unknown | high | 充 10 min 可工作 1.5–2 h |
| 充电（海康 CTU） | 充电 / 续航 | ≤2 h / 6–8 h | — | https://www.oskon.com.tr/en/mobile-robot/ctu | date unknown | medium | |
| 皮带输送机（实训项目） | 8000×800×750 mm PVC，单价 | 20,000 | 元/台 | Sichuan 公告 | 2025-09-28 | high（公告）/ 代表性低 | 国产小厂（冠鹏机械） |
| 出库 / 入库缓存工作站（实训项目） | 单价 | 27,500 / 6,000 | 元/套 | Sichuan 公告 | 2025-09-28 | high（公告）/ 代表性低 | 巨将智造 |
| WMS / WCS（实训项目） | 单价 | 198,000 / 168,000 | 元/套 | Sichuan 公告 | 2025-09-28 | high（公告）/ 代表性低 | 翰智；另有料箱机器人调度系统 90,000、库位管理系统 90,000 元/套 |
| 主流厂商 WMS/WES/RCS 许可费 | — | **NOT FOUND — needs quote** | — | — | — | — | 海柔 HaiQ、极智嘉 RMS/WES 无公开价 |

---

## 6. 消防（中国规范）

### 6.1 GB 50016-2014（2018 年版）《建筑设计防火规范》

来源：规范全文 PDF（中国消防资源网排版，大连化物所站点托管）https://ylaqjdb.dicp.ac.cn/__local/B/50/27/DE69BE1DA05C0B3C39F030E7790_97E042CF_629214.pdf 。我把条文页渲染成图片后逐条核对。2018 年版实施日期 2018-10-01（工标库页面，snippet）。可信度 high（标准原文转载）。

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 表 3.1.3 储存物品火灾危险性 | 丙类 | 1. 闪点 ≥60 ℃ 的液体；2. 可燃固体 | — | 上述 PDF | 2018 版 | high | 注塑件、PP/PE 周转箱、纸箱、树脂粒都是可燃固体，按**丙类 2 项**（推断依据是条文定义；条文说明里的举例表**未取得**） |
| 3.1.4 | 混存 | 同一仓库或防火分区内存放不同物品时，按火灾危险性最大的物品确定 | — | 同上 | 2018 版 | high | |
| 表 3.3.2 | 丙 2 项、一二级耐火、多层仓库 | 每座 4800；每个防火分区 1200 | m² | 同上 | 2018 版 | high | 最多层数不限；单层 6000/1500；高层 4000/1000；地下 300 |
| 表 3.3.2 | 丙 1 项、一二级耐火、多层仓库 | 每座 2800；每个防火分区 700 | m² | 同上 | 2018 版 | high | 最多 5 层 |
| 表 3.3.2 | 丙 2 项、三级耐火、多层 | 每座 1200；每个防火分区 400 | m² | 同上 | 2018 版 | high | 最多 3 层 |
| 3.3.3 | 设自动灭火系统 | 仓库每座最大允许占地面积和每个防火分区最大允许建筑面积可增加 **1.0 倍** | — | 同上 | 2018 版 | high | 派生：丙 2 项多层仓库设自动灭火后，防火分区为 1200×2 = 2400 m² |
| 本层面积对比 | 27×50 | 1350 | m² | 用户提供 | — | — | 派生：1350 > 1200（不设喷淋时需分区），1350 < 2400（设喷淋时可为一个分区）。需按实测面积复核 |
| 3.3.6 | 厂房内中间仓库 | 甲、乙、丙类中间仓库应采用**防火墙**和耐火极限不低于 **1.50 h** 的不燃性楼板与其他部位分隔；面积按 3.3.2、3.3.3 | — | 同上 | 2018 版 | high | 本项目首层仓储与 2、3 层的关系必须按此核对 |
| 3.3.9 | 仓库内办公 | 员工宿舍严禁设在仓库内；办公、休息室设在丙、丁类仓库内时，用 2.50 h 防火隔墙和 1.00 h 楼板分隔，并设独立安全出口 | — | 同上 | 2018 版 | high | |
| 3.3.10 | 物流建筑 | 储存区与作业区用防火墙完全分隔并满足条件时，储存区防火分区面积可按表 3.3.2 增加 3.0 倍 | — | 同上 | 2018 版 | high | 条件之一：储存非泡沫塑料等丙类物品，且耐火等级不低于**一级**，并全部设自动灭火和火灾自动报警（自动化控制的丙类高架仓库除外）。既有厂房的耐火等级**未知** |
| GB 55037-2022《建筑防火通用规范》 | 实施日期 | 2023-06-01（强制性工程规范，替代 GB 50016 部分强条） | — | https://www.chinesestandard.net/Related.aspx/GB55037-2022 | — | low | snippet only；**原文未取得，需复核其对仓库和中间仓库的规定** |

### 6.2 GB 50084-2017《自动喷水灭火系统设计规范》

来源：中国建筑科学研究院建筑防火研究所「消防规范网」逐章全文，表格是图片，我已逐张核读。发布 2017-05-27，实施 2018-01-01（工标库 https://www.gongbiaoku.com/mobile/book/g3n182519wr ）。5.0.4、5.0.5、5.0.8 等为强制性条文。

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 附录 A 续表 | 仓库危险级 Ⅰ 级 | 食品、烟酒；木箱、纸箱包装的不燃、难燃物品等 | — | https://gf.cabr-fire.com/article-25925.htm | 2017 版 | high | |
| 附录 A 续表 | 仓库危险级 Ⅱ 级 | 木材、纸、皮革、谷物、棉毛麻丝化纤、家用电器、电缆、**B 组塑料与橡胶及其制品**、钢塑混合材料制品、**各种塑料瓶盒包装的不燃、难燃物品**及各类物品混杂储存的仓库等 | — | 同上 | 2017 版 | high | |
| 附录 A 续表 | 仓库危险级 Ⅲ 级 | **A 组塑料与橡胶及其制品**；沥青制品等 | — | 同上 | 2017 版 | high | |
| 附录 B | A 组塑料 | ABS、聚甲醛、PMMA、FRP、PET、聚丁二烯、**聚碳酸酯、聚乙烯、聚丙烯、聚苯乙烯**、聚氨酯、高增塑 PVC、SAN 等 | — | https://gf.cabr-fire.com/article-25926.htm | 2017 版 | high | PP/PE 周转箱和 ABS/PC 制件都属于 A 组 → **Ⅲ 级**（推断，需按实际材质确认） |
| 附录 B | B 组塑料 | 醋酸纤维素、氟塑料、尼龙、三聚氰胺甲醛、酚醛、硬 PVC、PVDC、PVDF、PVF、脲甲醛等 | — | 同上 | 2017 版 | high | 「粉末、颗粒、压片状的 A 组塑料」列在 B 组清单之后。原料粒料可能按 B 组（Ⅱ 级），条文归属**需消防设计确认** |
| 表 5.0.4-2（Ⅱ 级） | 单/双/多排货架，储物高 ≤3.0 m | 喷水强度 8.0；作用面积 160；持续 1.5 h | L/(min·m²)；m² | https://gf.cabr-fire.com/article-25863.htm | 2017 版 | high | 最大净空高度 9.0 m |
| 表 5.0.4-2（Ⅱ 级） | 货架储物高 3.0–3.5 m | 12.0；200；1.5 h | 同上 | 同上 | 2017 版 | high | |
| 表 5.0.4-3（Ⅲ 级货架）序号 1 | 最大净空 4.5 m，储物高 1.5–3.0 m | 12.0，不设货架内置喷头 | L/(min·m²) | 同上 | 2017 版 | high | 表注：作用面积 ≥200 m²，持续 ≥2 h |
| 表 5.0.4-3 序号 2 | 净空 6.0 m，储物 1.5–3.0 m | 18.0 | L/(min·m²) | 同上 | 2017 版 | high | |
| 表 5.0.4-3 序号 3 / 4 | 净空 7.5 m，储物 3.0–4.5 m | 24.5（无货架内置）或 12.0 加 1 层货架内置（高 3.0 m，K80） | L/(min·m²) | 同上 | 2017 版 | high | 4 m 净高下若储物超过 3.0 m 适用哪一行，**需消防设计判定** |
| 5.0.7 | 货架层板 | 钢制货架用通透层板，通透面积 ≥50%；木货架或封闭层板按堆垛储存设计 | — | 同上 | 2017 版 | high | 料箱机器人货架多为角钢托条，需核实是否算通透 |
| 5.0.8 | 货架内置喷头 | 净空或储物高度超过 5.0.5 时设置；Ⅲ 级自地面每 1.5–3.0 m 一层；最高层距储物顶 ≤3.0 m；间距 2–3 m；上方层板应为实层板 | — | 同上 | 2017 版 | high | 同时影响机器人取放空间和货架设计 |
| 表 5.0.5（ESFR） | 最小适用工况 | Ⅰ、Ⅱ 级等：最大净空 9.0 m 起列 | — | 同上 | 2017 版 | high | 表内没有低于 7.5 m 净空的行，**4 m 净高不属 ESFR 的典型场景** |
| 表 5.0.6（仓库型特殊应用喷头） | 最低列表工况 | 最大净空 7.5 m、储物 6.0 m | — | 同上 | 2017 版 | high | 同上 |
| 7.1.6 | 溅水盘与顶板距离 | 75–150 mm；在梁底下方平面布置时，与顶板距离 ≤300 mm | mm | https://gf.cabr-fire.com/article-25882.htm | 2017 版 | high | 条文后半句（与梁底距离）未取得原文 |
| **表 7.1.8** | 溅水盘与保护对象最小垂直距离 | 标准覆盖面积、扩大覆盖面积喷头 **450**；特殊应用、ESFR **900** | mm | 同上 | 2017 版 | high | **直接限制 4 m 净高下的储物顶面** |
| 7.1.8 | 仓库通道上方 | 宜设喷头；喷头与保护对象水平距离 ≥0.30 m | m | 同上 | 2017 版 | high | |
| 7.1.9 | 货架内置喷头 | 与其下部储物顶面垂直距离 ≥150 mm | mm | 同上 | 2017 版 | high | |
| 表 5.0.4-5（混杂储存） | 数值 | **未转录** | — | 同上（图片） | — | — | 需补读 |

### 6.3 AGV 充电区

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 仓库内 AGV/锂电池充电区的防火分隔或间距 | — | **NOT FOUND** | — | — | — | — | 搜索额度用尽，未检索到条文。需查 GB 55037-2022、地方消防技术规定和《仓库防火安全管理规则》（公安部令第 6 号；上海消防站点 PDF 证书错误，未读到） |

---

## 7. 价格汇总（只列找到的；没有一条是本项目的报价）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| 多层料箱搬运机器人（巨将智造 AGV-LKX001） | 中标单价 | 96,250 | 元/台 | https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250928/8a69d6c0998b5e1a01998f0884c87d09.html | 2025-09-28 | high（官方公告）/ 代表性低 | 四川职业技术学院实训项目，总价 345 万元；新设备；公告未注明是否含税；**不是工业级主流品牌** |
| 潜伏式顶升料箱机器人（同上 AGV-JSX001） | 中标单价 | 41,500 | 元/台 | 同上 | 2025-09-28 | 同上 | |
| 对应充电桩 | 中标单价 | 38,000（多层）；26,000（潜伏） | 元/台 | 同上 | 2025-09-28 | 同上 | |
| 托盘式全向堆高机器人 REEMAN BBOT25F | 中标单价 | 322,500 | 元/台 | 同上 | 2025-09-28 | 同上 | 充电桩 55,500 元 |
| WMS / WCS / 机器人调度 / 库位管理 | 中标单价 | 198,000 / 168,000 / 90,000 / 90,000 | 元/套 | 同上 | 2025-09-28 | 同上 | |
| 海康机器人 移动机器人均价（全品类混合） | 2019 / 2020 / 2021 / 2022 年 1–9 月 | 7.89 / 6.60 / 7.38 / 7.21 | 万元/台 | https://news.qq.com/rain/a/20230311A05WWT00 | 2023-03-11 | medium | 罗戈网转载，口径为招股书收入/销量；混合了潜伏、叉取、料箱、移载；含税与否未说明 |
| 海柔：济南职业学院自动化仓储项目 | 中标总价 | 213.63 | 万元 | https://stock.10jqka.com.cn/20260916/c679974205.shtml | 2026-09-16（报道）；中标为 2024-03 | low | 二手报道，称其中海柔设备（伸缩升降机器人、WMS、输送线工作站、料箱货架）「逾百万元」；原公告未取得 |
| 海柔 ACR 投资回收期 | 最短 | 12 | 月 | https://news.qq.com/rain/a/20260916A05Q6600 | 2026-09-16 | medium | 智通财经转述招股书，属厂商口径 |
| 快仓 QuickBin 回本周期 | — | 1–2 | 年 | https://www.quicktron.com.cn/zh_CN/solutions/quick-bin | date unknown | low（营销） | |
| AGV 价格区间（磁条 500 kg 标准型 / 激光 SLAM 大型） | — | 4–8 / 15–25 | 万元/台 | https://www.sohu.com/a/899072573_120853013 | 2025 | low | snippet only；商家文章 |
| 海柔、极智嘉、快仓、海康：单台、工作站、软件、项目报价 | — | **NOT FOUND — needs quote** | — | — | — | — | 招股书（极智嘉 2590.HK、海柔 2026-09 递表、海康创业板）分产品单价未检索到 |

---

## 8. 布置规则（只列有来源的数值）

| item | spec | value | unit | source URL | date | credibility | notes |
|---|---|---|---|---|---|---|---|
| ACR 巷道 | 海柔 A3-G / A3-M / A3S-G | 1000 / 800 / 850 | mm | §2.1 | date unknown | high | 回转直径 1650 / 1520 / 1436 mm |
| CTU 巷道 | 海康 F0-50SC / F0-50DC / F0-50DCH / F0-50DCW | 900 / 1000 / 1100 / 1270 | mm | §2.4 | — | medium | |
| 挂架/挂轨通道 | 快仓 QuickBin Ultra / 海柔闪攀 / 极智嘉 RS Air | 860 / 850（货架间距） / 1015 | mm | §2.1–2.3 | — | high / medium | |
| 货架到人 | P 系列回转直径 | 950 / 1095 / 1325 | mm | §2.2 | date unknown | high | 货架底高 300 / 215 mm |
| 托盘 AGV 通道 | 快仓 FD140/FD150 最小巷道 | 2500 | mm | §4 | date unknown | high | |
| 托盘 AGV 通道 | VisionNav VNP15 堆垛 / 转弯通道 | 1424 / 3300 | mm | §4 | date unknown | high | |
| 喷头与储物 | 垂直 ≥450 mm（标准喷头）；水平 ≥0.30 m | — | — | §6.2 | 2017 版 | high | |
| 地面平整度 | 海柔 A3-G ±3 mm/2.25 m²；A3S-G ±4 mm/2.25 m²；极智嘉 P 系列 8 mm/2 m²、台阶 2 mm、缝 5 mm | — | — | §2.1、§2.2 | — | high | 落地板需实测 FF/FL，或按厂家方法验收 |
| 与柱的净距、工作站间距、缓存区、交通流线宽度 | — | **NOT FOUND — needs quote** | — | — | — | — | 公开资料里没有通用数值，需厂家按实际柱网仿真出图 |
| 仓库堆垛间距（墙距、柱距、梁距、主通道） | 《仓库防火安全管理规则》 | **NOT FOUND**（页面证书错误，未读到） | — | https://yw.xfjyzd.sh.gov.cn/uploads/xiaofang/doc/仓库防火安全管理规则.pdf | — | — | 需补读 |

---

## 9. 缺口清单（建议向 2–3 家厂商同时发 RFQ）

1. **实测**：梁底净高（每跨）、喷淋/风管/灯具标高、柱截面、地坪 FF/FL 和沉降缝位置。否则所有机型都无法定型。
2. **低机身版本**：海柔 A42 或 A3-G 在梁下 ~4 m 时的最大机身高度和最高取箱层；极智嘉 PopPick 是否有 <4 m 工作站；快仓 QuickBin Ultra / 海柔闪攀 / 极智嘉 RS Hyper 的最低货架高度和所需净空。
3. **存储密度**：请厂家在 27×50 m、9×7.1 m 柱网、600×400 箱下出布局和库位数，统一口径（箱/m² 建筑面积）。
4. **吞吐**：每台机器人、每个工作站的入库和出库箱/h（含连廊来箱节拍）。
5. **楼间连廊**：AMR 坡度上限、坡长、门槛/缝宽、户外或半户外温湿度、二维码或 SLAM 导航在连廊的可行性。
6. **价格**：机器人单价、工作站、货架（按库位）、充电桩、WMS/WCS/RCS 许可、实施和年度维保。注明含税与否、交钥匙范围、新机。
7. **消防**：由消防设计单位确认以下事项：
   - 仓库危险级取 Ⅱ 级还是 Ⅲ 级（制件和周转箱的实际材质）；
   - 储物高度与喷淋行的对应；
   - 货架层板是否算通透；
   - 中间仓库的防火墙和 1.50 h 楼板分隔；
   - GB 55037-2022 的适用条款；
   - AGV 锂电池充电区的要求；
   - 既有厂房的耐火等级。
8. **网络**：5 GHz Wi-Fi 覆盖勘测、AP 数量、是否需要 5G 专网（海柔 A42T 支持 5G）。

---

## 10. 来源 URL 一览

- 海柔：https://www.hairobotics.cn/ ；/products/haipick-a42 ；/products/haipick-a42t ；/products/haipick-a3 ；/products/haipick-a3s ；/robots/haiclimber ；/products/haistation ；/products/haicharger ；/products/haipick-k50 ；https://www.tmtpost.com/7498237.html
- 极智嘉：https://www.geekplus.com/hubfs/P-series-2.pdf ；https://www.geekplus.com/shelf-to-person-picking-0 ；https://geekplus.com/shelf-to-person-picking ；https://www.geekplus.com/robot/rs-robot ；https://www.geekplus.com/roboshuttle ；https://www.geekplus.com/technology-detail-page/p-series ；https://www.newequipment.com/home/product/55112435/72521-geeks-next-generation-system-poppick-goods-to-person-picking-system ；https://www.robotics247.com/article/geekplus-unveils-roboshuttle-hyper-tote-to-person-climbing-amr
- 快仓：https://www.quicktron.com.cn/zh_CN/products/c-series ；/products/m-series ；/products/f-series ；/landing/quick-bin-ultra ；/solutions/quick-bin
- 海康：https://www.oskon.com.tr/en/mobile-robot/ctu ；https://prostech.vn/wp-content/uploads/2022/04/Carton-robots-TDS.pdf ；https://www.hikrobotics.com/cn/mobilerobot/CTU ；/LMR ；/FMR ；/CMR
- 其他：https://www.mushiny.com/Shuttle-AMR.html ；https://www.swisslog.com/en-us/case-studies-and-resources/blog/autostore-system-flooring ；https://mobile-industrial-robots.com/products/mir-go/interroll-lcp-amr-top-module ；https://www.visionnav.com/product/detail/vnp15-pallet-stacker-agv ；/vnst20-pallet-stacker-agv ；/vnt30-01palletjackagv
- 价格：https://ggzyjy.sc.gov.cn/jyxx/002002/002002003/20250928/8a69d6c0998b5e1a01998f0884c87d09.html ；https://news.qq.com/rain/a/20230311A05WWT00 ；https://stock.10jqka.com.cn/20260916/c679974205.shtml ；https://news.qq.com/rain/a/20260916A05Q6600
- 规范：https://ylaqjdb.dicp.ac.cn/__local/B/50/27/DE69BE1DA05C0B3C39F030E7790_97E042CF_629214.pdf （GB 50016-2014/2018）；https://gf.cabr-fire.com/article-25863.htm （GB 50084 第 5 章）；https://gf.cabr-fire.com/article-25882.htm （7.1）；https://gf.cabr-fire.com/article-25925.htm （附录 A）；https://gf.cabr-fire.com/article-25926.htm （附录 B）；https://www.gongbiaoku.com/mobile/book/g3n182519wr
