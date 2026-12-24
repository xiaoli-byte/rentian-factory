# 凯颜集团稔田厂区：三维网页、图纸和生成程序

稔田厂区（宝安福海稔田社区工业区 28 号园区）26 栋、28 栋搬迁改造的三维展示页、现行图纸，以及生成它们的程序。

## 直接部署三维网站

在部署机的 `main` 分支拉取后，运行 `python3 deploy/unpack.py`。完整静态部署包已随仓库提供，无需另传素材或安装建模工具。只发布解压结果中的 `www/`，现有监控服务保持原状。见[部署步骤及验收](deploy/README.md)。

部署包包含网页展示所需的模型和图片。实拍原片、视频、原始渲染素材、报价及采购资料在本地保管。

## 目录

| 目录 | 内容 |
|---|---|
| `deploy/` | 当前三维网页的静态 ZIP 分卷、校验信息和解压工具 |
| `网页/` | 三维网页和它们的源码、模型、图片 |
| `模型/` | 生成程序：Blender 建模脚本（`build_*.py`）、网页素材导出（`export_*.py`）、图纸和清单生成（`make_*.py`）、布局参数 |
| `无人仓储系统/` | 无人仓储系统（WMS + 数字孪生）源码。三维页打包时引用它的布局、三维场景和仿真代码，见其中的 README |
| `参考资料/` | 生成程序的输入：装修公司图纸及从中提取的数据、用电需求、调研和价格资料 |
| `布局规划/` | 现行正式图纸：`全套图纸_<日期>/`（建施、装施、电施、暖施、水施、消施、消防报建、管综、设计变更、平面布置，DXF + PDF；仓库只留最新一份，合订本 PDF 太大，只留在本地），天车 / 行车对装修的调整 |

## 三维网页

| 页面 | 内容 | 源码 |
|---|---|---|
| `网页/稔田厂区三维.html` | 厂区三维（首页）。只有这一份，不再分 V5 / V6 和总览版：外景、各层室内、漫游镜头、设备图鉴都在里面；模型和渲染图在 `网页/data/`，要经 HTTP 打开（见下），不能双击。生成物，只留在本地 | `网页/campus-src/` |
| `网页/楼上各层/index.html` | 26 栋、28 栋楼上各层 | `模型/build_floors_upper.py`、`模型/export_floors_upper_web.py` |
| `网页/26栋注塑车间/index.html` | 26 栋首层注塑车间 | `模型/build_injection_26.py`、`模型/export_injection_26_web.py` |
| `网页/无人仓储演示.html` | 无人仓储运行演示 | `网页/demo-src/` |
| `网页/稔田厂区翻新.html` | 外墙翻新方案对比（与 `index.html` 相同） | `模型/build_campus.py`、`模型/export_web.py` |
| `网页/稔田生产布局.html` | 生产布局（与 `生产布局v2.html` 相同） | `模型/factory_layout_v2.py`、`模型/export_layout_page_v2.py` |
| `网页/film/index.html` | 录屏用的自动播放影片（约 3 分 10 秒）：对话 → 现场实拍 → 消防图 → 实地扫描测绘成 CAD → 图纸设计调整 → 三维工厂 → 仓储 / 注塑（含中排行车换模）/ 配送 | 页面本身；素材由 `模型/make_film_assets.py` 生成，三维部分嵌的是 `网页/film/3d/` 里的一份单文件三维页（摆镜头用；要更新，先 `node 网页/campus-src/buildTourV5.mts --zip 网页/稔田厂区_整厂三维漫游.zip`，再运行 `make_film_assets.py`） |

厂区三维页有中英两版，右上角 EN / 中文 切换，选择记在浏览器里；链接末尾加 `#en` 或 `#zh` 直接指定语言。线上另有 `/en/`、`/zh/` 两个入口，给其他网站按语言跳转用（英文站链 `/en/`，中文站链 `/zh/`）：它们只是转到首页并带上 `#en` / `#zh`，由 `monitor/deployment/package_site.py` 打包时写进静态包，本地预览的 `网页/` 目录里没有。没选过的按所在地区：设备时区在大陆、港澳台的显示中文，其他地区看浏览器语言，是中文就显示中文，不是就显示英文（`bilingual.ts` 的 `firstLang()`，不查 IP）。文字写法见 `网页/campus-src/bilingual.ts`：加界面文字时中英一起写。设备图鉴和渲染图说明的英文在 `equipmentEn.ts`，摄像头位置名称的英文在 `monitor/places.ts`，按中文原文对照，没对上的显示中文，所以这些中文改了要同步改对照。

