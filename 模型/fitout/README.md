# 六层装修模型

从发图工作副本读取建施、装施、暖施、电施和管综共用的几何与标高。导出 Blender 总模型、按楼层组织的 GLB 和单文件会审页。尺寸在出图程序与模型内用米，构件说明按毫米显示。

## 输入与环境

- 使用与发图同版的项目副本，须包含 `模型/_wms_layout_data.py`、卫生间和梁位等设计模块，以及仓储端门宽、更衣区等配置。精简的会审代码仓库可能缺少这些资料。只加载可信工作副本的 Python 模块。
- 变更 04 发图包的全套 CAD 文件名仍带 20261219。准备阶段读取建施门窗表的八列和新建墙体图的门弧，并核验出图程序的门窗规格、数量和变更后的桥架。送审图纸和布局快照留在本地。
- 需要安装出图程序的 Python 依赖（含 ezdxf 和 Shapely 2）、Node.js 22.18 或更高版本、`无人仓储系统/web` 的 npm 依赖和 Blender。已在 Blender 5.3 的后台模式下验证。Blender 的 Python 可从 `.local/fitout-libs` 加载与它版本匹配的 Shapely。可用 `FU_FONT` 指定中文字体。
- 建议取消旧的 `RT_WMS_DATA` 环境变量。显式指定它时出图程序按完整快照处理，会跳过门宽、门凹和风淋等配置的合并。

## 生成与验证

在项目根目录执行，先设置 `DESIGN` 指向发图项目根目录、`CAD` 指向其全套 CAD 压缩包、`BLENDER` 指向 Blender 可执行文件。

```sh
python3 模型/fitout/test_geometry.py
python3 模型/fitout/prepare.py --source "$DESIGN" --cad "$CAD"
node 模型/fitout/equipment.mjs
RT_DESIGN_MODEL="$DESIGN/模型" "$BLENDER" -b --factory-startup --python-exit-code 1 -P 模型/fitout/build_blender.py
python3 模型/fitout/verify_glb.py
node 网页/campus-src/buildFitout.mjs
```

默认输出在 `.local/fitout`，单文件和分层模型在其 `交付` 子目录。更换目录时，给 `prepare.py` 传 `--out 目录`、给 `equipment.mjs` 传同一目录作首个参数，并为 Blender 和网页构建设置 `RT_FIT_DIR`。回读程序接受同一目录作为位置参数。

## 变更 05 会审稿

变更 04 的 CAD 保留原墙。以这个 CAD 准备模型时，加 `--sewing-windows` 可以比较三个柱间开窗的效果，原门窗表维持 142 处。变更 05 的 CAD 会自动识别三樘已经列入门窗表的固定观察窗，整套 145 处。模型读取前核对新建墙体图与两份平面布置图的窗号、窗框和墙体断口。构件表中可检索 GC-01 至 GC-03，会审页可在同一视角切回原墙。

有变更 05 的全套 CAD 时，直接按上面的生成流程设置 `CAD` 即可。需要从 12 月 20 日发图包重制时，另需 PyMuPDF 和支持中文的 CAD 字体。将 `BASE_CAD` 和 `BASE_PDF` 指向该包的 29 份 DXF 压缩包与 223 页合订本。以下命令在项目根目录运行，`DESIGN` 和 `BLENDER` 仍按上文设置。

```sh
python3 模型/fitout/prepare.py --source "$DESIGN" --cad "$BASE_CAD" --sewing-windows --out .local/study
node 模型/fitout/equipment.mjs .local/study
RT_FIT_DIR="$PWD/.local/study" RT_DESIGN_MODEL="$DESIGN/模型" "$BLENDER" -b --factory-startup --python-exit-code 1 -P 模型/fitout/build_blender.py
python3 模型/fitout/revise_drawings.py --source "$DESIGN" --cad "$BASE_CAD" --pdf "$BASE_PDF" --model .local/study --out .local/review05
python3 模型/fitout/prepare.py --source "$DESIGN" --cad .local/review05/00_*.zip
node 模型/fitout/equipment.mjs
RT_DESIGN_MODEL="$DESIGN/模型" "$BLENDER" -b --factory-startup --python-exit-code 1 -P 模型/fitout/build_blender.py
python3 模型/fitout/verify_glb.py
node 网页/campus-src/buildFitout.mjs
```

出图使用新目录，输出全套 PDF、分册、8 页改图摘录、变更附图和 CAD 压缩包。建施-11 的定位以原结构柱内边为准。配套二层底图只同步建筑窗位及图签，保留各专业布置和既有报建底图的待审属性。施工前须由设计单位核定防火分隔、开洞条件、玻璃及构造。工程图、效果图、模型和现场数据不随源码提交。

`python3 -m unittest discover -s 模型/fitout` 可使用虚拟柱网及门窗数据运行回归测试。网页发布方式见[三维站点部署说明](../../网页/campus-src/monitor/deployment/README.md)。

## 厂区漫游与检查

有本地三维素材包时，执行 `node 网页/campus-src/buildTourV5.mts --fitout .local/fitout`。可加 `--zip 路径` 生成离线包。构建器默认使用通过回读的本地 `ready.json`，也支持用 `--legacy-floors` 对照旧模型。使用新版模型时，主场景只复用原来的动态设备，装修几何由六个 GLB 统一提供。

- 在构件表中搜索窗号、门号、回风柱编号或“开向复核”。单看模式保留门框、门扇和卷帘片的关联。拖动开度滑块时，风淋互锁门保持闭合。
- 注塑一层无吊顶。原顶标高来自管综，梁位按管综柱网假设 A 示意，未作结构实测。窗框截面、材料颜色、光泽与五金为样板表现。借光对比使用相同的灯位和曝光，未做照度计算。
- GLB 回读检查实际玻璃的透光模式和几何范围、门轴、夹芯板、回风百叶、吊顶以及原顶。检查不替代结构、消防或设备厂家的专业核定。

所有生成的图纸、模型、会审页面、预览和中间数据均保留在本地。