本地预览：

```bash
node 网页/serve_preview.mjs
```

然后打开 http://localhost:8775/ 。影片页是 http://localhost:8775/film/ ，全屏后按空格开始，用录屏软件录下来；文案和对话在页面脚本开头的 `CFG` 里改。

## 重新生成

- 改动仓储布局后，在仓库根目录运行 `npm --prefix 无人仓储系统/server run build`、`node 模型/export_wms_layout.mjs`、`python 模型/make_campus_data.py`，再出图或打包三维页。布局快照在本地生成。运行 `python 模型/test_door_swings.py` 检查平面门扇是否相交。

- 厂区三维页：`python 模型/make_campus_data.py && node 网页/campus-src/build.mjs`，写出 `网页/稔田厂区三维.html` 和 `网页/data/`。读工作区里的源码，楼上 2F / 3F 用 `网页/楼上各层/model/` 的现行模型，所以楼上改完要先在 Blender 里重新导出。外景和设备模型、渲染图取自本地素材包 `网页/campus-src/三维素材.zip`（不提交，别删）。打包用 `无人仓储系统/web/node_modules` 里的 esbuild 和 three，第一次先在 `无人仓储系统/web` 里执行 `npm install`。12-16 以前的 V5 / V6 和旧总览页在 `网页/_旧版本/`。
- 六层装修模型（两栋 1F–3F 的 GLB，装修几何和材质都在里面）由 `模型/fitout/` 的 Blender 流程生成，不进仓库。打包厂区三维页时读 `.local/fitout`；这个目录没有就不报错、退回旧楼层模型，所以打包输出里要看到「六层装修模型」一行。本机没跑那条流程时从静态包还原：`python deploy/unpack.py`（`.local/` 里已有同名目录说明解过了，跳过），再 `node 网页/campus-src/restoreFitout.mjs`，然后重新打包。静态包出新版后要重新还原一次。
- 无人仓储演示页：`node 网页/demo-src/build.mjs`。
- 天车（空轨）路线：12-16 起按「避开人流」排（主轨不沿主通道、走廊走，只垂直横穿），躲的天花设备、管线按现行设计。楼上布局、暖施或管综改了以后依次跑 `python -X utf8 模型/天车装修调整/export_current_items.py`（导出现行的灯、天花机、净化送风口、管线）→ `python -X utf8 模型/make_overhead_routes.py`（写 `网页/campus-src/overhead_routes.json`）→ `python -X utf8 模型/check_overhead.py` → 在 `模型/天车装修调整/` 里 `python -X utf8 adjust_current.py <输出目录> [原路线 json]`、`python -X utf8 make_xlsx.py <输出目录>/adjust.json <清单.xlsx> 避开人流`（标注图画在现行全套图纸上），再重建厂区三维页；给厂家的询价包是 `python -X utf8 模型/make_rfq_overhead.py`。交付的 xlsx、dxf 要另存明文。
- 建模脚本在 Blender 里运行，生成的 `.blend` 不提交。
- 图纸脚本用 `python -X utf8 模型/<脚本>.py` 运行，用法写在每个脚本开头。
- `_preview*.html` 是构建脚本写出的本地预览页，不提交。`campus-src/make_static_site.mjs` 打静态站：首页取 `稔田厂区三维.html` 和 `data/`，楼上各层取 `楼上各层/_preview.html`，运行前先构建一次。

## 本机 DLP 透明加密

开发机装有 DLP 透明加密，不在白名单里的程序（如 esbuild、部分终端里的 python）读到的是密文。构建脚本因此都由 node 读文件再交给 esbuild。详见 `无人仓储系统/README.md`。
